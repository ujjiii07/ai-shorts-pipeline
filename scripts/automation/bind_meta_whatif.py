#!/usr/bin/env python3
"""Safely discover and bind the real WhatIf Verse Facebook Page & @what_if_verses Instagram account."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.request

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
ENV_PATH = PROJECT_ROOT / ".env"
CHANNELS_PATH = PROJECT_ROOT / "automation" / "config" / "channels.json"


def _fetch(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _read_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if not ENV_PATH.exists():
        return env
    for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def _upsert_env(updates: dict[str, str]) -> None:
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    remaining = dict(updates)
    out: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        replaced = False
        for k in list(remaining.keys()):
            if stripped.startswith(k + "=") or stripped.startswith(f"# {k}="):
                out.append(f"{k}={remaining.pop(k)}")
                replaced = True
                break
        if not replaced:
            out.append(raw)
    for k, v in remaining.items():
        out.append(f"{k}={v}")
    ENV_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover and bind @what_if_verses Meta accounts")
    parser.add_argument("--token", default="", help="Optional Meta User/System-User token override")
    parser.add_argument("--expected-ig", default="what_if_verses", help="Expected Instagram username")
    args = parser.parse_args()

    env = _read_env()
    ver = env.get("META_GRAPH_VERSION", "v22.0")
    expected_ig = args.expected_ig.strip().lstrip("@").lower()

    candidate_tokens: list[tuple[str, str]] = []
    if args.token.strip():
        candidate_tokens.append(("CLI_TOKEN", args.token.strip()))
    seen: set[str] = set()
    for k, tok in env.items():
        if "IG_ACCESS_TOKEN_" in k and tok and tok not in seen:
            seen.add(tok)
            candidate_tokens.append((k, tok))

    matched_page = None
    matched_source_token = None
    all_seen_pages: list[str] = []

    for label, tok in candidate_tokens:
        try:
            res = _fetch(
                f"https://graph.facebook.com/{ver}/me/accounts"
                f"?fields=id,name,access_token,instagram_business_account{{id,username,name}}"
                f"&limit=100&access_token={tok}"
            )
        except Exception:
            continue
        for page in res.get("data", []):
            ig = page.get("instagram_business_account") or {}
            ig_user = str(ig.get("username", "")).strip().lower()
            page_name = str(page.get("name", "")).strip()
            all_seen_pages.append(f"{page_name} (id={page.get('id')}, IG=@{ig_user or 'none'})")
            if ig_user == expected_ig or ("whatif" in page_name.lower().replace(" ", "") and ig_user != "thrillquestx"):
                matched_page = page
                matched_source_token = tok
                break
        if matched_page:
            break

    if not matched_page:
        print(f"ERROR: Could not find Facebook Page / Instagram @{expected_ig} under any configured Meta token.")
        print("Pages currently visible to your Meta System Users:")
        for p in sorted(set(all_seen_pages)):
            print(f"  - {p}")
        print("\nNext step:")
        print("  1. Open Meta Business Settings -> Users -> System Users -> 'admin' (ID 122102098797545030)")
        print("  2. Click 'Assign Assets' -> Pages -> select your 'WhatIf Verse' page (Full Control)")
        print("  3. Click 'Assign Assets' -> Instagram Accounts -> select '@what_if_verses' (Full Control)")
        print("  4. Re-run: python scripts/automation/bind_meta_whatif.py")
        sys.exit(2)

    page_id = str(matched_page["id"])
    page_name = str(matched_page.get("name", "WhatIf Verse"))
    page_token = str(matched_page.get("access_token", ""))
    ig = matched_page.get("instagram_business_account") or {}
    ig_id = str(ig.get("id", ""))
    ig_username = str(ig.get("username", "")).strip()

    if ig_username.lower() != expected_ig:
        print(f"ERROR: Found page {page_name!r} (id={page_id}), but linked IG is @{ig_username!r} (expected @{expected_ig}).")
        print("Please link @what_if_verses to the WhatIf Verse Facebook Page in Meta Business Suite first.")
        sys.exit(3)

    _upsert_env(
        {
            "FB_PAGE_ID_WHATIF_VERSE": page_id,
            "FB_PAGE_TOKEN_WHATIF_VERSE": page_token,
            "IG_USER_ID_WHATIF_VERSE": ig_id,
            "IG_ACCESS_TOKEN_WHATIF_VERSE": matched_source_token or page_token,
        }
    )

    cfg = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))
    ch = cfg["channels"]["whatif-verse"]
    ch["facebookPageId"] = page_id
    ch["facebookPageName"] = page_name
    ch["instagramUserId"] = ig_id
    ch["instagramUsername"] = ig_username
    ch["platforms"] = ["youtube", "instagram", "facebook"]
    ch["metaStatus"] = "verified_bound"
    CHANNELS_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"SUCCESS: Bound WhatIf Verse -> FB Page {page_name!r} ({page_id}) + IG @{ig_username} ({ig_id})")
    print("Updated .env and enabled youtube + instagram + facebook in automation/config/channels.json.")


if __name__ == "__main__":
    main()
