#!/usr/bin/env python3
"""Local Kokoro-82M ONNX TTS helper shared by automation and automation_mpt."""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys
from typing import Any

import numpy as np
import soundfile as sf

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
KOKORO_DIR = PROJECT_ROOT / "scratch" / "kokoro_test"
MODEL_PATH = KOKORO_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = KOKORO_DIR / "voices-v1.0.bin"

_KOKORO_INSTANCE: Any = None
_KOKORO_VOICES: set[str] | None = None


def is_kokoro_voice(voice: str) -> bool:
    """Return True when voice is a Kokoro-82M voice ID (e.g. am_michael)."""
    v = (voice or "").strip()
    return bool(re.match(r"^[abefhijpz][fm]_[a-z0-9_]+$", v))


def _get_kokoro() -> tuple[Any, set[str]]:
    global _KOKORO_INSTANCE, _KOKORO_VOICES
    if _KOKORO_INSTANCE is None:
        from kokoro_onnx import Kokoro

        if not MODEL_PATH.exists() or not VOICES_PATH.exists():
            raise FileNotFoundError(
                f"Kokoro model files missing in {KOKORO_DIR} "
                f"(expected {MODEL_PATH.name} and {VOICES_PATH.name})"
            )
        _KOKORO_INSTANCE = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
        _KOKORO_VOICES = set(_KOKORO_INSTANCE.get_voices())
    return _KOKORO_INSTANCE, (_KOKORO_VOICES or set())


def parse_rate_to_speed(rate: str) -> float:
    """Convert Edge-TTS rate string like '+4%' or '-5%' to Kokoro speed float."""
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*%\s*$", str(rate or ""))
    if not m:
        return 1.0
    pct = float(m.group(1))
    return max(0.6, min(1.6, 1.0 + pct / 100.0))


def _kokoro_lang(voice: str) -> str:
    if voice.startswith("b"):
        return "en-gb"
    if voice.startswith("h"):
        return "hi"
    return "en-us"


def _estimate_word_boundaries(text: str, total_ms: int) -> list[dict[str, Any]]:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    if not words or total_ms <= 0:
        return []
    weights = [max(1, len(re.sub(r"[^A-Za-z0-9\u0900-\u097F]", "", w))) for w in words]
    tot_w = sum(weights) or len(words)
    bounds: list[dict[str, Any]] = []
    acc = 0
    for w, wt in zip(words, weights):
        s_ms = round((acc / tot_w) * total_ms)
        acc += wt
        e_ms = max(s_ms + 80, round((acc / tot_w) * total_ms))
        bounds.append({"text": w, "startMs": s_ms, "endMs": min(total_ms, e_ms)})
    return bounds


def synthesize_kokoro_to_mp3(
    text: str,
    voice: str,
    rate: str,
    out_mp3: pathlib.Path,
    ffmpeg_bin: str = "ffmpeg",
) -> list[dict[str, Any]]:
    """Synthesize text with Kokoro-82M, write MP3, and return WordBoundary-compatible dicts."""
    kokoro, available = _get_kokoro()
    v = voice.strip()
    if available and v not in available:
        v = "am_michael" if "am_michael" in available else next(iter(available))

    speed = parse_rate_to_speed(rate)
    samples, sr = kokoro.create(text, voice=v, speed=speed, lang=_kokoro_lang(v))
    samples = np.asarray(samples, dtype=np.float32)
    total_ms = max(100, round((len(samples) / sr) * 1000))

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_mp3.with_suffix(".kokoro_tmp.wav")
    sf.write(str(tmp_wav), samples, sr)
    try:
        subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(tmp_wav), "-ar", "24000", "-ac", "1", "-b:a", "192k", str(out_mp3)],
            capture_output=True,
            check=True,
        )
    finally:
        tmp_wav.unlink(missing_ok=True)

    return _estimate_word_boundaries(text, total_ms)


def synthesize_kokoro_to_wav(
    text: str,
    voice: str,
    rate: str,
    out_wav: pathlib.Path,
    ffmpeg_bin: str = "ffmpeg",
) -> tuple[int, list[dict[str, Any]]]:
    """Synthesize text with Kokoro-82M to 48kHz stereo WAV and return (total_ms, words)."""
    kokoro, available = _get_kokoro()
    v = voice.strip()
    if available and v not in available:
        v = "am_michael" if "am_michael" in available else next(iter(available))

    speed = parse_rate_to_speed(rate)
    samples, sr = kokoro.create(text, voice=v, speed=speed, lang=_kokoro_lang(v))
    samples = np.asarray(samples, dtype=np.float32)
    total_ms = max(100, round((len(samples) / sr) * 1000))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_wav.with_suffix(".kokoro_tmp.wav")
    sf.write(str(tmp_wav), samples, sr)
    try:
        subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(tmp_wav), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
            capture_output=True,
            check=True,
        )
    finally:
        tmp_wav.unlink(missing_ok=True)

    bounds = _estimate_word_boundaries(text, total_ms)
    words = [{"w": b["text"], "sMs": b["startMs"], "eMs": b["endMs"]} for b in bounds]
    return total_ms, words
