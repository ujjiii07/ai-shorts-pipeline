#!/usr/bin/env python3
"""Hash-Locked 2-Pass Script Critic & Visual Frame QA Gate for WhatIf Verse & Draw The Concept."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
from datetime import datetime
from typing import Any

_AUTOMATION_DIR = pathlib.Path(__file__).resolve().parent
if str(_AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(_AUTOMATION_DIR))

from audio_gen import find_ffmpeg
from topic_ledger import check_duplicate, load_ledger

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
CONFIG_DIR = PROJECT_ROOT / "automation" / "config"

BANNED_SFX_TOKENS = (
    "cat_yowl",
    "cat_chirp",
    "meow",
    "yowl",
    "laugh",
    "buzzer",
    "cookie_crunch",
    "shankh",
    "conch",
)

FORBIDDEN_LIGHTWEIGHT_MODELS = ("flash", "flash_lite", "flash-lite", "haiku", "mini", "nano")


def compute_file_sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_json_sha256(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def script_review_path(manifest_path: pathlib.Path) -> pathlib.Path:
    stem = manifest_path.stem.replace(".manifest", "").replace(".episode", "")
    return manifest_path.with_name(f"{stem}.script-review.json")


def script_session_path(manifest_path: pathlib.Path) -> pathlib.Path:
    stem = manifest_path.stem.replace(".manifest", "").replace(".episode", "")
    return manifest_path.with_name(f"{stem}.script-session.json")


def visual_review_path(mp4_path: pathlib.Path) -> pathlib.Path:
    return mp4_path.with_name(f"{mp4_path.stem}.visual-review.json")


def visual_session_path(mp4_path: pathlib.Path) -> pathlib.Path:
    return mp4_path.with_name(f"{mp4_path.stem}.visual-session.json")


def load_rules_for_engine(engine: str) -> dict[str, Any]:
    fname = "editorial_rules_whatif.json" if engine == "whatif" else "editorial_rules_whiteboard.json"
    p = CONFIG_DIR / fname
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _check_model(reviewer_model: str) -> str | None:
    low = (reviewer_model or "").strip().lower()
    if not low:
        return "reviewerModel cannot be empty"
    for bad in FORBIDDEN_LIGHTWEIGHT_MODELS:
        if bad in low:
            return f"Lightweight model {reviewer_model!r} is forbidden for Critic reviews; use 'inherit' or 'pro'."
    return None


def validate_manifest(manifest: dict[str, Any], check_ledger: bool = True) -> list[str]:
    errors: list[str] = []
    engine = str(manifest.get("engine", "")).strip()
    if engine not in ("whatif", "whiteboard"):
        errors.append(f"Invalid engine {engine!r}; expected 'whatif' or 'whiteboard'")
        return errors

    rules = load_rules_for_engine(engine)
    title = str(manifest.get("title", "")).strip()
    slug = str(manifest.get("slug", "")).strip()
    full_script = str(manifest.get("fullScript", "")).strip()
    beats = manifest.get("beats", [])

    if not title or len(title) < 8:
        errors.append("Missing or too-short title in manifest")
    if not slug or len(slug) < 3:
        errors.append("Missing or too-short slug in manifest")

    if not full_script and isinstance(beats, list):
        full_script = " ".join(str(b.get("spoken", "")).strip() for b in beats if isinstance(b, dict)).strip()

    words = [w for w in full_script.split() if w.strip()]
    dur_cfg = rules.get("duration", {})
    min_w = int(dur_cfg.get("minWordsProduction", 65))
    max_w = int(dur_cfg.get("maxWordsProduction", 150))
    if len(words) < min_w:
        errors.append(f"Script too short: {len(words)} words (min {min_w})")
    if len(words) > max_w:
        errors.append(f"Script too long: {len(words)} words (max {max_w})")

    min_beats = int(dur_cfg.get("minBeats", 4))
    max_beats = int(dur_cfg.get("maxBeats", 10))
    if not isinstance(beats, list) or len(beats) < min_beats or len(beats) > max_beats:
        errors.append(f"Expected {min_beats}-{max_beats} beats, got {len(beats) if isinstance(beats, list) else 0}")
    else:
        for idx, b in enumerate(beats, 1):
            if not isinstance(b, dict):
                errors.append(f"Beat #{idx} must be an object")
                continue
            if not str(b.get("spoken", "")).strip():
                errors.append(f"Beat #{idx} missing 'spoken' text")
            if not str(b.get("visualDescription", "")).strip():
                errors.append(f"Beat #{idx} missing 'visualDescription'")

    # Check banned SFX across sfxPlan and beats
    sfx_items: list[str] = []
    if isinstance(manifest.get("sfxPlan"), list):
        sfx_items.extend(str(x).lower() for x in manifest["sfxPlan"])
    for b in beats if isinstance(beats, list) else []:
        if isinstance(b, dict) and b.get("sfx"):
            sfx_items.append(str(b["sfx"]).lower())
    for sfx in sfx_items:
        for bad in BANNED_SFX_TOKENS:
            if bad in sfx:
                errors.append(f"Forbidden/spurious SFX detected in plan: {sfx!r} (matches banned '{bad}')")

    # Check closing engagement question or CTA
    if "?" not in full_script[-160:] and "comment" not in full_script[-120:].lower():
        errors.append("Closing beat should end with an engaging viewer question or comment CTA")

    # Check non-duplication in topic ledger
    if check_ledger and title and slug:
        ledger = load_ledger()
        dup, matched = check_duplicate(title, slug, ledger)
        if dup:
            errors.append(f"Duplicate topic rejected by topic_ledger: {title!r} / {slug!r} matches {matched!r}")

    return errors


def _probe_video(mp4_path: pathlib.Path) -> dict[str, Any]:
    ffmpeg = find_ffmpeg()
    ffprobe = str(pathlib.Path(ffmpeg).with_name("ffprobe.exe" if sys.platform == "win32" else "ffprobe"))
    if not pathlib.Path(ffprobe).exists():
        ffprobe = "ffprobe"
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,width,height,r_frame_rate,duration:format=duration",
        "-of",
        "json",
        str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration") or (vstream or {}).get("duration") or 0.0)
    return {
        "width": int((vstream or {}).get("width") or 0),
        "height": int((vstream or {}).get("height") or 0),
        "hasAudio": astream is not None,
        "durationSec": round(dur, 2),
    }


def extract_inspection_frames(mp4_path: pathlib.Path, count: int = 6) -> tuple[dict[str, Any], list[pathlib.Path]]:
    info = _probe_video(mp4_path)
    if info["width"] != 1080 or info["height"] != 1920:
        raise ValueError(
            f"Native 9:16 vertical violation: expected 1080x1920, got {info['width']}x{info['height']}"
        )
    if not info["hasAudio"]:
        raise ValueError(f"Rendered video {mp4_path.name} is missing an audio track")
    if info["durationSec"] < 18.0 or info["durationSec"] > 70.0:
        raise ValueError(f"Rendered video duration {info['durationSec']}s is outside allowed 18-70s range")

    ffmpeg = find_ffmpeg()
    out_dir = mp4_path.parent / "frames" / mp4_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    fracs = [0.05, 0.20, 0.38, 0.56, 0.74, 0.92][:count]
    frames: list[pathlib.Path] = []
    for i, frac in enumerate(fracs, 1):
        ts = max(0.2, min(info["durationSec"] - 0.3, info["durationSec"] * frac))
        frame_p = out_dir / f"frame_{i:02d}.png"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-ss",
                f"{ts:.2f}",
                "-i",
                str(mp4_path),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(frame_p),
            ],
            capture_output=True,
            check=True,
        )
        frames.append(frame_p)
    return info, frames


def run_script_stage(manifest_path: pathlib.Path, submit_path: pathlib.Path | None) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errs = validate_manifest(manifest, check_ledger=True)
    if errs:
        raise ValueError("Manifest validation failed:\n  - " + "\n  - ".join(errs))

    m_hash = compute_json_sha256(manifest)
    sess_p = script_session_path(manifest_path)
    rev_p = script_review_path(manifest_path)

    if submit_path is None:
        packet = {
            "manifestPath": str(manifest_path.resolve()),
            "manifestSha256": m_hash,
            "channelId": manifest.get("channelId"),
            "engine": manifest.get("engine"),
            "title": manifest.get("title"),
            "slug": manifest.get("slug"),
            "requiredCritiqueSchema": {
                "round": "1 (must be decision='revise' with >=2 issuesFound) or 2 (decision='approve' after edits)",
                "reviewedManifestSha256": m_hash,
                "reviewerRole": "whatif-screenplay-director",
                "reviewerModel": "inherit",
                "decision": "revise | approve",
                "overallScore": "1-10 (must be >=8 to approve)",
                "soundDesignApproved": True,
                "bannedSoundsDetected": [],
                "issuesFound": ["list of >=2 concrete issues in Round 1"],
                "fixesVerified": ["list of Round 1 fixes verified in Round 2"],
                "finalVerdict": "concise directorial verdict",
            },
        }
        sess_p.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")
        return packet

    crit = json.loads(submit_path.read_text(encoding="utf-8"))
    if str(crit.get("reviewedManifestSha256", "")).strip() != m_hash:
        raise ValueError(
            f"Hash mismatch: critique reviewedManifestSha256={crit.get('reviewedManifestSha256')!r} != current {m_hash!r}"
        )
    m_err = _check_model(str(crit.get("reviewerModel", "")))
    if m_err:
        raise ValueError(m_err)

    round_num = int(crit.get("round", 0))
    decision = str(crit.get("decision", "")).strip().lower()
    score = float(crit.get("overallScore", 0))
    banned = crit.get("bannedSoundsDetected", [])
    if banned:
        raise ValueError(f"Banned/spurious sounds reported by critic: {banned}")

    prior_r1 = None
    if rev_p.exists():
        try:
            existing = json.loads(rev_p.read_text(encoding="utf-8"))
            prior_r1 = existing.get("round1")
        except Exception:
            prior_r1 = None

    if round_num == 1:
        issues = crit.get("issuesFound", [])
        if decision != "revise":
            raise ValueError("Anti-rubber-stamp rule: Round 1 Critic must output decision='revise'.")
        if not isinstance(issues, list) or len(issues) < 2:
            raise ValueError("Anti-rubber-stamp rule: Round 1 must identify >=2 concrete issuesFound.")
        state = {
            "status": "revision_required",
            "approved": False,
            "manifestSha256": m_hash,
            "round1": {
                "reviewedAt": datetime.now().isoformat(),
                "manifestSha256": m_hash,
                "reviewerRole": crit.get("reviewerRole"),
                "reviewerModel": crit.get("reviewerModel"),
                "overallScore": score,
                "issuesFound": issues,
                "finalVerdict": crit.get("finalVerdict", ""),
            },
        }
        rev_p.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"reviewPath": str(rev_p), "status": "revision_required", "nextAction": "Edit manifest to resolve Round 1 issues, then submit Round 2 Critic verification."}

    if round_num >= 2:
        if not prior_r1:
            raise ValueError("Cannot submit Round 2 approval before submitting Round 1 critique.")
        if prior_r1.get("manifestSha256") == m_hash:
            raise ValueError("Manifest was NOT edited after Round 1 critique (SHA-256 unchanged). Apply Round 1 fixes first.")
        if decision != "approve":
            raise ValueError(f"Round {round_num} decision is {decision!r}; cannot approve.")
        if score < 8:
            raise ValueError(f"Score {score} < 8; cannot approve.")
        if not bool(crit.get("soundDesignApproved", False)):
            raise ValueError("soundDesignApproved must be true.")
        fixes = crit.get("fixesVerified", [])
        if not isinstance(fixes, list) or len(fixes) < 1:
            raise ValueError("Round 2 must list concrete fixesVerified.")

        final_doc = {
            "status": "approved",
            "approved": True,
            "approvedAt": datetime.now().isoformat(),
            "manifestSha256": m_hash,
            "engine": manifest.get("engine"),
            "slug": manifest.get("slug"),
            "title": manifest.get("title"),
            "reviewerRole": crit.get("reviewerRole"),
            "reviewerModel": crit.get("reviewerModel"),
            "overallScore": score,
            "soundDesignApproved": True,
            "bannedSoundsDetected": [],
            "round1": prior_r1,
            "round2": {
                "reviewedAt": datetime.now().isoformat(),
                "manifestSha256": m_hash,
                "overallScore": score,
                "fixesVerified": fixes,
                "finalVerdict": crit.get("finalVerdict", ""),
            },
        }
        rev_p.write_text(json.dumps(final_doc, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"reviewPath": str(rev_p), "status": "approved", "manifestSha256": m_hash}

    raise ValueError(f"Invalid round={round_num}; expected 1 or 2")


def run_frames_stage(
    mp4_path: pathlib.Path, manifest_path: pathlib.Path, submit_path: pathlib.Path | None
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    m_hash = compute_json_sha256(manifest)
    mp4_hash = compute_file_sha256(mp4_path)
    sess_p = visual_session_path(mp4_path)
    rev_p = visual_review_path(mp4_path)

    if submit_path is None:
        info, frames = extract_inspection_frames(mp4_path, count=6)
        packet = {
            "mp4Path": str(mp4_path.resolve()),
            "mp4Sha256": mp4_hash,
            "manifestPath": str(manifest_path.resolve()),
            "manifestSha256": m_hash,
            "videoSpecs": info,
            "extractedFrames": [str(f.resolve()) for f in frames],
            "scriptTitle": manifest.get("title"),
            "scriptBeats": manifest.get("beats", []),
            "requiredCritiqueSchema": {
                "reviewedMp4Sha256": mp4_hash,
                "reviewedManifestSha256": m_hash,
                "reviewerRole": "whatif-visual-critic",
                "reviewerModel": "inherit",
                "decision": "approve | revise",
                "overallScore": "1-10 (>=8 to approve)",
                "scriptVisualAlignmentScore": "1-10 (>=8 to approve: confirms visuals actually match the script)",
                "nativeVertical916Verified": True,
                "safeZoneCheck": True,
                "perFrameChecks": [
                    {"frame": "frame_01.png", "matchesScript": True, "notes": "specific visual observation"}
                ],
                "finalVerdict": "concise visual QA verdict",
            },
        }
        sess_p.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")
        return packet

    info = _probe_video(mp4_path)
    if info["width"] != 1080 or info["height"] != 1920:
        raise ValueError(f"Video is not native 1080x1920 (got {info['width']}x{info['height']})")

    crit = json.loads(submit_path.read_text(encoding="utf-8"))
    if str(crit.get("reviewedMp4Sha256", "")).strip() != mp4_hash:
        raise ValueError("MP4 SHA-256 mismatch: video changed after visual review.")
    if str(crit.get("reviewedManifestSha256", "")).strip() != m_hash:
        raise ValueError("Manifest SHA-256 mismatch: script changed after visual review.")
    m_err = _check_model(str(crit.get("reviewerModel", "")))
    if m_err:
        raise ValueError(m_err)

    decision = str(crit.get("decision", "")).strip().lower()
    score = float(crit.get("overallScore", 0))
    align_score = float(crit.get("scriptVisualAlignmentScore", 0))
    if decision != "approve" or score < 8 or align_score < 8:
        raise ValueError(
            f"Visual QA did not pass (decision={decision!r}, overallScore={score}, scriptVisualAlignmentScore={align_score})"
        )
    if not bool(crit.get("nativeVertical916Verified", False)) or not bool(crit.get("safeZoneCheck", False)):
        raise ValueError("nativeVertical916Verified and safeZoneCheck must both be true.")

    per_frame = crit.get("perFrameChecks", [])
    if not isinstance(per_frame, list) or len(per_frame) < 4:
        raise ValueError("perFrameChecks must inspect at least 4 extracted frames.")

    final_doc = {
        "status": "approved",
        "approved": True,
        "approvedAt": datetime.now().isoformat(),
        "mp4Sha256": mp4_hash,
        "manifestSha256": m_hash,
        "videoSpecs": info,
        "reviewerRole": crit.get("reviewerRole"),
        "reviewerModel": crit.get("reviewerModel"),
        "overallScore": score,
        "scriptVisualAlignmentScore": align_score,
        "nativeVertical916Verified": True,
        "safeZoneCheck": True,
        "perFrameChecks": per_frame,
        "finalVerdict": crit.get("finalVerdict", ""),
    }
    rev_p.write_text(json.dumps(final_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"reviewPath": str(rev_p), "status": "approved", "mp4Sha256": mp4_hash}


def verify_whatif_concept_script_review(manifest_path: pathlib.Path) -> tuple[bool, str, dict[str, Any]]:
    if not manifest_path.exists():
        return False, f"Missing episode manifest: {manifest_path}", {}
    rev_p = script_review_path(manifest_path)
    if not rev_p.exists():
        return False, f"Missing hash-locked 2-pass .script-review.json ({rev_p.name}); run whatif_concept_review.py script first", {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rev = json.loads(rev_p.read_text(encoding="utf-8"))
    if not rev.get("approved") or rev.get("status") != "approved":
        return False, f"Script review not approved ({rev_p.name})", rev
    cur_hash = compute_json_sha256(manifest)
    if rev.get("manifestSha256") != cur_hash:
        return False, "Episode manifest changed after Script Critic approval; re-review required", rev
    if not rev.get("round1") or not rev.get("round2"):
        return False, "Missing mandatory 2-pass adversarial review rounds in .script-review.json", rev
    m_err = _check_model(str(rev.get("reviewerModel", "")))
    if m_err:
        return False, m_err, rev
    if rev.get("bannedSoundsDetected"):
        return False, f"Banned sounds detected in script review: {rev['bannedSoundsDetected']}", rev
    return True, str(rev_p), rev


def verify_whatif_concept_visual_review(
    mp4_path: pathlib.Path, manifest_path: pathlib.Path
) -> tuple[bool, str, dict[str, Any]]:
    if not mp4_path.exists():
        return False, f"Rendered MP4 missing: {mp4_path}", {}
    rev_p = visual_review_path(mp4_path)
    if not rev_p.exists():
        return False, f"Missing hash-locked .visual-review.json ({rev_p.name}); run whatif_concept_review.py frames + Visual QA Critic first", {}
    rev = json.loads(rev_p.read_text(encoding="utf-8"))
    if not rev.get("approved") or rev.get("status") != "approved":
        return False, f"Visual review not approved ({rev_p.name})", rev
    cur_mp4_hash = compute_file_sha256(mp4_path)
    if rev.get("mp4Sha256") != cur_mp4_hash:
        return False, "Rendered MP4 changed after Visual QA approval; re-inspect frames", rev
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cur_m_hash = compute_json_sha256(manifest)
    if rev.get("manifestSha256") != cur_m_hash:
        return False, "Manifest changed after Visual QA approval; re-inspect frames", rev
    info = _probe_video(mp4_path)
    if info["width"] != 1080 or info["height"] != 1920:
        return False, f"MP4 is not native 1080x1920 ({info['width']}x{info['height']})", rev
    m_err = _check_model(str(rev.get("reviewerModel", "")))
    if m_err:
        return False, m_err, rev
    return True, str(rev_p), rev


def main() -> None:
    parser = argparse.ArgumentParser(description="Hash-locked Script & Visual Critic Gate for WhatIf & Whiteboard")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sc = sub.add_parser("script", help="Prepare or submit 2-pass Script Critic review")
    p_sc.add_argument("--manifest", required=True)
    p_sc.add_argument("--submit-critique", default="")

    p_fr = sub.add_parser("frames", help="Extract 6 visual inspection frames or submit Visual QA Critic review")
    p_fr.add_argument("--mp4", required=True)
    p_fr.add_argument("--manifest", required=True)
    p_fr.add_argument("--submit-critique", default="")

    args = parser.parse_args()
    if args.cmd == "script":
        res = run_script_stage(
            pathlib.Path(args.manifest),
            pathlib.Path(args.submit_critique) if args.submit_critique else None,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "frames":
        res = run_frames_stage(
            pathlib.Path(args.mp4),
            pathlib.Path(args.manifest),
            pathlib.Path(args.submit_critique) if args.submit_critique else None,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
