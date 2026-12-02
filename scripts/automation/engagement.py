#!/usr/bin/env python3
"""Post-publish engagement layer for YouTube, Facebook Reels, and Instagram Reels."""

from __future__ import annotations

import os
import random
import time
from typing import Any

import requests


def _env_for_channel(prefix: str, key: str) -> str:
    return os.environ.get(f"{key}_{prefix}", "").strip()


def pick_engagement_comment(
    channel_id: str,
    bundle: dict[str, Any],
    channels_root: dict[str, Any],
) -> str:
    explicit = str(bundle.get("pinnedComment") or "").strip()
    if explicit:
        return explicit
    templates = channels_root.get("pinnedCommentTemplates", {}).get(channel_id, [])
    if isinstance(templates, list) and templates:
        return str(random.choice(templates)).strip()
    return "What do you think? Comment below 👇"


def post_youtube_comment(video_id: str, comment_text: str, prefix: str) -> dict[str, Any]:
    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    refresh_token = _env_for_channel(prefix, "YT_REFRESH_TOKEN")
    if not (client_id and client_secret and refresh_token and video_id):
        return {"status": "skipped_missing_credentials"}

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
    )
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)
    resp = (
        yt.commentThreads()
        .insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "topLevelComment": {"snippet": {"textOriginal": comment_text}},
                }
            },
        )
        .execute()
    )
    return {"status": "commented", "commentId": resp.get("id"), "text": comment_text}


def post_facebook_comment(video_id: str, comment_text: str, prefix: str) -> dict[str, Any]:
    page_token = _env_for_channel(prefix, "FB_PAGE_TOKEN")
    if not (page_token and video_id):
        return {"status": "skipped_missing_credentials"}
    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"
    res = requests.post(
        f"https://graph.facebook.com/{ver}/{video_id}/comments",
        data={"message": comment_text, "access_token": page_token},
        timeout=30,
    ).json()
    if "error" in res:
        err = res["error"]
        msg = str(err.get("message", ""))
        if err.get("code") in (10, 200) or "pages_manage_" in msg or "pages_read_user_content" in msg:
            return {"status": "skipped_permissions", "detail": msg}
        raise RuntimeError(f"FB comment failed: {res}")
    return {"status": "commented", "commentId": res.get("id"), "text": comment_text}


def post_instagram_comment(media_id: str, comment_text: str, prefix: str) -> dict[str, Any]:
    ig_token = _env_for_channel(prefix, "IG_ACCESS_TOKEN")
    if not (ig_token and media_id):
        return {"status": "skipped_missing_credentials"}
    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"
    res = requests.post(
        f"https://graph.facebook.com/{ver}/{media_id}/comments",
        data={"message": comment_text, "access_token": ig_token},
        timeout=30,
    ).json()
    if "error" in res:
        raise RuntimeError(f"IG comment failed: {res}")
    return {"status": "commented", "commentId": res.get("id"), "text": comment_text}


def run_post_publish_engagement(
    platform: str,
    remote_id: str,
    channel_id: str,
    prefix: str,
    bundle: dict[str, Any],
    channels_root: dict[str, Any],
    rules: dict[str, Any],
) -> dict[str, Any]:
    eng = rules.get("engagement", {})
    if not eng or not remote_id:
        return {"status": "skipped"}

    flag_map = {
        "youtube": bool(eng.get("autoPostPinnedComment", False)),
        "facebook": bool(eng.get("autoPostFbComment", False)),
        "instagram": bool(eng.get("autoPostIgComment", False)),
    }
    if not flag_map.get(platform, False):
        return {"status": "disabled"}

    delay_s = min(15.0, max(0.0, float(eng.get("commentDelaySeconds", 5) or 0)))
    if delay_s > 0:
        time.sleep(delay_s)

    comment_text = pick_engagement_comment(channel_id, bundle, channels_root)
    try:
        if platform == "youtube":
            return post_youtube_comment(remote_id, comment_text, prefix)
        if platform == "facebook":
            return post_facebook_comment(remote_id, comment_text, prefix)
        if platform == "instagram":
            return post_instagram_comment(remote_id, comment_text, prefix)
        return {"status": "skipped_unknown_platform"}
    except Exception as exc:
        return {"status": "comment_error", "error": str(exc)}
