#!/usr/bin/env python3
"""SQLite database layer with versioned migrations, 9-channel seeding, restart recovery, and export."""

from __future__ import annotations

import csv
import io
import json
import pathlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "control_centre" / "data"
DB_PATH = DATA_DIR / "control_centre.db"
MIGRATIONS_DIR = pathlib.Path(__file__).resolve().parent / "migrations"
IST = timezone(timedelta(hours=5, minutes=30))


def now_ist_iso() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


def compute_next_run_ist(schedule_items: list[dict[str, str]], now: datetime | None = None) -> str | None:
    if not schedule_items:
        return None
    ref = now or datetime.now(IST)
    candidates: list[datetime] = []
    for item in schedule_items:
        t_str = str(item.get("time", "")).strip()
        if ":" not in t_str:
            continue
        hh, mm = map(int, t_str.split(":", 1))
        cand = ref.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if cand <= ref:
            cand += timedelta(days=1)
        candidates.append(cand)
    return min(candidates).isoformat(timespec="seconds") if candidates else None


SEED_AUTOMATIONS: list[dict[str, Any]] = [
    {
        "id": "curiosity-en",
        "name": "ThrillQuestX Shorts",
        "group_name": "Legacy Remotion",
        "description": "English curiosity Shorts (Qwen3.5:9B script, Kokoro am_michael voice, Remotion render, YT/IG/FB upload).",
        "pipeline_type": "legacy_remotion",
        "enabled": 1,
        "schedule": [{"time": "09:00", "slot": "morning"}, {"time": "18:00", "slot": "evening"}],
        "requires_gpu": 0,
        "priority": 2,
    },
    {
        "id": "curiosity-hi",
        "name": "ThrillQuestx Hindi",
        "group_name": "Legacy Remotion",
        "description": "Hinglish curiosity Shorts (Qwen3.5:9B script, EdgeTTS voice, Remotion render, YT/IG/FB upload).",
        "pipeline_type": "legacy_remotion",
        "enabled": 1,
        "schedule": [{"time": "09:20", "slot": "morning"}, {"time": "18:20", "slot": "evening"}],
        "requires_gpu": 0,
        "priority": 2,
    },
    {
        "id": "mythology-hi",
        "name": "Trinetra Tales (YodhaSpirit)",
        "group_name": "Legacy Remotion",
        "description": "Hinglish Ramayana/Mahabharata/Vedas Shorts (Qwen3.5:9B script, Remotion render, YT/IG/FB upload).",
        "pipeline_type": "legacy_remotion",
        "enabled": 1,
        "schedule": [{"time": "09:40", "slot": "morning"}, {"time": "18:40", "slot": "evening"}],
        "requires_gpu": 0,
        "priority": 2,
    },
    {
        "id": "whatif-verse",
        "name": "WhatIf Verse",
        "group_name": "WhatIf & Whiteboard",
        "description": "Hypothetical science animation Shorts via WhatIf Remotion studio pipeline.",
        "pipeline_type": "whatif",
        "enabled": 1,
        "schedule": [{"time": "19:15", "slot": "evening"}],
        "requires_gpu": 0,
        "priority": 2,
    },
    {
        "id": "draw-the-concept",
        "name": "Draw The Concept",
        "group_name": "WhatIf & Whiteboard",
        "description": "Mental models & cognitive bias whiteboard sketch Shorts pipeline.",
        "pipeline_type": "whiteboard",
        "enabled": 1,
        "schedule": [{"time": "19:35", "slot": "evening"}],
        "requires_gpu": 0,
        "priority": 2,
    },
    {
        "id": "cold-case-history",
        "name": "Cold Case History",
        "group_name": "MPT Parallax",
        "description": "Forensics, disasters & survival Shorts using SDXL RealVisXL + 2.5D depth parallax + Kokoro am_michael.",
        "pipeline_type": "mpt",
        "enabled": 1,
        "schedule": [{"time": "07:30", "slot": "morning"}, {"time": "15:15", "slot": "evening"}],
        "requires_gpu": 1,
        "priority": 1,
    },
    {
        "id": "hidden-ledger",
        "name": "Hidden Ledger",
        "group_name": "MPT Parallax",
        "description": "Money psychology & behavioral economics Shorts using SDXL + glass HUD widgets + Kokoro am_michael.",
        "pipeline_type": "mpt",
        "enabled": 1,
        "schedule": [{"time": "10:15", "slot": "morning"}, {"time": "17:00", "slot": "evening"}],
        "requires_gpu": 1,
        "priority": 1,
    },
    {
        "id": "niti-vault",
        "name": "Niti Vault",
        "group_name": "MPT Parallax",
        "description": "Chanakya Niti & strategy Shorts (Hinglish/EN) using SDXL/Gemini scenes + 2.5D depth parallax.",
        "pipeline_type": "mpt",
        "enabled": 1,
        "schedule": [{"time": "04:30", "slot": "morning"}, {"time": "13:00", "slot": "evening"}],
        "requires_gpu": 1,
        "priority": 1,
    },
    {
        "id": "gamezone-brief",
        "name": "GameZone Brief",
        "group_name": "GameZone Clipping",
        "description": "Autonomous stream viral peak detection, Whisper transcription, FFmpeg split-screen & YT/IG/FB upload.",
        "pipeline_type": "gamezone_clipping",
        "enabled": 1,
        "schedule": [
            {"time": "05:30", "slot": "clip-1"},
            {"time": "12:00", "slot": "clip-2"},
            {"time": "22:30", "slot": "clip-3"},
        ],
        "requires_gpu": 1,
        "priority": 3,
    },
    {
        "id": "bug-bounty-hunter",
        "name": "ARTEX Bug Bounty (Option C)",
        "group_name": "Security Automation",
        "description": "Native ARTEX inside Kali VM + Windows Ollama (qwen35-artex) gated by host idle & RAM/VRAM checks.",
        "pipeline_type": "artex_bounty",
        "enabled": 0,
        "schedule": [{"time": "03:15", "slot": "off-peak"}],
        "requires_gpu": 1,
        "priority": 4,
    },
]

