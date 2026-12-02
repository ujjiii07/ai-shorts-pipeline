#!/usr/bin/env python3
"""Validate an episode JSON, synthesize pause-tightened audio/BGM/SFX, and render Remotion Shorts/Reels MP4 + Cover PNG."""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
import subprocess
import sys
from datetime import datetime
from typing import Any

from audio_gen import generate_variant_props
from llm_review import verify_script_review_artifact
from validate_episode import load_editorial_rules, validate_episode_data

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def format_caption_block(seo_block: dict[str, Any]) -> str:
    desc = str(seo_block.get("description", "")).strip()
    tags = [t if str(t).startswith("#") else f"#{t}" for t in seo_block.get("hashtags", [])]
    tag_line = " ".join(tags)
    return f"{desc}\n\n{tag_line}".strip()


def run_remotion_render(
    comp_id: str,
    out_file: pathlib.Path,
    props_path: pathlib.Path,
    bundle_dir: pathlib.Path | None = None,
    is_still: bool = False,
) -> None:
    target = str(bundle_dir) if bundle_dir else "src/index.ts"
    cmd_name = "still" if is_still else "render"
    npx_bin = "npx.cmd" if sys.platform == "win32" else "npx"
    cmd = [
        npx_bin,
        "remotion",
        cmd_name,
        target,
        comp_id,
        str(out_file),
        f"--props={props_path}",
        "--gl=angle",
        "--overwrite",
        "--quiet",
    ]
    if is_still:
        cmd.append("--image-format=png")
    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)


async def build_variant(
    episode: dict[str, Any],
    variant_name: str,
    date_str: str,
    bundle_dir: pathlib.Path | None,
    dry_run: bool,
    skip_render: bool,
    slot: str = "",
    out_dir_override: str = "",
    ep_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    track = episode["track"]
    suffix = "hi" if variant_name == "hinglish" else "en"
    channel_id = f"{track}-{suffix}"
    if out_dir_override:
        out_dir = pathlib.Path(out_dir_override)
    elif slot:
        out_dir = PROJECT_ROOT / "out" / "daily" / date_str / slot
    else:
        out_dir = PROJECT_ROOT / "out" / "daily" / date_str
    out_dir.mkdir(parents=True, exist_ok=True)

    v_seo = episode["variants"][variant_name]["seo"]
    mp4_path = out_dir / f"{channel_id}-{episode['episodeId']}.mp4"
    cover_path = out_dir / f"{channel_id}-{episode['episodeId']}-cover.png"
    props_path = out_dir / f"{channel_id}-{episode['episodeId']}.props.json"
    publish_bundle_path = out_dir / f"{channel_id}-{episode['episodeId']}.publish.json"

    if dry_run:
        print(f"[DRY-RUN] Verified {channel_id} build plan -> {mp4_path}")
        return {
            "channelId": channel_id,
            "variant": variant_name,
            "dryRun": True,
            "mp4Path": str(mp4_path),
            "coverPath": str(cover_path),
        }

    props = await generate_variant_props(episode, variant_name, date_str)
    props_path.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    print(
        f"[{channel_id}] Audio & captions ready: {props['totalFrames']} frames ({props['totalFrames']/props['fps']:.2f}s)"
    )

    if bundle_dir and (PROJECT_ROOT / "public").exists():
        import shutil

        shutil.copytree(PROJECT_ROOT / "public", bundle_dir / "public", dirs_exist_ok=True)

    if not skip_render:
        run_remotion_render("AutoStoryVideo", mp4_path, props_path, bundle_dir=bundle_dir, is_still=False)
        run_remotion_render("AutoStoryCover", cover_path, props_path, bundle_dir=bundle_dir, is_still=True)

    bundle = {
        "date": date_str,
        "channelId": channel_id,
        "track": track,
        "category": episode["category"],
        "topicTitle": episode["topicTitle"],
        "episodeId": episode["episodeId"],
        "episodePath": str(ep_path.resolve()) if ep_path else "",
        "variant": variant_name,
        "durationSec": round(props["totalFrames"] / props["fps"], 2),
        "mp4Path": str(mp4_path),
        "coverPath": str(cover_path),
        "propsPath": str(props_path),
        "platforms": {
            "youtube": {
                "title": v_seo["youtube"]["title"],
                "description": format_caption_block(v_seo["youtube"]),
                "hashtags": v_seo["youtube"]["hashtags"],
            },
            "instagram": {
                "caption": format_caption_block(v_seo["instagram"]),
                "hashtags": v_seo["instagram"]["hashtags"],
            },
            "facebook": {
                "title": v_seo["facebook"]["title"],
                "description": format_caption_block(v_seo["facebook"]),
                "hashtags": v_seo["facebook"]["hashtags"],
            },
        },
    }
    publish_bundle_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{channel_id}] Publish bundle written -> {publish_bundle_path}")
    return bundle


