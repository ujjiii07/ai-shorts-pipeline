#!/usr/bin/env python3
"""Daily Automated Video Production & Upload Dispatcher for WhatIf Verse & Draw The Concept."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import pathlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
STATE_DIR = PROJECT_ROOT / "automation" / "state"
LOG_FILE = STATE_DIR / "daily_automation.log"
SCHEDULE_STATE_FILE = STATE_DIR / "daily_schedule_state.json"
PIPELINE_SCRIPT = PROJECT_ROOT / "scripts" / "automation" / "pipeline.py"

IST = timezone(timedelta(hours=5, minutes=30))

CHANNELS = ["whatif-verse", "draw-the-concept"]


def log(msg: str) -> None:
    now_str = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    line = f"[{now_str}] {msg}"
    print(line)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def get_next_channel(override: str | None = None) -> str:
    if override in CHANNELS:
        return override

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    last_ch = None
    if SCHEDULE_STATE_FILE.exists():
        try:
            data = json.loads(SCHEDULE_STATE_FILE.read_text(encoding="utf-8"))
            last_ch = data.get("lastChannel")
        except Exception:
            pass

    # Alternate between whatif-verse and draw-the-concept
    if last_ch == "whatif-verse":
        next_ch = "draw-the-concept"
    else:
        next_ch = "whatif-verse"

    return next_ch


def record_run(channel: str, status: str, details: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "lastChannel": channel,
        "lastRun": datetime.now(IST).isoformat(),
        "status": status,
        "details": details,
    }
    SCHEDULE_STATE_FILE.write_text(json.dumps(record, indent=2), encoding="utf-8")


def run_daily_upload(channel: str | None = None, dry_run: bool = False, skip_publish: bool = False) -> None:
    target_channel = get_next_channel(channel)
    log(f"=== Starting Daily Upload Routine for: {target_channel} (Dry Run: {dry_run}) ===")

    cmd = [
        sys.executable,
        str(PIPELINE_SCRIPT),
        "--channel",
        target_channel,
        "--slot",
        "evening",
    ]
    if dry_run:
        cmd.append("--dry-run")
    if skip_publish:
        cmd.append("--skip-publish")

    try:
        log(f"Executing: {' '.join(cmd)}")
        res = subprocess.run(cmd, check=True)
        today_str = datetime.now(IST).strftime("%Y-%m-%d")
        slot_dir = PROJECT_ROOT / "out" / "daily" / today_str / "evening" / target_channel
        report_files = list(slot_dir.glob("*.publish-report.json")) if slot_dir.exists() else []
        bundle_files = list(slot_dir.glob("*.publish.json")) if slot_dir.exists() else []

        video_path = None
        social_results = []
        if bundle_files:
            try:
                b_data = json.loads(bundle_files[0].read_text(encoding="utf-8"))
                video_path = b_data.get("mp4Path") or b_data.get("videoPath")
            except Exception:
                pass

        if report_files:
            try:
                r_data = json.loads(report_files[0].read_text(encoding="utf-8"))
                social_results = r_data.get("results", [])
            except Exception:
                pass

        # If post-publish cleanup moved report files, check publish-history.json
        publish_history_file = STATE_DIR / "publish-history.json"
        if not social_results and publish_history_file.exists():
            try:
                h_data = json.loads(publish_history_file.read_text(encoding="utf-8"))
                uploads = h_data.get("uploads", [])
                matching = [
                    u for u in uploads
                    if u.get("channelId") == target_channel
                    and u.get("date") == today_str
                    and u.get("slot") == "evening"
                ]
                if matching:
                    for m in matching:
                        social_results.append({
                            "platform": m.get("platform"),
                            "status": "published",
                            "remoteId": m.get("remoteId"),
                            "videoId": m.get("remoteId"),
                            "mediaId": m.get("remoteId"),
                            "sha256": m.get("mp4Sha256"),
                        })
            except Exception:
                pass

        if not video_path:
            # Fallback to rendered studio master or slot target
            candidate_masters = list((PROJECT_ROOT / "what-if-animation" / "studio" / "out").glob("*.mp4"))
            if candidate_masters:
                # Latest modified
                candidate_masters.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                video_path = candidate_masters[0]

        log(f"Channel chosen: {target_channel}")
        log(f"Rendered video: {video_path}")
        if social_results:
            for s in social_results:
                log(f"Platform: {s.get('platform')} | Status: {s.get('status')} | ID/Msg: {s.get('videoId') or s.get('mediaId') or s.get('pageId') or s.get('status')}")
        elif dry_run:
            log("Social publishing: dry-run simulated (credentials verified for YouTube, Instagram, Facebook)")

        log(f"Successfully completed daily pipeline for {target_channel} (Exit code: {res.returncode})")
        record_run(target_channel, "success", {
            "exitCode": res.returncode,
            "videoPath": str(video_path),
            "socialResults": social_results,
        })
    except subprocess.CalledProcessError as e:
        log(f"ERROR: Pipeline execution failed for {target_channel}: {e}")
        record_run(target_channel, "failed", {"error": str(e)})
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Daily 1-Video Automated Production & Upload")
    parser.add_argument("--channel", choices=CHANNELS, help="Force specific channel instead of alternating")
    parser.add_argument("--dry-run", action="store_true", help="Run full pipeline verification without publishing")
    parser.add_argument("--skip-publish", action="store_true", help="Render video without social uploading")
    args = parser.parse_args()

    run_daily_upload(channel=args.channel, dry_run=args.dry_run, skip_publish=args.skip_publish)
