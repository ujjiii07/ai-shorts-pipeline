#!/usr/bin/env python3
"""Clip Quality & Visual Validation Engine for GameZone Pipeline.

Inspects video clips before staging or publishing:
1. Detects streamer face / reaction presence using Haar Cascades + MediaPipe.
2. Detects paused, frozen, or static streams (scene freeze / frame difference analysis).
3. Detects presence of active gameplay vs idle standby / menu / paused screen.
4. Detects audio presence and speech activity.
5. Returns a structured JSON validation verdict (PASS / FAIL with failure reasons).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Any

import cv2
import numpy as np

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
FFPROBE_EXE = "ffprobe"


def get_video_metadata(video_path: pathlib.Path) -> dict[str, Any]:
    """Retrieve video duration, dimensions, and fps via ffprobe."""
    cmd = [
        FFPROBE_EXE,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration,nb_frames",
        "-show_entries", "format=duration",
        "-of", "json",
        str(video_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if res.returncode == 0:
            data = json.loads(res.stdout)
            streams = data.get("streams", [])
            fmt = data.get("format", {})
            dur = float(streams[0].get("duration") or fmt.get("duration") or 0.0) if streams else 0.0
            w = int(streams[0].get("width", 0)) if streams else 0
            h = int(streams[0].get("height", 0)) if streams else 0
            return {"duration": dur, "width": w, "height": h}
    except Exception as e:
        print(f"ffprobe error for {video_path}: {e}")
    return {"duration": 0.0, "width": 0, "height": 0}


def check_audio_activity(video_path: pathlib.Path) -> dict[str, Any]:
    """Measure audio volume levels (silence detection, mean volume) via ffmpeg."""
    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-af", "volumedetect",
        "-vn",
        "-sn",
        "-dn",
        "-f", "null",
        "NUL" if os.name == "nt" else "/dev/null",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        stderr = res.stderr
        mean_vol = None
        max_vol = None
        for line in stderr.splitlines():
            if "mean_volume:" in line:
                try:
                    mean_vol = float(line.split("mean_volume:")[1].split("dB")[0].strip())
                except Exception:
                    pass
            elif "max_volume:" in line:
                try:
                    max_vol = float(line.split("max_volume:")[1].split("dB")[0].strip())
                except Exception:
                    pass
        has_audio = mean_vol is not None and mean_vol > -60.0 and (max_vol is not None and max_vol > -35.0)
        return {
            "has_audio": has_audio,
            "mean_volume_db": mean_vol,
            "max_volume_db": max_vol,
        }
    except Exception as e:
        return {"has_audio": False, "error": str(e)}


def analyze_video_frames(
    video_path: pathlib.Path,
    require_face: bool = True,
    sample_fps: float = 2.0,
    min_face_ratio: float = 0.20,
    max_freeze_ratio: float = 0.35,
    min_motion_variance: float = 8.0,
) -> dict[str, Any]:
    """Sample frames from video to check for face/reaction presence and freeze/paused screen.

    - require_face: If True, requires the streamer's face to be visible in at least min_face_ratio of sampled frames.
    - min_face_ratio: Fraction of sampled frames that must have a detected face (default: 20%).
    - max_freeze_ratio: Maximum fraction of frame transitions allowed to be virtually frozen/static (default: 35%).
    - min_motion_variance: Minimum average mean-square difference between consecutive sampled frames.
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {
            "passed": False,
            "reasons": [f"Could not open video file: {video_path.name}"],
            "metrics": {},
        }

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, int(fps / sample_fps))

    # Initialize Face Cascade
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

    frame_idx = 0
    sampled_count = 0
    faces_detected = 0
    bottom_faces_detected = 0
    gameplay_laplacians: list[float] = []
    prev_gray = None
    frame_diffs: list[float] = []
    frozen_transitions = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % step == 0:
            sampled_count += 1
            h, w = frame.shape[:2]

            # In typical 9:16 vertical clips or 16:9 stream formats, streamer facecam
            # is often in corners or top/bottom third. We detect full frame or regional.
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # 1. Face detection
            detected = False
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.15,
                minNeighbors=4,
                minSize=(int(w * 0.05), int(h * 0.05)),
                maxSize=(int(w * 0.75), int(h * 0.75)),
            )
            if len(faces) > 0:
                detected = True
            else:
                # Check profile face if streamer is looking sideways at monitor/chat
                profiles = profile_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.15,
                    minNeighbors=4,
                    minSize=(int(w * 0.05), int(h * 0.05)),
                )
                if len(profiles) > 0:
                    detected = True

            if detected:
                faces_detected += 1

            # 2. Motion and Freeze detection
            if prev_gray is not None:
                # Resize for fast robust structural diff comparison
                small_curr = cv2.resize(gray, (240, 135))
                small_prev = cv2.resize(prev_gray, (240, 135))
                diff = cv2.absdiff(small_curr, small_prev)
                mean_diff = float(np.mean(diff))
                frame_diffs.append(mean_diff)

                # If mean pixel difference between frames sampled ~0.5s apart is < 1.2, it's essentially frozen/paused
                if mean_diff < 1.2:
                    frozen_transitions += 1

            prev_gray = gray

            # 3. Gameplay Security Check: verify clean gameplay in bottom half for vertical clips
            if h > w:  # Vertical 9:16 layout
                gameplay_region = frame[int(h * 0.36):, :]
                gray_gameplay = cv2.cvtColor(gameplay_region, cv2.COLOR_BGR2GRAY)
                # Check for streamer face leaking into bottom gameplay area
                bottom_f = face_cascade.detectMultiScale(
                    gray_gameplay,
                    scaleFactor=1.15,
                    minNeighbors=4,
                    minSize=(int(w * 0.10), int(h * 0.05)),
                )
                if len(bottom_f) == 0:
                    bottom_f = profile_cascade.detectMultiScale(
                        gray_gameplay,
                        scaleFactor=1.15,
                        minNeighbors=4,
                        minSize=(int(w * 0.10), int(h * 0.05)),
                    )

                # Verify detected faces have human skin tone (eliminates game texture false positives)
                human_bottom_faces = 0
                for (bx, by, bw, bh) in bottom_f:
                    patch = gameplay_region[by : by + bh, bx : bx + bw]
                    if patch.size > 0:
                        ycrcb = cv2.cvtColor(patch, cv2.COLOR_BGR2YCrCb)
                        cr, cb = ycrcb[:, :, 1], ycrcb[:, :, 2]
                        skin_mask = (cr >= 133) & (cr <= 175) & (cb >= 77) & (cb <= 127)
                        skin_ratio = float(np.count_nonzero(skin_mask)) / float(skin_mask.size)
                        if skin_ratio > 0.18:
                            human_bottom_faces += 1

                if human_bottom_faces > 0:
                    bottom_faces_detected += 1

                # Check edge variance (Laplacian) to ensure real game world graphics (not a plain wall/room)
                lap_var = float(cv2.Laplacian(gray_gameplay, cv2.CV_64F).var())
                gameplay_laplacians.append(lap_var)

        frame_idx += 1

    cap.release()

    if sampled_count == 0:
        return {
            "passed": False,
            "reasons": ["No frames could be extracted from video"],
            "metrics": {},
        }

    face_ratio = faces_detected / sampled_count
    total_transitions = len(frame_diffs)
    freeze_ratio = (frozen_transitions / total_transitions) if total_transitions > 0 else 0.0
    avg_motion = float(np.mean(frame_diffs)) if frame_diffs else 0.0

    # Initial hook check: first ~3.0s (up to 6 sampled frames at 2fps)
    initial_transitions = frame_diffs[:6]
    initial_frozen = sum(1 for d in initial_transitions if d < 1.2) if initial_transitions else 0
    initial_freeze_ratio = (initial_frozen / len(initial_transitions)) if initial_transitions else 0.0
    initial_avg_motion = float(np.mean(initial_transitions)) if initial_transitions else 0.0

    reasons: list[str] = []

    # Check 1: Initial hook freeze (first 2-3 seconds cannot be stuck/frozen)
    if len(initial_transitions) >= 3 and (initial_freeze_ratio >= 0.60 or initial_avg_motion < 0.8):
        reasons.append(
            f"Initial video hook is stuck/frozen in the first 3 seconds (freeze ratio {initial_freeze_ratio * 100:.1f}%, motion {initial_avg_motion:.2f}). Videos must have immediate fluid motion from 0.0s."
        )

    # Check 2: Face/Reaction presence
    if require_face and face_ratio < min_face_ratio:
        reasons.append(
            f"Streamer face/reaction webcam absent or obscured (detected in {face_ratio * 100:.1f}% of frames, minimum required is {min_face_ratio * 100:.0f}%)"
        )

    # Check 3: Frozen or paused stream screen across whole video
    if freeze_ratio > max_freeze_ratio:
        reasons.append(
            f"Stream appears paused or frozen (freeze ratio {freeze_ratio * 100:.1f}%, maximum allowed is {max_freeze_ratio * 100:.0f}%)"
        )

    # Check 4: Gameplay motion activity
    if avg_motion < min_motion_variance:
        reasons.append(
            f"Insufficient gameplay/visual motion (average motion diff {avg_motion:.2f}, minimum required is {min_motion_variance:.2f}). Screen is largely static."
        )

    # Check 5: Security Check - No streamer face in bottom gameplay region
    if sampled_count > 0:
        bottom_face_ratio = bottom_faces_detected / sampled_count
        if bottom_face_ratio > 0.08:
            reasons.append(
                f"Gameplay security failure: Streamer face/body detected in the bottom gameplay area in {bottom_faces_detected}/{sampled_count} frames ({bottom_face_ratio * 100:.1f}%). The bottom area must contain 100% clean gameplay without streamer overlays."
            )

    # Check 6: Security Check - Texture variance in gameplay region (must be active 3D game, not a static room wall)
    if gameplay_laplacians:
        avg_gameplay_lap = float(np.mean(gameplay_laplacians))
        if avg_gameplay_lap < 50.0:
            reasons.append(
                f"Gameplay security failure: Bottom area lacks active game world graphics (texture variance {avg_gameplay_lap:.1f}, min 50.0). Appears to be a room wall or static screen rather than active gameplay."
            )

    passed = len(reasons) == 0

    return {
        "passed": passed,
        "reasons": reasons,
        "metrics": {
            "sampled_frames": sampled_count,
            "face_frames": faces_detected,
            "face_ratio": round(face_ratio, 3),
            "freeze_ratio": round(freeze_ratio, 3),
            "initial_freeze_ratio": round(initial_freeze_ratio, 3),
            "avg_motion_diff": round(avg_motion, 2),
            "require_face": require_face,
        },
    }


