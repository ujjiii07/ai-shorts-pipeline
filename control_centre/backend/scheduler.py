#!/usr/bin/env python3
"""Persistent Asia/Kolkata scheduler with sleep/wake missed-run handling & duplicate slot guard."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta
from typing import Any

import db
from queue_manager import DuplicateExecutionError, ExecutionQueueManager


def evaluate_due_automations(now_ist: datetime, db_path=db.DB_PATH) -> list[dict[str, Any]]:
    """Evaluate which enabled automations have due slots at `now_ist` respecting missed_run_policy."""
    due: list[dict[str, Any]] = []
    today_str = now_ist.strftime("%Y-%m-%d")

    with db.get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM automations WHERE enabled = 1").fetchall()
        for r in rows:
            sched = json.loads(r["schedule_json"])
            policy = r["missed_run_policy"] or "skip"
            next_run_raw = r["next_run_at"]
            if not next_run_raw:
                nxt = db.compute_next_run_ist(sched, now_ist)
                conn.execute("UPDATE automations SET next_run_at = ? WHERE id = ?", (nxt, r["id"]))
                continue

            next_dt = datetime.fromisoformat(next_run_raw)
            if now_ist < next_dt:
                continue

            # Determine which slot `next_dt` corresponds to
            hhmm = next_dt.strftime("%H:%M")
            slot_name = next((s.get("slot", "default") for s in sched if s.get("time") == hhmm), "default")
            lag_sec = (now_ist - next_dt).total_seconds()

            # Prevent flooding outdated backlog after Windows sleep/restart
            should_fire = False
            if lag_sec <= 300:
                should_fire = True
            elif policy == "run_once_if_within_2h" and lag_sec <= 7200:
                should_fire = True

            # Always advance next_run_at strictly past now_ist so missed runs don't loop
            new_next = db.compute_next_run_ist(sched, now_ist)
            conn.execute("UPDATE automations SET next_run_at = ? WHERE id = ?", (new_next, r["id"]))

            if should_fire:
                already = conn.execute(
                    """
                    SELECT 1 FROM executions
                    WHERE automation_id = ? AND trigger_type = 'scheduled' AND schedule_date = ? AND slot = ?
                    """,
                    (r["id"], today_str, slot_name),
                ).fetchone()
                if not already:
                    due.append(
                        {
                            "automation_id": r["id"],
                            "schedule_date": today_str,
                            "slot": slot_name,
                        }
                    )
    return due


class PersistentScheduler:
    def __init__(self, queue_mgr: ExecutionQueueManager) -> None:
        self.queue_mgr = queue_mgr
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._tick_loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _tick_loop(self) -> None:
        while True:
            try:
                now_ist = datetime.now(db.IST)
                due_list = await asyncio.to_thread(evaluate_due_automations, now_ist)
                for item in due_list:
                    try:
                        self.queue_mgr.enqueue(
                            automation_id=item["automation_id"],
                            trigger_type="scheduled",
                            slot=item["slot"],
                            schedule_date=item["schedule_date"],
                        )
                    except DuplicateExecutionError:
                        pass
            except asyncio.CancelledError:
                raise
            except Exception:
                pass
            await asyncio.sleep(15.0)
