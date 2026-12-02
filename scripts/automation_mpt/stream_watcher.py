#!/usr/bin/env python3
"""Autonomous Stream Discovery, Download & Dynamic Clip Generator for GameZone.

Monitors creator feeds (Twitch & YouTube), discovers live streams and completed VODs,
downloads high-energy segments, detects per-creator facecam coordinates, and provides
crop configurations for Instagram-style split-screen and single-screen vertical layouts.
"""

from __future__ import annotations

import json
import os
import pathlib
import random
import subprocess
import sys
import time
from typing import Any

import cv2
import numpy as np

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SCRATCH_DIR = PROJECT_ROOT / "scratch"
CLIPPING_DIR = PROJECT_ROOT / "out" / "clipping"
SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
CLIPPING_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_EXE = PROJECT_ROOT / "MoneyPrinterTurbo" / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg-win-x86_64-v7.1.exe"
if not FFMPEG_EXE.exists():
    FFMPEG_EXE = pathlib.Path("ffmpeg")

# Monitored Creators, Campaigns, Facecam Locations, and Crop Coordinates
CREATORS: dict[str, dict[str, Any]] = {
    "lacy": {
        "creator_name": "Lacy",
        "platform": "twitch",
        "channel_url": "https://www.twitch.tv/lacy",
        "vods_url": "https://www.twitch.tv/lacy/videos",
        "bounty_campaign": "a5c63fad-cd53-4b81-9305-4a2d1696872a",  # $12,500 LACY Pool
        "hook_title": "LACY GTA 6 MARATHON",
        "tags": ["#LACY", "#gta6", "#grandtheftauto", "#vicecity", "#gaming", "#streamerfails"],
        "has_facecam": True,
        "facecam_position": "top-left",
        # 1920x1080 crops: top reaction 1080x646 aspect ratio (~1.67), bottom gameplay 1080x1274 aspect ratio (~0.85)
        "reaction_crop": (512, 306, 40, 20),
        "gameplay_crop": (915, 1080, 500, 0),
        "default_vod": "https://www.twitch.tv/videos/2933767012",
    },
    "kai_cenat": {
        "creator_name": "Kai Cenat",
        "platform": "youtube",
        "channel_url": "https://www.youtube.com/@KaiCenat",
        "vods_url": "https://www.youtube.com/watch?v=VZqAPdUvqnQ",
        "bounty_campaign": "1d2bcb00-c904-415f-aa82-f95b96baad86",  # $10,000 Kai Pool
        "hook_title": "KAI CENAT PLAYS GTA 6",
        "tags": ["#gta6", "#kaicenat", "#grandtheftauto", "#vicecity", "#gaming", "#streamer"],
        "has_facecam": True,
        "facecam_position": "left-center",
        "reaction_crop": (368, 220, 12, 350),
        "gameplay_crop": (915, 1080, 500, 0),
        "default_vod": "https://www.youtube.com/watch?v=VZqAPdUvqnQ",
    },
    "ishowspeed": {
        "creator_name": "IShowSpeed",
        "platform": "youtube",
        "channel_url": "https://www.youtube.com/@IShowSpeed",
        "vods_url": "https://www.youtube.com/@IShowSpeed/streams",
        "bounty_campaign": None,  # Organic growth
        "hook_title": "VIRAL STREAMER MOMENT",
        "tags": ["#gaming", "#streamer", "#viralclips", "#gamingmemes"],
        "has_facecam": True,
        "facecam_position": "auto",
        "reaction_crop": None,
        "gameplay_crop": None,
        "default_vod": "https://www.youtube.com/watch?v=kR8bhkVAgBY",
    },
    "jynxzi": {
        "creator_name": "Jynxzi",
        "platform": "youtube",
        "channel_url": "https://www.youtube.com/@Jynxzi",
        "vods_url": "https://www.youtube.com/@Jynxzi/streams",
        "bounty_campaign": None,  # Organic growth
        "hook_title": "JYNXZI VIRAL MOMENT",
        "tags": ["#jynxzi", "#gaming", "#streamerfails", "#viralclips"],
        "has_facecam": True,
        "facecam_position": "auto",
        "reaction_crop": None,
        "gameplay_crop": None,
        "default_vod": "https://www.youtube.com/watch?v=k3esjgmbphQ",
    },
    "cod": {
        "creator_name": "Call of Duty",
        "platform": "youtube",
        "channel_url": "https://www.youtube.com/@CallofDuty",
        "vods_url": "https://www.youtube.com/@CallofDuty/videos",
        "bounty_campaign": None,  # Organic growth
        "hook_title": "INSANE CLUTCH PLAY",
        "tags": ["#gaming", "#callofduty", "#warzone", "#gamer", "#fps", "#clutch"],
        "has_facecam": False,
        "facecam_position": "none",
        "reaction_crop": None,
        "gameplay_crop": None,
        "default_vod": None,
    },
}

