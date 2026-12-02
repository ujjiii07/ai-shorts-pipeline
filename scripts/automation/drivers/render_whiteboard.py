#!/usr/bin/env python3
"""Render Driver for Whiteboard Animation Skill (Warm parchment sketch, stream drawing, hand animation)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent.parent
WB_DIR = PROJECT_ROOT / "skills_temp" / "srt-whiteboard-animation"
WB_VENV_PYTHON = WB_DIR / ".venv" / "Scripts" / "python.exe"
WB_SCRIPTS = WB_DIR / "scripts"
WB_ASSETS = WB_DIR / "assets"


def find_ffmpeg() -> str:
    from shutil import which
    ffmpeg_bin = which("ffmpeg")
    if ffmpeg_bin:
        return ffmpeg_bin
    gyan_path = pathlib.Path(r"C:\Users\ujjwa\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe")
    if gyan_path.exists():
        return str(gyan_path)
    return "ffmpeg"


def render_whiteboard_reel(
    image_path: pathlib.Path,
    annotation_path: pathlib.Path,
    audio_path: pathlib.Path,
    out_dir: pathlib.Path,
    slug: str,
    total_ms: int = 0,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute complete Whiteboard Stream build, mux audio, and convert to 1080x1920 Reel."""
    image_path = image_path.resolve()
    annotation_path = annotation_path.resolve()
    audio_path = audio_path.resolve()
    out_dir = out_dir.resolve()

    if not image_path.exists():
        raise FileNotFoundError(f"Missing sketch image at {image_path}")
    if not annotation_path.exists():
        raise FileNotFoundError(f"Missing annotation.json at {annotation_path}")
    if not audio_path.exists():
        raise FileNotFoundError(f"Missing audio at {audio_path}")
    if not WB_VENV_PYTHON.exists():
        raise FileNotFoundError(f"Whiteboard Python environment not found at {WB_VENV_PYTHON}")

    out_dir.mkdir(parents=True, exist_ok=True)
    silent_mp4 = (out_dir / f"{slug}-silent.mp4").resolve()
    out_reel_mp4 = (out_dir / f"concept-{slug}-reel.mp4").resolve()
    out_cover_png = (out_dir / f"concept-{slug}-cover.png").resolve()

    if dry_run:
        print(f"[DRY-RUN] Verified Whiteboard build plan for '{slug}' -> {out_reel_mp4}")
        return {
            "engine": "whiteboard",
            "slug": slug,
            "reelPath": str(out_reel_mp4),
            "coverPath": str(out_cover_png),
            "dryRun": True,
        }

    # 1. Run render_stream_whiteboard.py
    stream_script = WB_SCRIPTS / "render_stream_whiteboard.py"
    hand_png = WB_ASSETS / "drawing-hand.png"
    
    cmd = [
        str(WB_VENV_PYTHON),
        str(stream_script),
        str(image_path),
        str(annotation_path),
        str(silent_mp4),
        str(hand_png),
        "--ink-path",
        "grid",
        "--color-fill",
        "contour-wipe",
        "--fps",
        "30",
        "--cap-long-edge",
        "1920",
    ]
    if total_ms > 0:
        cmd.extend(["--total-ms", str(total_ms)])

    print(f"Running Whiteboard stream painter: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(WB_DIR), check=True)

    # 2. Mux with Audio into native 1080x1920 full-screen vertical Reel (warm parchment background)
    ffmpeg = find_ffmpeg()
    reel_cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(silent_mp4),
        "-i",
        str(audio_path),
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#F5F0E6",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_reel_mp4),
    ]
    print(f"Formatting 9:16 Vertical Reel: {' '.join(reel_cmd)}")
    subprocess.run(reel_cmd, check=True)

    # 3. Extract cover PNG at ~20% duration
    cover_cmd = [
        ffmpeg,
        "-y",
        "-ss",
        "00:00:08.000",
        "-i",
        str(out_reel_mp4),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(out_cover_png),
    ]
    print(f"Extracting Cover PNG: {' '.join(cover_cmd)}")
    subprocess.run(cover_cmd, check=True)

    return {
        "engine": "whiteboard",
        "slug": slug,
        "silentMp4": str(silent_mp4),
        "reelPath": str(out_reel_mp4),
        "coverPath": str(out_cover_png),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render Driver for Whiteboard Animation")
    parser.add_argument("--image", required=True, help="Sketch PNG path")
    parser.add_argument("--annotation", required=True, help="Annotation JSON path")
    parser.add_argument("--audio", required=True, help="Audio WAV/MP3 path")
    parser.add_argument("--slug", required=True, help="Project slug")
    parser.add_argument("--out-dir", default=str(PROJECT_ROOT / "out" / "whiteboard"), help="Output directory")
    parser.add_argument("--total-ms", type=int, default=0, help="Total duration ms")
    parser.add_argument("--dry-run", action="store_true", help="Validate plan without rendering")
    args = parser.parse_args()

    res = render_whiteboard_reel(
        pathlib.Path(args.image),
        pathlib.Path(args.annotation),
        pathlib.Path(args.audio),
        pathlib.Path(args.out_dir),
        args.slug,
        total_ms=args.total_ms,
        dry_run=args.dry_run,
    )
    print(json.dumps(res, indent=2))