DEFAULT_SETTINGS: dict[str, Any] = {
    "timezone": "Asia/Kolkata",
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_default_model": "qwen3.5:9b",
    "max_concurrent_gpu": 1,
    "max_concurrent_total": 3,
    "min_free_vram_sdxl_mb": 5200,
    "min_free_vram_qwen_mb": 5000,
    "min_free_vram_whisper_mb": 1800,
    "auto_unload_idle_ollama": True,
    "log_retention_days": 2,
    "log_max_lines_per_execution": 5000,
    "media_retention_days": 2,
}


@contextmanager
def get_conn(db_path: pathlib.Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def run_migrations(db_path: pathlib.Path = DB_PATH) -> list[str]:
    applied: list[str] = []
    with get_conn(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        existing = {
            row["version"] for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
        }
        for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
            ver = sql_file.stem
            if ver in existing:
                continue
            sql = sql_file.read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.execute(
                "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                (ver, now_ist_iso()),
            )
            applied.append(ver)
    return applied


def seed_defaults(db_path: pathlib.Path = DB_PATH) -> None:
    ts = now_ist_iso()
    with get_conn(db_path) as conn:
        for auto in SEED_AUTOMATIONS:
            sched_json = json.dumps(auto["schedule"])
            next_run = compute_next_run_ist(auto["schedule"])
            conn.execute(
                """
                INSERT OR IGNORE INTO automations
                (id, name, group_name, description, pipeline_type, enabled, schedule_json,
                 missed_run_policy, requires_gpu, priority, next_run_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'skip', ?, ?, ?, ?)
                """,
                (
                    auto["id"],
                    auto["name"],
                    auto["group_name"],
                    auto["description"],
                    auto["pipeline_type"],
                    auto["enabled"],
                    sched_json,
                    auto["requires_gpu"],
                    auto["priority"],
                    next_run,
                    ts,
                ),
            )
        for k, v in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                (k, json.dumps(v), ts),
            )


def reconcile_orphaned_executions(db_path: pathlib.Path = DB_PATH) -> list[str]:
    """Reconcile executions left in 'running' state after an unexpected backend exit."""
    ts = now_ist_iso()
    reconciled: list[str] = []
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, automation_id, started_at, checkpoint_json FROM executions WHERE status = 'running'"
        ).fetchall()
        for row in rows:
            eid = row["id"]
            reconciled.append(eid)
            err_msg = "Backend terminated unexpectedly during execution (reconciled on startup)."
            conn.execute(
                """
                UPDATE executions
                SET status = 'failed', finished_at = ?, error_message = ?, job_handle_pid = NULL
                WHERE id = ?
                """,
                (ts, err_msg, eid),
            )
            conn.execute(
                """
                UPDATE execution_stages
                SET status = 'failed', finished_at = ?, detail_message = COALESCE(detail_message, ?)
                WHERE execution_id = ? AND status = 'running'
                """,
                (ts, err_msg, eid),
            )
            conn.execute(
                """
                INSERT INTO activity_feed(ts, automation_id, execution_id, event_type, summary)
                VALUES (?, ?, ?, 'execution.reconciled', ?)
                """,
                (ts, row["automation_id"], eid, f"{row['automation_id']} orphaned run reconciled as failed on startup"),
            )
    return reconciled


