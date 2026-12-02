#!/usr/bin/env python3
"""System & GPU resource telemetry (psutil CPU/RAM + nvidia-smi GPU/VRAM + Ollama active models)."""

from __future__ import annotations

import os
import subprocess
from typing import Any

import psutil
import requests


def get_gpu_metrics() -> dict[str, Any]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total,memory.free,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=3,
        ).strip()
        if not out:
            return {"available": False}
        parts = [p.strip() for p in out.splitlines()[0].split(",")]
        return {
            "available": True,
            "name": parts[0],
            "gpu_util_pct": float(parts[1]),
            "vram_used_mb": float(parts[2]),
            "vram_total_mb": float(parts[3]),
            "vram_free_mb": float(parts[4]),
            "gpu_temp_c": float(parts[5]),
        }
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def get_ollama_ps(ollama_url: str = "http://127.0.0.1:11434") -> dict[str, Any]:
    base = os.environ.get("OLLAMA_URL", ollama_url).rstrip("/")
    try:
        r = requests.get(f"{base}/api/ps", timeout=2)
        r.raise_for_status()
        models = r.json().get("models", [])
        return {
            "reachable": True,
            "loaded_models": [
                {
                    "name": m.get("name"),
                    "size_vram_mb": round(float(m.get("size_vram", 0)) / (1024 * 1024), 1),
                    "expires_at": m.get("expires_at"),
                }
                for m in models
            ],
        }
    except Exception:
        return {"reachable": False, "loaded_models": []}


def collect_system_metrics(active_chat_streams: int = 0) -> dict[str, Any]:
    vm = psutil.virtual_memory()
    return {
        "cpu_pct": psutil.cpu_percent(interval=None),
        "ram_used_gb": round(vm.used / (1024 ** 3), 2),
        "ram_total_gb": round(vm.total / (1024 ** 3), 2),
        "ram_pct": vm.percent,
        "gpu": get_gpu_metrics(),
        "ollama": get_ollama_ps(),
        "active_interactive_chat_streams": active_chat_streams,
    }
