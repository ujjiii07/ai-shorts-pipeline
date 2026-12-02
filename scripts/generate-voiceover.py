#!/usr/bin/env python3
"""Generate Kokoro neural voiceovers, exact neural word captions, and 30fps lip-sync envelopes.

Usage:
  python scripts/generate-voiceover.py scripts/manifests/bullet-explainer.json
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
import urllib.request
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODEL_URL = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/resolve/main/onnx/model_quantized.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

CACHE_DIR = pathlib.Path.home() / ".cache" / "kokoro"
MODEL_PATH = CACHE_DIR / "kokoro-v1.0-timestamped-q8.onnx"
VOICES_PATH = CACHE_DIR / "voices-v1.0.bin"


def ensure_models() -> tuple[str, str]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size < 1_000_000:
        print(f"Downloading Kokoro timestamped ONNX model to {MODEL_PATH}...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    if not VOICES_PATH.exists() or VOICES_PATH.stat().st_size < 1_000_000:
        print(f"Downloading Kokoro voices bundle to {VOICES_PATH}...")
        urllib.request.urlretrieve(VOICES_URL, VOICES_PATH)
    return str(MODEL_PATH), str(VOICES_PATH)


def normalize_token_spec(item: Any) -> tuple[str, str, bool]:
    if isinstance(item, str):
        return item, item, False
    if isinstance(item, dict):
        display = str(item["display"])
        spoken = str(item.get("spoken", display))
        page_break = bool(item.get("pageBreakAfter", False))
        return display, spoken, page_break
    raise TypeError(f"Unsupported word item: {item!r}")


def parse_cue_tokens(cue: dict[str, Any]) -> list[tuple[str, str, bool]]:
    """Return list of (display_word, spoken_word, force_page_break)."""
    if "tokens" in cue:
        return [normalize_token_spec(t) for t in cue["tokens"]]

    text = str(cue["text"]).strip()
    overrides: dict[str, str] = cue.get("pronounce", {})
    raw_words = re.findall(r"\S+", text)
    break_after_indices = set(cue.get("pageBreaksAfterWordIndex", []))
    out: list[tuple[str, str, bool]] = []
    for idx, word in enumerate(raw_words):
        cleaned = re.sub(r"^[^\w]+|[^\w]+$", "", word)
        spoken = overrides.get(word) or overrides.get(cleaned) or word
        force_break = idx in break_after_indices
        out.append((word, spoken, force_break))
    return out


def align_words_to_phoneme_timings(
    kokoro: Kokoro,
    tokens: list[tuple[str, str, bool]],
    timings: list[Any],
    total_ms: int,
    max_words_per_page: int,
) -> tuple[list[dict[str, Any]], str]:
    """Align display tokens to Kokoro neural phoneme duration timings."""
    groups: list[list[Any]] = []
    cur: list[Any] = []
    for t in timings:
        if t.phoneme == " ":
            if cur:
                groups.append(cur)
                cur = []
        else:
            cur.append(t)
    if cur:
        groups.append(cur)

    expected_counts: list[int] = []
    for _, spoken, _ in tokens:
        ph = kokoro.tokenizer.phonemize(spoken, norm=True)
        n = len([g for g in ph.split(" ") if g])
        expected_counts.append(max(1, n))

    captions: list[dict[str, Any]] = []
    speech_start_ms = round(groups[0][0].start * 1000) if groups else 0
    speech_end_ms = round(groups[-1][-1].end * 1000) if groups else total_ms

    if sum(expected_counts) == len(groups):
        mode = "exact"
        cursor = 0
        for idx, ((display, _, explicit_break), count) in enumerate(zip(tokens, expected_counts)):
            chunk_groups = groups[cursor : cursor + count]
            cursor += count
            start_ms = round(chunk_groups[0][0].start * 1000)
            end_ms = round(chunk_groups[-1][-1].end * 1000)
            end_ms = max(end_ms, start_ms + 80)
            mid_ms = (start_ms + end_ms) // 2
            text_val = display if idx == 0 else f" {display}"
            cap: dict[str, Any] = {
                "text": text_val,
                "startMs": start_ms,
                "endMs": end_ms,
                "timestampMs": mid_ms,
                "confidence": None,
            }
            if explicit_break or ((idx + 1) % max_words_per_page == 0 and idx < len(tokens) - 1):
                cap["pageBreakAfter"] = True
            captions.append(cap)
    else:
        mode = f"weighted(expected={sum(expected_counts)},actual={len(groups)})"
        # Flatten non-space timings so proportional phoneme weighting still follows actual bursts
        phoneme_spans = [
            (round(t.start * 1000), round(t.end * 1000))
            for g in groups
            for t in g
        ]
        ph_weights = [
            max(1, len(kokoro.tokenizer.phonemize(spoken, norm=True).replace(" ", "")))
            for _, spoken, _ in tokens
        ]
        total_w = sum(ph_weights)
        if phoneme_spans:
            acc = 0.0
            n_ph = len(phoneme_spans)
            for idx, ((display, _, explicit_break), w) in enumerate(zip(tokens, ph_weights)):
                s_idx = min(n_ph - 1, int(round((acc / total_w) * n_ph)))
                acc += w
                e_idx = min(n_ph - 1, max(s_idx, int(round((acc / total_w) * n_ph)) - 1))
                start_ms = phoneme_spans[s_idx][0]
                end_ms = max(start_ms + 80, phoneme_spans[e_idx][1])
                mid_ms = (start_ms + end_ms) // 2
                cap = {
                    "text": display if idx == 0 else f" {display}",
                    "startMs": start_ms,
                    "endMs": end_ms,
                    "timestampMs": mid_ms,
                    "confidence": None,
                }
                if explicit_break or ((idx + 1) % max_words_per_page == 0 and idx < len(tokens) - 1):
                    cap["pageBreakAfter"] = True
                captions.append(cap)
        else:
            span = max(200, speech_end_ms - speech_start_ms)
            acc = 0.0
            for idx, ((display, _, explicit_break), w) in enumerate(zip(tokens, ph_weights)):
                start_ms = speech_start_ms + round((acc / total_w) * span)
                acc += w
                end_ms = max(start_ms + 80, speech_start_ms + round((acc / total_w) * span))
                cap = {
                    "text": display if idx == 0 else f" {display}",
                    "startMs": start_ms,
                    "endMs": end_ms,
                    "timestampMs": (start_ms + end_ms) // 2,
                    "confidence": None,
                }
                if explicit_break or ((idx + 1) % max_words_per_page == 0 and idx < len(tokens) - 1):
                    cap["pageBreakAfter"] = True
                captions.append(cap)

    # Ensure strictly monotonic non-overlapping token boundaries cleanly for @remotion/captions
    for i in range(1, len(captions)):
        prev = captions[i - 1]
        cur_cap = captions[i]
        if cur_cap["startMs"] < prev["endMs"]:
            cur_cap["startMs"] = prev["endMs"]
        if cur_cap["endMs"] <= cur_cap["startMs"]:
            cur_cap["endMs"] = cur_cap["startMs"] + 80
        cur_cap["timestampMs"] = (cur_cap["startMs"] + cur_cap["endMs"]) // 2

    if captions:
        captions[-1]["pageBreakAfter"] = True

    return captions, mode


def compute_mouth_envelope(samples: np.ndarray, sample_rate: int, fps: int = 30) -> list[float]:
    total_frames = max(1, math.ceil((len(samples) / sample_rate) * fps))
    step = sample_rate / fps
    rms_vals = []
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
    # Mild temporal smoothing so jaw/mouth shapes stay snappy without flickering
    if len(norm) >= 3:
        norm = np.convolve(norm, np.array([0.22, 0.56, 0.22], dtype=np.float32), mode="same")
    return [round(float(x), 3) for x in norm]


def resolve_voice_style(kokoro: Kokoro, spec: str) -> Any:
    """Resolve either a single Kokoro voice ID or a linear blend like '0.76*am_puck + 0.24*af_heart'."""
    if "*" not in spec and "+" not in spec:
        return spec.strip()
    blended = None
    total_weight = 0.0
    for part in spec.split("+"):
        part = part.strip()
        if not part:
            continue
        if "*" in part:
            w_str, v_name = part.split("*", 1)
            weight = float(w_str.strip())
            v_name = v_name.strip()
        else:
            weight = 1.0
            v_name = part
        style = kokoro.get_voice_style(v_name)
        blended = style * weight if blended is None else (blended + style * weight)
        total_weight += weight
    if blended is None or total_weight <= 0:
        raise ValueError(f"Invalid voice blend spec: {spec!r}")
    return (blended / total_weight).astype(np.float32)


def apply_podcast_warmth(samples: np.ndarray, sr: int) -> np.ndarray:
    """Gentle studio broadcast warmth: subtle 165Hz chest body and 7.4kHz sibilance smoothing."""
    n = len(samples)
    if n < 64:
        return samples
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    spec = np.fft.rfft(samples)
    low_boost = 1.0 + 0.24 * np.exp(-((freqs - 165.0) / 110.0) ** 2)
    hf_taper = 1.0 / (1.0 + (freqs / 7400.0) ** 3)
    return np.fft.irfft(spec * low_boost * hf_taper, n=n).astype(np.float32)


def normalize_peak_wav(samples: np.ndarray, target_peak: float = 0.88) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 1e-5:
        samples = samples * (target_peak / peak)
    return np.clip(samples, -1.0, 1.0).astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Kokoro voiceovers + Remotion captions")
    parser.add_argument("manifest", help="Path to JSON voiceover manifest")
    args = parser.parse_args()

    manifest_path = pathlib.Path(args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    project_root = pathlib.Path(__file__).resolve().parent.parent
    out_dir = project_root / manifest["outputDir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    model_path, voices_path = ensure_models()
    kokoro = Kokoro(model_path, voices_path)
    kokoro.has_timings = True

    default_voice = manifest.get("voice", "0.76*am_puck + 0.24*af_heart")
    default_speed = float(manifest.get("speed", 0.98))
    default_warmth = bool(manifest.get("podcastWarmth", True))
    default_sentence_pause = float(manifest.get("sentencePause", 0.26))
    default_clause_pause = float(manifest.get("clausePause", 0.13))
    fps = int(manifest.get("fps", 30))
    max_words_per_page = int(manifest.get("maxWordsPerPage", 4))
    default_lead_pad_ms = int(manifest.get("leadPadMs", 30))
    default_tail_pad_ms = int(manifest.get("tailPadMs", 90))

    results: list[dict[str, Any]] = []
    for cue in manifest["cues"]:
        cue_id = cue["id"]
        voice_spec = str(cue.get("voice", default_voice))
        voice_style = resolve_voice_style(kokoro, voice_spec)
        speed = float(cue.get("speed", default_speed))
        use_warmth = bool(cue.get("podcastWarmth", default_warmth))
        tokens = parse_cue_tokens(cue)
        spoken_sentence = " ".join(sp for _, sp, _ in tokens)

        audio, sr, timings = kokoro.create_timed(
            spoken_sentence,
            voice=voice_style,
            speed=speed,
            sentence_pause=float(cue.get("sentencePause", default_sentence_pause)),
            clause_pause=float(cue.get("clausePause", default_clause_pause)),
        )

        if use_warmth:
            audio = apply_podcast_warmth(audio, sr)

        lead_pad_ms = int(cue.get("leadPadMs", default_lead_pad_ms))
        tail_pad_ms = int(cue.get("tailPadMs", default_tail_pad_ms))
        head_samples = int((lead_pad_ms / 1000.0) * sr)
        tail_samples = int((tail_pad_ms / 1000.0) * sr)
        padded = np.concatenate([
            np.zeros(head_samples, dtype=np.float32),
            normalize_peak_wav(audio),
            np.zeros(tail_samples, dtype=np.float32),
        ])

        # Shift phoneme timings by lead_pad_ms
        shifted_timings = []
        shift_s = lead_pad_ms / 1000.0
        for t in timings:
            shifted_timings.append(
                type(t)(t.phoneme, t.start + shift_s, t.end + shift_s)
            )

        dur_s = len(padded) / sr
        dur_ms = round(dur_s * 1000)
        dur_frames = math.ceil(dur_s * fps)

        wav_path = out_dir / f"{cue_id}.wav"
        sf.write(str(wav_path), padded, sr, subtype="PCM_16")

        captions, align_mode = align_words_to_phoneme_timings(
            kokoro=kokoro,
            tokens=tokens,
            timings=shifted_timings,
            total_ms=dur_ms,
            max_words_per_page=cue.get("maxWordsPerPage", max_words_per_page),
        )
        envelope = compute_mouth_envelope(padded, sr, fps=fps)

        rel_static = wav_path.relative_to(project_root / "public").as_posix()
        print(
            f"[{cue_id}] {dur_s:.2f}s ({dur_frames}f) | align={align_mode} | words={len(captions)} | {rel_static}"
        )
        results.append({
            "id": cue_id,
            "audioFile": rel_static,
            "durationSec": round(dur_s, 3),
            "durationMs": dur_ms,
            "durationInFrames": dur_frames,
            "suggestedFromFrame": cue.get("fromFrame"),
            "alignment": align_mode,
            "captions": captions,
            "mouthEnvelope": envelope,
        })

    out_json = manifest_path.with_suffix(".generated.json")
    out_json.write_text(json.dumps({"fps": fps, "cues": results}, indent=2), encoding="utf-8")
    print(f"Wrote generated metadata -> {out_json}")


if __name__ == "__main__":
    main()
