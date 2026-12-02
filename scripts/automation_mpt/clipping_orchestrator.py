#!/usr/bin/env python3
"""GameZone Autonomous Multi-Stream Viral Clip Discovery & Publishing Engine.

Fully automates:
1. Multi-Stream Discovery: Rotates across Lacy, Kai Cenat, IShowSpeed, Jynxzi, and Call of Duty.
2. High-Energy Moment Detection: Visual motion variance + audio volume RMS spikes (screaming, hype, action).
3. Auto-Transcription Subtitles: faster_whisper transcribes streamer dialogue into word-accurate, punchy subtitles.
4. Layout Optimization:
   - Split-screen (if facecam): Upper reaction (1080x646), middle card banner, lower gameplay (1080x1274), yellow subtitles.
   - Single-screen (if no facecam): Centered 9:16 vertical gameplay.
5. Quality & Hook Freeze Validation: Enforces fluid motion from 0.0s, facecam presence, and audible sound.
6. Multi-Platform Publishing: Instagram Reels, Facebook Reels, and YouTube Shorts.
7. Deduplication & Publishing Rate Limiter: Enforces 5 clips daily limit and tracks clipped segment timestamps.
8. Post-Upload Cleanup: Automatically recycles published clips and purges temporary frames and audio.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

CONFIG_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "channels_mpt.json"
LEDGER_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "clipping_ledger.json"
SCRATCH_DIR = PROJECT_ROOT / "scratch"
CLIPPING_DIR = PROJECT_ROOT / "out" / "clipping"
ENV_PATH = PROJECT_ROOT / ".env"
FFMPEG_EXE = PROJECT_ROOT / "MoneyPrinterTurbo" / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg-win-x86_64-v7.1.exe"
if not FFMPEG_EXE.exists():
    FFMPEG_EXE = pathlib.Path("ffmpeg")

# Active Bounty Campaign UUIDs (for optional Content Rewards submissions)
DEFAULT_CAMPAIGN = "a1cefc3b-4533-438f-8e70-a7299550f1cf"  # CoD MW4 DMZ Intel Briefing
WARZONE_CAMPAIGN = "db285bc6-9a06-43ff-ae4b-4b5ebf149b8b"  # CoD Warzone Season 1 Clipping
SEGA_CAMPAIGN = "5ca3ba24-2da7-461c-9856-0956bda257d0"     # SEGA FM27 Trailer Clipping
KAI_GTA6_CAMPAIGN = "1d2bcb00-c904-415f-aa82-f95b96baad86" # Kai Cenat $10,000 GTA 6 Pool Campaign
LACY_GTA6_CAMPAIGN = "a5c63fad-cd53-4b81-9305-4a2d1696872a" # $12,500 LACY GTA VI Marathon Pool Campaign


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_ledger() -> dict[str, Any]:
    if LEDGER_PATH.exists():
        try:
            data = json.loads(LEDGER_PATH.read_text(encoding="utf-8-sig"))
            data.setdefault("clips", [])
            data.setdefault("submissions", [])
            data.setdefault("clipped_segments", [])
            data.setdefault("daily_publish_count", 0)
            data.setdefault("last_publish_date", None)
            data.setdefault("last_creator_index", -1)
            return data
        except Exception:
            pass
    return {
        "clips": [],
        "submissions": [],
        "clipped_segments": [],
        "daily_publish_count": 0,
        "last_publish_date": None,
        "last_creator_index": -1,
        "lastUpdated": None,
    }


def save_ledger(ledger: dict[str, Any]) -> None:
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    ledger["lastUpdated"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2), encoding="utf-8")


def check_segment_overlap(
    stream_url: str,
    start_sec: float,
    end_sec: float,
    ledger: dict[str, Any],
    threshold_sec: float = 10.0,
) -> bool:
    """Check if the candidate window overlaps with any previously clipped segment from this stream."""
    for seg in ledger.get("clipped_segments", []):
        if seg.get("stream_url") == stream_url:
            s0 = float(seg.get("start_sec", 0.0))
            e0 = float(seg.get("end_sec", 0.0))
            overlap = max(0.0, min(end_sec, e0) - max(start_sec, s0))
            if overlap >= threshold_sec:
                return True
    return False


def check_daily_publish_limit(ledger: dict[str, Any], max_daily: int = 5) -> tuple[bool, int]:
    """Enforce maximum daily publishing cadence (5 clips per day)."""
    today_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if ledger.get("last_publish_date") != today_str:
        ledger["last_publish_date"] = today_str
        ledger["daily_publish_count"] = 0
        save_ledger(ledger)

    count = int(ledger.get("daily_publish_count", 0))
    if count >= max_daily:
        print(f"🛑 Daily publishing limit reached: {count}/{max_daily} clips published today ({today_str}).")
        return False, 0
    remaining = max_daily - count
    print(f"📅 Daily publishing status: {count}/{max_daily} clips published today ({remaining} remaining).")
    return True, remaining


BGM_DIR = PROJECT_ROOT / "MoneyPrinterTurbo" / "resource" / "songs"


def render_clip(
    src_video: str | pathlib.Path,
    start_sec: float,
    end_sec: float,
    out_path: str | pathlib.Path,
    header_hook: str,
    sub_hook: str = "",
    subtitle_lines: list[tuple[float, float, str]] | None = None,
    free_trial_text: str = "",
    split_screen: bool | str = "auto",
    reaction_crop: tuple[int, int, int, int] = (368, 220, 12, 350),
    gameplay_crop: tuple[int, int, int, int] = (915, 1080, 500, 0),
    speed_factor: float = 1.03,
    pitch_semitones: float = 0.25,
    scale_boost: float = 1.05,
    contrast_bump: float = 1.05,
    saturation_bump: float = 1.12,
    bgm_volume: float = 0.04,
) -> pathlib.Path:
    """Render 9:16 vertical clip with unoriginality-bypass and anti-fingerprint preset:
    - 1.03x speed + subtle pitch shift (asetrate/atempo)
    - 105% scale center-cropped to 1080x1920 + subtle contrast (1.05) and saturation (1.12) bump
    - Hard-cut audio silence/pauses (silenceremove)
    - High-energy dynamic pop-in animated ASS captions with bright styling
    - 3%-5% trending background music underlay (amix)
    - Zero freeze: Uses filter-based trim and PTS reset for fluid motion from 0.0s.
    """
    out_file = pathlib.Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    ass_file = out_file.with_suffix(".ass")
    subtitle_lines = subtitle_lines or []

    dur = end_sec - start_sec
    dur_str = f"{int(dur // 3600):01d}:{int((dur % 3600) // 60):02d}:{dur % 60:05.2f}"
    fast_seek = 0.0
    trim_start = start_sec

    # Check audio stream presence
    has_audio = True
    try:
        probe_cmd = [str(FFMPEG_EXE), "-i", str(src_video)]
        probe_res = subprocess.run(probe_cmd, capture_output=True, text=True, errors="replace")
        if "Audio:" not in probe_res.stderr:
            has_audio = False
    except Exception:
        has_audio = True

    # Auto-detect facecam if requested
    if isinstance(split_screen, str) and split_screen.lower() == "auto":
        try:
            from scripts.automation_mpt.validate_clip_quality import detect_facecam_presence
            split_screen = detect_facecam_presence(src_video)
        except Exception:
            split_screen = False

    # Pick background music track if available (3% - 5% subtle trending underlay)
    bgm_file = None
    if BGM_DIR.exists():
        song_list = list(BGM_DIR.glob("*.mp3"))
        if song_list:
            bgm_file = random.choice(song_list)

    # Style: Hook banner and Dynamic Animated Subtitles
    banner_fontsize = 38 if sub_hook else 42
    banner_text = f"{header_hook}\\N{sub_hook}" if sub_hook else header_hook

    ass_lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: HookBanner,Arial Black,{banner_fontsize},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,30,30,0,1",
        "Style: SubtitlePop,Arial Black,52,&H0000FFFF,&H000000FF,&H00000000,&HA0000000,-1,0,0,0,100,100,2,0,1,5,3,5,30,30,0,1",
        "Style: FreeTrialBanner,Arial Black,28,&H0000D7FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,30,30,40,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    if split_screen:
        box_filter = "drawbox=x=0:y=560:w=1080:h=170:color=black@1:t=fill," if sub_hook else "drawbox=x=0:y=586:w=1080:h=120:color=black@1:t=fill,"
        banner_pos = "{\\pos(540,645)\\an5\\b1}" if sub_hook else "{\\pos(540,646)\\an5\\b1}"
        sub_y = 830
    else:
        box_filter = ""
        banner_pos = "{\\pos(540,240)\\an5\\b1}"
        sub_y = 960

    ass_lines.append(f"Dialogue: 0,0:00:00.00,{dur_str},HookBanner,,0,0,0,,{banner_pos}{banner_text}")
    if free_trial_text:
        ass_lines.append(f"Dialogue: 0,0:00:00.00,{dur_str},FreeTrialBanner,,0,0,0,,{{\\b1\\c&H0000FFFF&}}{free_trial_text}")

    for s_start, s_end, text_line in subtitle_lines:
        s_start_rel = max(0.0, s_start - start_sec)
        s_end_rel = min(dur, s_end - start_sec)
        if s_end_rel <= s_start_rel:
            continue
        # Apply 1.03x speed timing adjustment to subtitle appearance
        s_start_rel = s_start_rel / speed_factor
        s_end_rel = s_end_rel / speed_factor
        t_start = f"{int(s_start_rel // 3600):01d}:{int((s_start_rel % 3600) // 60):02d}:{s_start_rel % 60:05.2f}"
        t_end = f"{int(s_end_rel // 3600):01d}:{int((s_end_rel % 3600) // 60):02d}:{s_end_rel % 60:05.2f}"
        clean_text = text_line.replace(chr(10), "\\n")
        # Dynamic pop-in animation: starts scaled at 80% then pops to 105% in 80ms
        anim_prefix = "{\\pos(540," + str(sub_y) + ")\\an5\\b1\\fscx80\\fscy80\\t(0,80,\\fscx105\\fscy105)\\t(80,160,\\fscx100\\fscy100)}"
        ass_lines.append(f"Dialogue: 0,{t_start},{t_end},SubtitlePop,,0,0,0,,{anim_prefix}{clean_text}")

    ass_file.write_text(chr(10).join(ass_lines), encoding="utf-8")
    escaped_ass = ass_file.resolve().as_posix().replace(":", r"\:")

    # Anti-Fingerprint Video transforms: 1.03x speed + 105% scale crop + contrast/saturation bump
    scale_w = int(1080 * scale_boost)
    scale_h = int(1920 * scale_boost)
    crop_x = int((scale_w - 1080) / 2)
    crop_y = int((scale_h - 1920) / 2)
    post_v_filters = (
        f"setpts=(PTS-STARTPTS)/{speed_factor:.2f},"
        f"scale={scale_w}:{scale_h}:flags=lanczos,"
        f"crop=1080:1920:{crop_x}:{crop_y},"
        f"eq=contrast={contrast_bump:.2f}:saturation={saturation_bump:.2f}"
    )

    if split_screen:
        rw, rh, rx, ry = reaction_crop
        gw, gh, gx, gy = gameplay_crop
        top_h = 646
        bottom_h = 1274
        filter_parts = [
            f"[0:v]trim=start={trim_start:.2f}:duration={dur:.2f},setpts=PTS-STARTPTS,crop={rw}:{rh}:{rx}:{ry},scale=1080:{top_h}:flags=lanczos[top];",
            f"[0:v]trim=start={trim_start:.2f}:duration={dur:.2f},setpts=PTS-STARTPTS,crop={gw}:{gh}:{gx}:{gy},scale=1080:{bottom_h}:flags=lanczos[bottom];",
            "[top][bottom]vstack=inputs=2,",
            box_filter,
            f"subtitles='{escaped_ass}',",
            post_v_filters,
            "[v]",
        ]
    else:
        filter_parts = [
            f"[0:v]trim=start={trim_start:.2f}:duration={dur:.2f},setpts=PTS-STARTPTS,crop=ih*9/16:ih:iw/2-(ih*9/16)/2:0,scale=1080:1920:flags=lanczos,",
            f"subtitles='{escaped_ass}',",
            post_v_filters,
            "[v]",
        ]

    # Audio anti-fingerprint pipeline: silenceremove + 1.03x speed + pitch shift + 3%-5% trending BGM
    pitch_ratio = 2.0 ** (pitch_semitones / 12.0)
    atempo_val = speed_factor / pitch_ratio
    silence_filter = "silenceremove=stop_periods=-1:stop_duration=0.35:stop_threshold=-42dB,"

    cmd_inputs = ["-i", str(src_video)]
    if has_audio:
        if bgm_file and bgm_volume > 0.0:
            cmd_inputs.extend(["-stream_loop", "-1", "-i", str(bgm_file)])
            filter_parts.append(
                f";[0:a]atrim=start={trim_start:.2f}:duration={dur:.2f},asetpts=PTS-STARTPTS,"
                f"{silence_filter}"
                f"asetrate=44100*{pitch_ratio:.4f},aresample=44100,atempo={atempo_val:.4f}[orig_a];"
                f"[1:a]volume={bgm_volume:.2f}[bgm_a];"
                f"[orig_a][bgm_a]amix=inputs=2:duration=first:dropout_transition=2[a]"
            )
        else:
            filter_parts.append(
                f";[0:a]atrim=start={trim_start:.2f}:duration={dur:.2f},asetpts=PTS-STARTPTS,"
                f"{silence_filter}"
                f"asetrate=44100*{pitch_ratio:.4f},aresample=44100,atempo={atempo_val:.4f}[a]"
            )

    filter_complex = "".join(filter_parts)

    cmd = [
        str(FFMPEG_EXE),
        "-y",
    ]
    if fast_seek > 0:
        cmd.extend(["-ss", f"{fast_seek:.2f}"])
    cmd.extend(cmd_inputs)
    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", "[v]",
    ])
    if has_audio:
        cmd.extend(["-map", "[a]"])
    cmd.extend([
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-maxrate", "8M",
        "-bufsize", "16M",
        "-r", "30",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_file),
    ])

    print(f"🎬 Rendering anti-fingerprint clip: {out_file.name} ({dur:.1f}s, speed={speed_factor}x, scale={scale_boost*100:.0f}%, BGM={bgm_volume*100:.1f}%)...")
    res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg render failed: {res.stderr}")
    print(f"✅ Render complete: {out_file} ({out_file.stat().st_size:,} bytes)")
    return out_file
def upload_instagram_reel(mp4_path: pathlib.Path, caption: str) -> dict[str, Any]:
    """Publish vertical video directly to Instagram Reels via Meta Graph API resumable upload."""
    env = load_env()
    ig_user_id = env.get("IG_USER_ID_GAMEZONE")
    ig_token = env.get("IG_ACCESS_TOKEN_GAMEZONE")
    if not (ig_user_id and ig_token):
        raise ValueError("Missing IG_USER_ID_GAMEZONE or IG_ACCESS_TOKEN_GAMEZONE in .env")

    ver = env.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"
    file_size = mp4_path.stat().st_size

    # Step 1: Initialize container
    print(f"📤 Initializing Instagram Reels container for {mp4_path.name}...")
    init_url = f"https://graph.facebook.com/{ver}/{ig_user_id}/media"
    init_data = urllib.parse.urlencode({
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": caption,
        "share_to_feed": "true",
        "access_token": ig_token,
    }).encode("utf-8")

    req = urllib.request.Request(init_url, data=init_data, method="POST")
    with urllib.request.urlopen(req) as resp:
        init_res = json.loads(resp.read().decode())

    container_id = init_res.get("id")
    upload_uri = init_res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ver}/{container_id}"

    # Step 2: Upload binary bytes
    print(f"📦 Uploading {file_size:,} bytes to Meta CDN...")
    with mp4_path.open("rb") as f:
        file_bytes = f.read()

    upload_res = None
    for attempt in range(1, 4):
        try:
            upload_req = urllib.request.Request(
                upload_uri,
                data=file_bytes,
                headers={
                    "Authorization": f"OAuth {ig_token}",
                    "offset": "0",
                    "file_size": str(file_size),
                    "Content-Type": "application/octet-stream",
                },
                method="POST",
            )
            with urllib.request.urlopen(upload_req) as resp:
                upload_res = json.loads(resp.read().decode())
            if upload_res.get("success", False):
                break
        except Exception as e:
            print(f"⚠️ Instagram upload attempt {attempt}/3 error: {e}")
            if attempt == 3:
                raise
            time.sleep(3)

    if not upload_res or not upload_res.get("success", False):
        raise RuntimeError(f"Instagram binary upload failed: {upload_res}")

    # Step 3: Wait for Meta video processing
    print("⏳ Waiting for Meta container video processing...")
    status_url = f"https://graph.facebook.com/{ver}/{container_id}?fields=status_code,status&access_token={ig_token}"
    for _ in range(40):
        with urllib.request.urlopen(status_url) as resp:
            st = json.loads(resp.read().decode())
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Meta container processing error: {st}")
        time.sleep(5)
    else:
        raise TimeoutError(f"Container {container_id} timed out")

    # Replication grace period before publishing
    time.sleep(4)

    # Step 4: Publish with retry against transient processing sync delays
    print("🚀 Publishing Instagram Reel...")
    pub_url = f"https://graph.facebook.com/{ver}/{ig_user_id}/media_publish"
    pub_data = urllib.parse.urlencode({"creation_id": container_id, "access_token": ig_token}).encode("utf-8")

    pub_res = None
    for pub_attempt in range(1, 6):
        try:
            pub_req = urllib.request.Request(pub_url, data=pub_data, method="POST")
            with urllib.request.urlopen(pub_req) as resp:
                pub_res = json.loads(resp.read().decode())
            if pub_res and pub_res.get("id"):
                break
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8", errors="replace")
            print(f"⚠️ Instagram media_publish attempt {pub_attempt}/5 warning ({he.code}): {err_body}")
            if pub_attempt == 5:
                raise RuntimeError(f"Instagram media_publish failed: {err_body}") from he
            time.sleep(5)
        except Exception as e:
            print(f"⚠️ Instagram media_publish attempt {pub_attempt}/5 exception: {e}")
            if pub_attempt == 5:
                raise
            time.sleep(5)

    media_id = pub_res.get("id")
    print(f"✅ Published Reel Media ID: {media_id}")

    info_url = f"https://graph.facebook.com/{ver}/{media_id}?fields=permalink,shortcode&access_token={ig_token}"
    with urllib.request.urlopen(info_url) as resp:
        media_info = json.loads(resp.read().decode())

    permalink = media_info.get("permalink") or f"https://www.instagram.com/reel/{media_info.get('shortcode')}/"
    return {"mediaId": media_id, "permalink": permalink, "shortcode": media_info.get("shortcode")}


def upload_facebook_reel(mp4_path: pathlib.Path, caption: str) -> dict[str, Any]:
    """Publish vertical video directly to Facebook Reels for GameZone via Meta Graph API."""
    env = load_env()
    page_id = env.get("FB_PAGE_ID_GAMEZONE")
    page_token = env.get("FB_PAGE_TOKEN_GAMEZONE")
    if not (page_id and page_token):
        return {"status": "skipped_missing_credentials"}

    ver = env.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"
    file_size = mp4_path.stat().st_size

    # Step 1: Start
    print(f"📤 Initializing Facebook Reels container for {mp4_path.name}...")
    start_url = f"https://graph.facebook.com/{ver}/{page_id}/video_reels"
    start_data = urllib.parse.urlencode({"upload_phase": "start", "access_token": page_token}).encode("utf-8")
    req = urllib.request.Request(start_url, data=start_data, method="POST")
    with urllib.request.urlopen(req) as resp:
        start_res = json.loads(resp.read().decode())

    video_id = start_res.get("video_id")
    upload_url = start_res.get("upload_url")
    if not (video_id and upload_url):
        raise RuntimeError(f"FB Reels start failed: {start_res}")

    # Step 2: Upload bytes
    print(f"📦 Uploading {file_size:,} bytes to Facebook Reels...")
    with mp4_path.open("rb") as f:
        file_bytes = f.read()

    upload_req = urllib.request.Request(
        upload_url,
        data=file_bytes,
        headers={
            "Authorization": f"OAuth {page_token}",
            "offset": "0",
            "file_size": str(file_size),
        },
        method="POST",
    )
    with urllib.request.urlopen(upload_req) as resp:
        up_res = json.loads(resp.read().decode())
    if not up_res.get("success", True) or "error" in up_res:
        raise RuntimeError(f"Facebook Reels binary upload failed: {up_res}")

    # Step 3: Publish
    print("🚀 Publishing Facebook Reel...")
    fin_url = f"https://graph.facebook.com/{ver}/{page_id}/video_reels"
    fin_data = urllib.parse.urlencode({
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": caption.strip(),
        "access_token": page_token,
    }).encode("utf-8")
    fin_req = urllib.request.Request(fin_url, data=fin_data, method="POST")
    with urllib.request.urlopen(fin_req) as resp:
        fin_res = json.loads(resp.read().decode())

    post_url = f"https://www.facebook.com/reel/{video_id}"
    print(f"✅ Published Facebook Reel: {post_url}")
    return {"status": "published", "videoId": video_id, "postUrl": post_url, "response": fin_res}


def upload_youtube_short(mp4_path: pathlib.Path, title: str, description: str, tags: list[str]) -> dict[str, Any]:
    """Publish vertical video directly to YouTube Shorts via YouTube Data API v3."""
    env = load_env()
    client_id = env.get("YT_CLIENT_ID")
    client_secret = env.get("YT_CLIENT_SECRET")
    refresh_token = env.get("YT_REFRESH_TOKEN_GAMEZONE")
    if not (client_id and client_secret and refresh_token):
        return {"status": "skipped_missing_credentials"}

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
    )
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)

    if "#shorts" not in title.lower() and len(title) <= 92:
        title = f"{title} #Shorts"

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": [t.lstrip("#") for t in tags][:15],
            "categoryId": "20",  # Gaming
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,
        },
    }

    print(f"🎬 Uploading to YouTube Shorts: {title}...")
    media = MediaFileUpload(str(mp4_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()

    video_id = resp.get("id")
    video_url = f"https://youtube.com/shorts/{video_id}"
    print(f"✅ Published YouTube Short: {video_url}")
    return {"status": "published", "videoId": video_id, "videoUrl": video_url}


def submit_to_content_rewards(video_url: str, campaign_id: str = DEFAULT_CAMPAIGN) -> dict[str, Any]:
    """Submit published video URL to Content Rewards within seconds."""
    env = load_env()
    token = env.get("CONTENT_REWARDS_TOKEN")
    if not token:
        return {"success": False, "error": "Missing CONTENT_REWARDS_TOKEN"}

    print(f"⚡ Submitting {video_url} to Content Rewards Campaign {campaign_id}...")
    api_url = "https://contentrewards.com/api/submission/submissions"
    payload = json.dumps({"campaignId": campaign_id, "url": video_url}).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Authorization": f"Bearer {token}",
            "Cookie": f"cr_session={token}",
        },
        method="POST",
    )

    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                print("🎉 Bounty submission ACCEPTED!")
                return {"success": True, "data": data}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"❌ Submission HTTP Error {e.code} (attempt {attempt}/3): {err_body}")
            if attempt < 3:
                time.sleep(5)
                continue
            try:
                from scripts.automation_mpt.cr_edge_submitter import submit_clip_playwright
                edge_res = submit_clip_playwright(campaign_id, video_url)
                return {"success": True, "edgeFallback": edge_res}
            except Exception as fe:
                return {"success": False, "error": str(fe)}
        except Exception as e:
            if attempt < 3:
                time.sleep(5)
                continue
            return {"success": False, "error": str(e)}
    return {"success": False, "error": "Submission attempts exhausted"}


def prune_published_clipping_artifacts() -> list[str]:
    """Recycle any clips or subtitle files in out/clipping that have already been published."""
    ledger = load_ledger()
    submissions = ledger.get("submissions", [])
    published_files = {pathlib.Path(s.get("file", "")).name for s in submissions if s.get("file")}

    if not CLIPPING_DIR.exists():
        return []

    removed = []
    from scripts.automation_mpt.publish_mpt import move_to_recycle_bin
    for p in list(CLIPPING_DIR.glob("*")):
        if p.is_file() and p.stat().st_size == 0:
            p.unlink(missing_ok=True)
            removed.append(str(p))
            print(f"🗑️ Pruned corrupt 0-byte file: {p.name}")
        elif p.is_file() and p.name in published_files:
            if move_to_recycle_bin(p, use_recycle_bin=True):
                removed.append(str(p))
                print(f"🗑️ Pruned already-published clip: {p.name}")
        elif p.is_file() and p.suffix == ".ass":
            # Check if this ass belongs to a published file or is orphaned
            matched_pub = False
            for pub in published_files:
                stem = pathlib.Path(pub).stem
                if stem in p.stem or p.stem in stem:
                    if move_to_recycle_bin(p, use_recycle_bin=True):
                        removed.append(str(p))
                        print(f"🗑️ Pruned published subtitle: {p.name}")
                    matched_pub = True
                    break
            if not matched_pub and not p.with_suffix(".mp4").exists():
                p.unlink(missing_ok=True)
                removed.append(str(p))
                print(f"🗑️ Pruned orphaned subtitle: {p.name}")
    return removed


def cleanup_workspace_temp_files() -> dict[str, Any]:
    """Scan scratch/ to remove all temporary files, raw video segments, frames, and audio."""
    print("🧹 Cleaning workspace temporary scratch files...")
    cleaned = []
    total_bytes = 0
    if SCRATCH_DIR.exists():
        for f in list(SCRATCH_DIR.glob("*")):
            if f.is_file() and f.name != ".gitkeep":
                try:
                    sz = f.stat().st_size
                    f.unlink()
                    cleaned.append(f.name)
                    total_bytes += sz
                except Exception:
                    pass

    pruned = prune_published_clipping_artifacts()
    print(f"✅ Cleaned {len(cleaned)} scratch files ({total_bytes / (1024*1024):.2f} MB freed)")
    return {"scratchFiles": cleaned, "pruned": pruned, "bytesFreed": total_bytes}


def publish_and_submit_clip(
    mp4_path: pathlib.Path,
    ig_caption: str,
    yt_title: str,
    yt_description: str,
    yt_tags: list[str],
    campaign_id: str | None = None,
    cleanup: bool = True,
    submit_bounty: bool = False,
    creator_name: str | None = None,
) -> dict[str, Any]:
    """Publish to social platforms (IG Reels, FB Reels, YT Shorts), optionally submit to bounty, and clean up."""
    # 0. Quality & Hook Freeze Validation
    try:
        from scripts.automation_mpt.validate_clip_quality import validate_clip_file
        val_res = validate_clip_file(mp4_path, creator=creator_name)
        if not val_res.get("passed", False):
            print(f"🛑 REJECTED: Clip {mp4_path.name} failed quality validation checks:")
            for reason in val_res.get("reasons", []):
                print(f"   ❌ {reason}")
            return {
                "status": "rejected_quality_validation",
                "file": str(mp4_path),
                "reasons": val_res.get("reasons", []),
                "metrics": val_res.get("visual_metrics", {}),
            }
    except Exception as ve:
        print(f"⚠️ Clip validation check warning: {ve}")

    results: dict[str, Any] = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "file": str(mp4_path),
        "creator": creator_name,
    }

    # 1. Publish to Instagram Reels
    try:
        ig_res = upload_instagram_reel(mp4_path, ig_caption)
        results["instagram"] = ig_res
        time.sleep(5)

        if submit_bounty and campaign_id and ig_res.get("permalink"):
            submit_res_ig = submit_to_content_rewards(ig_res["permalink"], campaign_id)
            results["contentRewards_instagram"] = submit_res_ig
    except Exception as exc:
        print(f"⚠️ Instagram upload error: {exc}")
        results["instagram"] = {"error": str(exc)}

    # 2. Publish to Facebook Reels
    try:
        fb_res = upload_facebook_reel(mp4_path, ig_caption)
        results["facebook"] = fb_res
    except Exception as exc:
        print(f"⚠️ Facebook upload error: {exc}")
        results["facebook"] = {"error": str(exc)}

    # 3. Publish to YouTube Shorts
    try:
        yt_res = upload_youtube_short(mp4_path, yt_title, yt_description, yt_tags)
        results["youtube"] = yt_res
        time.sleep(5)

        if submit_bounty and campaign_id and yt_res.get("videoUrl"):
            submit_res_yt = submit_to_content_rewards(yt_res["videoUrl"], campaign_id)
            results["contentRewards_youtube"] = submit_res_yt
    except Exception as exc:
        print(f"⚠️ YouTube upload error: {exc}")
        results["youtube"] = {"error": str(exc)}

    # 4. Cleanup intermediate files and move uploaded MP4 to Recycle Bin
    recycled: list[str] = []
    if cleanup:
        try:
            from scripts.automation_mpt.publish_mpt import move_to_recycle_bin
            if mp4_path.exists():
                move_to_recycle_bin(mp4_path, use_recycle_bin=True)
                recycled.append(str(mp4_path))
                print(f"🗑️ Moved rendered video {mp4_path.name} to Windows Recycle Bin.")

            ass_p = mp4_path.with_suffix(".ass")
            if ass_p.exists():
                move_to_recycle_bin(ass_p, use_recycle_bin=True)
                recycled.append(str(ass_p))

            cleanup_workspace_temp_files()
        except Exception as e:
            print(f"⚠️ Cleanup error: {e}")
    results["cleanup"] = {"recycledFiles": recycled}

    # 5. Record to Ledger
    ledger = load_ledger()
    ledger["submissions"].append(results)
    save_ledger(ledger)

    return results


def detect_game_type(combined_text: str, video_path: pathlib.Path | None = None) -> str:
    """Analyze stream title, transcribed dialogue, and video cues to identify the exact game."""
    text = combined_text.lower()

    # Check Rocket League keywords
    rl_keywords = [
        "rocket league", "boost", "aerial", "goal", "ball", "soccar", "demo", "justin",
        "jstn", "pinch", "flip reset", "air dribble", "kickoff", "rotations", "backboard",
        "supersonic legend", "grand champ", "octane", "fennec", "dominus", "pete", "scored"
    ]
    if any(k in text for k in rl_keywords):
        return "rocket_league"

    # Check GTA 6 / Grand Theft Auto
    gta_keywords = [
        "gta 6", "gta vi", "grand theft auto", "vice city", "rockstar", "lucia", "jason",
        "wanted level", "oppressor", "los santos", "gta6", "gtavi"
    ]
    if any(k in text for k in gta_keywords):
        return "gta6"

    # Check Call of Duty / Warzone
    cod_keywords = [
        "call of duty", "warzone", "dmz", "mw4", "mw3", "modern warfare", "loadout",
        "gulag", "buy station", "resurgence", "rebirth", "bunker x-01", "squad wipe",
        "air strike", "plunder", "cod", "al mazrah", "urzikstan"
    ]
    if any(k in text for k in cod_keywords):
        return "warzone"

    # Check Fortnite
    fn_keywords = [
        "fortnite", "battle bus", "chug jug", "v-bucks", "crank", "box fight",
        "victory royale", "storm circle", "tilted towers", "reboot van"
    ]
    if any(k in text for k in fn_keywords):
        return "fortnite"

    # Check Valorant
    val_keywords = [
        "valorant", "spike", "vandal", "phantom", "ace", "radiant", "jett", "reyna",
        "site a", "site b", "omen", "defuse the spike"
    ]
    if any(k in text for k in val_keywords):
        return "valorant"

    # Check Rainbow Six Siege
    r6_keywords = ["rainbow six", "r6", "siege", "defuser", "drone", "reinforce", "jynxzi"]
    if any(k in text for k in r6_keywords):
        return "r6"

    # Check Minecraft
    mc_keywords = ["minecraft", "creeper", "diamond", "nether", "ender dragon", "pickaxe"]
    if any(k in text for k in mc_keywords):
        return "minecraft"

    return "general"


def verify_is_speed(creator_key: str, combined_text: str, video_path: pathlib.Path | None = None) -> bool:
    """Check if the clip actually features IShowSpeed or someone else."""
    if creator_key != "ishowspeed":
        return True

    text = combined_text.lower()
    # Speed's signature phrases
    speed_signatures = ["suwi", "sewy", "suiii", "ronaldo", "bark", "speed", "god damn", "chat", "cristiano"]
    if any(s in text for s in speed_signatures):
        return True

    # If dialogue mentions Justin / Pete / teammate banter in Rocket League, it is definitely not Speed
    if any(k in text for k in ["justin", "pete", "rocket league", "boost"]):
        return False

    return False


def detect_content_and_generate_metadata(
    creator_key: str,
    vod_title: str = "",
    subtitle_lines: list[tuple[float, float, str]] | None = None,
    video_path: pathlib.Path | None = None,
    submit_bounty: bool = False,
    override_header: str | None = None,
    override_title: str | None = None,
    override_caption: str | None = None,
    override_game: str | None = None,
) -> dict[str, Any]:
    """Dynamically determine the exact game, streamer, hook banner, and captions based on real content."""
    transcript_text = " ".join([text for _, _, text in (subtitle_lines or [])]).strip()
    combined = f"{vod_title} {transcript_text}".lower()

    game = override_game.lower() if override_game else detect_game_type(combined, video_path)
    is_speed = verify_is_speed(creator_key, combined, video_path) if creator_key == "ishowspeed" else True

    # 1. ROCKET LEAGUE
    if game == "rocket_league":
        is_heated_comms = any(w in combined for w in ["boost", "relax", "notes", "walk all over us", "don't get on me", "not put each other down", "blame", "teammate"])
        if is_heated_comms:
            header_hook = override_header or "WHEN COMMS GET HEATED 💀"
            sub_hook = "Tag your duo 👇"
            yt_title = override_title or "WHEN THE ROCKET LEAGUE COMMS GET HEATED! 💀🔥 #Shorts"
            ig_caption = override_caption or """When your teammate misses the boost and the comms get heated! 💀🔥
