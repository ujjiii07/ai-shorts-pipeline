#!/usr/bin/env python3
"""Generate Edge-Neural Hinglish voiceovers, exact word captions, and 30fps lip-sync envelopes.

Usage:
  python scripts/generate-hinglish-voiceover.py scripts/manifests/story-perfect-railroad-hinglish.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import pathlib
import re
import subprocess
import tempfile
from typing import Any

import edge_tts
import numpy as np
import soundfile as sf


def find_ffmpeg(project_root: pathlib.Path) -> str:
    bundled = (
        project_root
        / "node_modules"
        / "@remotion"
        / "compositor-win32-x64-msvc"
        / "ffmpeg.exe"
    )
    if bundled.exists():
        return str(bundled)
    return "ffmpeg"


def normalize_token_spec(item: Any) -> tuple[str, str, bool]:
    if isinstance(item, str):
        return item, item, False
    if isinstance(item, dict):
        display = str(item["display"])
        spoken = str(item.get("spoken", display))
        page_break = bool(item.get("pageBreakAfter", False))
        return display, spoken, page_break
    raise TypeError(f"Unsupported word item: {item!r}")


def apply_podcast_warmth(samples: np.ndarray, sr: int) -> np.ndarray:
    """Broadcast velvet smoothing: remove rumble & MP3 sibilance glare, warm body, soft-knee leveler."""
    n = len(samples)
    if n < 64:
        return samples
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    spec = np.fft.rfft(samples)

    hp = (freqs ** 3) / (freqs ** 3 + 75.0 ** 3 + 1e-9)
    low_boost = 1.0 + 0.34 * np.exp(-((freqs - 150.0) / 95.0) ** 2)
    deharsh = 1.0 - 0.34 * np.exp(-((freqs - 2950.0) / 1150.0) ** 2)
    deess = 1.0 - 0.36 * np.exp(-((freqs - 5300.0) / 1300.0) ** 2)
    hf_taper = 1.0 / (1.0 + (freqs / 5800.0) ** 4)

    shaped = np.fft.irfft(
        spec * hp * low_boost * deharsh * deess * hf_taper, n=n
    ).astype(np.float32)

    win = max(1, int(0.025 * sr))
    kernel = np.ones(win, dtype=np.float32) / win
    rms_env = np.sqrt(np.convolve(shaped ** 2, kernel, mode="same") + 1e-8)
    thresh = 0.14
    gain = np.where(
        rms_env > thresh,
        (thresh + (rms_env - thresh) / 2.6) / (rms_env + 1e-8),
        1.0,
    )
    leveled = shaped * gain
    return (np.tanh(leveled * 1.15) / np.tanh(1.15)).astype(np.float32)


def normalize_peak_wav(samples: np.ndarray, target_peak: float = 0.78) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 1e-5:
        samples = samples * (target_peak / peak)
    return np.clip(samples, -1.0, 1.0).astype(np.float32)


def compute_mouth_envelope(samples: np.ndarray, sample_rate: int, fps: int = 30) -> list[float]:
    total_frames = max(1, math.ceil((len(samples) / sample_rate) * fps))
    step = sample_rate / fps
    rms_vals: list[float] = []
    for f in range(total_frames):
        s0 = int(f * step)
        s1 = max(s0 + 1, min(len(samples), int((f + 1) * step)))
        chunk = samples[s0:s1]
        rms = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0
        rms_vals.append(rms)

    arr = np.array(rms_vals, dtype=np.float32)
    peak = float(np.percentile(arr, 95)) if len(arr) else 1.0
    if peak < 1e-4:
        peak = 1.0
    norm = np.clip((arr - 0.015 * peak) / (0.65 * peak), 0.0, 1.0)
    if len(norm) >= 3:
        norm = np.convolve(norm, np.array([0.22, 0.56, 0.22], dtype=np.float32), mode="same")
    return [round(float(x), 3) for x in norm]


async def synthesize_cue_audio(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: pathlib.Path,
) -> list[dict[str, Any]]:
    comm = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    chunks: list[bytes] = []
    boundaries: list[dict[str, Any]] = []
    async for msg in comm.stream():
        if msg["type"] == "audio":
            chunks.append(msg["data"])
        elif msg["type"] == "WordBoundary":
            start_ms = round(msg["offset"] / 10000)
            dur_ms = max(80, round(msg["duration"] / 10000))
            boundaries.append(
                {
                    "text": str(msg["text"]),
                    "startMs": start_ms,
                    "endMs": start_ms + dur_ms,
                }
            )
    out_mp3.write_bytes(b"".join(chunks))
    return boundaries


def decode_mp3_to_float(mp3_path: pathlib.Path, ffmpeg_bin: str) -> tuple[np.ndarray, int]:
    wav_tmp = mp3_path.with_suffix(".tmp.wav")
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-v",
            "error",
            "-i",
            str(mp3_path),
            "-ar",
            "24000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(wav_tmp),
        ],
        check=True,
    )
    samples, sr = sf.read(str(wav_tmp), dtype="float32")
    wav_tmp.unlink(missing_ok=True)
    return samples, sr


def align_hinglish_tokens(
    tokens: list[tuple[str, str, bool]],
    boundaries: list[dict[str, Any]],
    total_ms: int,
    lead_pad_ms: int,
    max_words_per_page: int,
) -> tuple[list[dict[str, Any]], str]:
    # Count expected sub-words per token cleanly (spaces inside a token yield multiple boundaries;
    # Edge TTS emits hyphenated words such as "clickety-clack" as a single WordBoundary).
    sub_counts: list[int] = []
    for _, spoken, _ in tokens:
        parts = [p for p in re.split(r"\s+", spoken.strip()) if p]
        sub_counts.append(max(1, len(parts)))

    has_explicit_breaks = any(explicit_break for _, _, explicit_break in tokens)
    captions: list[dict[str, Any]] = []
    if sum(sub_counts) == len(boundaries):
        mode = "exact"
        cursor = 0
        since_break = 0
        for idx, ((display, _, explicit_break), count) in enumerate(zip(tokens, sub_counts)):
            chunk = boundaries[cursor : cursor + count]
            cursor += count
            start_ms = min(total_ms - 80, chunk[0]["startMs"] + lead_pad_ms)
            end_ms = min(total_ms, max(start_ms + 80, chunk[-1]["endMs"] + lead_pad_ms))
            cap: dict[str, Any] = {
                "text": display if idx == 0 else f" {display}",
                "startMs": start_ms,
                "endMs": end_ms,
                "timestampMs": (start_ms + end_ms) // 2,
                "confidence": None,
            }
            since_break += 1
            should_break = (
                explicit_break
                if has_explicit_breaks
                else (since_break >= max_words_per_page)
            )
            if should_break and idx < len(tokens) - 1:
                cap["pageBreakAfter"] = True
                since_break = 0
            captions.append(cap)
    else:
        mode = f"weighted(expected={sum(sub_counts)},actual={len(boundaries)})"
        speech_start = (boundaries[0]["startMs"] + lead_pad_ms) if boundaries else lead_pad_ms
        speech_end = min(
            total_ms,
            (boundaries[-1]["endMs"] + lead_pad_ms) if boundaries else max(200, total_ms - 60),
        )
        weights = [max(1, len(re.sub(r"\W+", "", sp)) or len(sp)) for _, sp, _ in tokens]
        total_w = sum(weights)
        acc = 0.0
        span = max(200, speech_end - speech_start)
        since_break = 0
        for idx, ((display, _, explicit_break), w) in enumerate(zip(tokens, weights)):
            s_ms = min(total_ms - 80, speech_start + round((acc / total_w) * span))
            acc += w
            e_ms = min(total_ms, max(s_ms + 80, speech_start + round((acc / total_w) * span)))
            cap = {
                "text": display if idx == 0 else f" {display}",
                "startMs": s_ms,
                "endMs": e_ms,
                "timestampMs": (s_ms + e_ms) // 2,
                "confidence": None,
            }
            since_break += 1
            should_break = (
                explicit_break
                if has_explicit_breaks
                else (since_break >= max_words_per_page)
            )
            if should_break and idx < len(tokens) - 1:
                cap["pageBreakAfter"] = True
                since_break = 0
            captions.append(cap)

    for i in range(1, len(captions)):
        prev = captions[i - 1]
        cur = captions[i]
        if cur["startMs"] < prev["endMs"]:
            cur["startMs"] = prev["endMs"]
        if cur["endMs"] <= cur["startMs"]:
            cur["endMs"] = min(total_ms, cur["startMs"] + 80)
        cur["timestampMs"] = (cur["startMs"] + cur["endMs"]) // 2

    if captions:
        captions[-1]["pageBreakAfter"] = True

    return captions, mode


async def process_manifest(manifest_path: pathlib.Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    project_root = pathlib.Path(__file__).resolve().parent.parent
    out_dir = project_root / manifest["outputDir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg_bin = find_ffmpeg(project_root)

    default_voice = str(manifest.get("voice", "hi-IN-MadhurNeural"))
    default_rate = str(manifest.get("rate", "+14%"))
    default_pitch = str(manifest.get("pitch", "+0Hz"))
    default_warmth = bool(manifest.get("podcastWarmth", True))
    fps = int(manifest.get("fps", 30))
    max_words_per_page = int(manifest.get("maxWordsPerPage", 3))
    default_lead_pad_ms = int(manifest.get("leadPadMs", 20))
    default_tail_pad_ms = int(manifest.get("tailPadMs", 45))

    results: list[dict[str, Any]] = []
    running_frame = 0

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = pathlib.Path(tmpdir_str)
        for cue in manifest["cues"]:
            cue_id = cue["id"]
            voice = str(cue.get("voice", default_voice))
            rate = str(cue.get("rate", default_rate))
            pitch = str(cue.get("pitch", default_pitch))
            use_warmth = bool(cue.get("podcastWarmth", default_warmth))
            tokens = [normalize_token_spec(t) for t in cue["tokens"]]
            spoken_sentence = " ".join(sp for _, sp, _ in tokens)

            mp3_path = tmpdir / f"{cue_id}.mp3"
            boundaries = await synthesize_cue_audio(
                text=spoken_sentence,
                voice=voice,
                rate=rate,
                pitch=pitch,
                out_mp3=mp3_path,
            )
            samples, sr = decode_mp3_to_float(mp3_path, ffmpeg_bin)

            # Trim trailing silence >60ms from neural mp3 before adding our crisp deterministic tailPadMs
            abs_s = np.abs(samples)
            non_silent = np.where(abs_s > 0.008)[0]
            if len(non_silent):
                end_trim = min(len(samples), int(non_silent[-1]) + int(0.05 * sr))
                start_trim = max(0, int(non_silent[0]) - int(0.03 * sr))
                trim_shift_ms = round((start_trim / sr) * 1000)
                samples = samples[start_trim:end_trim]
                for b in boundaries:
                    b["startMs"] = max(0, b["startMs"] - trim_shift_ms)
                    b["endMs"] = max(b["startMs"] + 80, b["endMs"] - trim_shift_ms)

            if use_warmth:
                samples = apply_podcast_warmth(samples, sr)

            # Soft micro-fade at splice edges to eliminate any onset/offset click
            fade_head = min(len(samples) // 4, int(0.012 * sr))
            fade_tail = min(len(samples) // 4, int(0.025 * sr))
            if fade_head > 1:
                samples[:fade_head] *= np.linspace(0.0, 1.0, fade_head, dtype=np.float32)
            if fade_tail > 1:
                samples[-fade_tail:] *= np.linspace(1.0, 0.0, fade_tail, dtype=np.float32)

            lead_pad_ms = int(cue.get("leadPadMs", default_lead_pad_ms))
            tail_pad_ms = int(cue.get("tailPadMs", default_tail_pad_ms))
            head_samples = int((lead_pad_ms / 1000.0) * sr)
            tail_samples = int((tail_pad_ms / 1000.0) * sr)
            padded = np.concatenate(
                [
                    np.zeros(head_samples, dtype=np.float32),
                    normalize_peak_wav(samples),
                    np.zeros(tail_samples, dtype=np.float32),
                ]
            )

            dur_s = len(padded) / sr
            dur_ms = round(dur_s * 1000)
            dur_frames = math.ceil(dur_s * fps)

            wav_path = out_dir / f"{cue_id}.wav"
            sf.write(str(wav_path), padded, sr, subtype="PCM_16")

            captions, align_mode = align_hinglish_tokens(
                tokens=tokens,
                boundaries=boundaries,
                total_ms=dur_ms,
                lead_pad_ms=lead_pad_ms,
                max_words_per_page=cue.get("maxWordsPerPage", max_words_per_page),
            )
            envelope = compute_mouth_envelope(padded, sr, fps=fps)

            rel_static = wav_path.relative_to(project_root / "public").as_posix()
            from_frame = cue.get("fromFrame", running_frame)
            print(
                f"[{cue_id}] from={from_frame} dur={dur_frames}f ({dur_s:.2f}s) | align={align_mode} | words={len(captions)} | {rel_static}"
            )
            results.append(
                {
                    "id": cue_id,
                    "fromFrame": running_frame,
                    "audioFile": rel_static,
                    "durationSec": round(dur_s, 3),
                    "durationMs": dur_ms,
                    "durationInFrames": dur_frames,
                    "alignment": align_mode,
                    "captions": captions,
                    "mouthEnvelope": envelope,
                }
            )
            running_frame += dur_frames

    out_json = manifest_path.with_suffix(".generated.json")
    out_json.write_text(
        json.dumps({"fps": fps, "totalFrames": running_frame, "cues": results}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Total timeline: {running_frame} frames ({running_frame / fps:.2f}s) -> {out_json}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Edge-Neural Hinglish voiceovers + captions")
    parser.add_argument("manifest", help="Path to JSON Hinglish manifest")
    args = parser.parse_args()
    asyncio.run(process_manifest(pathlib.Path(args.manifest).resolve()))


if __name__ == "__main__":
    main()
