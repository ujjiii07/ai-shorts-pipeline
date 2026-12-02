#!/usr/bin/env python3
"""Generate warm, pause-tightened neural voiceovers, procedural BGM/SFX, captions, and Remotion AutoStoryProps."""

from __future__ import annotations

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

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
BGM_SR = 44100


def find_ffmpeg() -> str:
    bundled = (
        PROJECT_ROOT
        / "node_modules"
        / "@remotion"
        / "compositor-win32-x64-msvc"
        / "ffmpeg.exe"
    )
    if bundled.exists():
        return str(bundled)
    return "ffmpeg"


def apply_podcast_warmth(samples: np.ndarray, sr: int) -> np.ndarray:
    """Broadcast velvet smoothing: remove rumble & HF sibilance, warm body, optical leveler."""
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


def tighten_internal_pauses(
    samples: np.ndarray,
    sr: int,
    boundaries: list[dict[str, Any]],
    max_pause_ms: int = 175,
    target_pause_ms: int = 120,
    silence_thresh: float = 0.011,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Compress overly long inter-sentence silent valleys while keeping captions aligned."""
    if len(samples) < int(0.25 * sr):
        return samples, boundaries

    win_n = max(1, int(0.01 * sr))  # 10ms hop
    n_wins = len(samples) // win_n
    if n_wins < 10:
        return samples, boundaries

    wins = samples[: n_wins * win_n].reshape(n_wins, win_n)
    rms = np.sqrt(np.mean(wins ** 2, axis=1))
    silent = rms < silence_thresh

    # Locate contiguous silent regions > max_pause_ms strictly between speech
    min_run = max(2, max_pause_ms // 10)
    keep_run = max(2, target_pause_ms // 10)

    edits: list[tuple[int, int, int]] = []  # (cut_start_samp, cut_end_samp, removed_ms)
    i = 0
    while i < n_wins:
        if not silent[i]:
            i += 1
            continue
        j = i
        while j < n_wins and silent[j]:
            j += 1
        # Only tighten interior gaps (not leading/trailing edges)
        if i > 0 and j < n_wins and (j - i) > min_run:
            # Keep half of keep_run on each side, drop middle
            left_keep = keep_run // 2
            right_keep = keep_run - left_keep
            c0 = (i + left_keep) * win_n
            c1 = (j - right_keep) * win_n
            if c1 > c0:
                removed_ms = round(((c1 - c0) / sr) * 1000)
                edits.append((c0, c1, removed_ms))
        i = j

    if not edits:
        return samples, boundaries

    fade = min(int(0.01 * sr), win_n)
    parts: list[np.ndarray] = []
    cursor = 0
    for c0, c1, _ in edits:
        seg = samples[cursor:c0].copy()
        if len(seg) > fade and fade > 1:
            seg[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
        parts.append(seg)
        cursor = c1
        if cursor + fade < len(samples):
            samples[cursor : cursor + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
    parts.append(samples[cursor:])
    tightened = np.concatenate(parts)

    # Shift downstream word boundaries accurately
    shifted: list[dict[str, Any]] = []
    for b in boundaries:
        s_ms = int(b["startMs"])
        e_ms = int(b["endMs"])
        shift_s = 0
        shift_e = 0
        for c0, c1, rem_ms in edits:
            cut_ms = round((c0 / sr) * 1000)
            if s_ms >= cut_ms:
                shift_s += rem_ms
            if e_ms >= cut_ms:
                shift_e += rem_ms
        new_s = max(0, s_ms - shift_s)
        new_e = max(new_s + 80, e_ms - shift_e)
        shifted.append({"text": b["text"], "startMs": new_s, "endMs": new_e})

    return tightened.astype(np.float32), shifted


def normalize_peak(samples: np.ndarray, target_peak: float = 0.78) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 1e-5:
        samples = samples * (target_peak / peak)
    return np.clip(samples, -1.0, 1.0).astype(np.float32)


def compute_mouth_envelope(samples: np.ndarray, sr: int, fps: int = 30) -> list[float]:
    total_frames = max(1, math.ceil((len(samples) / sr) * fps))
    step = sr / fps
    rms_vals: list[float] = []
    for f in range(total_frames):
        s0 = int(f * step)
        s1 = max(s0 + 1, min(len(samples), int((f + 1) * step)))
        chunk = samples[s0:s1]
        rms_vals.append(float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0)
    arr = np.array(rms_vals, dtype=np.float32)
    peak = float(np.percentile(arr, 95)) if len(arr) else 1.0
    if peak < 1e-4:
        peak = 1.0
    norm = np.clip((arr - 0.015 * peak) / (0.65 * peak), 0.0, 1.0)
    if len(norm) >= 3:
        norm = np.convolve(norm, np.array([0.22, 0.56, 0.22], dtype=np.float32), mode="same")
    return [round(float(x), 3) for x in norm]


def normalize_token_spec(item: Any) -> tuple[str, str, bool]:
    if isinstance(item, str):
        return item, item, False
    display = str(item["display"])
    spoken = str(item.get("spoken", display))
    page_break = bool(item.get("pageBreakAfter", False))
    return display, spoken, page_break


def align_tokens(
    tokens: list[tuple[str, str, bool]],
    boundaries: list[dict[str, Any]],
    total_ms: int,
    lead_pad_ms: int,
    max_words_per_page: int = 3,
) -> tuple[list[dict[str, Any]], str]:
    sub_counts: list[int] = []
    for _, spoken, _ in tokens:
        parts = [p for p in re.split(r"\s+", spoken.strip()) if p]
        sub_counts.append(max(1, len(parts)))

    has_breaks = any(brk for _, _, brk in tokens)
    captions: list[dict[str, Any]] = []

    if sum(sub_counts) == len(boundaries):
        mode = "exact"
        cursor = 0
        since = 0
        for idx, ((disp, _, brk), cnt) in enumerate(zip(tokens, sub_counts)):
            chunk = boundaries[cursor : cursor + cnt]
            cursor += cnt
            s_ms = min(total_ms - 80, chunk[0]["startMs"] + lead_pad_ms)
            e_ms = min(total_ms, max(s_ms + 80, chunk[-1]["endMs"] + lead_pad_ms))
            cap: dict[str, Any] = {
                "text": disp if idx == 0 else f" {disp}",
                "startMs": s_ms,
                "endMs": e_ms,
                "timestampMs": (s_ms + e_ms) // 2,
                "confidence": None,
            }
            since += 1
            if (brk if has_breaks else since >= max_words_per_page) and idx < len(tokens) - 1:
                cap["pageBreakAfter"] = True
                since = 0
            captions.append(cap)
    else:
        mode = f"weighted({sum(sub_counts)}!={len(boundaries)})"
        s0 = (boundaries[0]["startMs"] + lead_pad_ms) if boundaries else lead_pad_ms
        e0 = min(
            total_ms,
            (boundaries[-1]["endMs"] + lead_pad_ms) if boundaries else max(200, total_ms - 60),
        )
        weights = [max(1, len(re.sub(r"\W+", "", sp)) or len(sp)) for _, sp, _ in tokens]
        tot_w = sum(weights)
        acc = 0.0
        span = max(200, e0 - s0)
        since = 0
        for idx, ((disp, _, brk), w) in enumerate(zip(tokens, weights)):
            s_ms = min(total_ms - 80, s0 + round((acc / tot_w) * span))
            acc += w
            e_ms = min(total_ms, max(s_ms + 80, s0 + round((acc / tot_w) * span)))
            cap = {
                "text": disp if idx == 0 else f" {disp}",
                "startMs": s_ms,
                "endMs": e_ms,
                "timestampMs": (s_ms + e_ms) // 2,
                "confidence": None,
            }
            since += 1
            if (brk if has_breaks else since >= max_words_per_page) and idx < len(tokens) - 1:
                cap["pageBreakAfter"] = True
                since = 0
            captions.append(cap)

    for i in range(1, len(captions)):
        prev, cur = captions[i - 1], captions[i]
        if cur["startMs"] < prev["endMs"]:
            cur["startMs"] = prev["endMs"]
        if cur["endMs"] <= cur["startMs"]:
            cur["endMs"] = min(total_ms, cur["startMs"] + 80)
        cur["timestampMs"] = (cur["startMs"] + cur["endMs"]) // 2

    if captions:
        captions[-1]["pageBreakAfter"] = True
    return captions, mode


async def synthesize_cue_async(
    text: str, voice: str, rate: str, pitch: str, out_mp3: pathlib.Path
) -> list[dict[str, Any]]:
    from kokoro_tts import is_kokoro_voice, synthesize_kokoro_to_mp3

    if is_kokoro_voice(voice):
        return await asyncio.to_thread(
            synthesize_kokoro_to_mp3, text, voice, rate, out_mp3, find_ffmpeg()
        )

    last_err: Exception | None = None
    for attempt in range(6):
        try:
            comm = edge_tts.Communicate(
                text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary"
            )
            chunks: list[bytes] = []
            bounds: list[dict[str, Any]] = []
            async for msg in comm.stream():
                if msg["type"] == "audio":
                    chunks.append(msg["data"])
                elif msg["type"] == "WordBoundary":
                    s_ms = round(msg["offset"] / 10000)
                    dur = max(80, round(msg["duration"] / 10000))
                    bounds.append({"text": str(msg["text"]), "startMs": s_ms, "endMs": s_ms + dur})
            if not chunks:
                raise RuntimeError("Edge-TTS returned no audio chunks")
            out_mp3.write_bytes(b"".join(chunks))
            return bounds
        except Exception as e:
            last_err = e
            await asyncio.sleep(2.0 * (attempt + 1))
    if last_err:
        raise last_err
    return []


def filter_warm(samples: np.ndarray, lowpass_hz: float, highpass_hz: float = 40.0) -> np.ndarray:
    n = len(samples)
    if n < 32:
        return samples
    freqs = np.fft.rfftfreq(n, d=1.0 / BGM_SR)
    spec = np.fft.rfft(samples)
    hp = (freqs ** 2) / (freqs ** 2 + highpass_hz ** 2 + 1e-9)
    lp = 1.0 / (1.0 + (freqs / lowpass_hz) ** 3.6)
    return np.fft.irfft(spec * hp * lp, n=n).astype(np.float32)


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def generate_mood_bgm(
    mood: str, dur_s: float, climax_start_s: float, out_path: pathlib.Path
) -> None:
    buf = np.zeros(int(dur_s * BGM_SR), dtype=np.float32)
    rng = np.random.default_rng(2026)

    is_myth = mood.startswith("mythology")
    bpm = 96.0 if is_myth else 112.0
    beat_s = 60.0 / bpm
    eighth_s = beat_s * 0.5
    bar_s = 4 * beat_s

    if mood == "mythology-devotional":
        prog_main = [(38, [50, 54, 57, 62]), (45, [57, 61, 64, 69])]  # D Bhupali-feel
        prog_climax = [(38, [50, 53, 57, 62]), (43, [55, 58, 62, 67])]
    elif mood == "mythology-epic":
        prog_main = [(38, [50, 53, 57, 60]), (36, [48, 52, 55, 60])]
        prog_climax = [(38, [50, 53, 56, 62]), (40, [52, 55, 58, 64])]
    else:
        prog_main = [
            (43, [55, 59, 62, 67]),
            (40, [52, 55, 59, 64]),
            (48, [55, 60, 64, 67]),
            (50, [54, 57, 62, 66]),
        ]
        prog_climax = [(40, [52, 55, 58, 62]), (42, [54, 57, 60, 63])]

    # Tanpura warm fifth drone for mythology moods
    if is_myth:
        t_all = np.arange(len(buf), dtype=np.float32) / BGM_SR
        sa = midi_to_hz(38)
        pa = midi_to_hz(45)
        drone = 0.045 * np.sin(2 * np.pi * sa * t_all) + 0.03 * np.sin(2 * np.pi * pa * t_all)
        buf += drone.astype(np.float32)

    bars = int(dur_s / bar_s) + 1
    for bar in range(bars):
        bt = bar * bar_s
        prog = prog_climax if bt >= climax_start_s else prog_main
        bass_m, chord = prog[bar % len(prog)]
        for off, note_m, amp in [(0.0, bass_m, 0.30), (2 * beat_s, bass_m + 7, 0.24)]:
            i0 = int((bt + off) * BGM_SR)
            n = min(int(0.55 * BGM_SR), len(buf) - i0)
            if n > 16 and i0 >= 0:
                tt = np.arange(n, dtype=np.float32) / BGM_SR
                env = (1.0 - np.exp(-tt * 50.0)) * np.exp(-tt * 7.2)
                buf[i0 : i0 + n] += np.sin(2 * np.pi * midi_to_hz(note_m) * tt) * env * amp

        pat = [0, 2, 1, 2, 3, 2, 1, 2]
        for step, ci in enumerate(pat):
            ts = bt + step * eighth_s
            if ts >= dur_s:
                break
            i0 = int(ts * BGM_SR)
            n = min(int(0.28 * BGM_SR), len(buf) - i0)
            if n > 16:
                tt = np.arange(n, dtype=np.float32) / BGM_SR
                env = (1.0 - np.exp(-tt * 55.0)) * np.exp(-tt * 8.2)
                f = midi_to_hz(chord[ci])
                vel = 0.13 if step % 2 == 0 else 0.085
                buf[i0 : i0 + n] += (np.sin(2 * np.pi * f * tt) + 0.1 * np.sin(4 * np.pi * f * tt)) * env * vel
            if step % 2 == 1 and not is_myth:
                j0 = int(ts * BGM_SR)
                jn = min(int(0.04 * BGM_SR), len(buf) - j0)
                if jn > 16:
                    tt = np.arange(jn, dtype=np.float32) / BGM_SR
                    nz = filter_warm(rng.normal(0.0, 1.0, jn).astype(np.float32), 1700.0, 420.0)
                    buf[j0 : j0 + jn] += nz * np.exp(-tt * 52.0) * 0.035

    buf = filter_warm(buf, lowpass_hz=2600.0, highpass_hz=45.0)
    fi = min(len(buf) // 4, int(0.45 * BGM_SR))
    fo = min(len(buf) // 4, int(1.2 * BGM_SR))
    if fi > 1:
        buf[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo > 1:
        buf[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), normalize_peak(buf, 0.56), BGM_SR, subtype="PCM_16")


def ensure_auto_sfx(sfx_dir: pathlib.Path) -> None:
    """Create warm universal SFX bank if missing (permanently excluding shankh.wav)."""
    sfx_dir.mkdir(parents=True, exist_ok=True)
    banned_file = sfx_dir / "shankh.wav"
    if banned_file.exists():
        banned_file.unlink()
    specs = ["whoosh.wav", "ding.wav", "bow-twang.wav", "boom.wav"]
    if all((sfx_dir / s).exists() for s in specs):
        return
    rng = np.random.default_rng(77)

    # whoosh (0.55s)
    t = np.arange(int(0.55 * BGM_SR), dtype=np.float32) / BGM_SR
    w = filter_warm(rng.normal(0, 1, len(t)).astype(np.float32), 1600.0, 220.0)
    w *= np.sin(np.pi * np.clip(t / 0.55, 0, 1)) ** 1.2
    sf.write(str(sfx_dir / "whoosh.wav"), normalize_peak(w, 0.45), BGM_SR, subtype="PCM_16")

    # ding (0.5s)
    t = np.arange(int(0.5 * BGM_SR), dtype=np.float32) / BGM_SR
    d = (np.sin(2 * np.pi * 880 * t) + 0.3 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 7.5)
    sf.write(str(sfx_dir / "ding.wav"), normalize_peak(d, 0.5), BGM_SR, subtype="PCM_16")

    # bow-twang (0.65s)
    t = np.arange(int(0.65 * BGM_SR), dtype=np.float32) / BGM_SR
    bt = (np.sin(2 * np.pi * (165 + 40 * np.exp(-t * 14)) * t)) * np.exp(-t * 6.5)
    sf.write(str(sfx_dir / "bow-twang.wav"), normalize_peak(bt, 0.62), BGM_SR, subtype="PCM_16")

    # boom (1.6s deep warm impact)
    t = np.arange(int(1.6 * BGM_SR), dtype=np.float32) / BGM_SR
    sub = np.sin(2 * np.pi * (75 * np.exp(-t * 4.5) + 32) * t) * np.exp(-t * 2.8)
    rumble = filter_warm(rng.normal(0, 1, len(t)).astype(np.float32), 620.0, 30.0) * np.exp(-t * 2.6)
    sf.write(str(sfx_dir / "boom.wav"), normalize_peak(sub + rumble * 0.9, 0.72), BGM_SR, subtype="PCM_16")


async def generate_variant_props(
    episode: dict[str, Any], variant_name: str, date_str: str
) -> dict[str, Any]:
    from validate_episode import _find_banned_sfx_reason, load_editorial_rules

    rules = load_editorial_rules()
    for b in episode.get("beats", []):
        for sfx in b.get("sfx", []):
            sfx_file = str(sfx.get("file", "")).strip()
            reason = _find_banned_sfx_reason(sfx_file, rules)
            if reason:
                raise ValueError(f"Forbidden SFX in beat {b.get('id')}: {reason}")

    channels_cfg = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8"))["channels"]
    ch_key = f"{episode['track']}-{'hi' if variant_name == 'hinglish' else 'en'}"
    ch_defaults = channels_cfg.get(ch_key, {})

    vdata = episode["variants"][variant_name]
    fps = int(episode.get("fps", 30))
    ffmpeg = find_ffmpeg()

    slug = episode["episodeId"]
    audio_subdir = PROJECT_ROOT / "public" / "auto-audio" / date_str / f"{slug}-{variant_name}"
    audio_subdir.mkdir(parents=True, exist_ok=True)
    ensure_auto_sfx(PROJECT_ROOT / "public" / "auto-audio" / "sfx")

    default_voice = vdata.get("voice") or ch_defaults.get("defaultVoice", "en-US-AndrewNeural")
    default_rate = vdata.get("rate") or ch_defaults.get("defaultRate", "+4%")
    default_pitch = vdata.get("pitch") or ch_defaults.get("defaultPitch", "+0Hz")

    audio_beats: list[dict[str, Any]] = []
    sfx_cues: list[dict[str, Any]] = []
    running_frame = 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        for idx, cue in enumerate(vdata["cues"]):
            cue_id = episode["beats"][idx]["id"]
            voice = cue.get("voice", default_voice)
            rate = cue.get("rate", default_rate)
            pitch = cue.get("pitch", default_pitch)
            tokens = [normalize_token_spec(t) for t in cue["tokens"]]
            spoken_sentence = " ".join(sp for _, sp, _ in tokens)

            mp3_path = tmp_path / f"{cue_id}.mp3"
            bounds = await synthesize_cue_async(spoken_sentence, voice, rate, pitch, mp3_path)

            wav_tmp = tmp_path / f"{cue_id}.tmp.wav"
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-i", str(mp3_path), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_tmp)],
                check=True,
            )
            samples, sr = sf.read(str(wav_tmp), dtype="float32")

            # 1. Trim outer lead/tail silence cleanly
            non_silent = np.where(np.abs(samples) > 0.008)[0]
            if len(non_silent):
                s0 = max(0, int(non_silent[0]) - int(0.02 * sr))
                s1 = min(len(samples), int(non_silent[-1]) + int(0.035 * sr))
                shift_ms = round((s0 / sr) * 1000)
                samples = samples[s0:s1]
                for b in bounds:
                    b["startMs"] = max(0, b["startMs"] - shift_ms)
                    b["endMs"] = max(b["startMs"] + 80, b["endMs"] - shift_ms)

            # 2. Tighten sluggish internal silences cleanly (>175ms -> ~120ms)
            samples, bounds = tighten_internal_pauses(samples, sr, bounds)

            # 3. Broadcast warmth DSP + velvet fade edges
            samples = apply_podcast_warmth(samples, sr)
            fh = min(len(samples) // 4, int(0.012 * sr))
            ft = min(len(samples) // 4, int(0.02 * sr))
            if fh > 1:
                samples[:fh] *= np.linspace(0, 1, fh, dtype=np.float32)
            if ft > 1:
                samples[-ft:] *= np.linspace(1, 0, ft, dtype=np.float32)

            lead_pad_ms = int(cue.get("leadPadMs", 20))
            tail_pad_ms = int(cue.get("tailPadMs", 85 if idx == len(vdata["cues"]) - 1 else 40))
            padded = np.concatenate(
                [
                    np.zeros(int((lead_pad_ms / 1000.0) * sr), dtype=np.float32),
                    normalize_peak(samples, 0.78),
                    np.zeros(int((tail_pad_ms / 1000.0) * sr), dtype=np.float32),
                ]
            )

            dur_s = len(padded) / sr
            dur_ms = round(dur_s * 1000)
            dur_frames = math.ceil(dur_s * fps)
            wav_out = audio_subdir / f"{cue_id}.wav"
            sf.write(str(wav_out), padded, sr, subtype="PCM_16")

            captions, _ = align_tokens(tokens, bounds, dur_ms, lead_pad_ms)
            envelope = compute_mouth_envelope(padded, sr, fps=fps)

            rel_audio = wav_out.relative_to(PROJECT_ROOT / "public").as_posix()
            audio_beats.append(
                {
                    "id": cue_id,
                    "fromFrame": running_frame,
                    "durationInFrames": dur_frames,
                    "audioFile": rel_audio,
                    "captions": captions,
                    "mouthEnvelope": envelope,
                }
            )

            # Map optional beat SFX relative to this beat's resolved frame span
            for sfx in episode["beats"][idx].get("sfx", []):
                off = int(float(sfx.get("offsetProgress", 0.05)) * dur_frames)
                sfx_file = str(sfx.get("file", "auto-audio/sfx/whoosh.wav"))
                low_sfx = sfx_file.lower()
                if "shankh" in low_sfx or "conch" in low_sfx:
                    raise ValueError(
                        f"Forbidden SFX {sfx_file!r} in beat {cue_id}: shankh/conch SFX is permanently banned per editorial_rules.json"
                    )
                if not sfx_file.startswith("sfx/") and not sfx_file.startswith("auto-audio/"):
                    sfx_file = f"auto-audio/sfx/{sfx_file}"
                sfx_cues.append(
                    {
                        "name": sfx.get("name", f"SFX {cue_id}"),
                        "file": sfx_file,
                        "fromFrame": running_frame + max(0, off),
                        "volume": float(sfx.get("volume", 0.42)),
                    }
                )

            running_frame += dur_frames

    total_frames = max(60, running_frame)
    climax_idx = min(len(audio_beats) - 1, max(0, int(len(audio_beats) * 0.7)))
    climax_frame = audio_beats[climax_idx]["fromFrame"] if audio_beats else int(total_frames * 0.7)

    bgm_out = audio_subdir / "bgm.wav"
    bgm_mood = str(
        episode.get(
            "bgmMood",
            "mythology-devotional" if episode["track"] == "mythology" else "curiosity-wonder",
        )
    )
    generate_mood_bgm(
        mood=bgm_mood,
        dur_s=(total_frames / fps) + 2.0,
        climax_start_s=climax_frame / fps,
        out_path=bgm_out,
    )

    raw_cover_idx = episode.get("coverBeatIndex")
    if isinstance(raw_cover_idx, int) and audio_beats:
        cover_idx = max(0, min(len(audio_beats) - 1, raw_cover_idx))
    else:
        cover_idx = max(0, len(audio_beats) - 2)
    cover_frame = (
        audio_beats[cover_idx]["fromFrame"] + audio_beats[cover_idx]["durationInFrames"] // 2
        if audio_beats
        else total_frames // 2
    )

    return {
        "episodeId": f"{slug}-{variant_name}",
        "topicTitle": episode.get("topicTitle", ""),
        "visualEngine": str(episode.get("visualEngine", "whatif")),
        "characterModel": str(episode.get("characterModel", "enhanced")),
        "theme": episode["track"],
        "language": "hinglish" if variant_name == "hinglish" else "en",
        "coverHeadline": vdata["coverHeadline"],
        "coverHighlightWords": vdata.get("coverHighlightWords", []),
        "coverFrame": cover_frame,
        "fps": fps,
        "totalFrames": total_frames,
        "bgmFile": bgm_out.relative_to(PROJECT_ROOT / "public").as_posix(),
        "bgmVolume": 0.12,
        "climaxStartFrame": climax_frame,
        "beats": episode["beats"],
        "audioBeats": audio_beats,
        "sfxCues": sfx_cues,
    }
