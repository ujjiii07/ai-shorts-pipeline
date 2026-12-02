#!/usr/bin/env python3
"""Mastered Edge-TTS (pause-tightened + warmth DSP) + catalog BGM ducking + SFX timeline generator."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import Any

import edge_tts
import numpy as np
import soundfile as sf

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from validate_episode_mpt import (
    BGM_CATALOG_PATH,
    PROJECT_ROOT,
    find_banned_sfx_reason,
    find_ffmpeg,
    load_channels,
    load_rules,
    validate_episode_data,
)

SR = 24000
BGM_SR = 44100


def strip_voice_gender_suffix(voice_name: str) -> str:
    v = voice_name.strip()
    for suf in ("-Male", "-Female"):
        if v.endswith(suf):
            v = v[: -len(suf)]
    return v


def apply_podcast_warmth(samples: np.ndarray, sr: int) -> np.ndarray:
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

    shaped = np.fft.irfft(spec * hp * low_boost * deharsh * deess * hf_taper, n=n).astype(np.float32)

    win = max(1, int(0.025 * sr))
    kernel = np.ones(win, dtype=np.float32) / win
    rms_env = np.sqrt(np.convolve(shaped ** 2, kernel, mode="same") + 1e-8)
    thresh = 0.14
    gain = np.where(rms_env > thresh, (thresh + (rms_env - thresh) / 2.6) / (rms_env + 1e-8), 1.0)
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
    if len(samples) < int(0.25 * sr):
        return samples, boundaries
    win_n = max(1, int(0.01 * sr))
    n_wins = len(samples) // win_n
    if n_wins < 10:
        return samples, boundaries
    wins = samples[: n_wins * win_n].reshape(n_wins, win_n)
    rms = np.sqrt(np.mean(wins ** 2, axis=1))
    silent = rms < silence_thresh

    min_run = max(2, max_pause_ms // 10)
    keep_run = max(2, target_pause_ms // 10)
    edits: list[tuple[int, int, int]] = []
    i = 0
    while i < n_wins:
        if not silent[i]:
            i += 1
            continue
        j = i
        while j < n_wins and silent[j]:
            j += 1
        if i > 0 and j < n_wins and (j - i) > min_run:
            lk = keep_run // 2
            rk = keep_run - lk
            c0 = (i + lk) * win_n
            c1 = (j - rk) * win_n
            if c1 > c0:
                edits.append((c0, c1, round(((c1 - c0) / sr) * 1000)))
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

    shifted: list[dict[str, Any]] = []
    for b in boundaries:
        s_ms, e_ms = int(b["startMs"]), int(b["endMs"])
        sh_s, sh_e = 0, 0
        for c0, _, rem_ms in edits:
            cut_ms = round((c0 / sr) * 1000)
            if s_ms >= cut_ms:
                sh_s += rem_ms
            if e_ms >= cut_ms:
                sh_e += rem_ms
        ns = max(0, s_ms - sh_s)
        ne = max(ns + 80, e_ms - sh_e)
        shifted.append({"text": b["text"], "startMs": ns, "endMs": ne})
    return tightened.astype(np.float32), shifted


def normalize_peak(samples: np.ndarray, target_peak: float = 0.78) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 1e-5:
        samples = samples * (target_peak / peak)
    return np.clip(samples, -1.0, 1.0).astype(np.float32)


def align_tokens(
    tokens: list[tuple[str, str]],
    boundaries: list[dict[str, Any]],
    total_ms: int,
    lead_pad_ms: int,
) -> tuple[list[dict[str, Any]], str]:
    sub_counts = [max(1, len([p for p in re.split(r"\s+", sp.strip()) if p])) for _, sp in tokens]
    out: list[dict[str, Any]] = []
    if sum(sub_counts) == len(boundaries):
        mode = "exact"
        cur = 0
        for (disp, _), cnt in zip(tokens, sub_counts):
            ch = boundaries[cur : cur + cnt]
            cur += cnt
            s_ms = min(total_ms - 80, ch[0]["startMs"] + lead_pad_ms)
            e_ms = min(total_ms, max(s_ms + 80, ch[-1]["endMs"] + lead_pad_ms))
            out.append({"text": disp, "startMs": s_ms, "endMs": e_ms})
    else:
        mode = f"weighted({sum(sub_counts)}!={len(boundaries)})"
        s0 = (boundaries[0]["startMs"] + lead_pad_ms) if boundaries else lead_pad_ms
        e0 = min(total_ms, (boundaries[-1]["endMs"] + lead_pad_ms) if boundaries else max(200, total_ms - 60))
        weights = [max(1, len(re.sub(r"\W+", "", sp)) or len(sp)) for _, sp in tokens]
        tot_w = sum(weights)
        acc = 0.0
        span = max(200, e0 - s0)
        for (disp, _), w in zip(tokens, weights):
            s_ms = min(total_ms - 80, s0 + round((acc / tot_w) * span))
            acc += w
            e_ms = min(total_ms, max(s_ms + 80, s0 + round((acc / tot_w) * span)))
            out.append({"text": disp, "startMs": s_ms, "endMs": e_ms})

    for i in range(1, len(out)):
        if out[i]["startMs"] < out[i - 1]["endMs"]:
            out[i]["startMs"] = out[i - 1]["endMs"]
        if out[i]["endMs"] <= out[i]["startMs"]:
            out[i]["endMs"] = min(total_ms, out[i]["startMs"] + 80)
    return out, mode


async def synthesize_cue_async(
    text: str, voice: str, rate: str, pitch: str, out_mp3: pathlib.Path, max_attempts: int = 6
) -> list[dict[str, Any]]:
    auto_dir = str(PROJECT_ROOT / "scripts" / "automation")
    if auto_dir not in sys.path:
        sys.path.insert(0, auto_dir)
    from kokoro_tts import is_kokoro_voice, synthesize_kokoro_to_mp3

    clean_voice = strip_voice_gender_suffix(voice)
    if is_kokoro_voice(clean_voice):
        return await asyncio.to_thread(
            synthesize_kokoro_to_mp3, text, clean_voice, rate, out_mp3, find_ffmpeg()
        )

    last_err: Exception | None = None
    for attempt in range(max_attempts):
        try:
            async def _run() -> tuple[bytes, list[dict[str, Any]]]:
                comm = edge_tts.Communicate(
                    text=text, voice=clean_voice, rate=rate, pitch=pitch, boundary="WordBoundary"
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
                return b"".join(chunks), bounds

            audio_bytes, bounds = await asyncio.wait_for(_run(), timeout=35.0)
            if not audio_bytes:
                raise RuntimeError("Edge-TTS returned empty audio stream")
            out_mp3.write_bytes(audio_bytes)
            return bounds
        except Exception as exc:
            last_err = exc
            print(f"[{attempt+1}/{max_attempts}] Edge-TTS retry after {type(exc).__name__}: {exc}", flush=True)
            await asyncio.sleep(2.0 * (attempt + 1))
    if last_err:
        raise last_err
    return []


def _generate_procedural_tanpura_bgm(mood: str, dur_s: float, out_wav: pathlib.Path) -> None:
    buf = np.zeros(int(dur_s * BGM_SR), dtype=np.float32)
    t_all = np.arange(len(buf), dtype=np.float32) / BGM_SR
    sa = 440.0 * (2.0 ** ((38 - 69.0) / 12.0))
    pa = 440.0 * (2.0 ** ((45 - 69.0) / 12.0))
    buf += (0.048 * np.sin(2 * np.pi * sa * t_all) + 0.032 * np.sin(2 * np.pi * pa * t_all)).astype(np.float32)
    bpm = 92.0 if "devotional" in mood else 104.0
    beat_s = 60.0 / bpm
    bar_s = 4 * beat_s
    chord = [50, 53, 57, 62] if "epic" in mood else [50, 54, 57, 62]
    for bar in range(int(dur_s / bar_s) + 1):
        bt = bar * bar_s
        for step, ci in enumerate([0, 2, 1, 2, 3, 2, 1, 2]):
            i0 = int((bt + step * beat_s * 0.5) * BGM_SR)
            n = min(int(0.28 * BGM_SR), len(buf) - i0)
            if n > 16 and i0 >= 0:
                tt = np.arange(n, dtype=np.float32) / BGM_SR
                env = (1.0 - np.exp(-tt * 50.0)) * np.exp(-tt * 7.5)
                hz = 440.0 * (2.0 ** ((chord[ci] - 69.0) / 12.0))
                buf[i0 : i0 + n] += np.sin(2 * np.pi * hz * tt) * env * 0.11
    freqs = np.fft.rfftfreq(len(buf), d=1.0 / BGM_SR)
    spec = np.fft.rfft(buf)
    buf = np.fft.irfft(spec * (freqs ** 2 / (freqs ** 2 + 45.0 ** 2)) / (1.0 + (freqs / 2400.0) ** 3.6), n=len(buf)).astype(np.float32)
    sf.write(str(out_wav), normalize_peak(buf, 0.52), BGM_SR, subtype="PCM_16")


async def build_episode_audio_async(episode_path: pathlib.Path, out_dir: pathlib.Path) -> pathlib.Path:
    ep = json.loads(episode_path.read_text(encoding="utf-8-sig"))
    rules = load_rules()
    val_errs = validate_episode_data(ep, rules)
    if val_errs:
        raise RuntimeError(f"Episode failed validation: {val_errs[0]}")

    channels = load_channels()
    ch = channels[ep["channelId"]]
    lang = str(ep["language"])
    if ch.get("variantsByLanguage") and lang in ch["variantsByLanguage"]:
        vcfg = ch["variantsByLanguage"][lang]
        voice = str(ep.get("narration", {}).get("voice") or vcfg["voice"])
        rate = str(ep.get("narration", {}).get("rate") or vcfg["rate"])
        pitch = str(ep.get("narration", {}).get("pitch") or vcfg["pitch"])
    else:
        voice = str(ep.get("narration", {}).get("voice") or ch.get("defaultVoice", "en-US-AndrewMultilingualNeural"))
        rate = str(ep.get("narration", {}).get("rate") or ch.get("defaultRate", "+2%"))
        pitch = str(ep.get("narration", {}).get("pitch") or ch.get("defaultPitch", "+0Hz"))

    ffmpeg = find_ffmpeg()
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = int(ep.get("fps", 30))

    beats = ep["beats"]
    cues = ep["narration"]["cues"]
    all_words: list[dict[str, Any]] = []
    timeline_beats: list[dict[str, Any]] = []
    sfx_events: list[dict[str, Any]] = []
    segments: list[np.ndarray] = []
    t_cursor_ms = 0
    inter_gap_ms = 110
    align_modes: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = pathlib.Path(tmp)
        voice_candidates = [voice]
        if "MultilingualNeural" in strip_voice_gender_suffix(voice):
            voice_candidates.append(strip_voice_gender_suffix(voice).replace("MultilingualNeural", "Neural"))

        active_voice = voice
        for v_idx, cand_voice in enumerate(voice_candidates):
            active_voice = cand_voice
            all_words.clear()
            timeline_beats.clear()
            sfx_events.clear()
            segments.clear()
            align_modes.clear()
            t_cursor_ms = 0
            try:
                max_att = 3 if v_idx < len(voice_candidates) - 1 else 6
                for idx, (beat, cue) in enumerate(zip(beats, cues)):
                    bid = str(beat.get("id") or f"beat-{idx+1:02d}")
                    tokens = [(str(t["display"]), str(t.get("spoken", t["display"]))) for t in cue["tokens"]]
                    spoken_sentence = " ".join(sp for _, sp in tokens)
                    if idx > 0:
                        await asyncio.sleep(1.2)
                    print(f"[{idx+1}/{len(beats)}] Synthesizing {bid} ({strip_voice_gender_suffix(cand_voice)})...", flush=True)

                    mp3_p = tmp_p / f"{bid}.mp3"
                    bounds = await synthesize_cue_async(spoken_sentence, cand_voice, rate, pitch, mp3_p, max_attempts=max_att)
                    wav_p = tmp_p / f"{bid}.wav"
                    subprocess.run(
                        [ffmpeg, "-y", "-v", "error", "-i", str(mp3_p), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav_p)],
                        check=True,
                    )
                    samples, _ = sf.read(str(wav_p), dtype="float32")

                    non_silent = np.where(np.abs(samples) > 0.008)[0]
                    if len(non_silent):
                        s0 = max(0, int(non_silent[0]) - int(0.02 * SR))
                        s1 = min(len(samples), int(non_silent[-1]) + int(0.035 * SR))
                        shift_ms = round((s0 / SR) * 1000)
                        samples = samples[s0:s1]
                        for b in bounds:
                            b["startMs"] = max(0, b["startMs"] - shift_ms)
                            b["endMs"] = max(b["startMs"] + 80, b["endMs"] - shift_ms)

                    samples, bounds = tighten_internal_pauses(samples, SR, bounds)
                    samples = apply_podcast_warmth(samples, SR)
                    lead_ms = 20 if idx == 0 else 0
                    tail_ms = 280 if idx == len(beats) - 1 else inter_gap_ms
                    padded = np.concatenate(
                        [
                            np.zeros(int((lead_ms / 1000.0) * SR), dtype=np.float32),
                            normalize_peak(samples, 0.78),
                            np.zeros(int((tail_ms / 1000.0) * SR), dtype=np.float32),
                        ]
                    )
                    dur_ms = round((len(padded) / SR) * 1000)
                    beat_words, amode = align_tokens(tokens, bounds, dur_ms, lead_ms)
                    align_modes.append(amode)

                    start_ms = t_cursor_ms
                    end_ms = start_ms + dur_ms
                    for w in beat_words:
                        all_words.append(
                            {"text": w["text"], "startMs": start_ms + w["startMs"], "endMs": start_ms + w["endMs"]}
                        )

                    timeline_beats.append(
                        {
                            "id": bid,
                            "startSec": round(start_ms / 1000.0, 4),
                            "endSec": round(end_ms / 1000.0, 4),
                            "durationSec": round(dur_ms / 1000.0, 4),
                            "motionPreset": beat["motionPreset"],
                            "widget": beat.get("widget"),
                        }
                    )

                    for sfx in beat.get("sfx", []):
                        sf_file = str(sfx.get("file", "")).strip()
                        bad = find_banned_sfx_reason(sf_file, rules)
                        if bad:
                            raise RuntimeError(f"{bid}: {bad}")
                        sfx_path = PROJECT_ROOT / "public" / "auto-audio" / "sfx" / pathlib.Path(sf_file).name
                        if not sfx_path.exists():
                            sfx_path = PROJECT_ROOT / "public" / "sfx" / pathlib.Path(sf_file).name
                        off_s = (start_ms / 1000.0) + float(sfx.get("offsetProgress", 0.05)) * (dur_ms / 1000.0)
                        sfx_events.append(
                            {"file": str(sfx_path), "timeSec": round(off_s, 3), "volume": float(sfx.get("volume", 0.25))}
                        )

                    segments.append(padded)
                    t_cursor_ms = end_ms
                break
            except Exception as exc:
                if v_idx < len(voice_candidates) - 1:
                    print(f"[fallback] Edge-TTS failed with {cand_voice} ({type(exc).__name__}); retrying full episode with {voice_candidates[v_idx + 1]}...", flush=True)
                    continue
                raise
        voice = active_voice

        vo_full = np.concatenate(segments)
        vo_wav = out_dir / "vo_clean.wav"
        sf.write(str(vo_wav), vo_full, SR, subtype="PCM_16")
        total_sec = len(vo_full) / SR

        dur_cfg = rules.get("duration", {})
        hard_min = float(dur_cfg.get("hardMinSec", 40.0))
        hard_max = float(dur_cfg.get("hardMaxSec", 80.0))
        if total_sec < hard_min or total_sec > hard_max:
            raise RuntimeError(
                f"Synthesized duration {total_sec:.2f}s violates [{hard_min:.0f}s, {hard_max:.0f}s] guardrail! Revise script length."
            )

        # Resolve BGM track & measured gain calibration
        bgm_cfg = json.loads(BGM_CATALOG_PATH.read_text(encoding="utf-8-sig"))
        track_ref = str(ep["bgmSpec"]["track"])
        fade_out_s = max(0.5, total_sec - 2.2)

        if track_ref.startswith("procedural:"):
            bgm_wav = tmp_p / "bgm_proc.wav"
            _generate_procedural_tanpura_bgm(track_ref.split(":", 1)[1], total_sec + 1.0, bgm_wav)
            bgm_src = bgm_wav
            bgm_lead = 0.0
            bgm_gain_db = float(ep["bgmSpec"].get("gainDb", -2.0))
        else:
            meta = bgm_cfg["tracks"][track_ref]
            bgm_src = PROJECT_ROOT / "MoneyPrinterTurbo" / "resource" / "songs" / track_ref
            bgm_lead = float(meta.get("leadSilenceSec", 0.0))
            target_lufs = float(bgm_cfg.get("targetBgmLufsBeforeDuck", -28.0))
            measured_rms = float(meta.get("rmsDb", -27.0))
            bgm_gain_db = (target_lufs - measured_rms) + float(ep["bgmSpec"].get("gainDb", 0.0))

        # Mix VO + sidechain-ducked BGM + beat SFX -> -14 LUFS 48kHz stereo WAV
        filter_parts = [
            f"[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo_main][vo_sc]",
            f"[1:a]atrim=start={bgm_lead}:duration={total_sec + 1.0},asetpts=PTS-STARTPTS,"
            f"aresample=48000,aformat=channel_layouts=stereo,volume={bgm_gain_db:+.2f}dB,"
            f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_s:.2f}:d=2.0[bgm_pre]",
            f"[bgm_pre][vo_sc]sidechaincompress=threshold=0.018:ratio=3.5:attack=15:release=260[bgm_duck]",
        ]
        inputs = ["-i", str(vo_wav), "-i", str(bgm_src)]
        mix_labels = ["[vo_main]", "[bgm_duck]"]

        for s_idx, ev in enumerate(sfx_events):
            inp_idx = s_idx + 2
            inputs.extend(["-i", ev["file"]])
            delay_ms = max(0, int(round(ev["timeSec"] * 1000)))
            vol = ev["volume"]
            lbl = f"[s{s_idx}]"
            filter_parts.append(
                f"[{inp_idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={delay_ms}|{delay_ms}{lbl}"
            )
            mix_labels.append(lbl)

        filter_parts.append(
            "".join(mix_labels)
            + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            + "loudnorm=I=-14:TP=-1.5:LRA=9[outa]"
        )

        master_wav = out_dir / "master_mix.wav"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                *inputs,
                "-filter_complex",
                ";".join(filter_parts),
                "-map",
                "[outa]",
                "-t",
                f"{total_sec:.3f}",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                str(master_wav),
            ],
            check=True,
        )

    timeline_out = out_dir / "audio_timeline.json"
    timeline_data = {
        "episodeId": ep["episodeId"],
        "channelId": ep["channelId"],
        "language": lang,
        "voiceUsed": strip_voice_gender_suffix(voice),
        "bgmTrack": ep["bgmSpec"]["track"],
        "durationSec": round(total_sec, 4),
        "totalFrames": int(round(total_sec * fps)),
        "fps": fps,
        "masterAudioWav": str(master_wav),
        "alignmentModes": align_modes,
        "beats": timeline_beats,
        "words": all_words,
        "sfxCues": sfx_events,
    }
    timeline_out.write_text(json.dumps(timeline_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return timeline_out


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize and master audio timeline for an MPT episode")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out_p = asyncio.run(build_episode_audio_async(pathlib.Path(args.episode), pathlib.Path(args.out_dir)))
    print(f"AUDIO_TIMELINE={out_p}")


if __name__ == "__main__":
    main()
