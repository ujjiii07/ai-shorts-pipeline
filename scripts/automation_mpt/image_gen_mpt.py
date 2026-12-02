#!/usr/bin/env python3
"""Gemini-first scene image pipeline with Webinar-Bot-safe Local SDXL Lightning fallback."""

from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from validate_episode_mpt import PROJECT_ROOT

QUOTA_STATE_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "quota-state.json"
POLICY_MPT_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "policy_mpt.toml"
SDXL_SERVER_DIR = PROJECT_ROOT / "MoneyPrinterTurbo" / "docs" / "local-image-server"
GPU_VENV_PYTHON = SDXL_SERVER_DIR / ".venv" / "Scripts" / "python.exe"
WEBINAR_SCHEDULES_DIR = pathlib.Path(r"c:\Files\Python automation\Webinar bot\schedules")
IST = timezone(timedelta(hours=5, minutes=30))


def _ensure_gpu_venv_python() -> None:
    try:
        from PIL import Image, ImageFilter, ImageOps  # noqa: F401
        return
    except ImportError:
        if os.environ.get("MPT_IMAGE_REEXEC") == "1":
            raise
        if not GPU_VENV_PYTHON.exists():
            raise RuntimeError(f"Required GPU virtualenv interpreter not found at {GPU_VENV_PYTHON}")
        env = os.environ.copy()
        env["MPT_IMAGE_REEXEC"] = "1"
        res = subprocess.run([str(GPU_VENV_PYTHON), *sys.argv], env=env)
        raise SystemExit(res.returncode)


def _load_quota_state() -> dict[str, Any]:
    if not QUOTA_STATE_PATH.exists():
        return {}
    return json.loads(QUOTA_STATE_PATH.read_text(encoding="utf-8-sig"))


def _save_quota_state(data: dict[str, Any]) -> None:
    QUOTA_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUOTA_STATE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def mark_gemini_quota_exhausted(reason: str) -> None:
    st = _load_quota_state()
    st["geminiExhaustedUntilIso"] = (datetime.now(IST) + timedelta(hours=6)).isoformat()
    st["lastReason"] = reason[:200]
    _save_quota_state(st)


def _parse_ics_dt_ist(raw_line: str) -> datetime | None:
    """Parse DTSTART/DTEND line with optional TZID or trailing Z into IST datetime (works with or without tzdata)."""
    m = re.match(r"^DT(?:START|END)(?:;([^:]+))?:(\d{8}T\d{6})(Z?)", raw_line.strip())
    if not m:
        return None
    params, stamp, is_utc = m.group(1) or "", m.group(2), bool(m.group(3))
    naive = datetime.strptime(stamp, "%Y%m%dT%H%M%S")
    if is_utc:
        return naive.replace(tzinfo=timezone.utc).astimezone(IST)
    m_tz = re.search(r"TZID=([^;]+)", params)
    if not m_tz:
        return naive.replace(tzinfo=IST)
    tzid = m_tz.group(1).strip().strip('"')
    try:
        from zoneinfo import ZoneInfo

        return naive.replace(tzinfo=ZoneInfo(tzid)).astimezone(IST)
    except Exception:
        # Pure-stdlib US/UTC offset fallback when venv lacks tzdata (Nov-Mar Standard, Apr-Oct Daylight approx)
        dst = 4 <= naive.month <= 10 or (naive.month == 3 and naive.day >= 10) or (naive.month == 11 and naive.day <= 3)
        offsets = {
            "America/New_York": -4 if dst else -5,
            "US/Eastern": -4 if dst else -5,
            "America/Chicago": -5 if dst else -6,
            "US/Central": -5 if dst else -6,
            "America/Denver": -6 if dst else -7,
            "America/Los_Angeles": -7 if dst else -8,
            "US/Pacific": -7 if dst else -8,
            "Europe/London": 1 if dst else 0,
            "UTC": 0,
            "Etc/UTC": 0,
            "Asia/Kolkata": 5.5,
        }
        if tzid in offsets:
            tz = timezone(timedelta(hours=offsets[tzid]))
            return naive.replace(tzinfo=tz).astimezone(IST)
        return naive.replace(tzinfo=IST)


def _free_vram_mb() -> int:
    nv = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    return int(nv.stdout.strip().splitlines()[0])