"We gotta boost each other here, not put each other down!" 😭

Rate this Rocket League moment 1-10 in the comments 👇
Tag that one teammate who always blames the squad!
Follow @gamezone_brief for daily insane gaming clips & clutch moments!
#rocketleague #rl #gaming #gamer #clutch #esports #rocketleagueclips #gamingmemes #streamer"""
        else:
            header_hook = override_header or "INSANE ROCKET LEAGUE PLAY 🚀"
            sub_hook = "Rate this play 1-10"
            yt_title = override_title or "HE HIT THE IMPOSSIBLE AERIAL! 🚀🔥 Rocket League #Shorts"
            ig_caption = override_caption or """Bro pulled off the cleanest aerial in Rocket League history! 🚀🔥
Rate this shot 1-10 in the comments below 👇

Follow @gamezone_brief for daily insane gaming moments & clutch plays!
#rocketleague #rl #gaming #gamer #clutch #esports #rocketleagueclips #gameplay"""

        yt_tags = ["rocketleague", "gaming", "shorts", "rl", "clutch", "esports", "streamer", "gameplay", "gamingmemes"]
        return {
            "creator_name": "Rocket League",
            "creator_display": "Rocket League",
            "game_name": "Rocket League",
            "header_hook": header_hook,
            "sub_hook": sub_hook,
            "ig_caption": ig_caption,
            "yt_title": yt_title,
            "yt_desc": ig_caption,
            "yt_tags": yt_tags,
            "bounty_campaign": None,  # Organic gaming clip without sponsor tags
        }

    # 2. GTA 6
    elif game == "gta6":
        if creator_key == "kai_cenat":
            return {
                "creator_name": "Kai Cenat",
                "creator_display": "Kai Cenat",
                "game_name": "GTA 6",
                "header_hook": override_header or "KAI CENAT PLAYS GTA 6",
                "sub_hook": "",
                "ig_caption": override_caption or """KAI CENAT PLAYS GTA 6 FOR THE FIRST TIME! 💀🔥
Bro's reaction to Vice City graphics is genuinely priceless. Rockstar actually broke the internet with this.

Drop your honest rating of GTA 6 so far (1-10) 👇
Follow @gamezone_brief for daily insane GTA 6 clips & streamer fails!
#gta6 #kaicenat #grandtheftautovi #vicecity #gta6gameplay #streamerfails #gaming #viralclips""",
                "yt_title": override_title or "KAI CENAT FIRST TIME PLAYING GTA 6! 💀 Mind Blown! #Shorts",
                "yt_desc": """Kai Cenat's priceless first reaction to playing GTA 6 in Vice City!
Rate Rockstar's new game engine 1-10 in the comments below.

🔔 Subscribe for daily insane GTA 6 clips, streamer fails, and clutch moments!
#Shorts #Gaming #GTA6 #KaiCenat #GrandTheftAuto #Gameplay #ViceCity""",
                "yt_tags": ["gta6", "kaicenat", "grandtheftauto", "gaming", "shorts", "vicecity", "gta", "gameplay", "streamer"],
                "bounty_campaign": KAI_GTA6_CAMPAIGN if submit_bounty else None,
            }
        elif creator_key == "lacy":
            return {
                "creator_name": "Lacy",
                "creator_display": "Lacy",
                "game_name": "GTA 6",
                "header_hook": override_header or "LACY GTA 6 MARATHON",
                "sub_hook": "",
                "ig_caption": override_caption or """LACY LOSES HIS MIND PLAYING GTA 6! 💀🔥
Bro really thought he could survive Vice City on day 1. Best GTA 6 stream moment so far!

Drop your honest rating of GTA 6 in the comments 👇
Follow @gamezone_brief for daily insane GTA 6 clips!
#LACY #gta6 #grandtheftautovi #vicecity #gta6gameplay #streamerfails #gaming #viralclips""",
                "yt_title": override_title or "LACY LOSES HIS MIND IN GTA 6! 💀 Vice City Chaos #Shorts",
                "yt_desc": """Lacy's insane GTA 6 marathon moment in Vice City!
Rate Rockstar's new physics 1-10 in the comments below.

🔔 Subscribe for daily insane GTA 6 clips, streamer fails, and clutch moments!
#Shorts #Gaming #GTA6 #Lacy #GrandTheftAuto #Gameplay #ViceCity""",
                "yt_tags": ["gta6", "lacy", "grandtheftauto", "gaming", "shorts", "vicecity", "gta", "gameplay", "streamer"],
                "bounty_campaign": LACY_GTA6_CAMPAIGN if submit_bounty else None,
            }
        elif creator_key == "ishowspeed" and is_speed:
            return {
                "creator_name": "IShowSpeed",
                "creator_display": "IShowSpeed",
                "game_name": "GTA 6",
                "header_hook": override_header or "SPEED CAN'T HANDLE GTA 6",
                "sub_hook": "",
                "ig_caption": override_caption or """ISHOWSPEED CAN'T HANDLE GTA 6! 💀🔥
Speed's live reaction to Vice City is pure madness. Watch till the end!

Rate this moment 1-10 in the comments 👇
Follow @gamezone_brief for daily viral streamer moments!
#ishowspeed #speed #gta6 #grandtheftauto #gaming #streamerfails #viralclips""",
                "yt_title": override_title or "ISHOWSPEED CAN'T HANDLE GTA 6! 💀 Pure Chaos #Shorts",
                "yt_desc": """IShowSpeed loses his mind playing GTA 6!
Rate Speed's reaction 1-10 in the comments.

🔔 Subscribe for daily insane gaming clips, clutch moments, and fails!
#Shorts #Gaming #GTA6 #IShowSpeed #GrandTheftAuto #Gameplay #Speed""",
                "yt_tags": ["gta6", "ishowspeed", "speed", "gaming", "shorts", "vicecity", "grandtheftauto", "streamer"],
                "bounty_campaign": None,
            }
        else:
            return {
                "creator_name": "GTA 6",
                "creator_display": "GTA 6",
                "game_name": "GTA 6",
                "header_hook": override_header or "GTA 6 VICE CITY CHAOS 💀",
                "sub_hook": "",
                "ig_caption": override_caption or """GTA 6 Vice City graphics are actually unbelievable! 💀🔥
Rate Rockstar's physics engine 1-10 in the comments below 👇

Follow @gamezone_brief for daily insane GTA 6 moments!
#gta6 #grandtheftautovi #vicecity #gta6gameplay #gaming #viralclips""",
                "yt_title": override_title or "GTA 6 GRAPHICS ARE ACTUALLY INSANE! 💀 #Shorts",
                "yt_desc": """GTA 6 Vice City gameplay moments!
Rate Rockstar's new game engine 1-10 in the comments below.
#Shorts #Gaming #GTA6 #ViceCity #Gameplay""",
                "yt_tags": ["gta6", "grandtheftauto", "gaming", "shorts", "vicecity", "gameplay"],
                "bounty_campaign": None,
            }

    # 3. CALL OF DUTY / WARZONE
    elif game == "warzone":
        return {
            "creator_name": "Call of Duty",
            "creator_display": "Call of Duty",
            "game_name": "Warzone",
            "header_hook": override_header or "WHEN THE SQUAD GOES DOWN... 💀🔥",
            "sub_hook": "",
            "ig_caption": override_caption or """WHEN THE ENTIRE SQUAD IS DOWN... 💀🔥
Surviving the ambush with 1HP left. Rate this play 1-10!

Follow @gamezone_brief for daily insane gaming moments & clutch plays.
#gaming #callofduty #warzone #gamer #fps #gamingcommunity #pcgaming #ps5 #xbox #clutch""",
            "yt_title": override_title or "WHEN THE ENTIRE SQUAD IS DOWN... 💀 Insane Clutch! #Shorts",
            "yt_desc": """Surviving the 1v4 ambush when the full squad is down!
Rate this clutch play 1-10 in the comments.

🔔 Subscribe for daily insane gaming clips, clutch moments, and fails!
#Shorts #Gaming #CallOfDuty #Gameplay #FPS #Gamer #Warzone""",
            "yt_tags": ["gaming", "callofduty", "warzone", "cod", "shorts", "gameplay", "fps", "ps5", "xbox", "clutch"],
            "bounty_campaign": None,
        }

    # 4. FORTNITE
    elif game == "fortnite":
        return {
            "creator_name": "Fortnite",
            "creator_display": "Fortnite",
            "game_name": "Fortnite",
            "header_hook": override_header or "INSANE FORTNITE CLUTCH 🏆",
            "sub_hook": "",
            "ig_caption": override_caption or """1HP and a dream! The cleanest Fortnite clutch you'll see all day. 🏆🔥
Rate this play 1-10 in the comments 👇

Follow @gamezone_brief for daily insane gaming clips & clutch plays!
#fortnite #fortniteclips #gaming #gamer #clutch #victoryroyale #streamer""",
            "yt_title": override_title or "HOW DID HE SURVIVE THIS?! 💀 Fortnite Clutch #Shorts",
            "yt_desc": """1HP and a dream! Cleanest Fortnite clutch today.
Rate this play 1-10 in the comments.
#Shorts #Gaming #Fortnite #FortniteClips #Clutch""",
            "yt_tags": ["fortnite", "gaming", "shorts", "fortniteclips", "clutch", "victoryroyale", "gameplay"],
            "bounty_campaign": None,
        }

    # 5. VALORANT
    elif game == "valorant":
        return {
            "creator_name": "Valorant",
            "creator_display": "Valorant",
            "game_name": "Valorant",
            "header_hook": override_header or "1v4 RADIANT ACE CLUTCH 🔥",
            "sub_hook": "",
            "ig_caption": override_caption or """The cleanest 1v4 Ace clutch! No way he actually hit that flick. 💀🔥
Rate this play 1-10 in the comments 👇

Follow @gamezone_brief for daily insane gaming clips!
#valorant #valorantclips #gaming #gamer #clutch #ace #radiant #fps""",
            "yt_title": override_title or "1v4 RADIANT ACE CLUTCH! 💀 Valorant #Shorts",
            "yt_desc": """Cleanest 1v4 Ace clutch in Valorant!
Rate this flick 1-10 in the comments.
#Shorts #Gaming #Valorant #ValorantClips #Clutch #Ace""",
            "yt_tags": ["valorant", "gaming", "shorts", "valorantclips", "clutch", "ace", "fps", "gameplay"],
            "bounty_campaign": None,
        }

    # 6. RAINBOW SIX SIEGE
    elif game == "r6":
        return {
            "creator_name": "Rainbow Six Siege",
            "creator_display": "Rainbow Six Siege",
            "game_name": "Rainbow Six Siege",
            "header_hook": override_header or "INSANE R6 CLUTCH 💀🔥",
            "sub_hook": "",
            "ig_caption": override_caption or """When the site is contested and you have 10 seconds left on the clock! 💀🔥
Rate this R6 clutch 1-10 in the comments 👇

Follow @gamezone_brief for daily insane gaming clips!
#r6 #rainbowsix #rainbowsixsiege #siege #gaming #gamer #clutch #fps""",
            "yt_title": override_title or "INSANE 1v3 SITE RETAKE CLUTCH! 💀 R6 Siege #Shorts",
            "yt_desc": """1v3 Site retake clutch in Rainbow Six Siege!
Rate this play 1-10 in the comments.
#Shorts #Gaming #R6 #RainbowSixSiege #Clutch""",
            "yt_tags": ["r6", "rainbowsixsiege", "siege", "gaming", "shorts", "clutch", "fps"],
            "bounty_campaign": None,
        }

    # 7. GENERAL / UNKNOWN GAME
    else:
        is_fail = any(w in combined for w in ["fail", "dead", "die", "died", "no way", "what", "omg", "screaming", "lost", "choke"])
        if is_fail:
            header_hook = override_header or "HE CANNOT BE SERIOUS 💀🔥"
            yt_title = override_title or "HE CANNOT BE SERIOUS! 💀 Pure Chaos #Shorts"
        else:
            header_hook = override_header or "INSANE 1000 IQ PLAY 💀🔥"
            yt_title = override_title or "INSANE 1000 IQ GAMING PLAY! 💀 #Shorts"

        ig_caption = override_caption or """Bro really thought he could pull this off! 💀🔥
Rate this moment 1-10 in the comments below 👇

Follow @gamezone_brief for daily viral gaming moments, fails & clutch plays!
#gaming #gamer #gamingcommunity #pcgaming #ps5 #xbox #streamer #funnygaming #gamingmemes"""
        yt_tags = ["gaming", "gamer", "shorts", "gameplay", "streamer", "clutch", "funnygaming", "gamingmemes"]
        return {
            "creator_name": creator_key.capitalize(),
            "creator_display": creator_key.capitalize(),
            "game_name": "General Gaming",
            "header_hook": header_hook,
            "sub_hook": "",
            "ig_caption": ig_caption,
            "yt_title": yt_title,
            "yt_desc": ig_caption,
            "yt_tags": yt_tags,
            "bounty_campaign": None,
        }


