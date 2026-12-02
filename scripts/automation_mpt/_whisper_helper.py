#!/usr/bin/env python3
"""Internal helper to run faster_whisper within the MoneyPrinterTurbo virtualenv."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from faster_whisper import WhisperModel


def transcribe_wav(
    audio_path: str | pathlib.Path,
    model_size: str = "base",
    language: str = "en",
    device: str = "cpu",
    compute_type: str = "int8",
) -> list[dict]:
    path = pathlib.Path(audio_path)
    if not path.exists():
        return []

    try:
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        segments_gen, info = model.transcribe(
            str(path),
            language=language,
            word_timestamps=True,
            beam_size=5,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )
        segments_list = list(segments_gen)
    except Exception as ie:
        if device != "cpu":
            print(f"Device {device} failed ({ie}), falling back to CPU int8...", file=sys.stderr)
            model = WhisperModel(model_size, device="cpu", compute_type="int8")
            segments_gen, info = model.transcribe(
                str(path),
                language=language,
                word_timestamps=True,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
            )
            segments_list = list(segments_gen)
        else:
            raise

    results = []
    for s in segments_list:
        words_data = []
        if s.words:
            for w in s.words:
                words_data.append({
                    "word": w.word.strip(),
                    "start": round(w.start, 2),
                    "end": round(w.end, 2),
                    "probability": round(w.probability, 2),
                })
        results.append({
            "start": round(s.start, 2),
            "end": round(s.end, 2),
            "text": s.text.strip(),
            "words": words_data,
        })
    return results


def main():
    parser = argparse.ArgumentParser(description="faster_whisper helper")
    parser.add_argument("audio_path", help="Path to 16kHz WAV file")
    parser.add_argument("--model", default="base", help="Whisper model size")
    parser.add_argument("--language", default="en", help="Language code")
    parser.add_argument("--device", default="cpu", help="Compute device (cpu/cuda)")
    parser.add_argument("--compute-type", default="int8", help="Compute type (int8/float16/default)")
    args = parser.parse_args()

    try:
        segments = transcribe_wav(
            args.audio_path,
            model_size=args.model,
            language=args.language,
            device=args.device,
            compute_type=args.compute_type,
        )
        print("__WHISPER_JSON_START__")
        print(json.dumps(segments))
        print("__WHISPER_JSON_END__")
    except Exception as e:
        print(f"Error during transcription: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