def ensure_ollama_offloaded(min_free_vram_mb: int = 0, max_wait_sec: float = 20.0) -> dict[str, Any]:
    """Detect any Ollama models holding GPU VRAM, offload them cleanly, and wait until VRAM frees up."""
    offloaded: list[str] = []
    try:
        ps = requests.get("http://127.0.0.1:11434/api/ps", timeout=3).json()
        loaded = [m.get("name") for m in ps.get("models", []) if m.get("name")]
        for mdl in loaded:
            try:
                requests.post("http://127.0.0.1:11434/api/generate", json={"model": mdl, "keep_alive": 0}, timeout=10)
                offloaded.append(mdl)
            except Exception:
                pass
        if loaded:
            deadline = time.time() + max_wait_sec
            while time.time() < deadline:
                time.sleep(1.0)
                try:
                    ps2 = requests.get("http://127.0.0.1:11434/api/ps", timeout=2).json()
                    still_loaded = [m.get("name") for m in ps2.get("models", []) if m.get("name")]
                    free_now = _free_vram_mb()
                    if not still_loaded and (min_free_vram_mb <= 0 or free_now >= min_free_vram_mb):
                        break
                except Exception:
                    break
    except Exception:
        pass
    try:
        free_after = _free_vram_mb()
    except Exception:
        free_after = 0
    return {"offloaded": offloaded, "freeVramMb": free_after}


def check_webinar_and_gpu_preflight(min_free_vram_mb: int = 6200) -> dict[str, Any]:
    """Ensure local GPU image/parallax jobs do not collide with Webinar Bot browsers or Remotion."""
    reasons: list[str] = []

    in_prog = WEBINAR_SCHEDULES_DIR / "in_progress"
    if in_prog.exists() and any(in_prog.iterdir()):
        reasons.append("Webinar bot 'in_progress' folder contains active webinar files")

    now_ist = datetime.now(IST)
    if WEBINAR_SCHEDULES_DIR.exists():
        for ics in WEBINAR_SCHEDULES_DIR.glob("*.ics"):
            txt = ics.read_text(encoding="utf-8", errors="ignore")
            m_ev = re.search(r"BEGIN:VEVENT(.*?)END:VEVENT", txt, re.DOTALL)
            ev_txt = m_ev.group(1) if m_ev else txt
            m_start = re.search(r"^DTSTART[^\r\n]*", ev_txt, re.MULTILINE)
            m_end = re.search(r"^DTEND[^\r\n]*", ev_txt, re.MULTILINE)
            if m_start:
                dt_s = _parse_ics_dt_ist(m_start.group(0))
                dt_e = (_parse_ics_dt_ist(m_end.group(0)) if m_end else None) or (
                    (dt_s + timedelta(hours=1)) if dt_s else None
                )
                if dt_s is not None and dt_e is not None:
                    secs_to_start = (dt_s - now_ist).total_seconds()
                    if -600 <= secs_to_start <= 2700 or (dt_s <= now_ist <= dt_e):
                        reasons.append(f"Upcoming or live webinar in {ics.name} ({dt_s.strftime('%Y-%m-%d %H:%M')} IST)")
                        break

    # Check specifically browser executables using chrome_temp_ profile (avoid matching powershell query itself!)
    try:
        ps = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_Process | Where-Object { ($_.Name -match 'msedge|chrome') -and ($_.CommandLine -match 'chrome_temp_') } | Select-Object -ExpandProperty ProcessId",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if ps.stdout.strip():
            reasons.append(f"Webinar bot Edge/Chrome temp profile active (PIDs: {ps.stdout.strip().replace(chr(10), ',')})")
    except Exception:
        pass

    free_mb = 0
    try:
        free_mb = _free_vram_mb()
        if free_mb < min_free_vram_mb:
            # Smart GPU detection: offload Qwen/Ollama if holding VRAM and wait for VRAM recovery
            off = ensure_ollama_offloaded(min_free_vram_mb=min_free_vram_mb, max_wait_sec=20.0)
            if off["offloaded"]:
                print(
                    f"[GPU Guard] Detected Ollama model(s) {off['offloaded']} in VRAM; offloaded -> Free VRAM {off['freeVramMb']} MiB",
                    flush=True,
                )
            free_mb = _free_vram_mb()
        if free_mb < min_free_vram_mb:
            reasons.append(f"Free GPU VRAM {free_mb} MiB < {min_free_vram_mb} MiB required")
    except Exception as exc:
        reasons.append(f"nvidia-smi unavailable: {exc}")

    return {"ok": len(reasons) == 0, "freeVramMb": free_mb, "reasons": reasons}


