#!/usr/bin/env python3
"""Local Ollama (qwen3.5:9b) JSON & Vision client for script writing, script critic, and visual critic."""

from __future__ import annotations

import base64
import json
import os
import pathlib
from typing import Any

import requests

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_OLLAMA_MODEL = "qwen3.5:9b"


def call_ollama_json(
    prompt: str,
    image_paths: list[pathlib.Path] | None = None,
    model: str | None = None,
    num_ctx: int = 6144,
    temperature: float = 0.3,
    timeout: int = 300,
) -> dict[str, Any] | None:
    """Call local Ollama with JSON output (and optional PNG images for visual review).

    Returns parsed JSON dict, or None if Ollama is unreachable.
    """
    url = os.environ.get("OLLAMA_CHAT_URL", DEFAULT_OLLAMA_URL).strip() or DEFAULT_OLLAMA_URL
    mdl = (model or os.environ.get("OLLAMA_REVIEW_MODEL", DEFAULT_OLLAMA_MODEL)).strip() or DEFAULT_OLLAMA_MODEL

    msg: dict[str, Any] = {"role": "user", "content": prompt}
    encoded_imgs: list[str] = []
    for img_p in image_paths or []:
        if img_p.exists() and img_p.is_file():
            encoded_imgs.append(base64.b64encode(img_p.read_bytes()).decode("ascii"))
    if encoded_imgs:
        msg["images"] = encoded_imgs

    payload: dict[str, Any] = {
        "model": mdl,
        "messages": [msg],
        "format": "json",
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": num_ctx,
            "num_predict": 4096,
            "temperature": temperature,
        },
    }

    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        resp.raise_for_status()
        raw = (resp.json().get("message", {}).get("content") or "").strip()
        if not raw:
            return None
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            if raw.endswith("```"):
                raw = raw.rsplit("```", 1)[0]
            raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end > start:
                snippet = raw[start : end + 1]
                try:
                    return json.loads(snippet)
                except json.JSONDecodeError:
                    from json_repair import repair_json
                    repaired = repair_json(snippet, return_objects=True)
                    return repaired if isinstance(repaired, dict) else None
            return None
    except Exception as exc:
        import sys
        print(f"[ollama_llm] call_ollama_json failed: {exc}", file=sys.stderr)
        return None
