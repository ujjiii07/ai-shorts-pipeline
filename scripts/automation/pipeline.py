#!/usr/bin/env python3
"""Unified Multi-Channel Video Production Pipeline with Pluggable Render Drivers & Non-Bypassable Review Gates."""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
CONFIG_DIR = PROJECT_ROOT / "automation" / "config"
SCRIPTS_DIR = PROJECT_ROOT / "scripts" / "automation"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from whatif_concept_review import verify_whatif_concept_script_review

IST = timezone(timedelta(hours=5, minutes=30))


def load_channels_config() -> dict[str, Any]:
    channels_path = CONFIG_DIR / "channels.json"
    if not channels_path.exists():
        raise FileNotFoundError(f"Missing channels config at {channels_path}")
    return json.loads(channels_path.read_text(encoding="utf-8"))


def load_editorial_rules_for_channel(channel_cfg: dict[str, Any]) -> dict[str, Any]:
    rule_file = channel_cfg.get("editorialRuleFile", "editorial_rules.json")
    rule_path = CONFIG_DIR / rule_file
    if not rule_path.exists():
        rule_path = CONFIG_DIR / "editorial_rules.json"
    return json.loads(rule_path.read_text(encoding="utf-8"))


def get_slot_name(override: str | None = None) -> str:
    if override in {"morning", "evening"}:
        return override
    now = datetime.now(IST)
    return "evening" if now.hour >= 14 else "morning"


