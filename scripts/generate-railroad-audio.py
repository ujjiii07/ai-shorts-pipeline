#!/usr/bin/env python3
"""Generate warm, smooth frontier railroad BGM and story SFX WAV files."""

from __future__ import annotations

import pathlib
import numpy as np
import soundfile as sf

SR = 44100
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


def save_wav(rel_path: str, samples: np.ndarray, peak: float = 0.72) -> None:
    out = PROJECT_ROOT / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    mx = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if mx > 1e-5:
        samples = samples * (peak / mx)
    sf.write(str(out), np.clip(samples, -1.0, 1.0).astype(np.float32), SR, subtype="PCM_16")
    print(f"Wrote {rel_path} ({len(samples)/SR:.2f}s)")


def filter_warm(
    samples: np.ndarray,
    lowpass_hz: float,
    highpass_hz: float = 35.0,
    order: float = 1.8,
) -> np.ndarray:
    n = len(samples)
    if n < 32:
        return samples
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(samples)
    hp = (freqs ** 2) / (freqs ** 2 + highpass_hz ** 2 + 1e-9)
    lp = 1.0 / (1.0 + (freqs / lowpass_hz) ** (2.0 * order))
    return np.fft.irfft(spec * hp * lp, n=n).astype(np.float32)


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def add_felt_note(
    buf: np.ndarray,
    start_s: float,
    freq: float,
    dur_s: float,
    amp: float,
    overtone: float = 0.14,
) -> None:
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 >= len(buf) or n <= 0:
        return
    n = min(n, len(buf) - i0)
    t = np.arange(n, dtype=np.float32) / SR
    # Soft felt attack (no clicky transient) and smooth warm tail
    attack = 1.0 - np.exp(-t * 55.0)
    decay = np.exp(-t * 7.8)
    fade_tail = np.minimum(1.0, (dur_s - t) * 18.0)
    env = attack * decay * np.maximum(0.0, fade_tail)
    tone = (
        np.sin(2 * np.pi * freq * t)
        + overtone * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 14.0)
    )
    buf[i0 : i0 + n] += tone * env * amp


def add_warm_pad(
    buf: np.ndarray,
    start_s: float,
    dur_s: float,
    freqs: list[float],
    amp: float,
) -> None:
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 >= len(buf) or n <= 16:
        return
    n = min(n, len(buf) - i0)
    t = np.arange(n, dtype=np.float32) / SR
    # Smooth half-sine breath envelope per bar
    env = np.sin(np.pi * np.clip(t / (n / SR), 0.0, 1.0)) ** 0.85
    chord_wave = np.zeros(n, dtype=np.float32)
    for f in freqs:
        chord_wave += np.sin(2 * np.pi * f * t)
    chord_wave /= max(1, len(freqs))
    buf[i0 : i0 + n] += chord_wave * env * amp


def add_soft_brush(
    buf: np.ndarray,
    start_s: float,
    amp: float,
    rng: np.random.Generator,
    accent: bool = False,
) -> None:
    i0 = int(start_s * SR)
    dur = 0.065 if accent else 0.042
    n = min(int(dur * SR), len(buf) - i0)
    if i0 >= len(buf) or n <= 16:
        return
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    # Softly smoothed midrange brush without sharp high-pass clicks
    smooth_noise = filter_warm(noise, lowpass_hz=1750.0, highpass_hz=420.0, order=1.5)
    env = (1.0 - np.exp(-t * 90.0)) * np.exp(-t * (38.0 if accent else 58.0))
    buf[i0 : i0 + n] += smooth_noise * env * amp


