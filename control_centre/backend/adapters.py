#!/usr/bin/env python3
"""Non-invasive subprocess adapters with cooperative pause, verified checkpoints, and Job Object termination."""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import subprocess
import sys
from typing import Any, Awaitable, Callable

import checkpoints as cp
import db
from job_object import ProcessJob

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent

STAGE_DEFINITIONS: dict[str, list[str]] = {
    "legacy_remotion": [
        "Generating video script (Qwen3.5:9B)",
        "Validating script & editorial rules",
        "Synthesizing audio & rendering MP4 (Remotion)",
        "Visual QA Critic (Qwen3.5:9B Vision)",
        "Publishing to YT/IG/FB & engagement",
    ],
    "mpt": [
        "Generating video script (Qwen3.5:9B)",
        "Generating voiceover & BGM ducking",
        "Generating SDXL scenes (RealVisXL)",
        "Rendering 2.5D parallax video (FFmpeg)",
        "Visual QA Critic (Qwen3.5:9B Vision)",
        "Publishing to YT/IG/FB & engagement",
    ],
    "gamezone_clipping": [
        "Hunting, clipping, transcribing & publishing (clipping_orchestrator.py)",
    ],
    "whatif": [
        "Running WhatIf Studio pipeline (daily_auto_upload.py)",
    ],
    "whiteboard": [
        "Running Whiteboard Studio pipeline (daily_auto_upload.py)",
    ],
    "artex_bounty": [
        "Pre-wake gate & Kali VM startup",
        "ARTEX Option C run + drain/suspend watchdog",
    ],
}


async def run_cmd_with_job(
    cmd: list[str],
    execution_id: str,
    on_log: Callable[[str, str], Awaitable[None]],
    active_jobs: dict[str, ProcessJob],
    is_stop_requested: Callable[[], bool],
) -> int:
    """Spawn subprocess inside a Windows Job Object and stream real stdout/stderr lines."""
    job = ProcessJob()
    active_jobs[execution_id] = job
    child_env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    proc = subprocess.Popen(
        cmd,
        cwd=str(PROJECT_ROOT),
        env=child_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    job.assign(proc)
    with db.get_conn() as conn:
        conn.execute("UPDATE executions SET job_handle_pid = ? WHERE id = ?", (proc.pid, execution_id))

    async def _pump() -> int:
        assert proc.stdout is not None
        while True:
            if is_stop_requested():
                job.terminate(1)
                break
            line = await asyncio.to_thread(proc.stdout.readline)
            if not line:
                if proc.poll() is not None:
                    break
                await asyncio.sleep(0.05)
                continue
            await on_log("stdout", line.rstrip("\r\n"))
        return await asyncio.to_thread(proc.wait)

    try:
        rc = await _pump()
        return rc
    finally:
        active_jobs.pop(execution_id, None)
        job.close()
        with db.get_conn() as conn:
            conn.execute("UPDATE executions SET job_handle_pid = NULL WHERE id = ?", (execution_id,))


def verify_stage_checkpoint(
    pipeline_type: str,
    stage_idx: int,
    checkpoint: dict[str, Any],
) -> tuple[bool, str]:
    """Verify actual artifact integrity before allowing Resume to skip a stage."""
    artifacts = checkpoint.get("artifacts", {})
    sha_map = checkpoint.get("sha256", {})

    if pipeline_type == "legacy_remotion":
        if stage_idx in (0, 1):
            ep = artifacts.get("episode_path")
            if not ep:
                return False, "Missing episode_path in checkpoint"
            return cp.verify_json_artifact(pathlib.Path(ep), sha_map.get("episode_path"))
        if stage_idx == 2:
            mp4 = artifacts.get("mp4_path")
            return cp.verify_media_artifact(pathlib.Path(mp4), 5.0, sha_map.get("mp4_path")) if mp4 else (False, "Missing mp4_path")
        if stage_idx == 3:
            rep = artifacts.get("publish_report_path")
            return cp.verify_json_artifact(pathlib.Path(rep)) if rep else (False, "Missing publish_report_path")

    elif pipeline_type == "mpt":
        if stage_idx == 0:
            ep = artifacts.get("episode_path")
            return cp.verify_json_artifact(pathlib.Path(ep), sha_map.get("episode_path")) if ep else (False, "Missing episode_path")
        if stage_idx == 1:
            tl = artifacts.get("audio_timeline_path")
            return cp.verify_json_artifact(pathlib.Path(tl)) if tl else (False, "Missing audio_timeline_path")
        if stage_idx == 2:
            sd = artifacts.get("scenes_dir")
            return cp.verify_scenes_dir(pathlib.Path(sd), min_count=4) if sd else (False, "Missing scenes_dir")
        if stage_idx == 3:
            mp4 = artifacts.get("mp4_path")
            return cp.verify_media_artifact(pathlib.Path(mp4), 5.0, sha_map.get("mp4_path")) if mp4 else (False, "Missing mp4_path")

    return False, "No verifiable checkpoint for stage"