CREATOR_ROTATION_ORDER = ["lacy", "kai_cenat", "ishowspeed", "jynxzi", "cod"]


def check_stream_status(url: str) -> dict[str, Any]:
    """Check if creator is currently live and return title and status."""
    cmd = ["uv", "tool", "run", "yt-dlp", "--print", "%(is_live)s|||%(title)s|||%(duration)s", url]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=25, errors="replace")
        if res.returncode == 0 and "|||" in res.stdout:
            parts = res.stdout.strip().split("|||")
            is_live = parts[0].strip().lower() == "true"
            title = parts[1].strip() if len(parts) > 1 else ""
            dur = float(parts[2].strip()) if len(parts) > 2 and parts[2].strip() != "NA" else 0.0
            return {"is_live": is_live, "title": title, "duration": dur}
    except Exception as e:
        print(f"Error checking {url}: {e}")
    return {"is_live": False, "title": "", "duration": 0.0}


def find_latest_vod(creator_key: str) -> dict[str, Any]:
    """Find the latest accessible VOD for a creator, avoiding live or unfinalized streams."""
    info = CREATORS.get(creator_key)
    if not info:
        raise ValueError(f"Unknown creator: {creator_key}")

    vods_url = info.get("vods_url")
    default_vod = info.get("default_vod")

    if not vods_url:
        return {"url": default_vod, "title": info["hook_title"], "duration": 3600.0}

    # If it's a direct video link, return it
    if "watch?v=" in vods_url or "/videos/" in vods_url:
        st = check_stream_status(vods_url)
        return {"url": vods_url, "title": st.get("title") or info["hook_title"], "duration": st.get("duration", 3600.0)}

    print(f"🔍 Finding latest VOD for {info['creator_name']} from {vods_url}...")
    cmd = [
        "uv", "tool", "run", "yt-dlp",
        "--flat-playlist",
        "--playlist-end", "10",
        "--print", "%(id)s|||%(title)s|||%(is_live)s|||%(duration)s|||%(live_status)s",
        vods_url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, errors="replace")
        if res.returncode == 0 and res.stdout.strip():
            for line in res.stdout.strip().splitlines():
                if "|||" in line:
                    parts = line.split("|||")
                    vid_id = parts[0].strip()
                    title = parts[1].strip() if len(parts) > 1 else ""
                    is_live = parts[2].strip().lower() == "true" if len(parts) > 2 else False
                    dur_str = parts[3].strip() if len(parts) > 3 else "0"
                    dur = float(dur_str) if dur_str != "NA" and dur_str.replace(".", "", 1).isdigit() else 0.0
                    live_status = parts[4].strip().lower() if len(parts) > 4 else ""

                    # Skip currently live, upcoming, or unfinalized streams; require a valid completed duration
                    if not is_live and live_status not in ("is_live", "is_upcoming", "post_live") and (60.0 <= dur < 45000.0):
                        if info["platform"] == "twitch":
                            clean_id = vid_id.lstrip("v")
                            v_url = f"https://www.twitch.tv/videos/{clean_id}"
                        else:
                            v_url = f"https://www.youtube.com/watch?v={vid_id}"
                        print(f"✅ Found latest VOD for {info['creator_name']}: {title} ({v_url})")
                        return {"url": v_url, "title": title, "duration": dur or 3600.0}
    except Exception as e:
        print(f"⚠️ VOD discovery warning for {creator_key}: {e}")

    # Fallback to default VOD
    return {"url": default_vod, "title": info["hook_title"], "duration": 3600.0}


