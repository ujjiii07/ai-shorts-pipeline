#!/usr/bin/env python3
"""Generate whimsical historical BGM and story SFX WAV files for BroughtonBridgeStory."""

from __future__ import annotations

import pathlib
import numpy as np
import soundfile as sf

SR = 44100
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


def save_wav(rel_path: str, samples: np.ndarray, peak: float = 0.85) -> None:
    out = PROJECT_ROOT / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    mx = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if mx > 1e-5:
        samples = samples * (peak / mx)
    sf.write(str(out), np.clip(samples, -1.0, 1.0).astype(np.float32), SR, subtype="PCM_16")
    print(f"Wrote {rel_path} ({len(samples)/SR:.2f}s)")


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def add_pluck(buf: np.ndarray, start_s: float, freq: float, dur_s: float, amp: float, harmonic: float = 0.25) -> None:
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 >= len(buf) or n <= 0:
        return
    n = min(n, len(buf) - i0)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t * 9.5) * (1.0 - np.exp(-t * 220.0))
    tone = np.sin(2 * np.pi * freq * t) + harmonic * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 18.0)
    buf[i0 : i0 + n] += tone * env * amp


def add_shaker(buf: np.ndarray, start_s: float, amp: float, rng: np.random.Generator) -> None:
    i0 = int(start_s * SR)
    n = min(int(0.055 * SR), len(buf) - i0)
    if i0 >= len(buf) or n <= 8:
        return
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    # High-pass feel via difference
    hp = np.diff(noise, prepend=noise[0])
    env = np.exp(-t * 65.0)
    buf[i0 : i0 + n] += hp * env * amp


def generate_bgm() -> None:
    dur_s = 50.8
    buf = np.zeros(int(dur_s * SR), dtype=np.float32)
    rng = np.random.default_rng(42)

    bpm = 114.0
    beat_s = 60.0 / bpm  # ~0.5263s
    eighth_s = beat_s * 0.5

    # Quirky storytelling chord progression (F major / D minor / Bb major / C7 -> minor tension during 24.5s..32.8s Beat 4)
    prog_major = [
        (53, [65, 69, 72, 77]),  # F
        (50, [62, 65, 69, 74]),  # Dm
        (46, [58, 62, 65, 70]),  # Bb
        (48, [60, 64, 67, 72]),  # C
    ]
    prog_tension = [
        (50, [62, 65, 69, 72]),  # Dm
        (49, [61, 64, 68, 73]),  # C#dim feel
    ]

    bar_s = 4 * beat_s
    total_bars = int(dur_s / bar_s) + 1

    for bar in range(total_bars):
        bar_t = bar * bar_s
        is_tension = 24.5 <= bar_t < 32.8
        prog = prog_tension if is_tension else prog_major
        bass_midi, chord = prog[bar % len(prog)]

        # Pizzicato bass on beats 1 and 3
        add_pluck(buf, bar_t + 0 * beat_s, midi_to_hz(bass_midi - 12), 0.45, 0.36, harmonic=0.18)
        add_pluck(buf, bar_t + 2 * beat_s, midi_to_hz(bass_midi - 5), 0.38, 0.28, harmonic=0.18)

        # Playful marimba/pizzicato pattern on eighths
        pattern = [0, 1, 2, 1, 3, 2, 1, 2]
        for step, chord_idx in enumerate(pattern):
            t_step = bar_t + step * eighth_s
            if t_step >= dur_s:
                break
            vel = 0.20 if step % 2 == 0 else 0.13
            if is_tension and step % 2 == 1:
                vel *= 0.65
            add_pluck(buf, t_step, midi_to_hz(chord[chord_idx]), 0.24, vel, harmonic=0.12)
            if step in (2, 6):
                add_shaker(buf, t_step, 0.065, rng)

    # Gentle warm fade-in and fade-out
    fade_in = int(0.35 * SR)
    fade_out = int(0.8 * SR)
    buf[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    buf[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)

    save_wav("public/audio/story-bridge-bgm.wav", buf, peak=0.72)


def generate_sfx() -> None:
    rng = np.random.default_rng(1337)

    # 1. Playful cheerful soldier whistle tune (0.75s)
    t = np.arange(int(0.75 * SR), dtype=np.float32) / SR
    freq = np.where(t < 0.22, 1680 + 180 * np.sin(2 * np.pi * 12 * t),
           np.where(t < 0.46, 1960 + 220 * np.sin(2 * np.pi * 14 * t),
                    2240 - 240 * (t - 0.46)))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.sin(np.pi * np.clip(t / 0.75, 0, 1)) ** 0.55
    whistle = (np.sin(phase) + 0.18 * np.sin(2 * phase)) * env
    save_wav("public/sfx/story-whistle.wav", whistle, peak=0.68)

    # 2. Iron bolt metallic fracture snap + cable twang (0.85s)
    t = np.arange(int(0.85 * SR), dtype=np.float32) / SR
    burst = rng.normal(0.0, 1.0, len(t)).astype(np.float32) * np.exp(-t * 48.0)
    ping = (
        0.55 * np.sin(2 * np.pi * 1120 * t) * np.exp(-t * 14.0)
        + 0.42 * np.sin(2 * np.pi * 410 * t) * np.exp(-t * 8.5)
        + 0.65 * np.sin(2 * np.pi * 135 * np.exp(-t * 3.0) * t) * np.exp(-t * 10.0)
    )
    save_wav("public/sfx/story-snap.wav", burst * 0.75 + ping, peak=0.92)

    # 3. Cartoon river water splash (1.1s)
    t = np.arange(int(1.1 * SR), dtype=np.float32) / SR
    n_noise = rng.normal(0.0, 1.0, len(t)).astype(np.float32)
    # Smooth noise for watery low-mid splash body
    kernel = np.ones(14, dtype=np.float32) / 14.0
    water = np.convolve(n_noise, kernel, mode="same") * np.exp(-t * 4.5) * (1.0 - np.exp(-t * 80.0))
    # Subtle plop transient
    plop_f = 220 + 620 * np.clip(t / 0.14, 0, 1)
    plop = np.sin(2 * np.pi * np.cumsum(plop_f) / SR) * np.exp(-t * 24.0)
    save_wav("public/sfx/story-splash.wav", water * 1.4 + plop * 0.45, peak=0.84)

    # 4. Crisp resonance insight ding + chalk tap (0.45s)
    t = np.arange(int(0.45 * SR), dtype=np.float32) / SR
    tap = rng.normal(0.0, 1.0, len(t)).astype(np.float32) * np.exp(-t * 160.0) * 0.4
    ding = (np.sin(2 * np.pi * 1046.5 * t) + 0.35 * np.sin(2 * np.pi * 1568 * t)) * np.exp(-t * 8.5)
    save_wav("public/sfx/story-chalk.wav", tap + ding, peak=0.72)


if __name__ == "__main__":
    generate_bgm()
    generate_sfx()