def generate_bgm(
    dur_s: float = 70.0,
    tense_start_s: float = 50.5,
    rel_path: str = "public/audio/railroad-bgm.wav",
) -> None:
    buf = np.zeros(int(dur_s * SR), dtype=np.float32)
    rng = np.random.default_rng(1880)

    bpm = 114.0
    beat_s = 60.0 / bpm
    eighth_s = beat_s * 0.5
    bar_s = 4 * beat_s

    # Warm acoustic storytelling chords in mellow mid-low registers (no shrill top register)
    prog_story = [
        (43, [55, 59, 62, 67]),  # G
        (40, [52, 55, 59, 64]),  # Em
        (48, [55, 60, 64, 67]),  # C
        (50, [54, 57, 62, 66]),  # D
    ]
    prog_tense = [
        (40, [52, 55, 58, 62]),  # Em7b5 / suspense
        (42, [54, 57, 60, 63]),  # F#dim7 tension
    ]

    total_bars = int(dur_s / bar_s) + 1
    for bar in range(total_bars):
        bar_t = bar * bar_s
        is_tense = bar_t >= tense_start_s
        prog = prog_tense if is_tense else prog_story
        bass_midi, chord = prog[bar % len(prog)]

        # Warm upright pizzicato bass (Root on 1, Fifth on 3)
        add_felt_note(buf, bar_t + 0 * beat_s, midi_to_hz(bass_midi), 0.52, 0.34, overtone=0.08)
        add_felt_note(buf, bar_t + 2 * beat_s, midi_to_hz(bass_midi + 7), 0.45, 0.27, overtone=0.08)

        # Gentle pad cushion across the bar
        add_warm_pad(
            buf,
            bar_t,
            bar_s,
            [midi_to_hz(chord[0]), midi_to_hz(chord[2])],
            amp=0.055 if is_tense else 0.042,
        )

        # Smooth felt marimba / acoustic pluck pattern
        pattern = [0, 2, 1, 2, 3, 2, 1, 2]
        for step, c_idx in enumerate(pattern):
            t_step = bar_t + step * eighth_s
            if t_step >= dur_s:
                break
            vel = 0.14 if step % 2 == 0 else 0.095
            if is_tense:
                vel *= 0.85 if step % 2 == 0 else 0.55
            add_felt_note(buf, t_step, midi_to_hz(chord[c_idx]), 0.28, vel, overtone=0.11)
            if step % 2 == 1:
                add_soft_brush(buf, t_step, 0.05 if step in (3, 7) else 0.032, rng, accent=step == 7)

    # Final silky velvet low-pass rolloff so BGM sits comfortably beneath voice
    buf = filter_warm(buf, lowpass_hz=2800.0, highpass_hz=45.0, order=1.5)
    fade_in = int(0.45 * SR)
    fade_out = int(1.2 * SR)
    buf[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    buf[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    save_wav(rel_path, buf, peak=0.58)


def generate_sfx() -> None:
    rng = np.random.default_rng(1881)

    # 1. Warm muted handsaw rasp on steel (1.2s, no shrill 3.9kHz whistle)
    t = np.arange(int(1.2 * SR), dtype=np.float32) / SR
    strokes = np.maximum(0.0, np.abs(np.sin(2 * np.pi * 2.6 * t))) ** 1.5
    grit = filter_warm(rng.normal(0.0, 1.0, len(t)).astype(np.float32), lowpass_hz=1850.0, highpass_hz=320.0)
    metallic = 0.18 * np.sin(2 * np.pi * 640 * t) + 0.10 * np.sin(2 * np.pi * 960 * t)
    env = np.sin(np.pi * np.clip(t / 1.2, 0, 1)) ** 0.65
    saw = filter_warm((grit * 0.72 + metallic * 0.28) * strokes * env, lowpass_hz=2000.0)
    save_wav("public/sfx/rail-saw.wav", saw, peak=0.48)

    # 2. Warm 1880s wooden locomotive chord whistle + soft breath (1.5s)
    t = np.arange(int(1.5 * SR), dtype=np.float32) / SR
    doppler = np.where(t < 0.8, 1.0 + 0.025 * (t / 0.8), 1.025 - 0.12 * ((t - 0.8) / 0.7))
    freqs = [392.00, 493.88, 587.33, 659.25]
    whistle = np.zeros_like(t)
    for idx, f in enumerate(freqs):
        phase = 2 * np.pi * np.cumsum(f * doppler) / SR
        whistle += np.sin(phase) * (0.28 if idx < 2 else 0.16)
    breath = filter_warm(rng.normal(0.0, 1.0, len(t)).astype(np.float32), lowpass_hz=1500.0, highpass_hz=260.0)
    w_env = (np.sin(np.pi * np.clip(t / 1.5, 0, 1)) ** 0.75) * (1.0 - np.exp(-t * 18.0))
    save_wav("public/sfx/rail-whistle.wav", (whistle + breath * 0.18) * w_env, peak=0.58)

    # 3. Cartoon Boss purple steam puff (1.0s, warm pressure hiss instead of shrill siren)
    t = np.arange(int(1.0 * SR), dtype=np.float32) / SR
    kettle_f = 520.0 + 290.0 * (t ** 0.75)
    kettle = 0.65 * np.sin(2 * np.pi * np.cumsum(kettle_f) / SR) + 0.15 * np.sin(2 * np.pi * np.cumsum(kettle_f * 1.5) / SR)
    steam = filter_warm(rng.normal(0.0, 1.0, len(t)).astype(np.float32), lowpass_hz=2100.0, highpass_hz=450.0)
    s_env = np.exp(-np.maximum(0.0, t - 0.08) * 2.8) * (1.0 - np.exp(-t * 22.0))
    save_wav("public/sfx/rail-steam-angry.wav", (kettle * 0.35 + steam * 0.65) * s_env, peak=0.52)

    # 4. Warm wooden/iron clickety-clack joint thuds (2.4s)
    buf = np.zeros(int(2.4 * SR), dtype=np.float32)
    for k in range(5):
        for sub, pitch in [(0.0, 142.0), (0.11, 118.0)]:
            t0 = k * 0.45 + sub + 0.05
            i0 = int(t0 * SR)
            n = min(int(0.11 * SR), len(buf) - i0)
            if n > 0:
                tt = np.arange(n, dtype=np.float32) / SR
                atk = 1.0 - np.exp(-tt * 220.0)
                thump = np.sin(2 * np.pi * (pitch + 55 * np.exp(-tt * 55)) * tt) * np.exp(-tt * 38)
                clank = np.sin(2 * np.pi * 680 * tt) * np.exp(-tt * 75) * 0.18
                buf[i0 : i0 + n] += (thump + clank) * atk
    save_wav("public/sfx/rail-clack.wav", filter_warm(buf, lowpass_hz=2200.0), peak=0.68)

    # 5. Deep warm metal groaning in the sun (1.8s)
    t = np.arange(int(1.8 * SR), dtype=np.float32) / SR
    groan_f = 86.0 + 14.0 * np.sin(2 * np.pi * 2.2 * t) + 18.0 * (t / 1.8)
    groan = (
        0.65 * np.sin(2 * np.pi * np.cumsum(groan_f) / SR)
        + 0.30 * np.sin(2 * np.pi * np.cumsum(groan_f * 2.0) / SR)
        + 0.14 * np.sin(2 * np.pi * np.cumsum(280.0 + 22.0 * np.sin(2 * np.pi * 4.2 * t)) / SR)
    )
    g_env = np.sin(np.pi * np.clip(t / 1.8, 0, 1)) ** 0.85
    save_wav("public/sfx/rail-creak.wav", filter_warm(groan * g_env, lowpass_hz=1200.0), peak=0.60)

    # 6. Warm deep canyon boom + rounded rubble roar (2.2s)
    t = np.arange(int(2.2 * SR), dtype=np.float32) / SR
    snap = np.sin(2 * np.pi * 380 * t) * np.exp(-t * 16.0) * (1.0 - np.exp(-t * 120.0)) * 0.28
    te = np.maximum(0.0, t - 0.36)
    mask = (t >= 0.36).astype(np.float32)
    sub_boom = np.sin(2 * np.pi * (78.0 * np.exp(-te * 4.0) + 32.0) * te) * np.exp(-te * 2.7)
    rumble_raw = filter_warm(rng.normal(0.0, 1.0, len(t)).astype(np.float32), lowpass_hz=680.0, highpass_hz=30.0)
    roar = rumble_raw * np.exp(-te * 2.4) * (1.0 - np.exp(-te * 35.0))
    save_wav("public/sfx/rail-explode.wav", snap + (sub_boom * 0.9 + roar * 1.1) * mask, peak=0.78)


if __name__ == "__main__":
    generate_bgm()
    generate_bgm(dur_s=92.0, tense_start_s=66.5, rel_path="public/audio/railroad-bgm-hinglish.wav")
    generate_sfx()