def ensure_remotion_bundle(bundle_dir: pathlib.Path) -> pathlib.Path:
    """Create or refresh a cached Remotion bundle once per run for faster multi-channel renders."""
    npx_bin = "npx.cmd" if sys.platform == "win32" else "npx"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        npx_bin,
        "remotion",
        "bundle",
        "src/index.ts",
        "--out-dir",
        str(bundle_dir),
        "--rspack",
        "--quiet",
    ]
    print(f"Bundling Remotion once -> {bundle_dir}")
    subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=True)
    return bundle_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Build daily Shorts/Reels bundles from an episode JSON")
    parser.add_argument("--episode", required=True, help="Path to episode JSON")
    parser.add_argument("--variant", default="all", help="Variant name (en, hinglish, or all)")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--slot", default="", help="Optional schedule slot subfolder (e.g. 'morning' or 'evening')")
    parser.add_argument("--out-dir", default="", help="Optional explicit output directory override")
    parser.add_argument("--bundle-dir", default="", help="Optional Remotion bundle path (or 'auto' for system temp cache)")
    parser.add_argument("--dry-run", action="store_true", help="Validate without synthesizing or rendering video")
    parser.add_argument("--skip-render", action="store_true", help="Synthesize audio/props only without rendering MP4")
    parser.add_argument(
        "--skip-script-review",
        action="store_true",
        help="Skip requiring approved 2-round .script-review.json (for local sample debugging only)",
    )
    args = parser.parse_args()

    rules = load_editorial_rules()
    ep_path = pathlib.Path(args.episode)
    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    errors = validate_episode_data(episode, rules)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        raise SystemExit(1)

    is_sample = str(episode.get("episodeId", "")).startswith("sample-")
    if not is_sample and not args.dry_run and not args.skip_script_review:
        ok_script, msg_script, _ = verify_script_review_artifact(ep_path, rules)
        if not ok_script:
            print(f"ERROR: Script review gate blocked build: {msg_script}", file=sys.stderr)
            raise SystemExit(1)

    variants = list(episode["variants"].keys()) if args.variant == "all" else [args.variant]
    bundle_dir: pathlib.Path | None = None
    if args.bundle_dir == "auto" and not args.dry_run and not args.skip_render:
        import tempfile

        bundle_dir = ensure_remotion_bundle(pathlib.Path(tempfile.gettempdir()) / "remotion-daily-bundle")
    elif args.bundle_dir and args.bundle_dir != "auto":
        bundle_dir = pathlib.Path(args.bundle_dir)

    results: list[dict[str, Any]] = []
    for var_name in variants:
        if var_name not in episode["variants"]:
            raise ValueError(f"Variant {var_name!r} missing in {ep_path}")
        res = asyncio.run(
            build_variant(
                episode,
                var_name,
                args.date,
                bundle_dir,
                args.dry_run,
                args.skip_render,
                slot=args.slot,
                out_dir_override=args.out_dir,
                ep_path=ep_path,
            )
        )
        results.append(res)

    print(json.dumps({"built": len(results), "channels": [r["channelId"] for r in results]}, indent=2))


if __name__ == "__main__":
    main()
