#!/usr/bin/env python3
"""Auto-Transcription Subtitle Generator using faster_whisper for GameZone Clips.

Extracts speech audio from clipped stream segments, transcribes streamer dialogue
with word-level timestamps, and groups words into punchy, high-retention subtitles
formatted specifically for vertical 9:16 short-form video layouts.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
VENV_PYTHON = PROJECT_ROOT / "MoneyPrinterTurbo" / ".venv" / "Scripts" / "python.exe"
HELPER_SCRIPT = PROJECT_ROOT / "scripts" / "automation_mpt" / "_whisper_helper.py"
FFMPEG_EXE = PROJECT_ROOT / "MoneyPrinterTurbo" / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg-win-x86_64-v7.1.exe"
if not FFMPEG_EXE.exists():
    FFMPEG_EXE = pathlib.Path("ffmpeg")


def extract_audio_for_whisper(video_path: pathlib.Path, out_wav_path: pathlib.Path) -> bool:
    """Extract 16kHz mono 16-bit PCM WAV from video."""
    out_wav_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(FFMPEG_EXE),
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(out_wav_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return res.returncode == 0 and out_wav_path.exists() and out_wav_path.stat().st_size > 100


def group_words_into_subtitle_lines(
    segments: list[dict[str, Any]],
    max_duration: float = 3.2,
    max_chars: int = 36,
    uppercase: bool = True,
) -> list[tuple[float, float, str]]:
    """Group transcribed words into punchy subtitle lines suitable for vertical videos."""
    all_words: list[dict[str, Any]] = []
    for s in segments:
        words = s.get("words", [])
        if words:
            all_words.extend(words)
        else:
            # Fallback if no word timestamps
            text = s.get("text", "").strip()
            if text:
                all_words.append({
                    "word": text,
                    "start": s.get("start", 0.0),
                    "end": s.get("end", 0.0),
                })

    if not all_words:
        return []

    lines: list[tuple[float, float, str]] = []
    current_words: list[str] = []
    current_start = all_words[0]["start"]
    current_end = all_words[0]["end"]

    for w in all_words:
        word_text = w["word"].strip()
        if not word_text:
            continue

        prospective_text = " ".join(current_words + [word_text])
        dur = w["end"] - current_start

        # Check if line should be finalized
        if current_words and (len(prospective_text) > max_chars or dur > max_duration):
            line_str = " ".join(current_words)
            if uppercase:
                line_str = line_str.upper()
            lines.append((current_start, current_end, line_str))

            current_words = [word_text]
            current_start = w["start"]
            current_end = w["end"]
        else:
            current_words.append(word_text)
            current_end = max(current_end, w["end"])

    if current_words:
        line_str = " ".join(current_words)
        if uppercase:
            line_str = line_str.upper()
        lines.append((current_start, current_end, line_str))

    return lines


def transcribe_clip(
    video_path: str | pathlib.Path,
    model_size: str = "base",
    language: str = "en",
    max_line_duration: float = 3.2,
    max_chars_per_line: int = 36,
    uppercase: bool = True,
) -> list[tuple[float, float, str]]:
    """Extract speech from video and return subtitle lines: [(start_sec, end_sec, text), ...]."""
    vpath = pathlib.Path(video_path)
    if not vpath.exists():
        raise FileNotFoundError(f"Video file not found: {vpath}")

    scratch_dir = PROJECT_ROOT / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    temp_wav = scratch_dir / f"whisper_in_{vpath.stem}_{os.getpid()}.wav"

    try:
        ok = extract_audio_for_whisper(vpath, temp_wav)
        if not ok:
            print(f"⚠️ Audio extraction failed or audio is empty for {vpath.name}")
            return []

        # Run whisper helper in venv
        cmd = [
            str(VENV_PYTHON),
            str(HELPER_SCRIPT),
            str(temp_wav),
            "--model", model_size,
            "--language", language,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=60)
        if res.returncode != 0:
            print(f"⚠️ Whisper execution failed: {res.stderr}")
            return []

        stdout = res.stdout
        if "__WHISPER_JSON_START__" not in stdout:
            print(f"⚠️ Invalid Whisper output format: {stdout[:200]}")
            return []

        json_str = stdout.split("__WHISPER_JSON_START__")[1].split("__WHISPER_JSON_END__")[0].strip()
        segments = json.loads(json_str)

        lines = group_words_into_subtitle_lines(
            segments,
            max_duration=max_line_duration,
            max_chars=max_chars_per_line,
            uppercase=uppercase,
        )
        print(f"🎙️ Transcribed {len(lines)} subtitle lines from {vpath.name} using faster_whisper ({model_size})")
        return lines

    except Exception as e:
        print(f"⚠️ Transcription error: {e}")
        return []
    finally:
        if temp_wav.exists():
            try:
                temp_wav.unlink()
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(description="Auto-Transcription Subtitle Generator")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("--model", default="base", help="Whisper model size")
    args = parser.parse_args()

    lines = transcribe_clip(args.video_path, model_size=args.model)
    print(f"\n📝 GENERATED SUBTITLE LINES ({len(lines)} lines):")
    for s, e, t in lines:
        print(f"  [{s:.2f}s -> {e:.2f}s] {t}")


if __name__ == "__main__":
    main()
