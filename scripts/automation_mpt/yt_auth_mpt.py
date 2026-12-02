#!/usr/bin/env python3
"""Authorize the 3 new YouTube channels using the shared YT_CLIENT_ID and YT_CLIENT_SECRET in .env."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Any

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
CHANNELS_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "channels_mpt.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def load_dotenv(env_path: pathlib.Path = PROJECT_ROOT / ".env") -> dict[str, str]:
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        loaded[key] = val
        os.environ.setdefault(key, val)
    return loaded


def upsert_env_var(env_path: pathlib.Path, key: str, value: str) -> None:
    lines = env_path.read_text(encoding="utf-8-sig").splitlines() if env_path.exists() else []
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


def load_channels_cfg() -> dict[str, Any]:
    return json.loads(CHANNELS_PATH.read_text(encoding="utf-8-sig"))["channels"]


def print_status(channels_cfg: dict[str, Any]) -> None:
    has_client = bool(os.environ.get("YT_CLIENT_ID", "").strip()) and bool(
        os.environ.get("YT_CLIENT_SECRET", "").strip()
    )
    out: dict[str, Any] = {"sharedYtClientConfigured": has_client, "channels": {}}
    for cid, ch in channels_cfg.items():
        pref = ch["envPrefix"]
        key = f"YT_REFRESH_TOKEN_{pref}"
        out["channels"][cid] = {
            "displayName": ch["displayName"],
            "envKey": key,
            "configured": bool(os.environ.get(key, "").strip()),
        }
    print(json.dumps(out, indent=2))


def main() -> None:
    channels_cfg = load_channels_cfg()
    parser = argparse.ArgumentParser(
        description="Authorize a new YouTube channel (Hidden Ledger / Cold Case History / Niti Vault)"
    )
    parser.add_argument(
        "--channel",
        default="hidden-ledger",
        choices=list(channels_cfg.keys()),
        help="Target channel id from automation_mpt/config/channels_mpt.json",
    )
    parser.add_argument("--port", type=int, default=8080, help="Local OAuth callback port (default: 8080)")
    parser.add_argument("--status", action="store_true", help="Print OAuth readiness without opening browser")
    args = parser.parse_args()

    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path)

    if args.status:
        print_status(channels_cfg)
        return

    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        print("ERROR: YT_CLIENT_ID and YT_CLIENT_SECRET must be set in .env", file=sys.stderr)
        raise SystemExit(1)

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

    expected_name = ch.get("youtubeChannelName", ch.get("displayName"))
    expected_handle = ch.get("youtubeHandle", "")
    hint = f"{expected_name} ({expected_handle})" if expected_handle else expected_name
    print(f"Opening browser to authorize '{args.channel}' -> pick YouTube channel: {hint}", flush=True)
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)

    orig_fetch = flow.fetch_token
    def tolerant_fetch(*f_args: Any, **f_kwargs: Any) -> Any:
        flow.oauth2session._state = None
        if hasattr(flow.oauth2session, "_client"):
            flow.oauth2session._client.state = None
        return orig_fetch(*f_args, **f_kwargs)
    flow.fetch_token = tolerant_fetch

    creds = flow.run_local_server(
        port=args.port,
        prompt="consent select_account",
        access_type="offline",
    )

    if not creds.refresh_token:
        print(
            "ERROR: Google did not return a refresh_token. Revoke prior app access in Google Account Security and retry.",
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
        if expected_name and expected_name.lower() not in ch_title.lower():
            print(
                f"WARNING: Selected channel title is {ch_title!r}, expected {expected_name!r}. Re-run if wrong channel picked.",
                file=sys.stderr,
            )
    else:
        print("Authorized Google account (no channel metadata returned).")

    upsert_env_var(env_path, env_key, creds.refresh_token)
    print(f"Saved {env_key} cleanly to .env (secret not printed).")


if __name__ == "__main__":
    main()
