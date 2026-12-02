#!/usr/bin/env python3
"""Viral Peak Detector for Stream Highlights and Gameplay Moments.

Analyzes raw stream segments (60-180 seconds) to pinpoint high-energy viral windows (20-35s):
1. Audio Energy Analysis: Measures per-second RMS audio volume (screaming, reactions, laughter, hype).
2. Visual Motion Analysis: Samples frames at 2fps using OpenCV frame differencing (explosions, stunts, action).
3. Hook Fluidity: Prioritizes windows that start with immediate fluid motion and sound (no initial freeze).
4. Sliding Window Ranking: Returns ranked candidate windows with start/end timestamps and energy scores.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import wave
from typing import Any

import cv2
import numpy as np

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
FFMPEG_EXE = PROJECT_ROOT / "MoneyPrinterTurbo" / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg-win-x86_64-v7.1.exe"
if not FFMPEG_EXE.exists():
    FFMPEG_EXE = pathlib.Path("ffmpeg")


def extract_audio_rms_per_second(video_path: pathlib.Path, temp_wav_path: pathlib.Path | None = None) -> np.ndarray:
    """Extract audio to a temporary 16kHz mono WAV and calculate per-second RMS energy in dB."""
    cleanup_wav = False
    if temp_wav_path is None:
        temp_wav_path = PROJECT_ROOT / "scratch" / f"temp_rms_{os.getpid()}.wav"
        cleanup_wav = True
    temp_wav_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(FFMPEG_EXE),
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(temp_wav_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if res.returncode != 0 or not temp_wav_path.exists() or temp_wav_path.stat().st_size < 100:
            return np.array([])

        with wave.open(str(temp_wav_path), "rb") as wf:
            sample_rate = wf.getframerate()
            n_frames = wf.getnframes()
            audio_bytes = wf.readframes(n_frames)

        samples = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
        total_seconds = int(len(samples) // sample_rate)
        if total_seconds <= 0:
            return np.array([])

        rms_per_sec = []
        for s in range(total_seconds):
            chunk = samples[s * sample_rate : (s + 1) * sample_rate]
            rms = float(np.sqrt(np.mean(chunk**2) + 1e-9))
            rms_db = 20.0 * np.log10(max(rms, 1.0) / 32768.0)
            rms_per_sec.append(rms_db)

        return np.array(rms_per_sec)
    except Exception as e:
        print(f"⚠️ Audio RMS extraction error: {e}")
        return np.array([])
    finally:
        if cleanup_wav and temp_wav_path.exists():
            try:
                temp_wav_path.unlink()
            except Exception:
                pass


def extract_motion_per_second(video_path: pathlib.Path, sample_fps: float = 2.0) -> tuple[np.ndarray, float]:
    """Sample video frames at sample_fps and calculate average frame-difference motion per second."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return np.array([]), 0.0

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0.0
    step = max(1, int(fps / sample_fps))

    frame_idx = 0
    prev_small = None
    motion_records: list[tuple[float, float]] = []  # (timestamp_sec, motion_diff)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % step == 0:
            cur_sec = frame_idx / fps
            small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (240, 135))
            if prev_small is not None:
                diff = cv2.absdiff(small, prev_small)
                mean_diff = float(np.mean(diff))
                motion_records.append((cur_sec, mean_diff))
            prev_small = small

        frame_idx += 1

    cap.release()

    if not motion_records:
        return np.array([]), duration

    total_secs = max(1, int(np.ceil(duration)))
    motion_per_sec = np.zeros(total_secs, dtype=np.float32)
    counts = np.zeros(total_secs, dtype=np.int32)

    for sec, diff in motion_records:
        s_idx = min(int(sec), total_secs - 1)
        motion_per_sec[s_idx] += diff
        counts[s_idx] += 1

    counts[counts == 0] = 1
    motion_per_sec /= counts
    return motion_per_sec, duration


