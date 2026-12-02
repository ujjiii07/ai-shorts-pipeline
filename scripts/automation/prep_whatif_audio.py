#!/usr/bin/env python3
"""Synthesize fresh voiceover, exact word timestamps (words.json), and clean meow-free SFX for a WhatIf episode."""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
import shutil
import subprocess
import sys
from typing import Any

import edge_tts

_AUTOMATION_DIR = pathlib.Path(__file__).resolve().parent
if str(_AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(_AUTOMATION_DIR))

from audio_gen import find_ffmpeg
from whatif_concept_review import verify_whatif_concept_script_review

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
STUDIO_DIR = PROJECT_ROOT / "what-if-animation" / "studio"
SFX_LIB_DIR = STUDIO_DIR / "library" / "sfx"

# Strictly allowlisted atmospheric/cinematic SFX clips (ZERO cat meows, yowls, buzzers, or laughs!)
CLEAN_SFX_MAP = {
    "roof_wind": "roof_wind-cedc7edc.mp3",
    "room_tone": "room_tone-e711a45f.mp3",
    "glitch": "glitch-4bc7163d.mp3",
    "title_boom": "title_boom-91f4f23e.mp3",
    "drone_hit": "drone_hit-75f05067.mp3",
    "power_down": "power_down-46ef6bed.mp3",
    "power_hum": "power_hum-ae629acb.mp3",
    "crack": "crack-3cbd3c57.mp3",
    "sparkle": "sparkle-595dbfb7.mp3",
    "whoosh": "fall_whoosh-07978690.mp3",
    "pop": "pop-99ba70e6.mp3",
}


def _probe_duration(audio_path: pathlib.Path) -> float:
    ffmpeg = find_ffmpeg()
    ffprobe = str(pathlib.Path(ffmpeg).with_name("ffprobe.exe" if sys.platform == "win32" else "ffprobe"))
    if not pathlib.Path(ffprobe).exists():
        ffprobe = "ffprobe"
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        text=True,
    ).strip()
    return float(out)


async def _synth_with_words(text: str, voice: str, rate: str, out_mp3: pathlib.Path) -> list[dict[str, Any]]:
    from kokoro_tts import is_kokoro_voice, synthesize_kokoro_to_mp3

    if is_kokoro_voice(voice):
        bounds = await asyncio.to_thread(
            synthesize_kokoro_to_mp3, text, voice, rate, out_mp3, find_ffmpeg()
        )
        return [
            {"w": b["text"], "s": round(b["startMs"] / 1000.0, 3), "e": round(b["endMs"] / 1000.0, 3)}
            for b in bounds
        ]

    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as fh:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = round(chunk["offset"] / 10_000_000, 3)
                d = round(chunk["duration"] / 10_000_000, 3)
                words.append({"w": chunk["text"], "s": s, "e": round(s + d, 3)})
    return words


def _build_clean_sfx(out_sfx: pathlib.Path, duration_sec: float, cue_events: list[tuple[str, float, float]]) -> None:
    ffmpeg = find_ffmpeg()
    inputs: list[str] = []
    filters: list[str] = []
    labels: list[str] = []

    idx = 0
    for sfx_name, start_sec, vol in cue_events:
        fname = CLEAN_SFX_MAP.get(sfx_name.lower().strip())
        if not fname:
            continue
        clip_p = SFX_LIB_DIR / fname
        if not clip_p.exists():
            continue
        ms = max(0, int(round(start_sec * 1000)))
        inputs.extend(["-i", str(clip_p)])
        filters.append(f"[{idx}:a]volume={vol:.2f},adelay={ms}|{ms}[a{idx}]")
        labels.append(f"[a{idx}]")
        idx += 1

    if idx == 0:
        # Clean silent bed if no SFX cues requested
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=stereo",
                "-t",
                f"{duration_sec + 0.3:.2f}",
                "-b:a",
                "192k",
                str(out_sfx),
            ],
            capture_output=True,
            check=True,
        )
        return

    filter_complex = (
        ";".join(filters)
        + f";{''.join(labels)}amix=inputs={idx}:duration=longest:dropout_transition=2,apad=whole_dur={duration_sec + 0.3:.2f}[outa]"
    )
    cmd = [
        ffmpeg,
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[outa]",
        "-t",
        f"{duration_sec + 0.3:.2f}",
        "-b:a",
        "192k",
        str(out_sfx),
    ]
    subprocess.run(cmd, capture_output=True, check=True)


