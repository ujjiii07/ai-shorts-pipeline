#!/usr/bin/env python3
"""Safely bind Meta Facebook Page IDs, Page Tokens, and IG Business IDs into .env for the 3 new MPT channels."""

from __future__ import annotations

import argparse
import difflib
import getpass
import json
import os
import pathlib
import re
import sys
from datetime import datetime, timezone
from typing import Any

import requests

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from yt_auth_mpt import PROJECT_ROOT, load_channels_cfg, load_dotenv, upsert_env_var


def norm_label(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lstrip("@").lower())


def match_by_name(items: list[dict[str, Any]], key: str, target_name: str) -> dict[str, Any] | None:
    if not items or not target_name:
        return None
    want = norm_label(target_name)
    for item in items:
        if norm_label(item.get(key, "")) == want:
            return item
    scored = [
        (difflib.SequenceMatcher(None, want, norm_label(item.get(key, ""))).ratio(), item)
        for item in items
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    if scored and scored[0][0] >= 0.80:
        return scored[0][1]
    return None


def meta_get(ver: str, edge: str, token: str, params: dict[str, str] | None = None) -> tuple[int, dict[str, Any]]:
    url = f"https://graph.facebook.com/{ver}/{edge.lstrip('/')}"
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=25,
    )
    try:
        data = resp.json()
    except Exception:
        data = {"raw": resp.text[:300]}
    return resp.status_code, data


def collect_meta_inventory(ver: str, token: str) -> tuple[bool, list[dict[str, Any]], list[dict[str, Any]]]:
    page_fields = (
        "id,name,access_token,"
        "instagram_business_account{id,username,name},"
        "connected_instagram_account{id,username,name}"
    )
    acc_code, acc_data = meta_get(ver, "me/accounts", token, {"fields": page_fields, "limit": "100"})
    is_user_token = acc_code == 200 and isinstance(acc_data.get("data"), list)

    pages_by_id: dict[str, dict[str, Any]] = {}
    ig_by_id: dict[str, dict[str, Any]] = {}

    def ingest_page(pg: dict[str, Any]) -> None:
        pid = str(pg.get("id", ""))
        if not pid:
            return
        existing = pages_by_id.get(pid, {})
        ig = pg.get("instagram_business_account") or pg.get("connected_instagram_account") or {}
        pages_by_id[pid] = {
            "id": pid,
            "name": pg.get("name") or existing.get("name", ""),
            "access_token": pg.get("access_token") or existing.get("access_token", ""),
            "ig": ig or existing.get("ig", {}),
        }
        if ig.get("id"):
            iid = str(ig["id"])
            ig_by_id[iid] = {
                "id": iid,
                "username": ig.get("username", ""),
                "name": ig.get("name", ""),
                "linkedPageId": pid,
                "linkedPageName": pg.get("name", ""),
            }

    if is_user_token:
        for pg in acc_data.get("data", []):
            ingest_page(pg)

        biz_code, biz_data = meta_get(ver, "me/businesses", token, {"fields": "id,name", "limit": "50"})
        if biz_code == 200 and isinstance(biz_data.get("data"), list):
            for biz in biz_data["data"]:
                bid = str(biz.get("id", ""))
                for edge in ("owned_pages", "client_pages"):
                    pc, pd = meta_get(ver, f"{bid}/{edge}", token, {"fields": page_fields, "limit": "100"})
                    if pc == 200 and isinstance(pd.get("data"), list):
                        for pg in pd["data"]:
                            ingest_page(pg)
                ic, idata = meta_get(ver, f"{bid}/owned_instagram_accounts", token, {"fields": "id,username,name", "limit": "100"})
                if ic == 200 and isinstance(idata.get("data"), list):
                    for ig in idata["data"]:
                        iid = str(ig.get("id", ""))
                        if iid and iid not in ig_by_id:
                            ig_by_id[iid] = {
                                "id": iid,
                                "username": ig.get("username", ""),
                                "name": ig.get("name", ""),
                                "linkedPageId": None,
                                "linkedPageName": None,
                            }
    else:
        page_code, page_me = meta_get(
            ver,
            "me",
            token,
            {"fields": "id,name,instagram_business_account{id,username,name},connected_instagram_account{id,username,name}"},
        )
        if page_code == 200 and "error" not in page_me:
            page_me["access_token"] = token
            ingest_page(page_me)

    return is_user_token, list(pages_by_id.values()), list(ig_by_id.values())


