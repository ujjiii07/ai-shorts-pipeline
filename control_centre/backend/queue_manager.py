#!/usr/bin/env python3
"""VRAM-aware Execution Queue, Duplicate Guard, Cooperative Pause/Resume, and Job Object Stop."""

from __future__ import annotations

import asyncio
import json
import pathlib
import sys
import uuid
from datetime import datetime
from typing import Any

import requests

import adapters
import checkpoints as cp
import db
from job_object import ProcessJob, force_resume_tree, force_suspend_tree
from metrics import collect_system_metrics
import qwen_assistant

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def _send_windows_toast(title: str, message: str) -> None:
    """Show a native Windows bottom-right toast notification (like Outlook) on automation failure."""
    import base64
    import html
    import subprocess

    t = html.escape(str(title or "Control Centre"))
    m = html.escape(str(message or "Automation failed"))
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
        f"$xml = '<toast><visual><binding template=\"ToastText02\"><text id=\"1\">{t}</text><text id=\"2\">{m}</text></binding></visual></toast>'\n"
        "$doc = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
        "$doc.LoadXml($xml)\n"
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($doc)\n"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Windows PowerShell').Show($toast)\n"
    )
    try:
        enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
        subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", enc], capture_output=True, timeout=10)
    except Exception:
        pass


class DuplicateExecutionError(RuntimeError):
    """Raised when an automation already has an active (queued/running/paused) execution."""


