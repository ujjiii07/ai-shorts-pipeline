#!/usr/bin/env python3
"""Authorize a YouTube channel via OAuth 2.0 and store YT_REFRESH_TOKEN_<CHANNEL> safely in .env."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from publish_social import PROJECT_ROOT, load_dotenv

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def upsert_env_var(env_path: pathlib.Path, key: str, value: str) -> None:
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    replaced = False
    out: list[str] = []
    for line in lines:
        if line.strip().startswith(f"{key}="):
            out.append(f"{key}={value}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f"{key}={value}")
    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Authorize a YouTube channel and save refresh token to .env")
    channels_cfg = json.loads(
        (PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8")
    )["channels"]

    parser.add_argument(
        "--channel",
        default="curiosity-en",
        choices=list(channels_cfg.keys()),
        help="Target channel id from automation/config/channels.json",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Local OAuth callback port (default: 8080)",
    )
    args = parser.parse_args()

    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path)

    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        print("ERROR: YT_CLIENT_ID and YT_CLIENT_SECRET must be set in .env", file=sys.stderr)
        raise SystemExit(1)

    channels_cfg = json.loads(
        (PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8")
    )["channels"]
    ch = channels_cfg[args.channel]
    env_key = f"YT_REFRESH_TOKEN_{ch['envPrefix']}"

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [f"http://localhost:{args.port}/", "http://localhost"],
        }
    }

    print(f"Opening browser to authorize YouTube channel for '{args.channel}' ({ch.get('displayName')})...")
    expected_name = ch.get("youtubeChannelName", ch.get("displayName"))
    expected_handle = ch.get("youtubeHandle", "")
    hint = f"{expected_name} ({expected_handle})" if expected_handle else expected_name
    print(f"When Google asks which account/channel to select, pick: {hint}")
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)
    creds = flow.run_local_server(
        port=args.port,
        prompt="consent select_account",
        access_type="offline",
    )

    if not creds.refresh_token:
        print(
            "ERROR: Google did not return a refresh_token. Revoke previous app access in Google Account Security and retry.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    if items:
        snippet = items[0].get("snippet", {})
        ch_title = snippet.get("title", "Unknown")
        ch_handle = snippet.get("customUrl", "")
        ch_id = items[0].get("id", "Unknown")
        print(f"Authorized YouTube Channel: {ch_title} {ch_handle} (ID: {ch_id})".strip())
        if expected_handle and ch_handle and expected_handle.lower() != ch_handle.lower():
            print(
                f"WARNING: Expected handle {expected_handle}, but authorized {ch_handle}. Re-run with --channel {args.channel} if you picked a different channel.",
                file=sys.stderr,
            )
    else:
        print("Authorized Google account (no channel metadata returned).")

    upsert_env_var(env_path, env_key, creds.refresh_token)
    print(f"Saved {env_key} cleanly to .env (token not printed for safety).")


if __name__ == "__main__":
    main()
