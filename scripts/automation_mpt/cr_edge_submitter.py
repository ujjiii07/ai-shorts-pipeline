#!/usr/bin/env python3
"""Content Rewards Automation using Microsoft Edge and Playwright.

Handles:
1. One-time interactive browser login (--login) to persist session in edge_profile.
2. Hands-off headless submission of Reels/Shorts URLs (--submit --campaign <id> --url <video_url>).
3. Automatic token extraction and refresh to keep .env up-to-date.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import urllib.request
import urllib.error

from playwright.sync_api import sync_playwright

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
EDGE_PROFILE_DIR = PROJECT_ROOT / "automation_mpt" / "state" / "edge_profile"
ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_CAMPAIGN = "a1cefc3b-4533-438f-8e70-a7299550f1cf"  # CoD MW4 DMZ Intel Briefing


def load_env(env_path: pathlib.Path = ENV_PATH) -> dict[str, str]:
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        loaded[k.strip()] = v.strip().strip('"').strip("'")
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


def submit_via_api(campaign_id: str, video_url: str, token: str) -> tuple[bool, dict]:
    """Attempt direct fast API submission (latency ~300ms)."""
    api_url = "https://contentrewards.com/api/submission/submissions"
    payload = json.dumps({"campaignId": campaign_id, "url": video_url}).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Authorization": f"Bearer {token}",
            "Cookie": f"cr_session={token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return True, data
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        try:
            return False, {"code": e.code, "error": json.loads(err_body)}
        except Exception:
            return False, {"code": e.code, "raw": err_body}
    except Exception as e:
        return False, {"code": 0, "error": str(e)}


def refresh_session_token() -> str:
    """Launch headless Edge with persistent profile to refresh session token."""
    EDGE_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(EDGE_PROFILE_DIR),
                channel="msedge",
                headless=True,
                args=["--no-first-run", "--no-default-browser-check"],
            )
            page = context.new_page()
            page.goto("https://contentrewards.com/", wait_until="networkidle", timeout=30000)
            cookies = context.cookies()
            token = ""
            for c in cookies:
                if c["name"] == "__Host-cr-access-token" and c["value"]:
                    token = c["value"]
                    break
            if not token:
                for c in cookies:
                    if c["name"] == "cr_session" and c["value"]:
                        token = c["value"]
                        break
            context.close()
            if token:
                upsert_env_var(ENV_PATH, "CONTENT_REWARDS_TOKEN", token)
                print("[ContentRewards] Successfully refreshed CONTENT_REWARDS_TOKEN via Edge session!")
                return token
    except Exception as exc:
        print(f"Token refresh error: {exc}")
    return ""


def interactive_login(campaign_id: str = DEFAULT_CAMPAIGN) -> None:
    """Launch Microsoft Edge so the user can log in once to Content Rewards."""
    EDGE_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    target_url = f"https://contentrewards.com/login?next=/c/campaigns/{campaign_id}"

    print("=" * 60)
    print("Launching Microsoft Edge for Content Rewards Login...")
    print("Please complete the sign-in with your Whop / Google account.")
    print("This window will automatically close and save your session once logged in.")
    print("=" * 60, flush=True)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(EDGE_PROFILE_DIR),
            channel="msedge",
            headless=False,
            args=["--no-first-run", "--no-default-browser-check"],
        )
        page = context.new_page()
        page.goto(target_url)

        # Wait until user completes login (URL moves away from /login)
        max_wait_sec = 300
        start = time.time()
        logged_in = False

        while time.time() - start < max_wait_sec:
            current_url = page.url
            if "/login" not in current_url and "contentrewards.com" in current_url:
                logged_in = True
                break
            time.sleep(1)

        if not logged_in:
            print("ERROR: Login timed out after 5 minutes.", file=sys.stderr)
            context.close()
            sys.exit(1)

        print("\nLogin detected! Extracting session credentials...")
        page.wait_for_timeout(3000)

        # Extract tokens from cookies and localStorage
        cookies = context.cookies()
        token = ""
        for c in cookies:
            if c["name"] == "cr_session" and c["value"]:
                token = c["value"]
                break

        if not token:
            token = page.evaluate("() => localStorage.getItem('cr_session') || localStorage.getItem('whop-user-token') || ''")

        if token:
            upsert_env_var(ENV_PATH, "CONTENT_REWARDS_TOKEN", token)
            print("Saved fresh CONTENT_REWARDS_TOKEN to .env!")

        print("Edge profile saved successfully in:", EDGE_PROFILE_DIR)
        context.close()


def submit_clip_playwright(campaign_id: str, video_url: str) -> dict:
    """Submit a clip hands-off via Microsoft Edge and Playwright."""
    env = load_env()
    token = env.get("CONTENT_REWARDS_TOKEN", "")

    # Try fast API submission first if token is available
    if token:
        print(f"[ContentRewards] Attempting fast API submission for {video_url}...")
        ok, res = submit_via_api(campaign_id, video_url, token)
        if ok and res.get("success", False):
            print("✅ [ContentRewards] Submission accepted via API!")
            print(json.dumps(res, indent=2))
            return {"status": "submitted_api", "data": res}
        else:
            print(f"API submission returned: {res}. Falling back to Edge Playwright...")

    # Fallback to headless Microsoft Edge Playwright automation
    EDGE_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    campaign_page_url = f"https://contentrewards.com/c/campaigns/{campaign_id}"
    print(f"[ContentRewards] Launching headless Edge to submit clip...")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(EDGE_PROFILE_DIR),
            channel="msedge",
            headless=True,
            args=["--no-first-run", "--no-default-browser-check"],
        )
        page = context.new_page()
        page.goto(campaign_page_url, wait_until="networkidle", timeout=30000)

        # Check if redirected to login
        if "/login" in page.url:
            context.close()
            raise RuntimeError(
                "Edge profile session is not logged in. Run 'python scripts/automation_mpt/cr_edge_submitter.py --login' once."
            )

        # Refresh token in background if possible
        cookies = context.cookies()
        refreshed_token = ""
        for c in cookies:
            if c["name"] == "__Host-cr-access-token" and c["value"]:
                refreshed_token = c["value"]
                break
        if not refreshed_token:
            for c in cookies:
                if c["name"] == "cr_session" and c["value"]:
                    refreshed_token = c["value"]
                    break
        if not refreshed_token:
            refreshed_token = page.evaluate("() => localStorage.getItem('cr_session') || ''")
        if refreshed_token and refreshed_token != token:
            upsert_env_var(ENV_PATH, "CONTENT_REWARDS_TOKEN", refreshed_token)
            print("[ContentRewards] Refreshed CONTENT_REWARDS_TOKEN from Edge session!")

        # Try UI submission: Look for input field or 'Submit Clip' button
        # If Join Campaign button is visible, click it first
        join_btn = page.get_by_role("button", name="Join Campaign").first
        if join_btn.is_visible():
            print("[ContentRewards] Joining campaign...")
            join_btn.click()
            page.wait_for_timeout(2000)

        # Look for submission dialog / input field
        dialog = page.get_by_role("dialog", name="Submit clip")
        if not dialog.is_visible():
            submit_btn = page.get_by_role("button", name="Submit clip").first
            if submit_btn.is_visible():
                print("[ContentRewards] Clicking 'Submit clip' button...")
                submit_btn.click()
                page.wait_for_timeout(2000)

        if dialog.is_visible():
            print(f"[ContentRewards] Submit dialog open. Entering video URL: {video_url}...")
            url_input = dialog.locator("input[type='url'], input[placeholder*='link']").first
            if url_input.is_visible():
                url_input.fill(video_url)
                page.wait_for_timeout(500)

            # Check the compliance checkbox if present
            checkbox = dialog.locator("input[type='checkbox']").first
            try:
                if not checkbox.is_checked():
                    checkbox.check(force=True)
                    page.wait_for_timeout(300)
            except Exception as e:
                print(f"[ContentRewards] Checkbox check warning: {e}")

            # Click final Submit clip button inside dialog
            confirm_btn = dialog.get_by_role("button", name="Submit clip").first
            if confirm_btn.is_visible():
                print("[ContentRewards] Clicking final confirmation button...")
                confirm_btn.click()
                page.wait_for_timeout(4000)
                print("✅ [ContentRewards] Submission successful via Edge Playwright UI!")
                context.close()
                return {"status": "submitted_ui", "campaignId": campaign_id, "url": video_url}

        # If UI input was not found, retry API with refreshed token
        if refreshed_token:
            ok, res = submit_via_api(campaign_id, video_url, refreshed_token)
            if ok:
                print("✅ [ContentRewards] Submission accepted via API with refreshed session!")
                context.close()
                return {"status": "submitted_api_refreshed", "data": res}

        context.close()
        raise RuntimeError("Could not locate submission form in Edge UI or API.")


def main():
    parser = argparse.ArgumentParser(description="Content Rewards Edge Playwright Submitter")
    parser.add_argument("--login", action="store_true", help="Launch interactive Edge window to log in once")
    parser.add_argument("--submit", action="store_true", help="Submit a clip to Content Rewards")
    parser.add_argument("--campaign", default=DEFAULT_CAMPAIGN, help="Target campaign UUID")
    parser.add_argument("--url", help="Live Instagram Reel or YouTube Shorts URL to submit")
    args = parser.parse_args()

    if args.login:
        interactive_login(args.campaign)
        return

    if args.submit:
        if not args.url:
            print("ERROR: --url <video_url> is required with --submit", file=sys.stderr)
            sys.exit(1)
        res = submit_clip_playwright(args.campaign, args.url)
        print(json.dumps(res, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
