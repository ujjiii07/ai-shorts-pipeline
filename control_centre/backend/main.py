#!/usr/bin/env python3
"""Local Automation Control Centre — Phase 1 FastAPI Backend (127.0.0.1:8787)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import pathlib
import sys
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

_BACKEND_DIR = pathlib.Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import db  # noqa: E402
from metrics import collect_system_metrics  # noqa: E402
import qwen_assistant  # noqa: E402
import qwen_chat  # noqa: E402
from queue_manager import DuplicateExecutionError, ExecutionQueueManager  # noqa: E402
from scheduler import PersistentScheduler  # noqa: E402
from ws_hub import WebSocketHub  # noqa: E402

PROJECT_ROOT = _BACKEND_DIR.parent.parent
LOG_DIR = PROJECT_ROOT / "control_centre" / "data" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("control_centre")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _fh = RotatingFileHandler(LOG_DIR / "control_centre.log", maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
    _fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_fh)

ws_hub = WebSocketHub()
_ACTIVE_CHAT_STREAMS = 0
queue_mgr = ExecutionQueueManager(ws_hub, lambda: _ACTIVE_CHAT_STREAMS)
scheduler = PersistentScheduler(queue_mgr)


def _load_env_keys() -> dict[str, str]:
    env_path = PROJECT_ROOT / ".env"
    vals: dict[str, str] = {}
    if not env_path.exists():
        return vals
    for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


async def _metrics_broadcaster() -> None:
    while True:
        try:
            snap = await asyncio.to_thread(collect_system_metrics, _ACTIVE_CHAT_STREAMS)
            await ws_hub.broadcast("metrics.tick", snap)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Metrics tick error: %s", exc)
        await asyncio.sleep(2.0)


async def _retention_loop() -> None:
    while True:
        await asyncio.sleep(6 * 3600)
        try:
            res = await asyncio.to_thread(db.prune_old_logs)
            logger.info("Periodic 2-day retention cleanup: %s", res)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Periodic retention cleanup error: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_info = db.init_db()
    pruned = db.prune_old_logs()
    logger.info("Control Centre initialized: %s | pruned=%s", init_info, pruned)
    queue_mgr.start()
    scheduler.start()
    task = asyncio.create_task(_metrics_broadcaster())
    ret_task = asyncio.create_task(_retention_loop())
    try:
        yield
    finally:
        task.cancel()
        ret_task.cancel()
        await scheduler.stop()
        await queue_mgr.stop_dispatcher()
        for t in (task, ret_task):
            try:
                await t
            except asyncio.CancelledError:
                pass


app = FastAPI(title="Local Automation Control Centre", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8787"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AutomationPatch(BaseModel):
    enabled: bool | None = None
    schedule: list[dict[str, str]] | None = None
    missed_run_policy: str | None = None


class GroupToggle(BaseModel):
    enabled: bool


class RunRequest(BaseModel):
    slot: str | None = None
    dry_run: bool = False
    skip_publish: bool = False


class AskRequest(BaseModel):
    question: str
    execution_id: str | None = None


class ChatConvCreate(BaseModel):
    title: str = "New Chat"
    model: str | None = None
    language_mode: str = "en"
    system_prompt: str = ""
    params: dict[str, Any] | None = None


class ChatConvPatch(BaseModel):
    title: str | None = None
    model: str | None = None
    language_mode: str | None = None
    system_prompt: str | None = None
    params: dict[str, Any] | None = None


class ChatMsgRequest(BaseModel):
    content: str


class ActionResolveRequest(BaseModel):
    decision: str = "approved"
    chosen_option: str = ""
    user_reply: str = ""


@app.get("/api/health")
async def api_health() -> dict[str, Any]:
    return {"status": "ok", "phase": 1, "db_path": str(db.DB_PATH)}


@app.get("/api/automations")
async def api_list_automations() -> dict[str, Any]:
    items = db.list_automations()
    return {"count": len(items), "automations": items}


@app.patch("/api/automations/{automation_id}")
async def api_patch_automation(automation_id: str, body: AutomationPatch) -> dict[str, Any]:
    updated = db.update_automation(
        automation_id,
        enabled=body.enabled,
        schedule=body.schedule,
        missed_run_policy=body.missed_run_policy,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Automation {automation_id!r} not found")
    await ws_hub.broadcast("automation.updated", updated)
    return updated


@app.post("/api/automations/group/{group_name}/toggle")
async def api_toggle_group(group_name: str, body: GroupToggle) -> dict[str, Any]:
    count = db.toggle_group(group_name, body.enabled)
    if count == 0:
        raise HTTPException(status_code=404, detail=f"Group {group_name!r} not found")
    return {"group_name": group_name, "enabled": body.enabled, "updated_count": count}


@app.get("/api/queue")
async def api_queue() -> dict[str, Any]:
    return queue_mgr.get_queue_snapshot()


@app.post("/api/automations/{automation_id}/run")
async def api_run_automation(automation_id: str, body: RunRequest | None = None) -> dict[str, Any]:
    req = body or RunRequest()
    try:
        return queue_mgr.enqueue(
            automation_id=automation_id,
            trigger_type="manual",
            slot=req.slot,
            dry_run=req.dry_run,
            skip_publish=req.skip_publish,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except DuplicateExecutionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/executions/{execution_id}/pause")
async def api_pause_execution(execution_id: str) -> dict[str, Any]:
    try:
        return await queue_mgr.request_pause(execution_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Execution not found")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/executions/{execution_id}/force-suspend")
async def api_force_suspend_execution(execution_id: str) -> dict[str, Any]:
    try:
        return await queue_mgr.force_suspend(execution_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Execution not found")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/executions/{execution_id}/resume")
async def api_resume_execution(execution_id: str) -> dict[str, Any]:
    try:
        return await queue_mgr.resume(execution_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Execution not found")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/executions/{execution_id}/stop")
async def api_stop_execution(execution_id: str) -> dict[str, Any]:
    try:
        return await queue_mgr.stop(execution_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Execution not found")


@app.get("/api/executions/{execution_id}/logs")
async def api_get_execution_logs(execution_id: str, limit: int = Query(500, ge=1, le=5000)) -> dict[str, Any]:
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM execution_logs WHERE execution_id = ? ORDER BY id DESC LIMIT ?",
            (execution_id, limit),
        ).fetchall()
    return {"logs": [dict(r) for r in reversed(rows)]}


@app.get("/api/executions")
async def api_list_executions(
    automation_id: str | None = None,
    status: str | None = None,
    limit: int = Query(50, ge=1, le=500),
) -> dict[str, Any]:
    rows = db.list_executions(automation_id=automation_id, status=status, limit=limit)
    return {"count": len(rows), "executions": rows}


@app.get("/api/executions/export")
async def api_export_executions(format: str = Query("json", pattern="^(json|csv)$")) -> PlainTextResponse:
    content = db.export_executions(fmt=format)
    media = "text/csv" if format == "csv" else "application/json"
    return PlainTextResponse(content=content, media_type=media)


@app.get("/api/executions/{execution_id}")
async def api_get_execution(execution_id: str) -> dict[str, Any]:
    detail = db.get_execution_detail(execution_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Execution {execution_id!r} not found")
    return detail


@app.get("/api/activity")
async def api_activity(limit: int = Query(50, ge=1, le=200)) -> dict[str, Any]:
    return {"items": db.get_activity_feed(limit=limit)}


@app.post("/api/assistant/ask")
async def api_assistant_ask(body: AskRequest) -> dict[str, Any]:
    return await asyncio.to_thread(qwen_assistant.ask_about_executions, body.question, _ACTIVE_CHAT_STREAMS, body.execution_id)


@app.get("/api/actions")
async def api_list_actions(status: str = "pending") -> dict[str, Any]:
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM action_requests WHERE status = ? ORDER BY created_at DESC LIMIT 50",
            (status,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["options"] = json.loads(d.pop("options_json") or "[]")
            out.append(d)
        return {"actions": out}


@app.post("/api/actions/{action_id}/resolve")
async def api_resolve_action(action_id: str, body: ActionResolveRequest) -> dict[str, Any]:
    ts = db.now_ist_iso()
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM action_requests WHERE id = ?", (action_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Action request not found")
        conn.execute(
            """
            UPDATE action_requests
            SET status = ?, chosen_option = ?, user_reply = ?, resolved_at = ?
            WHERE id = ?
            """,
            (body.decision, body.chosen_option, body.user_reply, ts, action_id),
        )
        conn.execute(
            "INSERT INTO activity_feed(ts, automation_id, execution_id, event_type, summary) VALUES (?, ?, ?, 'action.resolved', ?)",
            (ts, row["automation_id"], row["execution_id"], f"User resolved '{row['title']}': {body.chosen_option or body.decision}"),
        )

    triggered = None
    opt = (body.chosen_option or "").lower()
    if body.decision == "approved":
        if "retry" in opt:
            try:
                triggered = queue_mgr.enqueue(automation_id=row["automation_id"], trigger_type="manual")
            except DuplicateExecutionError:
                pass
        elif "resume" in opt:
            with db.get_conn() as conn:
                conn.execute("UPDATE executions SET status = 'paused' WHERE id = ? AND status = 'failed'", (row["execution_id"],))
            try:
                triggered = await queue_mgr.resume(row["execution_id"])
            except Exception:
                pass

    await ws_hub.broadcast("action.resolved", {"id": action_id, "decision": body.decision, "chosen_option": body.chosen_option})
    return {"resolved": True, "id": action_id, "triggered_execution": triggered}


@app.get("/api/ollama/tags")
async def api_ollama_tags() -> dict[str, Any]:
    return {"models": await asyncio.to_thread(qwen_chat.list_installed_models)}


@app.get("/api/chat/conversations")
async def api_chat_list() -> dict[str, Any]:
    return {"conversations": qwen_chat.list_conversations()}


@app.post("/api/chat/conversations")
async def api_chat_create(body: ChatConvCreate | None = None) -> dict[str, Any]:
    b = body or ChatConvCreate()
    return qwen_chat.create_conversation(
        title=b.title,
        model=b.model,
        language_mode=b.language_mode,
        system_prompt=b.system_prompt,
        params=b.params,
    )


@app.get("/api/chat/conversations/{conversation_id}")
async def api_chat_get(conversation_id: str) -> dict[str, Any]:
    conv = qwen_chat.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@app.patch("/api/chat/conversations/{conversation_id}")
async def api_chat_patch(conversation_id: str, body: ChatConvPatch) -> dict[str, Any]:
    conv = qwen_chat.update_conversation(
        conversation_id,
        title=body.title,
        model=body.model,
        language_mode=body.language_mode,
        system_prompt=body.system_prompt,
        params=body.params,
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@app.delete("/api/chat/conversations/{conversation_id}")
async def api_chat_delete(conversation_id: str) -> dict[str, Any]:
    if not qwen_chat.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "id": conversation_id}


@app.post("/api/chat/conversations/{conversation_id}/messages/stream")
async def api_chat_stream(conversation_id: str, body: ChatMsgRequest) -> StreamingResponse:
    if not qwen_chat.get_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")

    def _on_start() -> None:
        global _ACTIVE_CHAT_STREAMS
        _ACTIVE_CHAT_STREAMS += 1

    def _on_end() -> None:
        global _ACTIVE_CHAT_STREAMS
        _ACTIVE_CHAT_STREAMS = max(0, _ACTIVE_CHAT_STREAMS - 1)

    return StreamingResponse(
        qwen_chat.stream_chat_message(conversation_id, body.content, _on_start, _on_end),
        media_type="text/event-stream",
    )


@app.get("/api/system/metrics")
async def api_system_metrics() -> dict[str, Any]:
    return await asyncio.to_thread(collect_system_metrics, _ACTIVE_CHAT_STREAMS)


class StagedVideoActionRequest(BaseModel):
    rel_path: str
    action: str  # approve | reject | recreate
    automation_id: str | None = None


def _ensure_staged_reviews_table(conn: Any) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS staged_video_reviews (
            rel_path TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )


@app.get("/api/staged-videos")
async def api_staged_videos() -> dict[str, Any]:
    """List rendered .mp4 videos yet to be uploaded (excludes already-published & sample folders)."""
    from datetime import datetime, timedelta, timezone
    from urllib.parse import quote

    ist = timezone(timedelta(hours=5, minutes=30))
    out_root = (PROJECT_ROOT / "out").resolve()
    staged_dirs = [out_root / "daily", out_root / "mpt-daily", out_root / "mpt", out_root / "clips"]
    autos = {a["id"]: a for a in db.list_automations()}

    with db.get_conn() as conn:
        _ensure_staged_reviews_table(conn)
        rows = conn.execute(
            """
            SELECT eo.local_path, eo.execution_id, e.automation_id, e.status, e.finished_at
            FROM execution_outputs eo
            JOIN executions e ON e.id = eo.execution_id
            WHERE eo.output_type = 'video'
            ORDER BY eo.id DESC
            """
        ).fetchall()
        rev_rows = conn.execute("SELECT rel_path, status FROM staged_video_reviews").fetchall()
    by_path = {str(pathlib.Path(r["local_path"]).resolve()): dict(r) for r in rows if r["local_path"]}
    reviews = {r["rel_path"]: r["status"] for r in rev_rows}

    videos: list[dict[str, Any]] = []
    mp4s: list[pathlib.Path] = []
    for sd in staged_dirs:
        if sd.exists():
            mp4s.extend(
                p for p in sd.rglob("*.mp4")
                if p.is_file() and ".part" not in p.name and "_tmp" not in p.name.lower()
            )
    mp4s.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    for p in mp4s[:60]:
        rel = p.relative_to(out_root).as_posix()
        meta = by_path.get(str(p.resolve()), {})
        exec_status = meta.get("status")
        pub_report = p.with_suffix(".publish-report.json")
        if exec_status == "completed" or pub_report.exists():
            continue

        st = p.stat()
        auto_id = meta.get("automation_id")
        if not auto_id:
            for aid in autos:
                if p.name.startswith(aid):
                    auto_id = aid
                    break
        auto = autos.get(auto_id or "", {})
        next_run = auto.get("next_run_at")
        if next_run:
            try:
                dt = datetime.fromisoformat(next_run.replace("Z", "+00:00")).astimezone(ist)
                status_label = f"Staged for upload at {dt.strftime('%I:%M %p IST')}"
            except Exception:
                status_label = "Ready to be uploaded"
        else:
            status_label = "Ready to be uploaded"

        videos.append({
            "id": rel,
            "filename": p.name,
            "rel_path": rel,
            "size_mb": round(st.st_size / (1024 * 1024), 2),
            "created_at": datetime.fromtimestamp(st.st_mtime, tz=ist).isoformat(),
            "automation_id": auto_id or "unknown",
            "channel_name": auto.get("display_name") or auto_id or "Generated Video",
            "execution_id": meta.get("execution_id"),
            "status_label": status_label,
            "approval_status": reviews.get(rel, "auto_approved"),
            "stream_url": f"/api/staged-videos/stream?rel_path={quote(rel)}",
        })
    return {"videos": videos}


@app.post("/api/staged-videos/action")
async def api_staged_video_action(req: StagedVideoActionRequest) -> dict[str, Any]:
    """Approve, reject, or reject & recreate a staged video."""
    from datetime import datetime, timezone

    action = req.action.strip().lower()
    if action not in ("approve", "reject", "recreate"):
        raise HTTPException(status_code=400, detail="action must be approve, reject, or recreate")

    out_root = (PROJECT_ROOT / "out").resolve()
    target = (out_root / req.rel_path).resolve()
    if out_root not in target.parents:
        raise HTTPException(status_code=400, detail="Invalid rel_path")

    now = datetime.now(timezone.utc).isoformat()
    new_status = "approved" if action == "approve" else "rejected"
    with db.get_conn() as conn:
        _ensure_staged_reviews_table(conn)
        conn.execute(
            """
            INSERT INTO staged_video_reviews(rel_path, status, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(rel_path) DO UPDATE SET status=excluded.status, updated_at=excluded.updated_at
            """,
            (req.rel_path, new_status, now),
        )

    queued_exec = None
    if action == "recreate":
        if target.exists() and target.is_file():
            target.unlink()
        auto_id = req.automation_id
        if not auto_id or auto_id == "unknown":
            autos = {a["id"]: a for a in db.list_automations()}
            for aid in autos:
                if target.name.startswith(aid):
                    auto_id = aid
                    break
        if auto_id and auto_id != "unknown":
            try:
                queued_exec = queue_mgr.enqueue(automation_id=auto_id, trigger_type="manual")
            except DuplicateExecutionError as exc:
                raise HTTPException(status_code=409, detail=str(exc))

    return {"status": new_status, "recreated": action == "recreate", "execution": queued_exec}


@app.get("/api/staged-videos/stream")
async def api_stream_staged_video(rel_path: str = Query(...)) -> FileResponse:
    """Safely stream a staged .mp4 file from out/ for in-browser preview."""
    out_root = (PROJECT_ROOT / "out").resolve()
    target = (out_root / rel_path).resolve()
    if out_root not in target.parents or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(target, media_type="video/mp4", filename=target.name)


@app.get("/api/recent-uploads")
async def api_recent_uploads(hours: int = 24) -> dict[str, Any]:
    """Return recently published video links from the last N hours (auto-expires from view after N hours)."""
    from datetime import datetime, timedelta, timezone

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    cutoff = now_ist - timedelta(hours=max(1, min(hours, 168)))
    cutoff_date = cutoff.strftime("%Y-%m-%d")

    grouped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for hp in (
        PROJECT_ROOT / "automation" / "state" / "publish-history.json",
        PROJECT_ROOT / "automation_mpt" / "state" / "publish-history.json",
    ):
        if not hp.exists():
            continue
        try:
            data = json.loads(hp.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        for item in data.get("uploads", []):
            ch = str(item.get("channelId") or "")
            plat = str(item.get("platform") or "").lower()
            rid = str(item.get("remoteId") or "").strip()
            ep_id = str(item.get("episodeId") or "")
            dt_str = str(item.get("publishedAt") or "")
            d_str = str(item.get("date") or "")
            slot = str(item.get("slot") or "")
            if not (ch and plat and rid):
                continue

            if dt_str:
                try:
                    dt_parsed = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                    if dt_parsed.tzinfo is None:
                        dt_parsed = dt_parsed.replace(tzinfo=ist)
                    if dt_parsed < cutoff:
                        continue
                    sort_ts = dt_parsed.isoformat()
                except Exception:
                    if d_str < cutoff_date:
                        continue
                    sort_ts = d_str
            else:
                if not d_str or d_str < cutoff_date:
                    continue
                sort_ts = d_str

            url = None
            if plat == "youtube":
                url = f"https://youtube.com/shorts/{rid}"
            elif plat == "facebook":
                url = f"https://www.facebook.com/reel/{rid}"
            elif plat == "instagram":
                url = f"https://www.instagram.com/reel/{rid}/" if not rid.isdigit() else "https://www.instagram.com/"

            key = (ch, d_str, slot, ep_id)
            grp = grouped.setdefault(
                key,
                {
                    "id": f"{ch}:{d_str}:{slot}:{ep_id}",
                    "channel_id": ch,
                    "episode_id": ep_id,
                    "date": d_str,
                    "slot": slot,
                    "published_at": sort_ts,
                    "links": {},
                },
            )
            if sort_ts > grp["published_at"]:
                grp["published_at"] = sort_ts
            grp["links"][plat] = {"remote_id": rid, "url": url}

    items = sorted(grouped.values(), key=lambda x: x["published_at"], reverse=True)
    return {"uploads": items[:30], "window_hours": hours}


@app.get("/api/settings")
async def api_get_settings() -> dict[str, Any]:
    return db.get_settings()


@app.patch("/api/settings")
async def api_patch_settings(updates: dict[str, Any]) -> dict[str, Any]:
    return db.update_settings(updates)


@app.get("/api/credentials/health")
async def api_credentials_health() -> dict[str, Any]:
    """Return boolean credential readiness only — never expose raw secrets."""
    env = _load_env_keys()
    merged = {**env, **os.environ}
    has_yt_client = bool(merged.get("YT_CLIENT_ID") and merged.get("YT_CLIENT_SECRET"))

    prefixes = {
        "curiosity-en": "CURIOSITY_EN",
        "curiosity-hi": "CURIOSITY_HI",
        "mythology-hi": "MYTHOLOGY_HI",
        "whatif-verse": "WHATIF_VERSE",
        "draw-the-concept": "DRAW_THE_CONCEPT",
        "cold-case-history": "COLD_CASE",
        "hidden-ledger": "HIDDEN_LEDGER",
        "niti-vault": "NITI_VAULT",
        "gamezone-brief": "GAMEZONE",
    }
    channels: dict[str, Any] = {}
    for cid, pref in prefixes.items():
        channels[cid] = {
            "youtube_ready": has_yt_client and bool(merged.get(f"YT_REFRESH_TOKEN_{pref}")),
            "instagram_ready": bool(merged.get(f"IG_USER_ID_{pref}") and merged.get(f"IG_ACCESS_TOKEN_{pref}")),
            "facebook_ready": bool(merged.get(f"FB_PAGE_ID_{pref}") and merged.get(f"FB_PAGE_TOKEN_{pref}")),
        }
    return {"has_youtube_oauth_client": has_yt_client, "channels": channels}


@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket) -> None:
    await ws_hub.connect(websocket)
    try:
        snap = await asyncio.to_thread(collect_system_metrics, _ACTIVE_CHAT_STREAMS)
        await websocket.send_json({"type": "metrics.tick", "payload": snap})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_hub.disconnect(websocket)
    except Exception:
        await ws_hub.disconnect(websocket)


FRONTEND_DIST = PROJECT_ROOT / "control_centre" / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not found")
        target = FRONTEND_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8787)
