#!/usr/bin/env python3
"""Dedicated ChatGPT/Gemini-style Local Qwen Chat backend (SSE streaming + persistent SQLite threads)."""

from __future__ import annotations

import json
import uuid
from typing import Any, AsyncIterator, Callable

import httpx

import db

LANGUAGE_SYSTEM_PROMPTS = {
    "en": "You are Qwen, a helpful, concise, local AI assistant. Format code clearly in fenced markdown blocks.",
    "hinglish": (
        "You are Qwen, a helpful local AI assistant fluent in natural Hinglish (Hindi written in Roman script mixed with English) "
        "and English. Reply clearly and concisely."
    ),
}


def list_installed_models() -> list[dict[str, Any]]:
    settings = db.get_settings()
    base = str(settings.get("ollama_url", "http://127.0.0.1:11434")).rstrip("/")
    try:
        r = httpx.get(f"{base}/api/tags", timeout=3.0)
        r.raise_for_status()
        models = r.json().get("models", [])
        return [
            {
                "name": m.get("name"),
                "size_gb": round(float(m.get("size", 0)) / (1024 ** 3), 2),
                "modified_at": m.get("modified_at"),
            }
            for m in models
        ]
    except Exception:
        return []


def list_conversations() -> list[dict[str, Any]]:
    with db.get_conn() as conn:
        rows = conn.execute("SELECT * FROM chat_conversations ORDER BY updated_at DESC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["params"] = json.loads(d.pop("params_json") or "{}")
            out.append(d)
        return out


def create_conversation(
    title: str = "New Chat",
    model: str | None = None,
    language_mode: str = "en",
    system_prompt: str = "",
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    settings = db.get_settings()
    mdl = model or str(settings.get("ollama_default_model", "qwen3.5:9b"))
    cid = str(uuid.uuid4())
    ts = db.now_ist_iso()
    merged_params = {"num_ctx": 6144, "temperature": 0.6, "top_p": 0.9, "think": False}
    if params:
        merged_params.update(params)
    with db.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO chat_conversations(id, title, model, language_mode, system_prompt, params_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, title, mdl, language_mode, system_prompt, json.dumps(merged_params), ts, ts),
        )
    return get_conversation(cid) or {}


def get_conversation(conversation_id: str) -> dict[str, Any] | None:
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM chat_conversations WHERE id = ?", (conversation_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["params"] = json.loads(d.pop("params_json") or "{}")
        msgs = conn.execute(
            "SELECT * FROM chat_messages WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()
        d["messages"] = [dict(m) for m in msgs]
        return d


def update_conversation(
    conversation_id: str,
    title: str | None = None,
    model: str | None = None,
    language_mode: str | None = None,
    system_prompt: str | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM chat_conversations WHERE id = ?", (conversation_id,)).fetchone()
        if not row:
            return None
        cur_params = json.loads(row["params_json"] or "{}")
        if params:
            cur_params.update(params)
        conn.execute(
            """
            UPDATE chat_conversations
            SET title = ?, model = ?, language_mode = ?, system_prompt = ?, params_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                title if title is not None else row["title"],
                model if model is not None else row["model"],
                language_mode if language_mode is not None else row["language_mode"],
                system_prompt if system_prompt is not None else row["system_prompt"],
                json.dumps(cur_params),
                db.now_ist_iso(),
                conversation_id,
            ),
        )
    return get_conversation(conversation_id)


def delete_conversation(conversation_id: str) -> bool:
    with db.get_conn() as conn:
        cur = conn.execute("DELETE FROM chat_conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0


async def stream_chat_message(
    conversation_id: str,
    user_content: str,
    on_stream_start: Callable[[], None],
    on_stream_end: Callable[[], None],
) -> AsyncIterator[str]:
    conv = get_conversation(conversation_id)
    if not conv:
        raise KeyError(conversation_id)

    ts = db.now_ist_iso()
    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_messages(conversation_id, role, content, model, created_at) VALUES (?, 'user', ?, ?, ?)",
            (conversation_id, user_content, conv["model"], ts),
        )
        # Auto-title first user prompt
        if conv["title"] == "New Chat" and len(conv["messages"]) == 0:
            short_title = user_content.strip().splitlines()[0][:48] or "Chat"
            conn.execute("UPDATE chat_conversations SET title = ?, updated_at = ? WHERE id = ?", (short_title, ts, conversation_id))
        else:
            conn.execute("UPDATE chat_conversations SET updated_at = ? WHERE id = ?", (ts, conversation_id))

    sys_prompt = conv["system_prompt"].strip() or LANGUAGE_SYSTEM_PROMPTS.get(conv["language_mode"], LANGUAGE_SYSTEM_PROMPTS["en"])
    history_msgs: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    for m in conv["messages"][-24:]:
        history_msgs.append({"role": m["role"], "content": m["content"]})
    history_msgs.append({"role": "user", "content": user_content})

    settings = db.get_settings()
    base = str(settings.get("ollama_url", "http://127.0.0.1:11434")).rstrip("/")
    params = conv.get("params", {})

    payload = {
        "model": conv["model"],
        "messages": history_msgs,
        "stream": True,
        "think": bool(params.get("think", False)),
        "options": {
            "num_ctx": int(params.get("num_ctx", 6144)),
            "temperature": float(params.get("temperature", 0.6)),
            "top_p": float(params.get("top_p", 0.9)),
        },
    }

    full_reply: list[str] = []
    eval_stats: dict[str, Any] = {}
    on_stream_start()
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            async with client.stream("POST", f"{base}/api/chat", json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    delta = chunk.get("message", {}).get("content", "")
                    if delta:
                        full_reply.append(delta)
                        yield f"data: {json.dumps({'delta': delta})}\n\n"
                    if chunk.get("done"):
                        eval_stats = {
                            "eval_count": chunk.get("eval_count"),
                            "eval_duration": chunk.get("eval_duration"),
                        }
                        break

        assistant_text = "".join(full_reply)
        with db.get_conn() as conn:
            conn.execute(
                "INSERT INTO chat_messages(conversation_id, role, content, model, eval_stats_json, created_at) VALUES (?, 'assistant', ?, ?, ?, ?)",
                (conversation_id, assistant_text, conv["model"], json.dumps(eval_stats), db.now_ist_iso()),
            )
            conn.execute("UPDATE chat_conversations SET updated_at = ? WHERE id = ?", (db.now_ist_iso(), conversation_id))
        yield f"data: {json.dumps({'done': True, 'eval_stats': eval_stats})}\n\n"
    finally:
        on_stream_end()