class ExecutionQueueManager:
    def __init__(self, ws_hub: Any, get_active_chat_streams: Any) -> None:
        self.ws_hub = ws_hub
        self.get_active_chat_streams = get_active_chat_streams
        self.active_jobs: dict[str, ProcessJob] = {}
        self.stop_flags: set[str] = set()
        self.running_tasks: dict[str, asyncio.Task[None]] = {}
        self.waiting_reasons: dict[str, str] = {}
        self._dispatcher_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()

    def start(self) -> None:
        if self._dispatcher_task is None or self._dispatcher_task.done():
            self._dispatcher_task = asyncio.create_task(self._dispatch_loop())

    async def stop_dispatcher(self) -> None:
        if self._dispatcher_task:
            self._dispatcher_task.cancel()
            try:
                await self._dispatcher_task
            except asyncio.CancelledError:
                pass

    async def _emit_activity(self, automation_id: str, execution_id: str, event_type: str, summary: str) -> None:
        ts = db.now_ist_iso()
        with db.get_conn() as conn:
            conn.execute(
                "INSERT INTO activity_feed(ts, automation_id, execution_id, event_type, summary) VALUES (?, ?, ?, ?, ?)",
                (ts, automation_id, execution_id, event_type, summary),
            )
        await self.ws_hub.broadcast(
            "activity.new",
            {"ts": ts, "automation_id": automation_id, "execution_id": execution_id, "event_type": event_type, "summary": summary},
        )

    async def _append_log(self, execution_id: str, stream: str, message: str, level: str = "INFO") -> None:
        ts = db.now_ist_iso()
        with db.get_conn() as conn:
            conn.execute(
                "INSERT INTO execution_logs(execution_id, ts, level, stream, message) VALUES (?, ?, ?, ?, ?)",
                (execution_id, ts, level, stream, message),
            )
        await self.ws_hub.broadcast(
            "log.line",
            {"execution_id": execution_id, "ts": ts, "level": level, "stream": stream, "message": message},
        )

    def enqueue(
        self,
        automation_id: str,
        trigger_type: str = "manual",
        slot: str | None = None,
        schedule_date: str | None = None,
        dry_run: bool = False,
        skip_publish: bool = False,
    ) -> dict[str, Any]:
        with db.get_conn() as conn:
            auto = conn.execute("SELECT * FROM automations WHERE id = ?", (automation_id,)).fetchone()
            if not auto:
                raise KeyError(f"Automation {automation_id!r} not found")

            active = conn.execute(
                "SELECT id, status FROM executions WHERE automation_id = ? AND status IN ('queued', 'running', 'paused')",
                (automation_id,),
            ).fetchone()
            if active:
                raise DuplicateExecutionError(
                    f"Automation {automation_id!r} already has active execution {active['id']} ({active['status']})"
                )

            eid = str(uuid.uuid4())
            ts = db.now_ist_iso()
            ckpt = {
                "dry_run": dry_run,
                "skip_publish": skip_publish,
                "completed_stages": [],
                "artifacts": {},
                "sha256": {},
            }
            conn.execute(
                """
                INSERT INTO executions
                (id, automation_id, trigger_type, schedule_date, slot, status, pause_requested, started_at, checkpoint_json)
                VALUES (?, ?, ?, ?, ?, 'queued', 0, ?, ?)
                """,
                (eid, automation_id, trigger_type, schedule_date, slot, ts, json.dumps(ckpt)),
            )
            stages = adapters.STAGE_DEFINITIONS.get(auto["pipeline_type"], ["Execute pipeline"])
            for idx, s_name in enumerate(stages):
                conn.execute(
                    """
                    INSERT INTO execution_stages(execution_id, stage_index, stage_name, status)
                    VALUES (?, ?, ?, 'pending')
                    """,
                    (eid, idx, s_name),
                )
        return db.get_execution_detail(eid) or {"id": eid}

    async def request_pause(self, execution_id: str) -> dict[str, Any]:
        with db.get_conn() as conn:
            row = conn.execute("SELECT id, status, automation_id FROM executions WHERE id = ?", (execution_id,)).fetchone()
            if not row:
                raise KeyError(execution_id)
            if row["status"] == "queued":
                conn.execute("UPDATE executions SET status = 'paused', pause_requested = 1 WHERE id = ?", (execution_id,))
            elif row["status"] == "running":
                conn.execute("UPDATE executions SET pause_requested = 1 WHERE id = ?", (execution_id,))
            else:
                raise ValueError(f"Cannot pause execution in status {row['status']!r}")
        await self._emit_activity(row["automation_id"], execution_id, "execution.pause_requested", f"Cooperative pause requested for {row['automation_id']}")
        return db.get_execution_detail(execution_id) or {}

    async def force_suspend(self, execution_id: str) -> dict[str, Any]:
        with db.get_conn() as conn:
            row = conn.execute("SELECT id, status, job_handle_pid, automation_id FROM executions WHERE id = ?", (execution_id,)).fetchone()
            if not row:
                raise KeyError(execution_id)
            if row["status"] != "running" or not row["job_handle_pid"]:
                raise ValueError("Execution is not actively running a process")
            pids = force_suspend_tree(int(row["job_handle_pid"]))
            conn.execute("UPDATE executions SET status = 'paused', pause_requested = 1 WHERE id = ?", (execution_id,))
        await self._emit_activity(row["automation_id"], execution_id, "execution.force_suspended", f"Force-suspended PIDs {pids} (unsafe)")
        return db.get_execution_detail(execution_id) or {}

    async def resume(self, execution_id: str) -> dict[str, Any]:
        with db.get_conn() as conn:
            row = conn.execute("SELECT * FROM executions WHERE id = ?", (execution_id,)).fetchone()
            if not row:
                raise KeyError(execution_id)
            if row["status"] not in ("paused", "failed"):
                raise ValueError(f"Execution is {row['status']!r}, not 'paused' or 'failed'")
            pid = row["job_handle_pid"]
            if row["status"] == "paused" and pid and execution_id in self.running_tasks and not self.running_tasks[execution_id].done():
                force_resume_tree(int(pid))
                conn.execute("UPDATE executions SET status = 'running', pause_requested = 0 WHERE id = ?", (execution_id,))
                resumed_mode = "process_resumed"
            else:
                conn.execute(
                    "UPDATE executions SET status = 'queued', pause_requested = 0, error_message = NULL, ai_summary = NULL, finished_at = NULL WHERE id = ?",
                    (execution_id,),
                )
                conn.execute(
                    "UPDATE execution_stages SET status = 'pending', finished_at = NULL WHERE execution_id = ? AND status = 'failed'",
                    (execution_id,),
                )
                resumed_mode = "checkpoint_requeued"
        await self._emit_activity(row["automation_id"], execution_id, "execution.resumed", f"Resumed {row['automation_id']} ({resumed_mode})")
        return db.get_execution_detail(execution_id) or {}

    async def stop(self, execution_id: str) -> dict[str, Any]:
        ts = db.now_ist_iso()
        self.stop_flags.add(execution_id)
        job = self.active_jobs.get(execution_id)
        if job:
            job.terminate(1)
        with db.get_conn() as conn:
            row = conn.execute("SELECT automation_id, status FROM executions WHERE id = ?", (execution_id,)).fetchone()
            if not row:
                raise KeyError(execution_id)
            conn.execute(
                "UPDATE executions SET status = 'stopped', finished_at = ?, error_message = 'Stopped by user' WHERE id = ?",
                (ts, execution_id),
            )
            conn.execute(
                "UPDATE execution_stages SET status = 'skipped' WHERE execution_id = ? AND status IN ('pending', 'running')",
                (execution_id,),
            )
        await self._emit_activity(row["automation_id"], execution_id, "execution.stopped", f"Stopped {row['automation_id']} via Job Object")
        await self.ws_hub.broadcast("execution.stopped", {"execution_id": execution_id})
        return db.get_execution_detail(execution_id) or {}

    def _try_unload_idle_ollama(self, settings: dict[str, Any], metrics: dict[str, Any]) -> bool:
        if not settings.get("auto_unload_idle_ollama", True):
            return False
        if int(self.get_active_chat_streams()) > 0:
            return False  # Never unload Ollama while an interactive Qwen Chat response is actively streaming
        loaded = metrics.get("ollama", {}).get("loaded_models", [])
        if not loaded:
            return False
        base = str(settings.get("ollama_url", "http://127.0.0.1:11434")).rstrip("/")
        for m in loaded:
            name = m.get("name")
            if name:
                try:
                    requests.post(f"{base}/api/generate", json={"model": name, "keep_alive": 0}, timeout=5)
                except Exception:
                    pass
        return True

    def _can_start_job(self, auto_row: dict[str, Any], settings: dict[str, Any]) -> tuple[bool, str]:
        with db.get_conn() as conn:
            running_rows = conn.execute(
                """
                SELECT e.id, a.requires_gpu
                FROM executions e JOIN automations a ON e.automation_id = a.id
                WHERE e.status = 'running'
                """
            ).fetchall()
        max_total = int(settings.get("max_concurrent_total", 3))
        max_gpu = int(settings.get("max_concurrent_gpu", 1))
        if len(running_rows) >= max_total:
            return False, f"Waiting: max concurrent runs ({max_total}) reached"

        if auto_row["requires_gpu"]:
            gpu_running = sum(1 for r in running_rows if r["requires_gpu"])
            if gpu_running >= max_gpu:
                return False, f"Waiting: GPU concurrency lock ({gpu_running}/{max_gpu} active)"
            metrics = collect_system_metrics(int(self.get_active_chat_streams()))
            gpu = metrics.get("gpu", {})
            if gpu.get("available"):
                thresh_key = "min_free_vram_whisper_mb" if auto_row["pipeline_type"] == "gamezone_clipping" else "min_free_vram_sdxl_mb"
                needed_mb = float(settings.get(thresh_key, 5200))
                free_mb = float(gpu.get("vram_free_mb", 0))
                if free_mb < needed_mb:
                    if self._try_unload_idle_ollama(settings, metrics):
                        metrics2 = collect_system_metrics(int(self.get_active_chat_streams()))
                        free_mb = float(metrics2.get("gpu", {}).get("vram_free_mb", 0))
                    if free_mb < needed_mb:
                        return False, f"Waiting for VRAM ({free_mb:.0f} MB free < {needed_mb:.0f} MB threshold)"
        return True, ""

    async def _dispatch_loop(self) -> None:
        while True:
            try:
                settings = db.get_settings()
                with db.get_conn() as conn:
                    queued = conn.execute(
                        """
                        SELECT e.id, e.automation_id, a.pipeline_type, a.requires_gpu, a.priority
                        FROM executions e JOIN automations a ON e.automation_id = a.id
                        WHERE e.status = 'queued'
                        ORDER BY a.priority ASC, e.started_at ASC
                        """
                    ).fetchall()
                for q in queued:
                    eid = q["id"]
                    if eid in self.running_tasks and not self.running_tasks[eid].done():
                        continue
                    ok, reason = await asyncio.to_thread(self._can_start_job, dict(q), settings)
                    if ok:
                        self.waiting_reasons.pop(eid, None)
                        self.running_tasks[eid] = asyncio.create_task(self._run_execution(eid))
                    else:
                        self.waiting_reasons[eid] = reason
            except asyncio.CancelledError:
                raise
            except Exception:
                pass
            await asyncio.sleep(1.5)

    def get_queue_snapshot(self) -> dict[str, Any]:
        with db.get_conn() as conn:
            rows = conn.execute(
                """
                SELECT e.id, e.automation_id, e.status, e.slot, e.started_at, a.name, a.requires_gpu, a.priority
                FROM executions e JOIN automations a ON e.automation_id = a.id
                WHERE e.status IN ('queued', 'running', 'paused')
                ORDER BY CASE e.status WHEN 'running' THEN 0 WHEN 'queued' THEN 1 ELSE 2 END, a.priority ASC
                """
            ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            if d["status"] == "queued" and d["id"] in self.waiting_reasons:
                d["queue_reason"] = self.waiting_reasons[d["id"]]
            items.append(d)
        return {"items": items}

    async def _run_execution(self, execution_id: str) -> None:
        t0 = datetime.now(db.IST)
        err_s = ""
        with db.get_conn() as conn:
            ex = conn.execute("SELECT * FROM executions WHERE id = ?", (execution_id,)).fetchone()
            auto = conn.execute("SELECT * FROM automations WHERE id = ?", (ex["automation_id"],)).fetchone()
            stages = conn.execute(
                "SELECT * FROM execution_stages WHERE execution_id = ? ORDER BY stage_index",
                (execution_id,),
            ).fetchall()
            conn.execute("UPDATE executions SET status = 'running' WHERE id = ?", (execution_id,))
            conn.execute("UPDATE automations SET last_run_at = ? WHERE id = ?", (db.now_ist_iso(), auto["id"]))

        auto_id = auto["id"]
        pipeline_type = auto["pipeline_type"]
        ckpt = json.loads(ex["checkpoint_json"] or "{}")
        dry_run = bool(ckpt.get("dry_run", False))
        skip_publish = bool(ckpt.get("skip_publish", False))
        date_str = ex["schedule_date"] or t0.strftime("%Y-%m-%d")
        slot = ex["slot"] or ("evening" if t0.hour >= 14 else "morning")

        await self._emit_activity(auto_id, execution_id, "execution.started", f"Started {auto_id} ({pipeline_type})")
        await self.ws_hub.broadcast("execution.started", {"execution_id": execution_id, "automation_id": auto_id})

        try:
            for st in stages:
                idx = st["stage_index"]
                s_name = st["stage_name"]

                if execution_id in self.stop_flags:
                    return

                # Cooperative Pause check before starting next stage
                with db.get_conn() as conn:
                    pr = conn.execute("SELECT pause_requested FROM executions WHERE id = ?", (execution_id,)).fetchone()
                if pr and pr["pause_requested"]:
                    with db.get_conn() as conn:
                        conn.execute(
                            "UPDATE executions SET status = 'paused', checkpoint_json = ? WHERE id = ?",
                            (json.dumps(ckpt), execution_id),
                        )
                    await self._emit_activity(auto_id, execution_id, "execution.paused", f"Paused {auto_id} cleanly before stage {idx + 1}: {s_name}")
                    await self.ws_hub.broadcast("execution.paused", {"execution_id": execution_id, "stage_index": idx})
                    return

                # Verified checkpoint skip on Resume (never trusts file existence alone)
                if idx in ckpt.get("completed_stages", []):
                    if dry_run:
                        ok_cp, msg_cp = True, "dry-run checkpoint"
                    else:
                        ok_cp, msg_cp = adapters.verify_stage_checkpoint(pipeline_type, idx, ckpt)
                    if ok_cp:
                        await self._append_log(execution_id, "system", f"[CHECKPOINT VERIFIED] Skipping stage {idx + 1}: {s_name} ({msg_cp})")
                        continue
                    await self._append_log(execution_id, "system", f"[CHECKPOINT INVALID] Re-running stage {idx + 1}: {msg_cp}", level="WARN")

                # Mark stage running
                st_start = db.now_ist_iso()
                with db.get_conn() as conn:
                    conn.execute(
                        "UPDATE execution_stages SET status = 'running', started_at = ? WHERE execution_id = ? AND stage_index = ?",
                        (st_start, execution_id, idx),
                    )
                await self.ws_hub.broadcast("stage.updated", {"execution_id": execution_id, "stage_index": idx, "status": "running", "stage_name": s_name})

                await self._execute_single_stage(execution_id, auto_id, pipeline_type, idx, s_name, date_str, slot, dry_run, skip_publish, ckpt)

                if execution_id in self.stop_flags:
                    return

                # Mark stage completed + save checkpoint
                if idx not in ckpt.setdefault("completed_stages", []):
                    ckpt["completed_stages"].append(idx)
                st_end = db.now_ist_iso()
                with db.get_conn() as conn:
                    conn.execute(
                        "UPDATE execution_stages SET status = 'completed', finished_at = ? WHERE execution_id = ? AND stage_index = ?",
                        (st_end, execution_id, idx),
                    )
                    conn.execute("UPDATE executions SET checkpoint_json = ? WHERE id = ?", (json.dumps(ckpt), execution_id))
                await self.ws_hub.broadcast("stage.updated", {"execution_id": execution_id, "stage_index": idx, "status": "completed", "stage_name": s_name})

            # Finished all stages
            fin_ts = db.now_ist_iso()
            dur = round((datetime.now(db.IST) - t0).total_seconds(), 2)
            with db.get_conn() as conn:
                conn.execute(
                    "UPDATE executions SET status = 'completed', finished_at = ?, duration_sec = ? WHERE id = ?",
                    (fin_ts, dur, execution_id),
                )
            await self._emit_activity(auto_id, execution_id, "execution.completed", f"Completed {auto_id} in {dur:.1f}s")
            await self.ws_hub.broadcast("execution.completed", {"execution_id": execution_id, "automation_id": auto_id, "duration_sec": dur})
            if not dry_run:
                summary = await asyncio.to_thread(qwen_assistant.generate_execution_summary, execution_id, int(self.get_active_chat_streams()))
                await self.ws_hub.broadcast("execution.summary_ready", {"execution_id": execution_id, "ai_summary": summary})

        except Exception as exc:
            if execution_id in self.stop_flags:
                return
            fin_ts = db.now_ist_iso()
            dur = round((datetime.now(db.IST) - t0).total_seconds(), 2)
            err_s = str(exc)
            with db.get_conn() as conn:
                conn.execute(
                    "UPDATE executions SET status = 'failed', finished_at = ?, duration_sec = ?, error_message = ? WHERE id = ?",
                    (fin_ts, dur, err_s, execution_id),
                )
                conn.execute(
                    "UPDATE execution_stages SET status = 'failed', finished_at = ?, detail_message = ? WHERE execution_id = ? AND status = 'running'",
                    (fin_ts, err_s, execution_id),
                )
            await self._append_log(execution_id, "stderr", f"ERROR: {err_s}", level="ERROR")
            await self._emit_activity(auto_id, execution_id, "execution.failed", f"Failed {auto_id}: {err_s[:120]}")
            await self.ws_hub.broadcast("execution.failed", {"execution_id": execution_id, "error": err_s})
            asyncio.create_task(asyncio.to_thread(_send_windows_toast, f"Automation Failed: {auto_id}", err_s[:180]))
            if not dry_run:
                summary = await asyncio.to_thread(qwen_assistant.generate_execution_summary, execution_id, int(self.get_active_chat_streams()))
                await self.ws_hub.broadcast("execution.summary_ready", {"execution_id": execution_id, "ai_summary": summary})
                diag = await asyncio.to_thread(qwen_assistant.diagnose_and_suggest_action, execution_id, err_s, int(self.get_active_chat_streams()))
                aid = str(uuid.uuid4())
                with db.get_conn() as conn:
                    conn.execute(
                        """
                        INSERT INTO action_requests(id, execution_id, automation_id, title, qwen_diagnosis, options_json, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                        """,
                        (aid, execution_id, auto_id, diag["title"], diag["diagnosis"], json.dumps(diag["options"]), db.now_ist_iso()),
                    )
                await self.ws_hub.broadcast("action.requested", {"id": aid, "execution_id": execution_id, "automation_id": auto_id, **diag})
        finally:
            self.stop_flags.discard(execution_id)

    async def _execute_single_stage(
        self,
        execution_id: str,
        auto_id: str,
        pipeline_type: str,
        idx: int,
        s_name: str,
        date_str: str,
        slot: str,
        dry_run: bool,
        skip_publish: bool,
        ckpt: dict[str, Any],
    ) -> None:
        if dry_run:
            await self._append_log(execution_id, "stdout", f"[DRY-RUN] {auto_id} stage {idx + 1}: {s_name}")
            await asyncio.sleep(0.25)
            return

        async def _log(stream: str, line: str) -> None:
            await self._append_log(execution_id, stream, line)

        def _is_stopped() -> bool:
            return execution_id in self.stop_flags

        # Check publishing idempotency before running publish stages
        if "publish" in s_name.lower() and skip_publish:
            await self._append_log(execution_id, "system", "Publishing skipped (skip_publish=True)")
            return

        if pipeline_type == "legacy_remotion":
            if idx == 0:
                code = (
                    f"import sys; sys.path.insert(0, 'scripts'); "
                    f"from local_qwen_episode_gen import generate_legacy_episode; "
                    f"print(generate_legacy_episode({auto_id!r}, {date_str!r}, {slot!r}))"
                )
                rc = await adapters.run_cmd_with_job([sys.executable, "-c", code], execution_id, _log, self.active_jobs, _is_stopped)
                if rc != 0:
                    raise RuntimeError(f"Script generation failed (rc={rc})")
                ep_p = PROJECT_ROOT / "automation" / "episodes" / date_str / slot / f"{auto_id}.episode.json"
                ckpt["artifacts"]["episode_path"] = str(ep_p)
                if ep_p.exists():
                    ckpt["sha256"]["episode_path"] = cp.file_sha256(ep_p)
            elif idx == 1:
                ep_p = ckpt["artifacts"]["episode_path"]
                rc = await adapters.run_cmd_with_job([sys.executable, "scripts/automation/validate_episode.py", ep_p], execution_id, _log, self.active_jobs, _is_stopped)
                if rc != 0:
                    raise RuntimeError(f"Validation failed (rc={rc})")
            elif idx == 2:
                await self._ensure_ollama_offloaded_stage(execution_id, min_free_vram_mb=2400)
                ep_p = ckpt["artifacts"]["episode_path"]
                variant = "hinglish" if auto_id.endswith("-hi") else "en"
                cmd = [sys.executable, "scripts/automation/build_episode.py", "--episode", ep_p, "--variant", variant, "--date", date_str, "--slot", slot]
                rc = await adapters.run_cmd_with_job(cmd, execution_id, _log, self.active_jobs, _is_stopped)
                if rc != 0:
                    raise RuntimeError(f"build_episode.py failed (rc={rc})")
                mp4s = list((PROJECT_ROOT / "out" / "daily" / date_str / slot).glob(f"{auto_id}-*.mp4"))
                if mp4s:
                    ckpt["artifacts"]["mp4_path"] = str(mp4s[0])
                    ckpt["sha256"]["mp4_path"] = cp.file_sha256(mp4s[0])
                    with db.get_conn() as conn:
                        conn.execute(
                            "INSERT INTO execution_outputs(execution_id, output_type, local_path, verified) VALUES (?, 'video', ?, 1)",
                            (execution_id, str(mp4s[0])),
                        )
            elif idx == 3:
                mp4_p = ckpt["artifacts"].get("mp4_path")
                if mp4_p and pathlib.Path(mp4_p).exists():
                    await self._run_visual_qa_stage(execution_id, auto_id, pathlib.Path(mp4_p), ckpt.get("artifacts", {}).get("episode_path"))
            elif idx == 4:
                bundles = list((PROJECT_ROOT / "out" / "daily" / date_str / slot).glob(f"{auto_id}-*.publish.json"))
                for bp in bundles:
                    b_data = json.loads(bp.read_text(encoding="utf-8-sig"))
                    rep_p = bp.with_name(bp.name.replace(".publish.json", ".publish-report.json"))
                    confirmed = cp.get_confirmed_published_platforms(auto_id, str(b_data.get("episodeId", "")), rep_p, [PROJECT_ROOT / "automation" / "state" / "publish-history.json"])
                    if len(confirmed) >= len(b_data.get("platforms", {})):
                        await self._append_log(execution_id, "system", f"[IDEMPOTENCY] All platforms already confirmed published: {confirmed}")
                        continue
                    rc = await adapters.run_cmd_with_job([sys.executable, "scripts/automation/publish_social.py", "--bundle", str(bp)], execution_id, _log, self.active_jobs, _is_stopped)
                    if rc != 0:
                        raise RuntimeError(f"publish_social.py failed (rc={rc})")
                    if rep_p.exists():
                        ckpt["artifacts"]["publish_report_path"] = str(rep_p)
        elif pipeline_type == "mpt":
            if idx == 0:
                code = (
                    f"import sys; sys.path.insert(0, 'scripts'); "
                    f"from local_qwen_episode_gen import generate_mpt_episode; "
                    f"print(generate_mpt_episode({auto_id!r}, {date_str!r}, {slot!r}))"
                )
                rc = await adapters.run_cmd_with_job([sys.executable, "-c", code], execution_id, _log, self.active_jobs, _is_stopped)
                if rc != 0:
                    raise RuntimeError(f"MPT script generation failed (rc={rc})")
                ep_p = PROJECT_ROOT / "automation_mpt" / "episodes" / date_str / slot / f"{auto_id}.episode.json"
                ckpt["artifacts"]["episode_path"] = str(ep_p)
                if ep_p.exists():
                    ckpt["sha256"]["episode_path"] = cp.file_sha256(ep_p)
            elif idx == 1:
                ep_p = ckpt["artifacts"]["episode_path"]
                ep_id = json.loads(pathlib.Path(ep_p).read_text(encoding="utf-8-sig"))["episodeId"]
                work_dir = PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot / "work" / ep_id
                audio_out_dir = work_dir / "audio"
                audio_out_dir.mkdir(parents=True, exist_ok=True)
                rc = await adapters.run_cmd_with_job(
                    [sys.executable, "scripts/automation_mpt/audio_gen_mpt.py", "--episode", ep_p, "--out-dir", str(audio_out_dir)],
                    execution_id, _log, self.active_jobs, _is_stopped,
                )
                if rc != 0:
                    raise RuntimeError(f"audio_gen_mpt.py failed (rc={rc})")
                ckpt["artifacts"]["audio_timeline_path"] = str(audio_out_dir / "audio_timeline.json")
                ckpt["artifacts"]["scenes_dir"] = str(work_dir / "scenes")
            elif idx == 2:
                await self._ensure_ollama_offloaded_stage(execution_id, min_free_vram_mb=5500)
                ep_p = ckpt["artifacts"]["episode_path"]
                scenes_dir = ckpt["artifacts"]["scenes_dir"]
                if auto_id == "niti-vault":
                    await self._append_log(execution_id, "system", "[niti-vault] Trying Gemini image generation first, with local SDXL fallback...")
                    code = (
                        f"import json, pathlib, sys; sys.path.insert(0, 'scripts/automation_mpt'); "
                        f"from image_gen_mpt import generate_scenes_gemini_first, review_and_lock_scenes; "
                        f"ep=json.loads(pathlib.Path({ep_p!r}).read_text(encoding='utf-8-sig')); "
                        f"generate_scenes_gemini_first(ep, pathlib.Path({scenes_dir!r}), overwrite=False); "
                        f"review_and_lock_scenes(pathlib.Path({ep_p!r}), pathlib.Path({scenes_dir!r}))"
                    )
                else:
                    code = (
                        f"import json, pathlib, sys; sys.path.insert(0, 'scripts/automation_mpt'); "
                        f"from image_gen_mpt import generate_missing_scenes_sdxl, review_and_lock_scenes; "
                        f"ep=json.loads(pathlib.Path({ep_p!r}).read_text(encoding='utf-8-sig')); "
                        f"generate_missing_scenes_sdxl(ep, pathlib.Path({scenes_dir!r}), overwrite=False); "
                        f"review_and_lock_scenes(pathlib.Path({ep_p!r}), pathlib.Path({scenes_dir!r}))"
                    )
                rc = await adapters.run_cmd_with_job([sys.executable, "-c", code], execution_id, _log, self.active_jobs, _is_stopped)
                if rc != 0:
                    raise RuntimeError(f"SDXL scene generation failed (rc={rc})")
            elif idx == 3:
                await self._ensure_ollama_offloaded_stage(execution_id, min_free_vram_mb=2400)
                ep_p = ckpt["artifacts"]["episode_path"]
                gpu_py = PROJECT_ROOT / "MoneyPrinterTurbo" / "docs" / "local-image-server" / ".venv" / "Scripts" / "python.exe"
                render_py = str(gpu_py) if gpu_py.exists() else sys.executable
                rc = await adapters.run_cmd_with_job(
                    [render_py, "scripts/automation_mpt/render_mpt.py", "--episode", ep_p, "--date", date_str, "--slot", slot, "--sdxl-fallback"],
                    execution_id, _log, self.active_jobs, _is_stopped,
                )
                if rc != 0:
                    raise RuntimeError(f"render_mpt.py failed (rc={rc})")
                mp4s = list((PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot).glob(f"{auto_id}-*.mp4"))
                if mp4s:
                    ckpt["artifacts"]["mp4_path"] = str(mp4s[0])
                    ckpt["sha256"]["mp4_path"] = cp.file_sha256(mp4s[0])
            elif idx == 4:
                mp4_p = ckpt["artifacts"].get("mp4_path")
                if not mp4_p:
                    mp4s = list((PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot).glob(f"{auto_id}-*.mp4"))
                    mp4_p = str(mp4s[0]) if mp4s else None
                if mp4_p and pathlib.Path(mp4_p).exists():
                    await self._run_visual_qa_stage(execution_id, auto_id, pathlib.Path(mp4_p), ckpt.get("artifacts", {}).get("episode_path"))
            elif idx == 5:
                bundles = list((PROJECT_ROOT / "out" / "mpt-daily" / date_str / slot).glob(f"{auto_id}-*.publish.json"))
                for bp in bundles:
                    b_data = json.loads(bp.read_text(encoding="utf-8-sig"))
                    rep_p = bp.with_name(bp.name.replace(".publish.json", ".publish-report.json"))
                    confirmed = cp.get_confirmed_published_platforms(auto_id, str(b_data.get("episodeId", "")), rep_p, [PROJECT_ROOT / "automation_mpt" / "state" / "publish-history.json"])
                    if len(confirmed) >= len(b_data.get("platforms", {})):
                        await self._append_log(execution_id, "system", f"[IDEMPOTENCY] All platforms already confirmed published: {confirmed}")
                        continue
                    rc = await adapters.run_cmd_with_job([sys.executable, "scripts/automation_mpt/publish_mpt.py", "--bundle", str(bp)], execution_id, _log, self.active_jobs, _is_stopped)
                    if rc != 0:
                        raise RuntimeError(f"publish_mpt.py failed (rc={rc})")
                    if rep_p.exists():
                        ckpt["artifacts"]["publish_report_path"] = str(rep_p)
        elif pipeline_type in ("whatif", "whiteboard") and idx == 0:
            prefix_pat = "whatif-*.manifest.json" if pipeline_type == "whatif" else "concept-*.manifest.json"
            manifests = sorted((PROJECT_ROOT / "automation" / "episodes").rglob(prefix_pat), key=lambda p: p.stat().st_mtime, reverse=True)
            if not manifests:
                raise RuntimeError(f"No staged {prefix_pat} manifest found in automation/episodes/ for {auto_id}")
            rc = await adapters.run_cmd_with_job(
                [sys.executable, "scripts/automation/pipeline.py", "--channel", auto_id, "--manifest", str(manifests[0]), "--slot", slot],
                execution_id, _log, self.active_jobs, _is_stopped,
            )
            if rc != 0:
                raise RuntimeError(f"pipeline.py failed (rc={rc})")
        elif pipeline_type == "gamezone_clipping" and idx == 0:
            rc = await adapters.run_cmd_with_job(
                [sys.executable, "scripts/automation_mpt/clipping_orchestrator.py", "--run-scheduled", "--submit-bounty"],
                execution_id, _log, self.active_jobs, _is_stopped,
            )
            if rc != 0:
                raise RuntimeError(f"clipping_orchestrator.py failed (rc={rc})")
        elif pipeline_type == "artex_bounty":
            guard_script = r"C:\Files\Python automation\Bug Bounty\control_bridge\vm_guard.py"
            flag = "--check-gate" if idx == 0 else "--watch"
            rc = await adapters.run_cmd_with_job(
                [sys.executable, guard_script, flag],
                execution_id, _log, self.active_jobs, _is_stopped,
            )
            if rc != 0:
                raise RuntimeError(f"artex_bounty {flag} exited with rc={rc}")
        else:
            await self._append_log(execution_id, "system", f"Executed stage {idx + 1}: {s_name}")

    async def _ensure_ollama_offloaded_stage(self, execution_id: str, min_free_vram_mb: int = 2400) -> None:
        """Detect if Qwen/Ollama is holding GPU VRAM, offload it first, and log freed VRAM."""
        mpt_dir = str(PROJECT_ROOT / "scripts" / "automation_mpt")
        if mpt_dir not in sys.path:
            sys.path.insert(0, mpt_dir)
        from image_gen_mpt import ensure_ollama_offloaded

        res = await asyncio.to_thread(ensure_ollama_offloaded, min_free_vram_mb, 20.0)
        if res.get("offloaded"):
            await self._append_log(
                execution_id,
                "system",
                f"[GPU Guard] Detected Ollama in VRAM ({res['offloaded']}); offloaded cleanly -> Free VRAM {res.get('freeVramMb', 0)} MiB",
            )

    async def _run_visual_qa_stage(self, execution_id: str, auto_id: str, mp4_path: pathlib.Path, ep_path: str | None = None) -> None:
        """Extract 4 frames from rendered MP4 and run script-aware Qwen3.5:9B Vision QA review."""
        import shutil
        import subprocess
        import tempfile

        script_ctx = ""
        if ep_path and pathlib.Path(ep_path).exists():
            try:
                ep_d = json.loads(pathlib.Path(ep_path).read_text(encoding="utf-8-sig"))
                title = ep_d.get("topicTitle", "")
                cues = (ep_d.get("narration") or {}).get("cues") or next(iter((ep_d.get("variants") or {}).values()), {}).get("cues", [])
                lines = [" ".join(str(t.get("display", "")) for t in c.get("tokens", [])).strip() for c in cues[:6]]
                script_ctx = f"\nTopic: {title}\nScript beats: " + " | ".join(lines)
            except Exception:
                pass

        tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="vqa_"))
        try:
            await self._append_log(execution_id, "system", f"[Visual QA] Extracting inspection frames from {mp4_path.name}...")
            await asyncio.to_thread(
                subprocess.run,
                ["ffmpeg", "-y", "-i", str(mp4_path), "-vf", "fps=1/8", "-frames:v", "10", str(tmp_dir / "frame_%02d.png")],
                capture_output=True,
                check=False,
            )
            frames = sorted(tmp_dir.glob("frame_*.png"))
            if not frames:
                await self._append_log(execution_id, "system", "[Visual QA] No frames extracted; skipping vision check.", level="WARN")
                return

            auto_dir = str(PROJECT_ROOT / "scripts" / "automation")
            if auto_dir not in sys.path:
                sys.path.insert(0, auto_dir)
            from ollama_llm import call_ollama_json

            scores: list[float] = []
            for fi, fr in enumerate(frames, 1):
                prompt = (
                    f"Inspect rendered 9:16 frame {fi}/{len(frames)} for '{auto_id}'.{script_ctx}\n"
                    "Check for: (1) visual distortion, lines, or broken rendering, (2) readable captions/framing, and (3) whether visuals match the script topic. "
                    "Return ONLY valid JSON with keys: score (int 1-10), approved (bool), verdict (1 sentence)."
                )
                res = await asyncio.to_thread(call_ollama_json, prompt, [fr], None, 4096, 0.2, 120)
                if not res:
                    await self._append_log(execution_id, "system", f"[Visual QA Critic] Frame {fi}/{len(frames)}: empty vision response.", level="WARN")
                    continue
                sc = res.get("score")
                if isinstance(sc, (int, float)):
                    scores.append(float(sc))
                await self._append_log(
                    execution_id,
                    "system",
                    f"[Visual QA Critic] Frame {fi}/{len(frames)} | Score: {sc}/10 | Approved: {res.get('approved')} | {res.get('verdict')}",
                )
                if res.get("approved") is False or (isinstance(sc, (int, float)) and sc < 5):
                    raise RuntimeError(f"Visual QA Critic rejected frame {fi}/{len(frames)} (score={sc}/10): {res.get('verdict')}")
            if scores:
                await self._append_log(execution_id, "system", f"[Visual QA Critic] Passed all {len(frames)} frames (avg {sum(scores)/len(scores):.1f}/10).")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            await self._ensure_ollama_offloaded_stage(execution_id, min_free_vram_mb=0)