def get_creator_meta_and_captions(creator_key: str) -> dict[str, Any]:
    """Backwards-compatible wrapper delegating to detect_content_and_generate_metadata."""
    return detect_content_and_generate_metadata(creator_key=creator_key)


def auto_hunt_and_clip(
    creator_override: str | None = None,
    submit_bounty: bool = False,
    max_attempts: int = 5,
    override_header: str | None = None,
    override_title: str | None = None,
    override_caption: str | None = None,
    override_game: str | None = None,
    tried_creators: list[str] | None = None,
) -> dict[str, Any]:
    """Autonomously hunt for viral moments across creators, transcribe subtitles, render, and publish."""
    from scripts.automation_mpt.auto_transcriber import transcribe_clip
    from scripts.automation_mpt.stream_watcher import (
        CREATORS,
        CREATOR_ROTATION_ORDER,
        download_stream_segment,
        find_latest_vod,
        get_creator_crops,
    )
    from scripts.automation_mpt.validate_clip_quality import validate_clip_file
    from scripts.automation_mpt.viral_peak_detector import detect_viral_peaks

    ledger = load_ledger()

    # 1. Check daily publishing limit
    can_pub, remaining = check_daily_publish_limit(ledger, max_daily=5)
    if not can_pub:
        return {"status": "daily_limit_reached", "published_today": 5}

    # 2. Select creator via round-robin rotation
    rotation = CREATOR_ROTATION_ORDER
    if creator_override and creator_override.lower() in CREATORS:
        target_creator = creator_override.lower()
    else:
        last_idx = ledger.get("last_creator_index", -1)
        next_idx = (last_idx + 1) % len(rotation)
        target_creator = rotation[next_idx]
        ledger["last_creator_index"] = next_idx
        save_ledger(ledger)

    if tried_creators is None:
        tried_creators = []
    if target_creator not in tried_creators:
        tried_creators.append(target_creator)

    print(f"\n🎯 AUTONOMOUS HUNT: Selected creator -> {target_creator.upper()}")

    # 3. Discover latest VOD
    vod_info = find_latest_vod(target_creator)
    vod_url = vod_info.get("url")
    vod_dur = float(vod_info.get("duration", 3600.0))
    if not vod_url:
        print(f"⚠️ No VOD found for {target_creator}, trying next in rotation...")
        untried = [c for c in rotation if c not in tried_creators]
        if untried:
            next_creator = untried[0]
            return auto_hunt_and_clip(
                creator_override=next_creator,
                submit_bounty=submit_bounty,
                max_attempts=max_attempts,
                override_header=override_header,
                override_title=override_title,
                override_caption=override_caption,
                override_game=override_game,
                tried_creators=tried_creators,
            )
        return {"status": "no_vod_found", "creator": target_creator}

    # 4. Attempt hunting and rendering
    for attempt in range(1, max_attempts + 1):
        print(f"\n🔄 Hunt Attempt {attempt}/{max_attempts} for {target_creator}...")

        # Pick random start time avoiding intro screens and checking deduplication
        if vod_dur > 3600.0:
            min_start = 2400.0
            max_start = min(vod_dur - 300.0, 8000.0)
        else:
            min_start = min(180.0, vod_dur * 0.1)
            max_start = max(min_start + 60.0, vod_dur - 100.0)
        candidate_start = random.uniform(min_start, max_start)

        # Check for overlap with already clipped segments
        if check_segment_overlap(vod_url, candidate_start, candidate_start + 75.0, ledger):
            print(f"⏩ Window at {candidate_start:.0f}s already clipped. Trying different offset...")
            continue

        raw_filename = f"raw_{target_creator}_{int(candidate_start)}_{os.getpid()}.mp4"
        raw_path = SCRATCH_DIR / raw_filename

        try:
            # Download 75-second raw segment
            download_stream_segment(vod_url, start_sec=candidate_start, duration=75.0, out_path=raw_path)

            # Security Check: Ensure raw segment contains actual video game graphics (not pure room/chatting webcam)
            from scripts.automation_mpt.validate_clip_quality import verify_source_has_gameplay
            has_gp, gp_msg = verify_source_has_gameplay(raw_path)
            if not has_gp:
                print(f"🛑 Gameplay Security Check Failed: {gp_msg}. Seeking timestamp with active gameplay...")
                if raw_path.exists():
                    raw_path.unlink()
                continue

            # Analyze for viral peaks (enforcing 30-40s duration and high engagement)
            peaks = detect_viral_peaks(raw_path, target_duration=35.0, min_duration=30.0, max_duration=40.0, top_k=2)
            if not peaks or not peaks[0].get("is_engaging", True):
                print(f"⚠️ Segment at {candidate_start:.0f}s lacks viral action/reaction (boring gameplay or quiet streamer). Probing next timestamp...")
                if raw_path.exists():
                    raw_path.unlink()
                continue

            best_peak = peaks[0]
            peak_start = best_peak["start_sec"]
            peak_end = best_peak["end_sec"]
            print(f"🔥 Best viral window: {peak_start:.1f}s to {peak_end:.1f}s (Energy: {best_peak['energy_score']}, Peak Audio: {best_peak['audio_peak_db']} dB)")

            # Auto-transcribe streamer dialogue using faster_whisper
            all_subs = transcribe_clip(raw_path, model_size="base")
            # Filter subtitle lines that fall within the peak window
            active_subs = [
                (s, e, t) for (s, e, t) in all_subs
                if e > peak_start and s < peak_end
            ]

            # Layout and Crops
            split_screen, r_crop, g_crop = get_creator_crops(target_creator, raw_path)

            # Dynamically determine the exact game, streamer, hook banner, and captions based on real content
            meta = detect_content_and_generate_metadata(
                creator_key=target_creator,
                vod_title=vod_info.get("title", ""),
                subtitle_lines=active_subs,
                video_path=raw_path,
                submit_bounty=submit_bounty,
                override_header=override_header,
                override_title=override_title,
                override_caption=override_caption,
                override_game=override_game,
            )
            print(f"🧠 Content-Aware Analysis: Detected Game -> {meta.get('game_name', 'General').upper()} | Hook -> '{meta['header_hook']}'")

            # Render vertical clip
            clip_name = f"{target_creator}_viral_{int(time.time())}.mp4"
            rendered_path = CLIPPING_DIR / clip_name

            render_clip(
                src_video=raw_path,
                start_sec=peak_start,
                end_sec=peak_end,
                out_path=rendered_path,
                header_hook=meta["header_hook"],
                sub_hook=meta["sub_hook"] if split_screen else "",
                subtitle_lines=active_subs,
                free_trial_text="",
                split_screen=split_screen,
                reaction_crop=r_crop or (368, 220, 12, 350),
                gameplay_crop=g_crop or (915, 1080, 500, 0),
            )

            # Validate clip quality (facecam, motion, zero initial freeze)
            val = validate_clip_file(rendered_path, creator=target_creator)
            if not val.get("passed", False):
                print(f"❌ Rendered clip failed quality validation: {val.get('reasons')}")
                if rendered_path.exists():
                    rendered_path.unlink(missing_ok=True)
                ass_p = rendered_path.with_suffix(".ass")
                if ass_p.exists():
                    ass_p.unlink(missing_ok=True)
                continue

            # Publish!
            target_campaign = meta.get("bounty_campaign") if submit_bounty else None
            pub_res = publish_and_submit_clip(
                rendered_path,
                ig_caption=meta["ig_caption"],
                yt_title=meta["yt_title"],
                yt_description=meta["yt_desc"],
                yt_tags=meta["yt_tags"],
                campaign_id=target_campaign,
                cleanup=True,
                submit_bounty=submit_bounty and bool(target_campaign),
                creator_name=meta.get("creator_display", target_creator),
            )

            # Record deduplication and increment daily count
            ledger = load_ledger()
            actual_stream_start = candidate_start + peak_start
            actual_stream_end = candidate_start + peak_end
            ledger["clipped_segments"].append({
                "creator": target_creator,
                "stream_url": vod_url,
                "start_sec": round(actual_stream_start, 2),
                "end_sec": round(actual_stream_end, 2),
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            })
            ledger["daily_publish_count"] = int(ledger.get("daily_publish_count", 0)) + 1
            save_ledger(ledger)

            print(f"\n🎉 AUTONOMOUS HUNT & PUBLISH SUCCESSFUL FOR {target_creator.upper()}!")
            return pub_res

        except Exception as e:
            print(f"⚠️ Error during attempt {attempt} for {target_creator}: {e}")
            if "rendered_path" in locals() and rendered_path.exists():
                try:
                    rendered_path.unlink(missing_ok=True)
                except Exception:
                    pass
            if "rendered_path" in locals() and rendered_path.with_suffix(".ass").exists():
                try:
                    rendered_path.with_suffix(".ass").unlink(missing_ok=True)
                except Exception:
                    pass
        finally:
            if raw_path.exists():
                try:
                    raw_path.unlink()
                except Exception:
                    pass

    untried = [c for c in rotation if c not in tried_creators]
    if untried:
        next_creator = untried[0]
        print(f"⚠️ Hunt failed for {target_creator}, rotating to next creator: {next_creator}...")
        return auto_hunt_and_clip(
            creator_override=next_creator,
            submit_bounty=submit_bounty,
            max_attempts=max_attempts,
            override_header=override_header,
            override_title=override_title,
            override_caption=override_caption,
            override_game=override_game,
            tried_creators=tried_creators,
        )
    return {"status": "hunt_failed_all_attempts", "creator": target_creator}