def main() -> None:
    channels_cfg = load_channels_cfg()
    parser = argparse.ArgumentParser(description="Discover and bind FB Pages & IG Business IDs for the 3 MPT channels")
    parser.add_argument(
        "--channel",
        default="all",
        choices=list(channels_cfg.keys()) + ["all"],
        help="Target channel id or 'all' (default: all)",
    )
    parser.add_argument("--page-id", default="", help="Optional specific FB Page ID for single-channel lookup")
    parser.add_argument("--token-stdin", action="store_true", help="Read Meta token cleanly from stdin")
    args = parser.parse_args()

    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path)
    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"

    if args.token_stdin:
        token = sys.stdin.read().strip()
    else:
        token = getpass.getpass(f"Enter Meta access token for {args.channel} (hidden): ").strip()
    if not token:
        print("ERROR: Empty token", file=sys.stderr)
        raise SystemExit(1)

    me_code, me_data = meta_get(ver, "me", token, {"fields": "id,name"})
    if me_code != 200 or "error" in me_data:
        print(json.dumps({"status": "token_error", "http": me_code, "error": me_data.get("error", me_data)}, indent=2))
        raise SystemExit(2)

    perm_code, perm_data = meta_get(ver, "me/permissions", token)
    granted: list[str] = []
    declined: list[str] = []
    if perm_code == 200 and isinstance(perm_data.get("data"), list):
        for p in perm_data["data"]:
            if p.get("status") == "granted":
                granted.append(str(p.get("permission")))
            else:
                declined.append(f"{p.get('permission')}:{p.get('status')}")

    is_user_token, pages_inv, ig_inv = collect_meta_inventory(ver, token)
    target_ids = list(channels_cfg.keys()) if args.channel == "all" else [args.channel]
    mappings: dict[str, Any] = {}

    for cid in target_ids:
        ch = channels_cfg[cid]
        prefix = ch["envPrefix"]
        saved_keys: list[str] = []

        selected_page: dict[str, Any] | None = None
        if args.page_id and len(target_ids) == 1:
            selected_page = next((p for p in pages_inv if p["id"] == str(args.page_id)), None)
        if selected_page is None and ch.get("facebookPageId"):
            selected_page = next((p for p in pages_inv if p["id"] == str(ch["facebookPageId"])), None)
        if selected_page is None and ch.get("facebookPageName"):
            selected_page = match_by_name(pages_inv, "name", str(ch["facebookPageName"]))

        selected_ig: dict[str, Any] | None = None
        if ch.get("instagramUsername"):
            selected_ig = match_by_name(ig_inv, "username", str(ch["instagramUsername"]))
        if selected_ig is None and selected_page and (selected_page.get("ig") or {}).get("id"):
            ig_id = str(selected_page["ig"]["id"])
            selected_ig = next((i for i in ig_inv if i["id"] == ig_id), None)

        if selected_page:
            pg_token = str(selected_page.get("access_token") or token)
            upsert_env_var(env_path, f"FB_PAGE_ID_{prefix}", selected_page["id"])
            upsert_env_var(env_path, f"FB_PAGE_TOKEN_{prefix}", pg_token)
            saved_keys.extend([f"FB_PAGE_ID_{prefix}", f"FB_PAGE_TOKEN_{prefix}"])

        if selected_ig:
            upsert_env_var(env_path, f"IG_USER_ID_{prefix}", selected_ig["id"])
            upsert_env_var(env_path, f"IG_ACCESS_TOKEN_{prefix}", token)
            saved_keys.extend([f"IG_USER_ID_{prefix}", f"IG_ACCESS_TOKEN_{prefix}"])

        mappings[cid] = {
            "expectedPage": ch.get("facebookPageName"),
            "matchedPage": {"id": selected_page["id"], "name": selected_page["name"]} if selected_page else None,
            "expectedIg": ch.get("instagramUsername"),
            "matchedIg": {"id": selected_ig["id"], "username": selected_ig["username"]} if selected_ig else None,
            "savedEnvKeys": saved_keys,
        }

    # Warn if user-token lacks System User permanence (best-effort via debug_token if app creds present)
    dbg_code, dbg_data = meta_get(ver, "debug_token", token, {"input_token": token})
    token_warning = None
    if dbg_code == 200 and isinstance(dbg_data.get("data"), dict):
        exp = int(dbg_data["data"].get("expires_at", 0) or 0)
        if exp > 0:
            days_left = round((exp - datetime.now(timezone.utc).timestamp()) / 86400.0, 1)
            token_warning = f"Token expires in ~{days_left} days; consider Business Manager System User non-expiring token."

    print(
        json.dumps(
            {
                "tokenKind": "user_token" if is_user_token else "page_or_direct_token",
                "tokenExpiryWarning": token_warning,
                "me": {"id": me_data.get("id"), "name": me_data.get("name")},
                "grantedPermissions": granted,
                "declinedPermissions": declined,
                "discoveredPages": [
                    {"pageId": p["id"], "pageName": p["name"], "igUsername": (p.get("ig") or {}).get("username")}
                    for p in pages_inv
                ],
                "discoveredInstagramAccounts": ig_inv,
                "channelMappings": mappings,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