async def run_pipeline_for_channel(
    channel_id: str,
    channel_cfg: dict[str, Any],
    manifest_path: pathlib.Path,
    slot: str = "evening",
    date_str: str | None = None,
    dry_run: bool = False,
    skip_publish: bool = False,
) -> dict[str, Any]:
    today_str = date_str or datetime.now(IST).strftime("%Y-%m-%d")
    engine = channel_cfg.get("visualEngine", "whatif")
    rules = load_editorial_rules_for_channel(channel_cfg)

    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Missing episode manifest at {manifest_path}. "
            "Hardcoded fallback templates are disabled; every run must author and review a fresh unique manifest."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    topic = str(manifest.get("title", "")).strip()
    slug = str(manifest.get("slug", "")).strip()
    if not topic or not slug:
        raise ValueError(f"Manifest {manifest_path} must define non-empty 'title' and 'slug'.")

    print(f"\n{'='*70}")
    print(f"[PIPELINE] Channel: {channel_cfg.get('displayName', channel_id)} ({channel_id}) | Engine: {engine}")
    print(f"[PIPELINE] Date: {today_str} | Slot: {slot} | Slug: {slug} | Title: {topic}")
    print(f"{'='*70}\n")

    # Enforce Hash-Locked 2-Pass Script Critic BEFORE rendering
    if not dry_run and engine in ("whatif", "whiteboard"):
        ok_sc, msg_sc, _ = verify_whatif_concept_script_review(manifest_path)
        if not ok_sc:
            raise RuntimeError(f"Script Critic gate blocked render: {msg_sc}")
        print(f"[PIPELINE] Script Critic verified -> {msg_sc}")

    out_dir = PROJECT_ROOT / "out" / "daily" / today_str / slot / channel_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Driver Dispatch (NO hardcoded fallback slugs!)
    if engine == "whatif":
        from drivers.render_whatif import render_whatif_reel

        studio_ep_dir = PROJECT_ROOT / "what-if-animation" / "studio" / "src" / "episodes" / slug
        if not (studio_ep_dir / "episode.json").exists() or not (studio_ep_dir / "shots.tsx").exists():
            raise FileNotFoundError(
                f"Missing custom WhatIf episode files under {studio_ep_dir} (need episode.json, shots.tsx, index.tsx, words.json). "
                "Hardcoded template fallback is disabled to guarantee unique videos."
            )
        res = render_whatif_reel(slug, out_dir, dry_run=dry_run)

    elif engine == "whiteboard":
        from drivers.render_whiteboard import render_whiteboard_reel

        wb_project_dir = PROJECT_ROOT / "whiteboard-projects" / slug
        img_p = wb_project_dir / f"scene-01-{slug}.png"
        ann_p = wb_project_dir / f"scene-01-{slug}.annotation.json"
        aud_p = wb_project_dir / "voice.wav"
        for req_p in (img_p, ann_p, aud_p):
            if not req_p.exists():
                raise FileNotFoundError(
                    f"Missing custom Whiteboard asset: {req_p}. "
                    "Hardcoded Feynman fallback is disabled to guarantee a brand-new sketch and script each run."
                )
        res = render_whiteboard_reel(img_p, ann_p, aud_p, out_dir, slug, dry_run=dry_run)

    else:
        raise ValueError(f"Unsupported engine {engine!r} in pipeline.py; use build_episode.py for 3-channel Remotion.")

    chosen_video = str(res.get("reelPath") or res.get("mp4Path") or "")
    chosen_cover = str(res.get("coverPath") or "")
    default_tags = rules.get("publishing", {}).get("defaultHashtags", ["#Shorts"])
    custom_tags = manifest.get("hashtags") or default_tags
    tag_str = " ".join(custom_tags)
    yt_title = str(manifest.get("youtubeTitle") or f"{topic} | {channel_cfg.get('displayName', channel_id)}")[:98]
    desc = str(manifest.get("description") or f"{topic}\n\nComment below what you think!\n\n{tag_str}")

    publish_bundle = {
        "channelId": channel_id,
        "displayName": channel_cfg.get("displayName", channel_id),
        "engine": engine,
        "track": channel_cfg.get("track", engine),
        "episodeId": slug,
        "slug": slug,
        "topic": topic,
        "date": today_str,
        "slot": slot,
        "manifestPath": str(manifest_path.resolve()),
        "episodePath": str(manifest_path.resolve()),
        "mp4Path": chosen_video,
        "videoPath": chosen_video,
        "coverPath": chosen_cover,
        "platforms": {
            "youtube": {
                "title": yt_title,
                "description": desc,
                "hashtags": custom_tags,
                "categoryId": channel_cfg.get("youtubeCategoryId", "27"),
                "privacyStatus": "public",
            },
            "instagram": {
                "caption": f"{topic}\n.\n.\n{tag_str}",
                "hashtags": custom_tags,
            },
            "facebook": {
                "title": yt_title,
                "description": desc,
                "caption": desc,
                "hashtags": custom_tags,
            },
        },
        "status": "ready_for_visual_qa" if not dry_run else "dry_run_verified",
    }

    bundle_path = out_dir / f"{channel_id}-{slug}.publish.json"
    bundle_path.write_text(json.dumps(publish_bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{channel_id}] Created publish bundle -> {bundle_path}")

    if not dry_run and not skip_publish:
        pub_script = SCRIPTS_DIR / "publish_social.py"
        cmd = [sys.executable, str(pub_script), "--bundle", str(bundle_path), "--require-review"]
        print(f"[{channel_id}] Launching publisher: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)
        publish_bundle["status"] = "published"

    return publish_bundle


async def main() -> None:
    parser = argparse.ArgumentParser(description="Unified Multi-Channel Video Production Pipeline")
    parser.add_argument("--channel", required=True, help="Channel ID (whatif-verse or draw-the-concept)")
    parser.add_argument("--manifest", required=True, help="Path to the reviewed episode manifest JSON")
    parser.add_argument("--slot", choices=["morning", "evening"], default=get_slot_name(), help="Publish slot")
    parser.add_argument("--date", default="", help="Optional YYYY-MM-DD date override")
    parser.add_argument("--dry-run", action="store_true", help="Simulate pipeline without rendering or uploading")
    parser.add_argument("--skip-publish", action="store_true", help="Render video & bundle only (for Visual QA before publish_social.py)")
    args = parser.parse_args()

    cfg = load_channels_config()
    channels = cfg.get("channels", {})
    if args.channel not in channels:
        print(f"Error: Channel '{args.channel}' not found in channels.json. Available: {list(channels.keys())}")
        sys.exit(1)

    res = await run_pipeline_for_channel(
        args.channel,
        channels[args.channel],
        manifest_path=pathlib.Path(args.manifest),
        slot=args.slot,
        date_str=args.date or None,
        dry_run=args.dry_run,
        skip_publish=args.skip_publish,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