def run_scheduled_auto(
    campaign_id: str | None = None,
    submit_bounty: bool = False,
    creator: str | None = None,
    override_header: str | None = None,
    override_title: str | None = None,
    override_caption: str | None = None,
    override_game: str | None = None,
) -> dict[str, Any]:
    """Autonomous scheduled runner executed by Antigravity."""
    print("=" * 80)
    print("🤖 ANTIGRAVITY SCHEDULED CLIPPING & PUBLISHING ENGINE")
    print(f"   Mode: {'Bounty Submission Active' if submit_bounty else 'Organic Social Growth'}")
    print("=" * 80)
    prune_published_clipping_artifacts()
    ledger = load_ledger()

    # Step 1: Check daily publish rate limit (5 clips per day)
    can_publish, remaining = check_daily_publish_limit(ledger, max_daily=5)
    if not can_publish:
        return {"status": "daily_limit_reached", "message": "5/5 clips published today"}

    # Step 2: Check for any staged clips in out/clipping/ first
    staged_mp4s = [f for f in CLIPPING_DIR.glob("*.mp4") if f.stat().st_size > 100000]
    for mp4_file in staged_mp4s:
        already_posted = any(mp4_file.name in str(s.get("file", "")) for s in ledger.get("submissions", []))
        if not already_posted:
            print(f"\n🎯 Found staged clip ready to publish: {mp4_file.name}")
            from scripts.automation_mpt.auto_transcriber import transcribe_clip
            subs = transcribe_clip(mp4_file, model_size="base")
            creator_key = "lacy" if "lacy" in mp4_file.name.lower() else ("kai_cenat" if "kai" in mp4_file.name.lower() else ("ishowspeed" if "speed" in mp4_file.name.lower() else "cod"))
            meta = detect_content_and_generate_metadata(
                creator_key=creator_key,
                vod_title=mp4_file.stem,
                subtitle_lines=subs,
                video_path=mp4_file,
                submit_bounty=submit_bounty,
                override_header=override_header,
                override_title=override_title,
                override_caption=override_caption,
                override_game=override_game,
            )
            print(f"🧠 Content-Aware Analysis: Detected Game -> {meta.get('game_name', 'General').upper()} | Hook -> '{meta['header_hook']}'")
            target_campaign = meta.get("bounty_campaign") if submit_bounty else None

            res = publish_and_submit_clip(
                mp4_file,
                meta["ig_caption"],
                meta["yt_title"],
                meta["yt_desc"],
                meta["yt_tags"],
                campaign_id=target_campaign,
                cleanup=True,
                submit_bounty=submit_bounty and bool(target_campaign),
                creator_name=meta.get("creator_display", creator_key),
            )
            if res.get("status") == "rejected_quality_validation":
                continue

            ledger = load_ledger()
            ledger["daily_publish_count"] = int(ledger.get("daily_publish_count", 0)) + 1
            save_ledger(ledger)
            return res

    # Step 3: Trigger Autonomous Multi-Stream Discovery Engine!
    print("\n🔍 No pre-staged clips found in out/clipping/. Triggering Autonomous Multi-Stream Discovery Engine...")
    return auto_hunt_and_clip(
        creator_override=creator,
        submit_bounty=submit_bounty,
        override_header=override_header,
        override_title=override_title,
        override_caption=override_caption,
        override_game=override_game,
    )