async def prep_audio(manifest_path: pathlib.Path, skip_review: bool = False) -> dict[str, Any]:
    if not skip_review:
        ok, msg, _ = verify_whatif_concept_script_review(manifest_path)
        if not ok:
            raise RuntimeError(f"Script Critic gate blocked audio prep: {msg}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    slug = str(manifest["slug"]).strip()
    voice = str(manifest.get("voice") or "en-US-ChristopherNeural").strip()
    rate = str(manifest.get("rate") or "+6%").strip()
    beats = manifest.get("beats", [])
    full_script = str(manifest.get("fullScript") or "").strip()
    if not full_script:
        full_script = " ".join(str(b.get("spoken", "")).strip() for b in beats).strip()

    pub_dir = STUDIO_DIR / "public" / slug
    ep_dir = STUDIO_DIR / "src" / "episodes" / slug
    pub_dir.mkdir(parents=True, exist_ok=True)
    ep_dir.mkdir(parents=True, exist_ok=True)

    voice_mp3 = pub_dir / "voice.mp3"
    words = await _synth_with_words(full_script, voice, rate, voice_mp3)
    dur_sec = _probe_duration(voice_mp3)

    # Fallback if WordBoundary returned empty
    if not words:
        toks = [w for w in full_script.split() if w.strip()]
        step = dur_sec / max(1, len(toks))
        words = [{"w": w, "s": round(i * step, 3), "e": round((i + 1) * step, 3)} for i, w in enumerate(toks)]

    words_path = ep_dir / "words.json"
    words_path.write_text(json.dumps(words, indent=1, ensure_ascii=False), encoding="utf-8")

    # Compute exact beat start frames by cumulative word count
    fps = 30
    beat_timings: list[dict[str, Any]] = []
    word_cursor = 0
    cue_events: list[tuple[str, float, float]] = [("roof_wind", 0.0, 0.16)]
    for i, b in enumerate(beats):
        b_words = [w for w in str(b.get("spoken", "")).split() if w.strip()]
        start_idx = min(word_cursor, max(0, len(words) - 1))
        start_sec = 0.0 if i == 0 else float(words[start_idx]["s"])
        start_frame = int(round(start_sec * fps))
        beat_id = str(b.get("id") or f"S{i+1}")
        beat_timings.append(
            {
                "id": beat_id,
                "startSec": round(start_sec, 3),
                "startFrame": start_frame,
                "cue": f"f:{start_frame}",
            }
        )
        sfx_name = str(b.get("sfx") or "").strip().lower()
        if sfx_name in CLEAN_SFX_MAP:
            vol = 0.65 if sfx_name in ("title_boom", "drone_hit", "power_down") else 0.35
            cue_events.append((sfx_name, start_sec, vol))
        word_cursor += len(b_words)

    sfx_mp3 = pub_dir / "sfx.mp3"
    _build_clean_sfx(sfx_mp3, dur_sec, cue_events)

    # Copy clean ambient music bed (ducked cleanly)
    music_mp3 = pub_dir / "music.mp3"
    src_music_candidates = [
        STUDIO_DIR / "public" / "earth-rings" / "music.mp3",
        STUDIO_DIR / "library" / "sfx" / "music-4cdabe20.mp3",
    ]
    for cand in src_music_candidates:
        if cand.exists():
            shutil.copy2(cand, music_mp3)
            break

    return {
        "slug": slug,
        "voicePath": str(voice_mp3),
        "sfxPath": str(sfx_mp3),
        "musicPath": str(music_mp3),
        "wordsPath": str(words_path),
        "durationSec": round(dur_sec, 2),
        "totalFrames": int(round(dur_sec * fps)) + 15,
        "wordCount": len(words),
        "beatTimings": beat_timings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare fresh voiceover, words.json, and clean SFX for WhatIf episode")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--skip-review", action="store_true")
    args = parser.parse_args()
    res = asyncio.run(prep_audio(pathlib.Path(args.manifest), skip_review=args.skip_review))
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
