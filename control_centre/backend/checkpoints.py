#!/usr/bin/env python3
"""Artifact integrity verification for checkpointed Resume and publishing idempotency."""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
from typing import Any


def file_sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_json_artifact(path: pathlib.Path, expected_sha256: str | None = None) -> tuple[bool, str]:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return False, f"Missing or empty JSON: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return False, f"Corrupt JSON {path.name}: {exc}"
    if not isinstance(data, dict) or not data:
        return False, f"Invalid JSON structure in {path.name}"
    if expected_sha256 and file_sha256(path) != expected_sha256:
        return False, f"SHA-256 mismatch on {path.name}"
    return True, "ok"


def verify_media_artifact(path: pathlib.Path, min_sec: float = 1.0, expected_sha256: str | None = None) -> tuple[bool, str]:
    if not path.exists() or not path.is_file() or path.stat().st_size < 1024:
        return False, f"Missing or too small media file: {path}"
    if expected_sha256 and file_sha256(path) != expected_sha256:
        return False, f"SHA-256 mismatch on {path.name}"
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            text=True,
            timeout=10,
        ).strip()
        dur = float(out)
        if dur < min_sec:
            return False, f"Media duration {dur:.2f}s < {min_sec}s in {path.name}"
    except Exception as exc:
        return False, f"ffprobe failed on {path.name}: {exc}"
    return True, "ok"


def verify_scenes_dir(scenes_dir: pathlib.Path, min_count: int = 1) -> tuple[bool, str]:
    if not scenes_dir.exists() or not scenes_dir.is_dir():
        return False, f"Missing scenes dir: {scenes_dir}"
    imgs = sorted([p for p in scenes_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
    if len(imgs) < min_count:
        return False, f"Found {len(imgs)} scene images (< {min_count})"
    for img in imgs:
        if img.stat().st_size < 5000:
            return False, f"Corrupt/tiny scene image {img.name} ({img.stat().st_size} bytes)"
        head = img.read_bytes()[:8]
        is_jpg = head[:3] == b"\xff\xd8\xff"
        is_png = head[:8] == b"\x89PNG\r\n\x1a\n"
        if not (is_jpg or is_png):
            return False, f"Invalid image header in {img.name}"
    return True, "ok"


def get_confirmed_published_platforms(
    channel_id: str,
    episode_id: str,
    report_path: pathlib.Path | None,
    history_paths: list[pathlib.Path],
) -> dict[str, str]:
    """Return {platform: remote_id} already confirmed published to guarantee publish idempotency."""
    confirmed: dict[str, str] = {}
    if report_path and report_path.exists():
        try:
            rep = json.loads(report_path.read_text(encoding="utf-8-sig"))
            for item in rep.get("results", []):
                if item.get("status") == "published":
                    rid = str(item.get("videoId") or item.get("mediaId") or item.get("remoteId") or "")
                    if rid:
                        confirmed[str(item["platform"])] = rid
        except Exception:
            pass

    for hp in history_paths:
        if not hp.exists():
            continue
        try:
            rows = json.loads(hp.read_text(encoding="utf-8-sig")).get("uploads", [])
            for row in rows:
                if (
                    row.get("channelId") == channel_id
                    and row.get("episodeId") == episode_id
                    and row.get("remoteId")
                ):
                    confirmed.setdefault(str(row["platform"]), str(row["remoteId"]))
        except Exception:
            continue
    return confirmed
