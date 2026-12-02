#!/usr/bin/env python3
"""Synthesize fresh voiceover (voice.wav) and exact beat timing windows for a Draw The Concept whiteboard episode."""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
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


def _probe_duration_ms(audio_path: pathlib.Path) -> int:
    ffmpeg = find_ffmpeg()
    ffprobe = str(pathlib.Path(ffmpeg).with_name("ffprobe.exe" if sys.platform == "win32" else "ffprobe"))
    if not pathlib.Path(ffprobe).exists():
        ffprobe = "ffprobe"
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        text=True,
    ).strip()
    return int(round(float(out) * 1000))


async def _synth_wav(text: str, voice: str, rate: str, out_wav: pathlib.Path) -> tuple[int, list[dict[str, Any]]]:
    from kokoro_tts import is_kokoro_voice, synthesize_kokoro_to_wav

    if is_kokoro_voice(voice):
        return await asyncio.to_thread(
            synthesize_kokoro_to_wav, text, voice, rate, out_wav, find_ffmpeg()
        )

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp3 = out_wav.with_suffix(".tmp.mp3")
    words: list[dict[str, Any]] = []

    last_err: Exception | None = None
    voice_candidates = [voice]
    if voice != "en-US-GuyNeural":
        voice_candidates.append("en-US-GuyNeural")
    if "en-US-BrianNeural" not in voice_candidates:
        voice_candidates.append("en-US-BrianNeural")

    for cand_voice in voice_candidates:
        for attempt in range(1, 4):
            try:
                words.clear()
                comm = edge_tts.Communicate(text, voice=cand_voice, rate=rate, boundary="WordBoundary")
                with tmp_mp3.open("wb") as fh:
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            fh.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            s_ms = int(round(chunk["offset"] / 10_000))
                            d_ms = int(round(chunk["duration"] / 10_000))
                            words.append({"w": chunk["text"], "sMs": s_ms, "eMs": s_ms + d_ms})
                if tmp_mp3.exists() and tmp_mp3.stat().st_size > 1000:
                    last_err = None
                    break
            except Exception as e:
                last_err = e
                await asyncio.sleep(1.5 * attempt)
        if last_err is None:
            break

    if last_err is not None:
        raise last_err

    ffmpeg = find_ffmpeg()
    subprocess.run(
        [ffmpeg, "-y", "-i", str(tmp_mp3), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        capture_output=True,
        check=True,
    )
    tmp_mp3.unlink(missing_ok=True)
    total_ms = _probe_duration_ms(out_wav)
    return total_ms, words


async def prep_whiteboard_audio(manifest_path: pathlib.Path, skip_review: bool = False) -> dict[str, Any]:
    if not skip_review:
        ok, msg, _ = verify_whatif_concept_script_review(manifest_path)
        if not ok:
            raise RuntimeError(f"Script Critic gate blocked whiteboard audio prep: {msg}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    slug = str(manifest["slug"]).strip()
    voice = str(manifest.get("voice") or "en-US-AndrewNeural").strip()
    rate = str(manifest.get("rate") or "+4%").strip()
    beats = manifest.get("beats", [])
    full_script = str(manifest.get("fullScript") or "").strip()
    if not full_script:
        full_script = " ".join(str(b.get("spoken", "")).strip() for b in beats).strip()

    proj_dir = PROJECT_ROOT / "whiteboard-projects" / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    out_wav = proj_dir / "voice.wav"

    total_ms, words = await _synth_wav(full_script, voice, rate, out_wav)

    # Calculate non-overlapping sequential draw windows per beat
    beat_windows: list[dict[str, Any]] = []
    n_beats = max(1, len(beats))
    word_cursor = 0
    usable_end_ms = max(2000, total_ms - 500)  # Leave 500ms final hold

    for i, b in enumerate(beats):
        b_words = [w for w in str(b.get("spoken", "")).split() if w.strip()]
        if words and word_cursor < len(words):
            start_ms = 200 if i == 0 else int(words[word_cursor]["sMs"])
        else:
            start_ms = 200 + int((i / n_beats) * (usable_end_ms - 200))
        next_cursor = word_cursor + len(b_words)
        if i == n_beats - 1:
            end_ms = usable_end_ms
        elif words and next_cursor < len(words):
            end_ms = max(start_ms + 1200, int(words[next_cursor]["sMs"]) - 150)
        else:
            end_ms = 200 + int(((i + 1) / n_beats) * (usable_end_ms - 200)) - 150

        dur_ms = max(1200, end_ms - start_ms)
        beat_windows.append(
            {
                "id": str(b.get("id") or f"step_{i+1}"),
                "sequence": i + 1,
                "startMs": start_ms,
                "durationMs": dur_ms,
                "spoken": str(b.get("spoken", "")).strip(),
            }
        )
        word_cursor = next_cursor

    return {
        "slug": slug,
        "projectDir": str(proj_dir),
        "voicePath": str(out_wav),
        "sceneDurationMs": total_ms,
        "beatWindows": beat_windows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare fresh voiceover and timing windows for Draw The Concept")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--skip-review", action="store_true")
    args = parser.parse_args()
    res = asyncio.run(prep_whiteboard_audio(pathlib.Path(args.manifest), skip_review=args.skip_review))
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