def prune_old_logs(db_path: pathlib.Path = DB_PATH) -> dict[str, int]:
    """Prune >N-day verbose logs, activity_feed, and old workspace media/episode dirs, then compact SQLite."""
    import shutil
    import time

    with get_conn(db_path) as conn:
        s_row = conn.execute("SELECT value_json FROM settings WHERE key = 'log_retention_days'").fetchone()
        days = int(json.loads(s_row["value_json"])) if s_row else 2
        m_row = conn.execute("SELECT value_json FROM settings WHERE key = 'media_retention_days'").fetchone()
        media_days = int(json.loads(m_row["value_json"])) if m_row else days
        cutoff_iso = (datetime.now(IST) - timedelta(days=days)).isoformat(timespec="seconds")
        c1 = conn.execute("DELETE FROM execution_logs WHERE ts < ?", (cutoff_iso,)).rowcount
        c2 = conn.execute("DELETE FROM activity_feed WHERE ts < ?", (cutoff_iso,)).rowcount

    if c1 or c2:
        try:
            with get_conn(db_path) as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.execute("VACUUM;")
        except Exception:
            pass

    cutoff_date = (datetime.now(IST) - timedelta(days=media_days)).strftime("%Y-%m-%d")
    cutoff_epoch = time.time() - (media_days * 86400)
    dirs_removed = 0
    files_removed = 0

    for base in (
        PROJECT_ROOT / "out" / "daily",
        PROJECT_ROOT / "out" / "mpt-daily",
        PROJECT_ROOT / "automation" / "episodes",
        PROJECT_ROOT / "automation_mpt" / "episodes",
    ):
        if not base.exists():
            continue
        for child in list(base.iterdir()):
            if child.is_dir() and len(child.name) == 10 and child.name < cutoff_date:
                try:
                    datetime.strptime(child.name, "%Y-%m-%d")
                    shutil.rmtree(child, ignore_errors=True)
                    dirs_removed += 1
                except ValueError:
                    pass

    for file_dir in (
        PROJECT_ROOT / "out" / "clipping",
        PROJECT_ROOT / "control_centre" / "data" / "logs",
    ):
        if not file_dir.exists():
            continue
        for p in list(file_dir.rglob("*")):
            if p.is_file() and p.name != "control_centre.log" and p.stat().st_mtime < cutoff_epoch:
                try:
                    p.unlink(missing_ok=True)
                    files_removed += 1
                except Exception:
                    pass

    return {
        "deleted_log_rows": c1,
        "deleted_activity_rows": c2,
        "removed_date_dirs": dirs_removed,
        "removed_old_files": files_removed,
    }


def init_db(db_path: pathlib.Path = DB_PATH) -> dict[str, Any]:
    applied = run_migrations(db_path)
    seed_defaults(db_path)
    reconciled = reconcile_orphaned_executions(db_path)
    return {"migrations_applied": applied, "reconciled_executions": reconciled}