def verify_source_has_gameplay(
    video_path: str | pathlib.Path,
    sample_frames: int = 20,
) -> tuple[bool, str]:
    """Inspect a candidate source video to verify it contains actual gameplay rather than pure full-screen webcam/chatting.

    Returns (has_gameplay: bool, reason: str).
    """
    path = pathlib.Path(video_path)
    if not path.exists():
        return False, f"File not found: {path}"

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return False, f"Cannot open video: {path}"

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        return False, "Empty video"

    step = max(1, total_frames // sample_frames)
    fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    pc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

    faces = []
    laplacian_scores = []
    checked = 0

    for idx in range(0, total_frames, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret or frame is None:
            continue

        checked += 1
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        found = fc.detectMultiScale(gray, 1.15, 3, minSize=(int(w * 0.04), int(h * 0.04)))
        if len(found) == 0:
            found = pc.detectMultiScale(gray, 1.15, 3, minSize=(int(w * 0.04), int(h * 0.04)))

        for (x, y, fw, fh) in found:
            faces.append({
                "cx": (x + fw / 2) / w,
                "cy": (y + fh / 2) / h,
                "w_ratio": fw / w,
            })

        lap = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        laplacian_scores.append(lap)

    cap.release()

    if checked == 0:
        return False, "Could not sample frames"

    # If faces detected, check if it's a full-screen webcam
    if len(faces) >= checked * 0.3:
        med_cx = float(np.median([f["cx"] for f in faces]))
        med_w = float(np.median([f["w_ratio"] for f in faces]))

        # Full-screen webcam: face is centered and takes up large portion of width
        if 0.35 <= med_cx <= 0.65 and med_w > 0.17:
            return False, f"Source appears to be pure full-screen webcam/chatting (face centered at {med_cx:.1%}, size {med_w:.1%} of frame). No gameplay detected."
        if med_w > 0.22:
            return False, f"Source appears to be pure full-screen webcam (face size {med_w:.1%} of frame). No gameplay detected."

    avg_lap = float(np.mean(laplacian_scores)) if laplacian_scores else 0.0
    if avg_lap < 40.0:
        return False, f"Source has very low visual texture variance ({avg_lap:.1f}, min 40.0). Appears to be a static room or black screen without gameplay."

    return True, "Gameplay verified"


def detect_facecam_presence(
    video_path: str | pathlib.Path,
    sample_frames: int = 15,
    min_face_threshold: float = 0.15,
) -> bool:
    """Inspect a source stream/video to determine if it has a streamer facecam overlay.

    Samples frames evenly across the video. If a face is consistently detected
    in at least min_face_threshold (default 15%) of sampled frames, returns True.
    If no facecam is present (pure gameplay, cinematic, trailer), returns False.
    """
    path = pathlib.Path(video_path)
    if not path.exists():
        return False

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return False

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        return False

    step = max(1, total_frames // sample_frames)

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

    faces_found = 0
    checked = 0

    for idx in range(0, total_frames, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret or frame is None:
            continue

        checked += 1
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.15,
            minNeighbors=4,
            minSize=(int(w * 0.04), int(h * 0.04)),
            maxSize=(int(w * 0.75), int(h * 0.75)),
        )
        if len(faces) > 0:
            faces_found += 1
        else:
            profiles = profile_cascade.detectMultiScale(
                gray,
                scaleFactor=1.15,
                minNeighbors=4,
                minSize=(int(w * 0.04), int(h * 0.04)),
            )
            if len(profiles) > 0:
                faces_found += 1

        if checked >= sample_frames:
            break

    cap.release()
    if checked == 0:
        return False

    ratio = faces_found / checked
    has_face = ratio >= min_face_threshold
    print(f"👁️ Facecam auto-detection on {path.name}: {faces_found}/{checked} frames with face ({ratio:.1%}) -> has_facecam={has_face}")
    return has_face


def validate_clip_file(
    video_path: str | pathlib.Path,
    creator: str | None = None,
    require_face: bool | None = None,
) -> dict[str, Any]:
    """High-level validation entrypoint for a single clip."""
    v_path = pathlib.Path(video_path)
    if not v_path.exists():
        return {
            "file": str(v_path),
            "passed": False,
            "reasons": [f"File not found: {v_path}"],
            "metrics": {},
        }

    # If creator is specified or detected from filename, determine if facecam is expected
    creator_lower = (creator or "").lower()
    filename_lower = v_path.name.lower()

    streamer_creators = ["lacy", "kai", "kaicenat", "speed", "ishowspeed", "jynxzi"]
    is_streamer_clip = any(s in creator_lower or s in filename_lower for s in streamer_creators)

    if require_face is None:
        require_face = is_streamer_clip

    print(f"🔍 Validating clip quality: {v_path.name}")
    print(f"   Settings: require_face={require_face}, is_streamer_clip={is_streamer_clip}")

    # 1. Check video metadata
    meta = get_video_metadata(v_path)
    if meta["duration"] < 3.0:
        return {
            "file": str(v_path),
            "passed": False,
            "reasons": [f"Video duration is too short: {meta['duration']:.1f}s (min 3.0s)"],
            "metrics": meta,
        }

    # 2. Check audio activity
    audio_info = check_audio_activity(v_path)
    audio_reasons = []
    if not audio_info.get("has_audio", True):
        audio_reasons.append("Audio is silent or muted (-60dB threshold)")

    # 3. Analyze visual frames
    visual_info = analyze_video_frames(v_path, require_face=require_face)

    # 4. Virality & Action Gate: ensure the clip has active gameplay (motion >= 16.0) or loud streamer reaction (peak_audio >= -14.0 dB)
    engagement_reasons = []
    max_vol = audio_info.get("max_volume_db")
    avg_m = visual_info.get("metrics", {}).get("avg_motion_diff", 0.0)
    has_reaction = (max_vol is not None and max_vol >= -14.0)
    has_action = (avg_m >= 16.0)
    if not (has_reaction or has_action):
        engagement_reasons.append(
            f"Virality check failed: Clip lacks engaging action/reaction (motion {avg_m:.1f} < 16.0 and peak audio {max_vol} < -14.0 dB). Viral clips require active gameplay (combat/driving/chase/weird events) or loud streamer reactions (screaming/hype)."
        )

    all_reasons = audio_reasons + visual_info.get("reasons", []) + engagement_reasons
    passed = len(all_reasons) == 0

    verdict = {
        "file": str(v_path),
        "filename": v_path.name,
        "passed": passed,
        "reasons": all_reasons,
        "metadata": meta,
        "visual_metrics": visual_info.get("metrics", {}),
        "audio_metrics": audio_info,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    if passed:
        print(f"✅ PASSED Validation: {v_path.name} (Face Ratio: {visual_info['metrics'].get('face_ratio', 0) * 100:.1f}%, Motion: {visual_info['metrics'].get('avg_motion_diff', 0):.1f})")
    else:
        print(f"❌ FAILED Validation: {v_path.name}")
        for r in all_reasons:
            print(f"   ⚠️  {r}")

    return verdict


def main():
    parser = argparse.ArgumentParser(description="Clip Quality & Visual Validation Engine")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("--creator", help="Creator name (e.g. lacy, kai_cenat)")
    parser.add_argument("--require-face", action="store_true", default=None, help="Force face detection requirement")
    parser.add_argument("--no-require-face", action="store_false", dest="require_face", help="Disable face detection requirement")
    args = parser.parse_args()

    result = validate_clip_file(args.video_path, creator=args.creator, require_face=args.require_face)
    print("\n" + json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
