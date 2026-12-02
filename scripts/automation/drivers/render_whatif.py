#!/usr/bin/env python3
"""Render Driver for What-If Animation Skill (Remotion 2D Vector Characters & Schematics)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent.parent
STUDIO_DIR = PROJECT_ROOT / "what-if-animation" / "studio"
STUDIO_SCRIPTS = PROJECT_ROOT / "what-if-animation" / "scripts"


def find_ffmpeg() -> str:
    from shutil import which
    ffmpeg_bin = which("ffmpeg")
    if ffmpeg_bin:
        return ffmpeg_bin
    gyan_path = pathlib.Path(r"C:\Users\ujjwa\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe")
    if gyan_path.exists():
        return str(gyan_path)
    return "ffmpeg"


def prevalidate_and_fix_cues(episode_data: dict[str, Any], words_data: list[dict[str, Any]]) -> dict[str, Any]:
    """Ensure all edit cut cues exist in words_data; auto-snap missing cues to nearest valid word or frame."""
    available_words = {w["w"].strip().lower() for w in words_data if "w" in w}
    edit = episode_data.get("edit", [])
    
    for i, e in enumerate(edit):
        cue = str(e.get("at", "")).strip()
        if not cue or cue.startswith("f:"):
            continue
        
        # Strip #index suffix if any
        base_cue = cue.split("#")[0].strip().lower()
        if base_cue not in available_words:
            # Fallback to frame timestamp based on proportional beat index
            fps = 30
            total_words = max(1, len(words_data))
            approx_frame = int((i / max(1, len(edit))) * (words_data[-1].get("e", 30.0) * fps))
            print(f"[CUE-VALIDATOR] Cue '{cue}' not found in words.json. Snapping to frame f:{approx_frame}")
            e["at"] = f"f:{approx_frame}"
            
    return episode_data


def ensure_episode_registered(episode_id: str, slug: str) -> None:
    """Ensure the episode is imported and listed in studio/src/episodes/index.ts."""
    index_ts = STUDIO_DIR / "src" / "episodes" / "index.ts"
    if not index_ts.exists():
        return

    content = index_ts.read_text(encoding="utf-8")
    var_name = slug.replace("-", "_")
    # camelCase name
    parts = slug.split("-")
    camel_name = parts[0] + "".join(p.capitalize() for p in parts[1:])

    import_stmt = f"import {{ {camel_name} }} from './{slug}';"
    if import_stmt not in content:
        # Prepend import
        lines = content.splitlines()
        first_export_idx = next((i for i, l in enumerate(lines) if "export const EPISODES" in l), len(lines))
        lines.insert(first_export_idx, import_stmt)
        
        # Add to EPISODES array
        for i, l in enumerate(lines):
            if "export const EPISODES =" in l:
                if camel_name not in l:
                    lines[i] = l.replace("];", f", {camel_name}];")
        
        index_ts.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[REGISTRY] Registered {camel_name} in studio/src/episodes/index.ts")



def sanitize_episode_audio(slug: str) -> None:
    """Ensure no unwanted/spurious audio clips (e.g. cat meows, buzzers, laughs) are included."""
    pub_dir = STUDIO_DIR / "public" / slug
    sfx_mp3 = pub_dir / "sfx.mp3"
    tl_path = STUDIO_DIR / "src" / "episodes" / slug / "timeline.json"

    # Known signature hash of the cat/comedy sfx template
    KNOWN_SPURIOUS_SFX_HASHES = {"acff1ead48b3dbf7e2c458d6301b9e8b", "a9ab13af679c5922ceeb55c110b49ca8"}

    if sfx_mp3.exists():
        import hashlib
        h = hashlib.md5(sfx_mp3.read_bytes()).hexdigest()
        if h in KNOWN_SPURIOUS_SFX_HASHES:
            print(f"[AUDIO-SANITIZER] Purging unwanted template sound effects (meows/buzzers/laughs) in {sfx_mp3}")
            sfx_mp3.unlink()

    # If timeline exists, ensure audio dict does not reference deleted or spurious sfx
    if tl_path.exists():
        try:
            tl = json.loads(tl_path.read_text(encoding="utf-8"))
            if "audio" in tl:
                if not sfx_mp3.exists() and "sfx" in tl["audio"]:
                    del tl["audio"]["sfx"]
                    tl_path.write_text(json.dumps(tl, indent=1), encoding="utf-8")
                    print(f"[AUDIO-SANITIZER] Cleaned audio manifest in {tl_path.name}")
        except Exception as e:
            print(f"[AUDIO-SANITIZER] Warning: {e}")

def render_whatif_reel(
    slug: str,
    out_dir: pathlib.Path,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute complete What-If Remotion build and convert to 1080x1920 Reel."""
    ep_dir = STUDIO_DIR / "src" / "episodes" / slug
    ep_json_path = ep_dir / "episode.json"
    words_json_path = ep_dir / "words.json"

    if not ep_json_path.exists():
        raise FileNotFoundError(f"Missing episode.json at {ep_json_path}")
    if not words_json_path.exists():
        raise FileNotFoundError(f"Missing words.json at {words_json_path}")

    ep_data = json.loads(ep_json_path.read_text(encoding="utf-8"))
    words_data = json.loads(words_json_path.read_text(encoding="utf-8"))

    episode_id = ep_data.get("id", slug.replace("-", " ").title().replace(" ", ""))

    # 1. Prevalidate cues
    ep_data = prevalidate_and_fix_cues(ep_data, words_data)
    ep_json_path.write_text(json.dumps(ep_data, indent=1, ensure_ascii=False), encoding="utf-8")

    out_dir.mkdir(parents=True, exist_ok=True)
    out_master_mp4 = STUDIO_DIR / "out" / f"{slug}.mp4"
    out_reel_mp4 = out_dir / f"whatif-{slug}-reel.mp4"
    out_cover_png = out_dir / f"whatif-{slug}-cover.png"

    if dry_run:
        print(f"[DRY-RUN] Verified What-If build plan for '{slug}' -> {out_reel_mp4}")
        return {
            "engine": "whatif",
            "slug": slug,
            "episodeId": episode_id,
            "reelPath": str(out_reel_mp4),
            "coverPath": str(out_cover_png),
            "dryRun": True,
        }

    # 2. Run plan.py to generate timeline.json
    plan_script = STUDIO_SCRIPTS / "plan.py"
    print(f"Running plan.py for {slug}...")
    subprocess.run([sys.executable, str(plan_script), slug], cwd=str(STUDIO_DIR), check=True)

    # 3. Ensure registered in index.ts
    ensure_episode_registered(episode_id, slug)

    # 3.5 Sanitize audio (purge meows and spurious comedy sounds)
    sanitize_episode_audio(slug)

    # 4. Render native 9:16 Vertical Remotion master (1080x1920 from frame 0)
    npx_bin = "npx.cmd" if sys.platform == "win32" else "npx"
    out_master_mp4.parent.mkdir(parents=True, exist_ok=True)
    remotion_cmd = [
        npx_bin,
        "remotion",
        "render",
        "src/index.ts",
        episode_id,
        f"out/{slug}.mp4",
        "--width",
        "1080",
        "--height",
        "1920",
        "--concurrency",
        "6",
        "--overwrite",
    ]
    print(f"Rendering Remotion master: {' '.join(remotion_cmd)}")
    subprocess.run(remotion_cmd, cwd=str(STUDIO_DIR), check=True)

    # 5. Direct Stream Copy into 1080x1920 Vertical Reel (already native 9:16 from frame 0)
    ffmpeg = find_ffmpeg()
    reel_cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(out_master_mp4),
        "-c",
        "copy",
        str(out_reel_mp4),
    ]
    print(f"Exporting Native 9:16 Vertical Reel: {' '.join(reel_cmd)}")
    subprocess.run(reel_cmd, check=True)

    # 6. Extract high-impact cover PNG at ~25% duration
    cover_cmd = [
        ffmpeg,
        "-y",
        "-ss",
        "00:00:12.000",
        "-i",
        str(out_reel_mp4),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(out_cover_png),
    ]
    print(f"Extracting Cover PNG: {' '.join(cover_cmd)}")
    subprocess.run(cover_cmd, check=True)

    return {
        "engine": "whatif",
        "slug": slug,
        "episodeId": episode_id,
        "masterMp4": str(out_master_mp4),
        "reelPath": str(out_reel_mp4),
        "coverPath": str(out_cover_png),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render Driver for What-If Animation")
    parser.add_argument("slug", help="Episode slug")
    parser.add_argument("--out-dir", default=str(PROJECT_ROOT / "out" / "whatif"), help="Output directory")
    parser.add_argument("--dry-run", action="store_true", help="Validate plan without rendering")
    args = parser.parse_args()

    res = render_whatif_reel(args.slug, pathlib.Path(args.out_dir), dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