def list_automations(db_path: pathlib.Path = DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM automations ORDER BY group_name, priority, id").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["enabled"] = bool(d["enabled"])
            d["requires_gpu"] = bool(d["requires_gpu"])
            d["schedule"] = json.loads(d.pop("schedule_json"))
            latest = conn.execute(
                """
                SELECT id, status, started_at, finished_at, duration_sec
                FROM executions WHERE automation_id = ?
                ORDER BY COALESCE(started_at, '') DESC, rowid DESC LIMIT 1
                """,
                (d["id"],),
            ).fetchone()
            last_ok = conn.execute(
                """
                SELECT finished_at, duration_sec
                FROM executions WHERE automation_id = ? AND status = 'completed'
                ORDER BY COALESCE(finished_at, '') DESC, rowid DESC LIMIT 1
                """,
                (d["id"],),
            ).fetchone()
            d["latest_execution"] = dict(latest) if latest else None
            d["last_success_at"] = last_ok["finished_at"] if last_ok else None
            out.append(d)
        return out


def update_automation(
    automation_id: str,
    enabled: bool | None = None,
    schedule: list[dict[str, str]] | None = None,
    missed_run_policy: str | None = None,
    db_path: pathlib.Path = DB_PATH,
) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        cur_row = conn.execute("SELECT * FROM automations WHERE id = ?", (automation_id,)).fetchone()
        if not cur_row:
            return None
        new_enabled = int(enabled) if enabled is not None else cur_row["enabled"]
        new_sched = json.dumps(schedule) if schedule is not None else cur_row["schedule_json"]
        new_next = compute_next_run_ist(json.loads(new_sched))
        new_policy = missed_run_policy or cur_row["missed_run_policy"]
        conn.execute(
            """
            UPDATE automations
            SET enabled = ?, schedule_json = ?, next_run_at = ?, missed_run_policy = ?
            WHERE id = ?
            """,
            (new_enabled, new_sched, new_next, new_policy, automation_id),
        )
    return next((a for a in list_automations(db_path) if a["id"] == automation_id), None)


def toggle_group(group_name: str, enabled: bool, db_path: pathlib.Path = DB_PATH) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "UPDATE automations SET enabled = ? WHERE group_name = ?",
            (int(enabled), group_name),
        )
        return cur.rowcount


def list_executions(
    automation_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    db_path: pathlib.Path = DB_PATH,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if automation_id:
        clauses.append("automation_id = ?")
        params.append(automation_id)
    if status:
        clauses.append("status = ?")
        params.append(status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(500, limit)))
    with get_conn(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM executions {where} ORDER BY COALESCE(started_at, '') DESC, rowid DESC LIMIT ?",
            params,
        ).fetchall()
        return [dict(r) for r in rows]


def get_execution_detail(execution_id: str, db_path: pathlib.Path = DB_PATH) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM executions WHERE id = ?", (execution_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["stages"] = [
            dict(s)
            for s in conn.execute(
                "SELECT * FROM execution_stages WHERE execution_id = ? ORDER BY stage_index",
                (execution_id,),
            ).fetchall()
        ]
        d["outputs"] = [
            dict(o)
            for o in conn.execute(
                "SELECT * FROM execution_outputs WHERE execution_id = ? ORDER BY id",
                (execution_id,),
            ).fetchall()
        ]
        d["logs"] = [
            dict(lg)
            for lg in conn.execute(
                "SELECT * FROM execution_logs WHERE execution_id = ? ORDER BY id DESC LIMIT 500",
                (execution_id,),
            ).fetchall()
        ][::-1]
        return d


def export_executions(fmt: str = "json", db_path: pathlib.Path = DB_PATH) -> str:
    rows = list_executions(limit=500, db_path=db_path)
    if fmt == "csv":
        buf = io.StringIO()
        fields = [
            "id", "automation_id", "trigger_type", "schedule_date", "slot",
            "status", "started_at", "finished_at", "duration_sec", "error_message",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        return buf.getvalue()
    return json.dumps({"exported_at": now_ist_iso(), "count": len(rows), "executions": rows}, indent=2)


def get_settings(db_path: pathlib.Path = DB_PATH) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT key, value_json FROM settings").fetchall()
        return {r["key"]: json.loads(r["value_json"]) for r in rows}


def update_settings(updates: dict[str, Any], db_path: pathlib.Path = DB_PATH) -> dict[str, Any]:
    ts = now_ist_iso()
    with get_conn(db_path) as conn:
        for k, v in updates.items():
            conn.execute(
                """
                INSERT INTO settings(key, value_json, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
                """,
                (k, json.dumps(v), ts),
            )
    return get_settings(db_path)


def get_activity_feed(limit: int = 50, db_path: pathlib.Path = DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM activity_feed ORDER BY id DESC LIMIT ?",
            (max(1, min(200, limit)),),
        ).fetchall()
        return [dict(r) for r in rows]