def detect_viral_peaks(
    video_path: str | pathlib.Path,
    target_duration: float = 35.0,
    min_duration: float = 30.0,
    max_duration: float = 40.0,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Pinpoint the highest-energy windows in a video for viral short-form clipping.

    Enforces engagement thresholds: rewards intense streamer reactions (shouting/laughter)
    and high gameplay action (shooting/chases/explosions/weird events), while heavily penalizing
    boring walking around or silent streamer segments.
    """
    vpath = pathlib.Path(video_path)
    if not vpath.exists():
        raise FileNotFoundError(f"Video file not found: {vpath}")

    motion_per_sec, duration = extract_motion_per_second(vpath)
    audio_rms_per_sec = extract_audio_rms_per_second(vpath)

    total_secs = int(duration)
    if total_secs < int(min_duration):
        return [{
            "start_sec": 0.0,
            "end_sec": round(duration, 2),
            "duration": round(duration, 2),
            "energy_score": 50.0,
            "audio_peak_db": float(np.max(audio_rms_per_sec)) if len(audio_rms_per_sec) > 0 else -30.0,
            "motion_score": float(np.mean(motion_per_sec)) if len(motion_per_sec) > 0 else 10.0,
            "initial_motion": float(np.mean(motion_per_sec[:3])) if len(motion_per_sec) >= 3 else 10.0,
            "is_engaging": True,
        }]

    # Align lengths
    n_secs = min(len(motion_per_sec), total_secs)
    if len(audio_rms_per_sec) > 0:
        n_secs = min(n_secs, len(audio_rms_per_sec))

    if n_secs < int(min_duration):
        return [{
            "start_sec": 0.0,
            "end_sec": round(duration, 2),
            "duration": round(duration, 2),
            "energy_score": 50.0,
            "audio_peak_db": -30.0,
            "motion_score": 10.0,
            "initial_motion": 10.0,
            "is_engaging": True,
        }]

    motion_arr = motion_per_sec[:n_secs]
    audio_arr = audio_rms_per_sec[:n_secs] if len(audio_rms_per_sec) >= n_secs else np.full(n_secs, -35.0)

    # 1. Absolute Audio Score: -35dB (quiet) -> 0.0, -20dB (talking) -> 0.4, -12dB (loud) -> 0.8, >= -6dB (screaming) -> 1.2
    abs_audio_score = np.clip((audio_arr + 35.0) / 25.0, 0.0, 1.2)

    # 2. Absolute Motion Score: <10 (static/walking) -> 0.2, 20 (active) -> 0.7, >=35 (intense action/combat) -> 1.2
    abs_motion_score = np.clip(motion_arr / 30.0, 0.0, 1.3)

    # Combined base energy: 50% audio reaction + 50% gameplay motion
    second_energy = (0.50 * abs_audio_score + 0.50 * abs_motion_score) * 100.0

    candidates = []
    test_durs = sorted(list({int(min_duration), int(target_duration), int(max_duration)}))

    for win_dur in test_durs:
        if win_dur > n_secs:
            continue
        for start_s in range(0, n_secs - win_dur + 1, 2):
            end_s = start_s + win_dur
            win_audio = audio_arr[start_s:end_s]
            win_motion = motion_arr[start_s:end_s]

            avg_m = float(np.mean(win_motion))
            max_m = float(np.max(win_motion))
            avg_a = float(np.mean(win_audio))
            peak_a = float(np.max(win_audio))
            dyn_range = peak_a - avg_a  # Audio burst / sudden scream

            win_energy = float(np.mean(second_energy[start_s:end_s]))

            # Initial hook check: first 3 seconds must have active motion
            initial_m = float(np.mean(motion_arr[start_s : min(start_s + 3, n_secs)]))
            if initial_m < 1.0:
                win_energy -= 35.0

            # BONUS: Big streamer reaction (screaming/shouting/laughing)
            if peak_a >= -12.0:
                win_energy += 15.0
            if dyn_range >= 14.0:
                win_energy += 12.0  # Sudden reaction spike

            # BONUS: High gameplay action (combat/chases/gunfights/explosions)
            if avg_m >= 20.0:
                win_energy += 15.0
            if max_m >= 35.0:
                win_energy += 10.0

            # PENALTY: Boring scene filter (quiet streamer AND low motion walking)
            if avg_m < 15.0 and peak_a < -16.0:
                win_energy -= 40.0  # Heavily de-prioritize boring walking

            # Determine engagement qualification
            is_engaging = (win_energy >= 45.0) and (avg_m >= 16.0 or peak_a >= -14.0 or dyn_range >= 12.0)

            candidates.append({
                "start_sec": float(start_s),
                "end_sec": float(end_s),
                "duration": float(win_dur),
                "energy_score": round(win_energy, 2),
                "audio_peak_db": round(peak_a, 1),
                "motion_score": round(avg_m, 2),
                "initial_motion": round(initial_m, 2),
                "is_engaging": is_engaging,
            })

    # Sort descending by energy score
    candidates.sort(key=lambda c: c["energy_score"], reverse=True)

    # Filter out overlapping candidates
    top_candidates = []
    for cand in candidates:
        overlap = False
        for chosen in top_candidates:
            o_start = max(cand["start_sec"], chosen["start_sec"])
            o_end = min(cand["end_sec"], chosen["end_sec"])
            if (o_end - o_start) > 10.0:
                overlap = True
                break
        if not overlap:
            top_candidates.append(cand)
            if len(top_candidates) >= top_k:
                break

    return top_candidates


def main():
    parser = argparse.ArgumentParser(description="Viral Peak Detector for Stream Highlights")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("--duration", type=float, default=28.0, help="Target duration in seconds")
    parser.add_argument("--top-k", type=int, default=3, help="Number of candidate windows to return")
    args = parser.parse_args()

    results = detect_viral_peaks(args.video_path, target_duration=args.duration, top_k=args.top_k)
    print(f"\n🔥 TOP {len(results)} VIRAL WINDOWS FOUND FOR {pathlib.Path(args.video_path).name}:")
    for idx, c in enumerate(results, 1):
        print(f"[{idx}] {c['start_sec']:.1f}s - {c['end_sec']:.1f}s ({c['duration']:.1f}s) | Score: {c['energy_score']} | Motion: {c['motion_score']} (Init: {c['initial_motion']}) | Peak Audio: {c['audio_peak_db']} dB")
    print("\nJSON Output:")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