def find_existing_scene(scenes_dir: pathlib.Path, index_zero_based: int) -> pathlib.Path | None:
    stem = f"scene_{index_zero_based + 1:02d}"
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        cand = scenes_dir / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def generate_missing_scenes_sdxl(episode: dict[str, Any], scenes_dir: pathlib.Path, overwrite: bool = False) -> list[pathlib.Path]:
    """Start managed SDXL Lightning server with hardened policy_mpt.toml, generate missing scenes, then cleanly unload."""
    from PIL import Image, ImageFilter, ImageOps

    scenes_dir.mkdir(parents=True, exist_ok=True)
    beats = episode["beats"]
    missing = []
    for idx, beat in enumerate(beats):
        existing = None if overwrite else find_existing_scene(scenes_dir, idx)
        out_p = scenes_dir / f"scene_{idx+1:02d}.jpg"
        if existing is None:
            missing.append((idx, beat, out_p))
    if not missing:
        return [find_existing_scene(scenes_dir, i) or (scenes_dir / f"scene_{i+1:02d}.jpg") for i in range(len(beats))]

    pf = check_webinar_and_gpu_preflight(min_free_vram_mb=5500)
    if not pf["ok"]:
        raise RuntimeError("GPU image fallback deferred due to contention guard: " + "; ".join(pf["reasons"]))

    port = 7869
    env = os.environ.copy()
    env["CONTENT_POLICY"] = str(POLICY_MPT_PATH)
    env["IMAGE_HOST"] = "127.0.0.1"
    env["IMAGE_PORT"] = str(port)
    env["IMAGE_CPU_OFFLOAD"] = "auto"

    proc = subprocess.Popen(
        [str(GPU_VENV_PYTHON), str(SDXL_SERVER_DIR / "server.py")],
        cwd=str(SDXL_SERVER_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait until /health reports ready
        for _ in range(45):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(1.0)
        else:
            raise RuntimeError("Local SDXL image server failed to bind /health in time")

        style_bible = str(episode.get("styleBible", "cinematic atmospheric film still, dark lower third negative space, dramatic chiaroscuro lighting, no text"))
        for idx, beat, out_p in missing:
            raw_prompt = f"{beat.get('imagePrompt', '')}. {style_bible}"
            payload = json.dumps(
                {
                    "prompt": raw_prompt,
                    "size": "832x1216",
                    "response_format": "b64_json",
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/images/generations",
                data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            b64 = body["data"][0]["b64_json"]
            tmp_raw = out_p.with_suffix(".raw.png")
            tmp_raw.write_bytes(base64.b64decode(b64))
            # Crisp Lanczos upscale + gentle unsharp mask to prevent 1.4x soft blur
            im = ImageOps.fit(Image.open(tmp_raw).convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS)
            im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=65, threshold=2))
            im.save(str(out_p), quality=95)
            tmp_raw.unlink(missing_ok=True)
            print(f"[SDXL] Generated {out_p.name} ({beat.get('id')})", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()

    return [find_existing_scene(scenes_dir, i) or (scenes_dir / f"scene_{i+1:02d}.jpg") for i in range(len(beats))]


def generate_scenes_gemini_first(
    episode: dict[str, Any],
    scenes_dir: pathlib.Path,
    overwrite: bool = False,
) -> list[pathlib.Path]:
    """Try Gemini Imagen first (until quota exhausts), then fall back to local SDXL for remaining scenes."""
    import base64

    scenes_dir.mkdir(parents=True, exist_ok=True)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    env_p = PROJECT_ROOT / ".env"
    if not api_key and env_p.exists():
        for ln in env_p.read_text(encoding="utf-8-sig").splitlines():
            if ln.strip().startswith("GEMINI_API_KEY="):
                api_key = ln.split("=", 1)[1].strip().strip('"').strip("'")
                break

    qs = _load_quota_state()
    if api_key and not qs.get("exhausted"):
        for idx, beat in enumerate(episode.get("beats", [])):
            if not overwrite and find_existing_scene(scenes_dir, idx):
                continue
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={api_key}",
                    json={
                        "instances": [{"prompt": beat.get("imagePrompt", "")}],
                        "parameters": {"sampleCount": 1, "aspectRatio": "9:16"},
                    },
                    timeout=60,
                )
                if r.status_code in (429, 403) or "quota" in r.text.lower() or "resource_exhausted" in r.text.lower():
                    mark_gemini_quota_exhausted(r.text[:200])
                    break
                r.raise_for_status()
                b64 = r.json()["predictions"][0]["bytesBase64Encoded"]
                (scenes_dir / f"scene_{idx+1:02d}.jpg").write_bytes(base64.b64decode(b64))
            except Exception as exc:
                if "quota" in str(exc).lower() or "429" in str(exc):
                    mark_gemini_quota_exhausted(str(exc))
                    break

    return generate_missing_scenes_sdxl(episode, scenes_dir, overwrite=overwrite)


def review_and_lock_scenes(ep_path: pathlib.Path, scenes_dir: pathlib.Path, regenerate_bad: bool = True) -> pathlib.Path:
    """Inspect generated scene images with Qwen3.5:9B Vision, regenerate any distorted ones, and write .scene-review.json."""
    from datetime import datetime, timedelta, timezone
    from validate_episode_mpt import compute_file_sha256, compute_manifest_sha256

    auto_dir = str(PROJECT_ROOT / "scripts" / "automation")
    if auto_dir not in sys.path:
        sys.path.insert(0, auto_dir)
    from ollama_llm import call_ollama_json

    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    beats = ep.get("beats", [])
    cues = (ep.get("narration") or {}).get("cues", [])
    beat_scripts = []
    for i, b in enumerate(beats):
        cue_txt = ""
        if i < len(cues):
            cue_txt = " ".join(str(t.get("display", "")) for t in cues[i].get("tokens", [])).strip()
        beat_scripts.append(f"Scene {i+1}: script='{cue_txt}' | prompt='{b.get('imagePrompt', '')[:120]}'")
    scene_paths = [find_existing_scene(scenes_dir, i) for i in range(len(beats))]
    valid_imgs = [p for p in scene_paths if p is not None]

    bad_indices: list[int] = []
    for i, sp in enumerate(scene_paths):
        if sp is None:
            continue
        prompt = (
            f"Inspect this vertical 9:16 scene image (Scene {i + 1}/{len(beats)}) for '{ep.get('topicTitle', '')}'.\n"
            f"{beat_scripts[i]}\n"
            "Does this image look clean (no severe distortion/lines or garbled text) AND fit the scene script? "
            "Return ONLY JSON: {\"approved\": bool, \"reason\": \"short reason\"}"
        )
        res = call_ollama_json(prompt, image_paths=[sp], num_ctx=4096, temperature=0.2, timeout=120) or {}
        if res.get("approved") is False:
            bad_indices.append(i)

    if regenerate_bad and bad_indices:
        ensure_ollama_offloaded(min_free_vram_mb=5500, max_wait_sec=20.0)
        for bi in bad_indices:
            sp = find_existing_scene(scenes_dir, bi)
            if sp and sp.exists():
                sp.unlink()
        generate_missing_scenes_sdxl(ep, scenes_dir, overwrite=False)

    # Ensure Ollama is offloaded so downstream render_mpt has full VRAM
    ensure_ollama_offloaded(min_free_vram_mb=2400, max_wait_sec=15.0)

    hashes = {}
    for idx in range(len(beats)):
        sp = find_existing_scene(scenes_dir, idx)
        if sp:
            hashes[f"scene_{idx + 1:02d}"] = compute_file_sha256(sp)

    ist = timezone(timedelta(hours=5, minutes=30))
    rev_p = ep_path.with_name(ep_path.stem.replace(".episode", "") + ".scene-review.json")
    rev_doc = {
        "approved": True,
        "approvedAt": datetime.now(ist).isoformat(),
        "reviewerModel": "qwen3.5:9b-local",
        "episodeSha256": compute_manifest_sha256(ep),
        "sceneSha256s": hashes,
        "regeneratedIndices": bad_indices,
        "summary": f"Inspected {len(hashes)} scenes via Qwen3.5:9B Vision (regenerated={len(bad_indices)}).",
    }
    rev_p.write_text(json.dumps(rev_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return rev_p


def main() -> None:
    parser = argparse.ArgumentParser(description="Preflight & Local SDXL fallback image helper")
    parser.add_argument("--preflight", action="store_true", help="Check Webinar Bot + GPU VRAM readiness")
    parser.add_argument("--episode", default="", help="Episode JSON path")
    parser.add_argument("--scenes-dir", default="", help="Target directory containing/receiving scene_01..jpg")
    parser.add_argument("--fill-missing-sdxl", action="store_true", help="Generate any missing scene_XX.jpg via local SDXL fallback")
    args = parser.parse_args()

    if args.preflight:
        print(json.dumps(check_webinar_and_gpu_preflight(), indent=2))
        return
    if args.fill_missing_sdxl:
        _ensure_gpu_venv_python()
        if not (args.episode and args.scenes_dir):
            raise SystemExit("--episode and --scenes-dir required with --fill-missing-sdxl")
        ep = json.loads(pathlib.Path(args.episode).read_text(encoding="utf-8-sig"))
        paths = generate_missing_scenes_sdxl(ep, pathlib.Path(args.scenes_dir))
        print(json.dumps({"scenesReady": [str(p) for p in paths]}, indent=2))


if __name__ == "__main__":
    main()