def auto_detect_crops(video_path: pathlib.Path) -> tuple[tuple[int, int, int, int] | None, tuple[int, int, int, int] | None]:
    """Sample video frames to auto-detect facecam location and generate reaction/gameplay crop coordinates."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None, None

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    profile_path = cv2.data.haarcascades + "haarcascade_profileface.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    profile_cascade = cv2.CascadeClassifier(profile_path)

    faces: list[tuple[int, int, int, int]] = []
    w, h = 1920, 1080

    for _ in range(30):
        ret, frame = cap.read()
        if not ret:
            break
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        found = face_cascade.detectMultiScale(gray, 1.15, 4, minSize=(int(w * 0.05), int(h * 0.05)))
        for (x, y, fw, fh) in found:
            faces.append((x + fw // 2, y + fh // 2, fw, fh))
        if len(found) == 0:
            profiles = profile_cascade.detectMultiScale(gray, 1.15, 4, minSize=(int(w * 0.05), int(h * 0.05)))
            for (x, y, fw, fh) in profiles:
                faces.append((x + fw // 2, y + fh // 2, fw, fh))

    cap.release()

    if not faces:
        return None, None

    # Median face position
    faces.sort(key=lambda f: f[0])
    med_cx, med_cy, fw, fh = faces[len(faces) // 2]

    # Reaction crop matching 1080x646 aspect ratio
    rw = int(min(w, max(fw * 2.8, w * 0.40)))
    rh = int(rw * (646 / 1080))
    rw, rh = (rw // 2) * 2, (rh // 2) * 2
    rx = max(0, min(w - rw, (int(med_cx - rw // 2) // 2) * 2))
    ry = max(0, min(h - rh, (int(med_cy - rh // 2) // 2) * 2))
    reaction_crop = (rw, rh, rx, ry)

    # Gameplay crop matching 1080x1274 aspect ratio
    gh = (h // 2) * 2
    gw = (int(gh * (1080 / 1274)) // 2) * 2
    if med_cx < w / 2:
        # Streamer facecam is on left: center gameplay without cutting off protagonist
        webcam_right = int(rx + rw)
        center_target = int(w * 0.48)
        gx = max(webcam_right, int(center_target - gw // 2))
        gx = min(w - gw, max(0, (gx // 2) * 2))
    else:
        # Streamer facecam is on right: center gameplay towards left/middle
        center_target = int(w * 0.52)
        gx = max(0, min(rx - gw, int(center_target - gw // 2)))
        gx = min(w - gw, max(0, (gx // 2) * 2))
    gy = 0
    gameplay_crop = (gw, gh, gx, gy)

    print(f"👁️ Auto-detected crops from {video_path.name}: reaction={reaction_crop}, gameplay={gameplay_crop}")
    return reaction_crop, gameplay_crop


def get_creator_crops(
    creator_key: str,
    video_path: pathlib.Path | None = None,
) -> tuple[bool, tuple[int, int, int, int] | None, tuple[int, int, int, int] | None]:
    """Retrieve split_screen bool and crops for creator. Falls back to auto-detection if needed."""
    info = CREATORS.get(creator_key, {})
    has_facecam = info.get("has_facecam", True)
    if not has_facecam:
        return False, None, None

    r_crop = info.get("reaction_crop")
    g_crop = info.get("gameplay_crop")

    if r_crop and g_crop:
        if video_path and video_path.exists():
            cap = cv2.VideoCapture(str(video_path))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
            cap.release()
            base_h = g_crop[1]
            if base_h > 0 and abs(h - base_h) > 50:
                scale_f = h / float(base_h)
                r_crop = (
                    int(r_crop[0] * scale_f) // 2 * 2,
                    int(r_crop[1] * scale_f) // 2 * 2,
                    int(r_crop[2] * scale_f) // 2 * 2,
                    int(r_crop[3] * scale_f) // 2 * 2,
                )
                g_crop = (
                    int(g_crop[0] * scale_f) // 2 * 2,
                    h,
                    int(g_crop[2] * scale_f) // 2 * 2,
                    int(g_crop[3] * scale_f) // 2 * 2,
                )
        return True, r_crop, g_crop

    if video_path and video_path.exists():
        r_auto, g_auto = auto_detect_crops(video_path)
        if r_auto and g_auto:
            return True, r_auto, g_auto

    # Default fallback crops
    return True, (512, 306, 40, 20), (915, 1080, 500, 0)


def download_stream_segment(
    stream_url: str,
    start_sec: float,
    duration: float,
    out_path: pathlib.Path,
    timeout_sec: int = 120,
) -> pathlib.Path:
    """Download a specific time slice using yt-dlp section downloading with fallback."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    end_sec = start_sec + duration
    sec_range = f"*{int(start_sec)}-{int(end_sec)}"
    print(f"📥 Downloading {duration:.1f}s section [{sec_range}] from {stream_url}...")

    # For Twitch HLS m3u8 streams, select 720p to ensure rapid section extraction without timeouts
    if "twitch.tv" in stream_url:
        fmt_strategy1 = "best[height<=720]/best"
        fmt_strategy2 = "best[height<=480]/best"
    else:
        fmt_strategy1 = "298+140/299+140/bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
        fmt_strategy2 = "best[ext=mp4]/best"

    # Strategy 1: Section download with high-quality streams
    cmd = [
        "uv", "tool", "run", "yt-dlp",
        "-f", fmt_strategy1,
        "--download-sections", sec_range,
        "--force-keyframes-at-cuts",
        "-o", str(out_path),
        stream_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, errors="replace")
    if res.returncode == 0 and out_path.exists() and out_path.stat().st_size > 10000:
        print(f"✅ Downloaded section: {out_path.name} ({out_path.stat().st_size:,} bytes)")
        return out_path

    # Strategy 2: Fallback with format 18 or simple best
    print("⚠️ Strategy 1 failed, trying fallback download format...")
    cmd_fallback = [
        "uv", "tool", "run", "yt-dlp",
        "-f", fmt_strategy2,
        "--download-sections", sec_range,
        "-o", str(out_path),
        stream_url,
    ]
    res_fallback = subprocess.run(cmd_fallback, capture_output=True, text=True, timeout=timeout_sec, errors="replace")
    if res_fallback.returncode == 0 and out_path.exists() and out_path.stat().st_size > 10000:
        print(f"✅ Downloaded section via fallback: {out_path.name}")
        return out_path

    raise RuntimeError(f"Failed to download stream section from {stream_url}: {res.stderr}\nFallback: {res_fallback.stderr}")


def scan_and_report_creators():
    """Scan all target creators and print active streams."""
    print("=" * 80)
    print("🔍 GAMEZONE CREATOR STREAM & VOD WATCHER")
    print("=" * 80)
    for name, info in CREATORS.items():
        vod_info = find_latest_vod(name)
        st = check_stream_status(info["channel_url"])
        print(f"[{name.upper()}] Live: {st['is_live']} | Latest VOD: {vod_info.get('title')} ({vod_info.get('url')})")


if __name__ == "__main__":
    scan_and_report_creators()
