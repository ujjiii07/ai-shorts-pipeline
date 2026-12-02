#!/usr/bin/env python3
"""Grounded Qwen3.5:9B Execution Summary Generator & 'Ask Qwen About Executions' Assistant."""

from __future__ import annotations

import json
from typing import Any

import requests

import db


def _ollama_chat_sync(
    messages: list[dict[str, str]],
    model: str,
    ollama_url: str,
    keep_alive: int | str = 0,
    num_ctx: int = 6144,
    temperature: float = 0.2,
) -> str:
    base = ollama_url.rstrip("/")
    resp = requests.post(
        f"{base}/api/chat",
        json={
            "model": model,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": keep_alive,
            "options": {"num_ctx": num_ctx, "num_predict": 1024, "temperature": temperature},
        },
        timeout=120,
    )
    resp.raise_for_status()
    return (resp.json().get("message", {}).get("content") or "").strip()


def generate_execution_summary(execution_id: str, active_chat_streams: int = 0) -> str:
    """Generate a strictly grounded natural-language summary for a completed/failed/stopped execution."""
    detail = db.get_execution_detail(execution_id)
    if not detail:
        raise KeyError(execution_id)

    settings = db.get_settings()
    model = str(settings.get("ollama_default_model", "qwen3.5:9b"))
    ollama_url = str(settings.get("ollama_url", "http://127.0.0.1:11434"))
    keep_alive: int | str = "5m" if active_chat_streams > 0 else 0

    context = {
        "automation_id": detail["automation_id"],
        "status": detail["status"],
        "started_at": detail["started_at"],
        "finished_at": detail["finished_at"],
        "duration_sec": detail["duration_sec"],
        "error_message": detail["error_message"],
        "stages": [
            {"stage": s["stage_name"], "status": s["status"], "detail": s["detail_message"]}
            for s in detail.get("stages", [])
        ],
        "outputs": detail.get("outputs", []),
        "log_tail": [lg["message"] for lg in detail.get("logs", [])[-25:]],
    }

    prompt = (
        "You are an operations reporting assistant. Summarize this automation execution concisely.\n"
        "STRICT GROUNDING RULE: Only state facts explicitly confirmed in the JSON below. "
        "NEVER claim an upload, render, or stage succeeded unless its status is 'completed' or verified in outputs. "
        "If status is 'failed' or 'stopped', clearly state where it failed/stopped and whether manual intervention is needed.\n\n"
        f"Execution Data:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
    )

    try:
        summary = _ollama_chat_sync(
            [{"role": "user", "content": prompt}],
            model=model,
            ollama_url=ollama_url,
            keep_alive=keep_alive,
        )
    except Exception as exc:
        summary = f"Execution {detail['status']} (AI summary unavailable: {exc})."

    with db.get_conn() as conn:
        conn.execute("UPDATE executions SET ai_summary = ? WHERE id = ?", (summary, execution_id))
    return summary


def ask_about_executions(
    question: str,
    active_chat_streams: int = 0,
    execution_id: str | None = None,
) -> dict[str, Any]:
    """Answer natural-language questions grounded in SQLite execution history & logs."""
    settings = db.get_settings()
    model = str(settings.get("ollama_default_model", "qwen3.5:9b"))
    ollama_url = str(settings.get("ollama_url", "http://127.0.0.1:11434"))
    keep_alive: int | str = "5m" if active_chat_streams > 0 else 0

    enriched = []
    if execution_id:
        det = db.get_execution_detail(execution_id)
        if det:
            enriched.append(
                {
                    "id": det["id"],
                    "automation_id": det["automation_id"],
                    "status": det["status"],
                    "slot": det["slot"],
                    "started_at": det["started_at"],
                    "finished_at": det["finished_at"],
                    "error_message": det["error_message"],
                    "stages": [(s["stage_name"], s["status"], s["detail_message"]) for s in det.get("stages", [])],
                    "outputs": det.get("outputs", []),
                    "ai_summary": det.get("ai_summary"),
                    "log_tail": [lg["message"] for lg in det.get("logs", [])[-60:]],
                }
            )
    else:
        recent = db.list_executions(limit=8)
        for ex in recent:
            det = db.get_execution_detail(ex["id"])
            if not det:
                continue
            enriched.append(
                {
                    "id": det["id"],
                    "automation_id": det["automation_id"],
                    "status": det["status"],
                    "slot": det["slot"],
                    "started_at": det["started_at"],
                    "finished_at": det["finished_at"],
                    "error_message": det["error_message"],
                    "stages": [(s["stage_name"], s["status"]) for s in det.get("stages", [])],
                    "recent_errors": [lg["message"] for lg in det.get("logs", []) if lg["level"] in ("ERROR", "WARN")][-3:],
                }
            )

    prompt = (
        "You are the Control Centre Execution Analyst. Answer the user's question concisely using ONLY the SQLite execution history below. "
        "Cite exact automation IDs, timestamps, and error messages. If no relevant execution exists, say so plainly.\n\n"
        f"Executions:\n{json.dumps(enriched, ensure_ascii=False)}\n\n"
        f"User Question: {question}"
    )

    answer = _ollama_chat_sync(
        [{"role": "user", "content": prompt}],
        model=model,
        ollama_url=ollama_url,
        keep_alive=keep_alive,
        num_ctx=4096,
    )
    return {"question": question, "answer": answer, "model": model, "executions_inspected": len(enriched)}


def diagnose_and_suggest_action(execution_id: str, error_msg: str, active_chat_streams: int = 0) -> dict[str, Any]:
    """Ask Qwen to diagnose a failure/stall and propose actionable options for user approval."""
    detail = db.get_execution_detail(execution_id)
    if not detail:
        return {"title": "Execution failed", "diagnosis": error_msg, "options": ["Retry", "Dismiss"]}

    settings = db.get_settings()
    model = str(settings.get("ollama_default_model", "qwen3.5:9b"))
    ollama_url = str(settings.get("ollama_url", "http://127.0.0.1:11434"))
    keep_alive: int | str = "5m" if active_chat_streams > 0 else 0
    log_tail = [lg["message"] for lg in detail.get("logs", [])[-30:]]

    prompt = (
        "An automation failed. Return ONLY valid JSON with keys:\n"
        "- title (short <= 10 words)\n"
        "- diagnosis (2-3 sentences explaining root cause and what to do)\n"
        "- options (array of 2-3 short choices from: 'Retry', 'Resume from checkpoint', 'Dismiss')\n\n"
        f"Automation: {detail['automation_id']}\nError: {error_msg}\nLast logs:\n" + "\n".join(log_tail)
    )
    try:
        resp = requests.post(
            f"{ollama_url.rstrip('/')}/api/chat",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "format": "json",
                "stream": False,
                "think": False,
                "keep_alive": keep_alive,
                "options": {"num_ctx": 4096, "num_predict": 512, "temperature": 0.2},
            },
            timeout=90,
        )
        resp.raise_for_status()
        parsed = json.loads((resp.json().get("message", {}).get("content") or "{}").strip())
        return {
            "title": str(parsed.get("title") or f"{detail['automation_id']} needs attention"),
            "diagnosis": str(parsed.get("diagnosis") or error_msg),
            "options": parsed.get("options") if isinstance(parsed.get("options"), list) and parsed.get("options") else ["Retry", "Resume from checkpoint", "Dismiss"],
        }
    except Exception:
        return {
            "title": f"{detail['automation_id']} failed",
            "diagnosis": error_msg,
            "options": ["Retry", "Resume from checkpoint", "Dismiss"],
        }