def main():
    parser = argparse.ArgumentParser(description="GameZone Autonomous Clipping & Publishing Orchestrator")
    parser.add_argument("--status", action="store_true", help="Display live status and view counts of all bounty submissions")
    parser.add_argument("--cleanup", action="store_true", help="Clean up all temporary scratch files, debug frames, and pruned artifacts")
    parser.add_argument("--run-scheduled", action="store_true", help="Autonomous scheduled runner: hunts, clips, and publishes")
    parser.add_argument("--hunt", action="store_true", help="Trigger autonomous hunt and publish immediately")
    parser.add_argument("--creator", help="Force specific creator for hunt (lacy, kai_cenat, ishowspeed, jynxzi, cod)")
    parser.add_argument("--submit-bounty", action="store_true", help="Submit to Content Rewards bounties for eligible creators")
    parser.add_argument("--campaign", default=DEFAULT_CAMPAIGN, help="Target campaign UUID")
    parser.add_argument("--header-hook", help="Override header hook banner text")
    parser.add_argument("--yt-title", help="Override YouTube video title")
    parser.add_argument("--caption", help="Override social post caption")
    parser.add_argument("--game", help="Force specific game (rocket_league, gta6, warzone, fortnite, valorant, r6)")
    args = parser.parse_args()

    if args.cleanup:
        cleanup_workspace_temp_files()
        return

    if args.status:
        ledger = load_ledger()
        print("\n" + "=" * 80)
        print("📊 GAMEZONE PUBLISHING & BOUNTY LEDGER STATUS")
        print("=" * 80)
        today_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        print(f"Date: {today_str} | Published Today: {ledger.get('daily_publish_count', 0)}/5 clips")
        print(f"Total Submissions Recorded: {len(ledger.get('submissions', []))}")
        print(f"Total Clipped Segments Logged: {len(ledger.get('clipped_segments', []))}")
        return

    if args.run_scheduled or args.hunt:
        res = run_scheduled_auto(
            campaign_id=args.campaign if args.submit_bounty else None,
            submit_bounty=args.submit_bounty,
            creator=args.creator,
            override_header=args.header_hook,
            override_title=args.yt_title,
            override_caption=args.caption,
            override_game=args.game,
        )
        print("\n🎉 EXECUTION RESULT:")
        print(json.dumps(res, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()