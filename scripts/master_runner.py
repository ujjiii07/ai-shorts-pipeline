#!/usr/bin/env python3
"""100% Local Master Orchestrator (0 Antigravity/Gemini text credits) with per-subtask manual stop/resume."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTROL_PATH = PROJECT_ROOT / "automation_control.json"
LOG_PATH = PROJECT_ROOT / "automation" / "state" / "master_runner.log"
IST = timezone(timedelta(hours=5, minutes=30))

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
from local_qwen_episode_gen import generate_legacy_episode, generate_mpt_episode


def log(msg: str) -> None:
    ts = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_control() -> dict[str, Any]:
    if not CONTROL_PATH.exists():
        raise FileNotFoundError(f"Missing {CONTROL_PATH}")
    return json.loads(CONTROL_PATH.read_text(encoding="utf-8"))


def save_control(ctrl: dict[str, Any]) -> None:
    CONTROL_PATH.write_text(json.dumps(ctrl, indent=2) + "\n", encoding="utf-8")


def set_enabled(target: str, enabled: bool) -> None:
    ctrl = load_control()
    if target == "all":
        ctrl["enabled"] = enabled
    elif target in ctrl.get("subtasks", {}):
        ctrl["subtasks"][target]["enabled"] = enabled
    else:
        raise SystemExit(f"Unknown subtask {target!r}. Valid: all, {', '.join(ctrl.get('subtasks', {}).keys())}")
    save_control(ctrl)
    state = "ENABLED" if enabled else "STOPPED"
    print(f"{target} -> {state}")


def run_subtask(
    channel_id: str,
    pipeline: str,
    date_str: str,
    slot: str,
    dry_run: bool,
    skip_publish: bool,
) -> dict[str, Any]:
    log(f"[{channel_id}] Starting ({pipeline}) | date={date_str} slot={slot} dry_run={dry_run}")

    if dry_run:
        log(f"[{channel_id}] DRY-RUN ready (Ollama qwen3.5:9b -> {pipeline})")
        return {"channelId": channel_id, "pipeline": pipeline, "status": "dry_run_ready"}

    if pipeline == "legacy_remotion":
        ep_path = generate_legacy_episode(channel_id, date_str, slot)
        variant = "hinglish" if channel_id.endswith("-hi") else "en"
        build_cmd = [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "automation" / "build_episode.py"),
            "--episode", str(ep_path),
            "--variant", variant,
            "--date", date_str,
            "--slot", slot,
            "--skip-script-review",
        ]
        subprocess.run(build_cmd, cwd=str(PROJECT_ROOT), check=True)

        if not skip_publish:
            bundle_glob = list((PROJECT_ROOT / "out" / "daily" / date_str / slot).glob(f"{channel_id}-*.publish.json"))
            for bp in bundle_glob:
                subprocess.run(
                    [sys.executable, str(PROJECT_ROOT / "scripts" / "automation" / "publish_social.py"), "--bundle", str(bp)],
                    cwd=str(PROJECT_ROOT),
                    check=True,
                )
        return {"channelId": channel_id, "pipeline": pipeline, "status": "completed", "episode": str(ep_path)}

    if pipeline == "mpt":
        ep_path = generate_mpt_episode(channel_id, date_str, slot)
        subprocess.run(
            [
                sys.executable,
                str(PROJECT_ROOT / "scripts" / "automation_mpt" / "audio_gen_mpt.py"),
                "--episode", str(ep_path),
                "--date", date_str,
                "--slot", slot,
                "--skip-review-gate",
            ],
            cwd=str(PROJECT_ROOT),
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                str(PROJECT_ROOT / "scripts" / "automation_mpt" / "render_mpt.py"),
                "--episode", str(ep_path),
                "--date", date_str,
                "--slot", slot,
                "--sdxl-fallback",
                "--skip-review-gate",
            ],
            cwd=str(PROJECT_ROOT),
            check=True,
        )
        if not skip_publish:
            bundle_glob = list((PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot).glob(f"{channel_id}-*.publish.json"))
            for bp in bundle_glob:
                subprocess.run(
                    [sys.executable, str(PROJECT_ROOT / "scripts" / "automation_mpt" / "publish_mpt.py"), "--bundle", str(bp)],
                    cwd=str(PROJECT_ROOT),
                    check=True,
                )
        return {"channelId": channel_id, "pipeline": pipeline, "status": "completed", "episode": str(ep_path)}

    if pipeline == "gamezone_clipping":
        subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "scripts" / "automation_mpt" / "clipping_orchestrator.py")],
            cwd=str(PROJECT_ROOT),
            check=True,
        )
        return {"channelId": channel_id, "pipeline": pipeline, "status": "completed"}

    raise ValueError(f"Unknown pipeline {pipeline!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Master 100% local automation runner with subtask controls")
    parser.add_argument("--status", action="store_true", help="Show master switch and subtask states")
    parser.add_argument("--stop", metavar="TARGET", help="Stop 'all' or a specific subtask in automation_control.json")
    parser.add_argument("--resume", metavar="TARGET", help="Enable 'all' or a specific subtask in automation_control.json")
    parser.add_argument("--only", metavar="CHANNEL", help="Run only one subtask channel")
    parser.add_argument("--slot", default="auto", choices=["auto", "morning", "evening"])
    parser.add_argument("--date", default="", help="Override YYYY-MM-DD")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-publish", action="store_true")
    args = parser.parse_args()

    if args.stop:
        set_enabled(args.stop, False)
        return
    if args.resume:
        set_enabled(args.resume, True)
        return

    ctrl = load_control()
    if args.status:
        print(json.dumps(ctrl, indent=2))
        return

    if not ctrl.get("enabled", True):
        log("[MASTER] Stopped via automation_control.json (enabled=false). Exiting cleanly.")
        return

    now_ist = datetime.now(IST)
    date_str = args.date or now_ist.strftime("%Y-%m-%d")
    slot = ("evening" if now_ist.hour >= 14 else "morning") if args.slot == "auto" else args.slot

    results: list[dict[str, Any]] = []
    for ch_id, cfg in ctrl.get("subtasks", {}).items():
        if args.only and ch_id != args.only:
            continue
        # Re-read control file before every subtask so manual stops take effect immediately
        live_ctrl = load_control()
        if not live_ctrl.get("enabled", True):
            log("[MASTER] Master switch flipped to false mid-run. Stopping remaining subtasks.")
            break
        if not live_ctrl.get("subtasks", {}).get(ch_id, {}).get("enabled", False):
            log(f"[{ch_id}] Skipped (subtask disabled in automation_control.json)")
            results.append({"channelId": ch_id, "status": "skipped_disabled"})
            continue

        try:
            res = run_subtask(ch_id, cfg["pipeline"], date_str, slot, args.dry_run, args.skip_publish)
            results.append(res)
        except Exception as exc:
            log(f"[{ch_id}] ERROR: {exc}")
            results.append({"channelId": ch_id, "status": "error", "error": str(exc)})

    print(json.dumps({"date": date_str, "slot": slot, "results": results}, indent=2))


if __name__ == "__main__":
    main()
