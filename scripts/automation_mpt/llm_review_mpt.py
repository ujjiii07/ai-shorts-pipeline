#!/usr/bin/env python3
"""Adversarial 2-Pass Hash-Locked Critic & Visual QA Gate for Hidden Ledger / Cold Case History / Niti Vault."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime
from typing import Any

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from validate_episode_mpt import (
    PROJECT_ROOT,
    _cue_text,
    compute_file_sha256,
    compute_manifest_sha256,
    find_banned_sfx_reason,
    find_ffmpeg,
    load_channels,
    load_rules,
    validate_episode_data,
)


def script_review_path(ep_path: pathlib.Path) -> pathlib.Path:
    return ep_path.with_name(ep_path.stem.replace(".episode", "") + ".script-review.json")


def script_session_path(ep_path: pathlib.Path) -> pathlib.Path:
    return ep_path.with_name(ep_path.stem.replace(".episode", "") + ".script-session.json")


def scene_review_path(ep_path: pathlib.Path) -> pathlib.Path:
    return ep_path.with_name(ep_path.stem.replace(".episode", "") + ".scene-review.json")


def _find_scene_file(scenes_dir: pathlib.Path, idx: int) -> pathlib.Path | None:
    stem = f"scene_{idx + 1:02d}"
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        cand = scenes_dir / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def visual_review_path(mp4_path: pathlib.Path) -> pathlib.Path:
    return mp4_path.with_name(mp4_path.stem + ".visual-review.json")


def _check_lightweight_model(reviewer_model: str, rules: dict[str, Any]) -> str | None:
    if not rules.get("critic", {}).get("forbidLightweightCriticModels", True):
        return None
    low = reviewer_model.strip().lower()
    if not low:
        return "reviewerModel cannot be empty"
    if "flash" in low or "lite" in low:
        return f"Lightweight model {reviewer_model!r} is forbidden for adversarial critique; use 'inherit' or 'pro'."
    return None


def build_script_audit_packet(episode: dict[str, Any], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    rules = rules or load_rules()
    beats = episode.get("beats", [])
    cues = (episode.get("narration") or {}).get("cues", [])
    lang = str(episode.get("language", "en"))
    wps = float(
        rules.get("duration", {}).get("estimatedWpsHinglish" if lang == "hinglish" else "estimatedWpsEn", 2.8)
    )
    word_count = sum(len(_cue_text(c, "display").split()) for c in cues)
    est_sec = round(word_count / max(1.0, wps), 1)

    rows = []
    observed_sfx: list[str] = []
    for idx, b in enumerate(beats):
        slist = b.get("sfx", [])
        for s in slist:
            if s.get("file"):
                observed_sfx.append(str(s["file"]))
        rows.append(
            {
                "beatIndex": idx + 1,
                "id": b.get("id"),
                "motionPreset": b.get("motionPreset"),
                "imagePrompt": b.get("imagePrompt"),
                "widget": b.get("widget"),
                "sfx": slist,
                "narration": {
                    "display": _cue_text(cues[idx], "display") if idx < len(cues) else "",
                    "spoken": _cue_text(cues[idx], "spoken") if idx < len(cues) else "",
                },
            }
        )

    ch_cfg = load_channels().get(str(episode.get("channelId", "")), {})
    return {
        "episodeId": episode.get("episodeId"),
        "channelId": episode.get("channelId"),
        "category": episode.get("category"),
        "language": lang,
        "visualMode": episode.get("visualMode"),
        "allowedVisualModes": ch_cfg.get("allowedVisualModes", ["option-a", "option-d", "option-ad"]),
        "visualModeRationale": episode.get("visualModeRationale", ""),
        "topicTitle": episode.get("topicTitle"),
        "sources": episode.get("sources", []),
        "bgmSpec": episode.get("bgmSpec"),
        "manifestSha256": compute_manifest_sha256(episode),
        "wordCount": word_count,
        "estimatedDurationSec": est_sec,
        "durationTarget": "45-60s target, 80s (1'20\") hard max",
        "observedSfxFiles": sorted(set(observed_sfx)),
        "beats": rows,
        "validationErrors": validate_episode_data(episode, rules),
    }


def _script_template(ep: dict[str, Any]) -> dict[str, Any]:
    return {
        "decision": "revise",
        "round": 1,
        "reviewerModel": "inherit",
        "reviewedManifestSha256": compute_manifest_sha256(ep),
        "recommendedVisualMode": ep.get("visualMode"),
        "scores": {
            "script": 7,
            "screenplay": 7,
            "bgm": 7,
            "pacing": 7,
            "visualModeFit": 7,
        },
        "issuesFound": [
            {"dimension": "script|screenplay|bgm|pacing", "beatId": "beat-01", "problem": "", "requiredFix": ""},
            {"dimension": "script|screenplay|bgm|pacing", "beatId": "beat-03", "problem": "", "requiredFix": ""},
        ],
        "addressedPriorIssues": [],
        "summary": "",
    }


def submit_script_critique(ep_path: pathlib.Path, critique_path: pathlib.Path) -> dict[str, Any]:
    rules = load_rules()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    val_errs = validate_episode_data(ep, rules)
    if val_errs:
        raise RuntimeError(f"Fix validate_episode_mpt errors first: {val_errs[0]}")

    critique = json.loads(critique_path.read_text(encoding="utf-8-sig"))
    err_model = _check_lightweight_model(str(critique.get("reviewerModel", "")), rules)
    if err_model:
        raise RuntimeError(err_model)

    ch_cfg = load_channels().get(str(ep.get("channelId", "")), {})
    allowed_modes = [str(m).strip() for m in ch_cfg.get("allowedVisualModes", []) if str(m).strip()]
    rec_mode = str(critique.get("recommendedVisualMode", "")).strip()
    if allowed_modes and rec_mode and rec_mode not in allowed_modes:
        raise RuntimeError(f"Channel {ep.get('channelId')} restricts visualMode to {allowed_modes}, cannot recommend {rec_mode!r}")

    cur_sha = compute_manifest_sha256(ep)
    if critique.get("reviewedManifestSha256") != cur_sha:
        raise RuntimeError("reviewedManifestSha256 does not match current episode JSON")

    sess_p = script_session_path(ep_path)
    session = json.loads(sess_p.read_text(encoding="utf-8-sig")) if sess_p.exists() else {"rounds": []}
    decision = str(critique.get("decision", "")).lower()
    rnd = int(critique.get("round", 0))

    if decision == "revise":
        issues = critique.get("issuesFound", [])
        if len(issues) < int(rules.get("critic", {}).get("minRound1Improvements", 2)):
            raise RuntimeError("Round 1 revise must record at least 2 concrete issuesFound across script/screenplay/bgm/pacing")
        session.setdefault("rounds", []).append({"round": rnd, "manifestSha256": cur_sha, "critique": critique})
        sess_p.write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"status": "revision_recorded", "round": rnd, "sessionFile": str(sess_p)}

    if decision != "approve":
        raise RuntimeError(f"Unsupported decision {decision!r} (expected 'revise' or 'approve')")

    rev_rounds = [r for r in session.get("rounds", []) if r.get("critique", {}).get("decision") == "revise"]
    if not rev_rounds:
        raise RuntimeError("Adversarial gate blocked: must submit at least one Round 1 'revise' critique before 'approve'")
    if cur_sha == rev_rounds[-1]["manifestSha256"]:
        raise RuntimeError("Manifest SHA-256 unchanged since Round 1 'revise'; revise the episode JSON first")

    min_score = int(rules.get("critic", {}).get("minScoreToApprove", 8))
    scores = critique.get("scores", {})
    for k in ("script", "screenplay", "bgm", "pacing", "visualModeFit"):
        if int(scores.get(k, 0)) < min_score:
            raise RuntimeError(f"Score {k}={scores.get(k)} < {min_score} minimum")
    if len(critique.get("addressedPriorIssues", [])) < len(rev_rounds[-1]["critique"].get("issuesFound", [])):
        raise RuntimeError("addressedPriorIssues must confirm every Round 1 issue was resolved")

    rev_file = script_review_path(ep_path)
    out = {
        "approved": True,
        "approvedAt": datetime.now().isoformat(),
        "approvedManifestSha256": cur_sha,
        "reviewerModel": critique["reviewerModel"],
        "roundsCompleted": rnd,
        "scores": scores,
        "addressedPriorIssues": critique["addressedPriorIssues"],
        "summary": critique.get("summary", ""),
    }
    rev_file.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"status": "approved", "reviewFile": str(rev_file), "approvedManifestSha256": cur_sha}


def verify_script_review_artifact(ep_path: pathlib.Path, rules: dict[str, Any] | None = None) -> tuple[bool, str, dict[str, Any] | None]:
    rules = rules or load_rules()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    rev_p = script_review_path(ep_path)
    if not rev_p.exists():
        return False, f"Missing script review file: {rev_p.name}", None
    rev = json.loads(rev_p.read_text(encoding="utf-8-sig"))
    if not rev.get("approved"):
        return False, f"{rev_p.name} not approved", rev
    if rev.get("approvedManifestSha256") != compute_manifest_sha256(ep):
        return False, f"Manifest edited after review approval ({rev_p.name})", rev
    err_m = _check_lightweight_model(str(rev.get("reviewerModel", "")), rules)
    if err_m:
        return False, err_m, rev
    return True, str(rev_p), rev


def extract_visual_frames(mp4_path: pathlib.Path, props_path: pathlib.Path, ep_path: pathlib.Path) -> dict[str, Any]:
    props = json.loads(props_path.read_text(encoding="utf-8-sig"))
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    ffmpeg = find_ffmpeg()
    frames_dir = mp4_path.parent / "frames" / mp4_path.stem
    frames_dir.mkdir(parents=True, exist_ok=True)

    extracted = []
    for idx, b in enumerate(props.get("timelineBeats", [])):
        s_s = float(b["startSec"])
        e_s = float(b["endSec"])
        t_mid = round(s_s + (e_s - s_s) * 0.55, 2)
        out_png = frames_dir / f"beat-{idx+1:02d}-mid.png"
        subprocess.run([ffmpeg, "-y", "-v", "error", "-ss", str(t_mid), "-i", str(mp4_path), "-frames:v", "1", str(out_png)], check=True)
        extracted.append({"beatIndex": idx + 1, "id": b.get("id"), "timeSec": t_mid, "framePath": str(out_png)})

    template = {
        "decision": "approve",
        "reviewerModel": "inherit",
        "mp4Sha256": compute_file_sha256(mp4_path),
        "propsSha256": compute_file_sha256(props_path),
        "episodeSha256": compute_manifest_sha256(ep),
        "observedDurationSec": props.get("durationSec"),
        "sfxZeroBannedConfirmed": True,
        "beatObservations": [{"beatIndex": r["beatIndex"], "observedVisual": ""} for r in extracted],
        "summary": "",
    }
    return {"frames": extracted, "critiqueTemplate": template}


def submit_visual_critique(
    mp4_path: pathlib.Path, props_path: pathlib.Path, ep_path: pathlib.Path, critique_path: pathlib.Path
) -> dict[str, Any]:
    rules = load_rules()
    props = json.loads(props_path.read_text(encoding="utf-8-sig"))
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    crit = json.loads(critique_path.read_text(encoding="utf-8-sig"))

    err_m = _check_lightweight_model(str(crit.get("reviewerModel", "")), rules)
    if err_m:
        raise RuntimeError(err_m)
    if crit.get("mp4Sha256") != compute_file_sha256(mp4_path):
        raise RuntimeError("mp4Sha256 mismatch")
    if crit.get("propsSha256") != compute_file_sha256(props_path):
        raise RuntimeError("propsSha256 mismatch")
    if crit.get("episodeSha256") != compute_manifest_sha256(ep):
        raise RuntimeError("episodeSha256 mismatch")

    for sfx in props.get("sfxCues", []):
        r = find_banned_sfx_reason(str(sfx.get("file", "")), rules)
        if r:
            raise RuntimeError(r)

    if str(crit.get("decision", "")).lower() != "approve":
        raise RuntimeError("Visual critique decision must be 'approve' before creating visual-review.json; revise and re-render first.")

    out_p = visual_review_path(mp4_path)
    out = {
        "approved": True,
        "approvedAt": datetime.now().isoformat(),
        "reviewerModel": crit["reviewerModel"],
        "mp4Sha256": crit["mp4Sha256"],
        "propsSha256": crit["propsSha256"],
        "episodeSha256": crit["episodeSha256"],
        "beatObservations": crit.get("beatObservations", []),
        "summary": crit.get("summary", ""),
    }
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"status": "approved", "visualReviewFile": str(out_p)}


def verify_visual_review_artifact(
    mp4_path: pathlib.Path, props_path: pathlib.Path, ep_path: pathlib.Path, rules: dict[str, Any] | None = None
) -> tuple[bool, str, dict[str, Any] | None]:
    rules = rules or load_rules()
    rev_p = visual_review_path(mp4_path)
    if not rev_p.exists():
        return False, f"Missing visual review file: {rev_p.name}", None
    rev = json.loads(rev_p.read_text(encoding="utf-8-sig"))
    if not rev.get("approved"):
        return False, f"{rev_p.name} not approved", rev
    if rev.get("mp4Sha256") != compute_file_sha256(mp4_path):
        return False, "MP4 changed after visual review", rev
    if rev.get("propsSha256") != compute_file_sha256(props_path):
        return False, "Props JSON changed after visual review", rev
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    if rev.get("episodeSha256") != compute_manifest_sha256(ep):
        return False, "Episode manifest changed after visual review", rev
    err_m = _check_lightweight_model(str(rev.get("reviewerModel", "")), rules)
    if err_m:
        return False, err_m, rev
    return True, str(rev_p), rev


def build_scenes_audit_packet(ep_path: pathlib.Path, scenes_dir: pathlib.Path) -> dict[str, Any]:
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    beats = ep.get("beats", [])
    cues = (ep.get("narration") or {}).get("cues", [])
    rows = []
    missing: list[str] = []
    hashes: dict[str, str] = {}
    beat_checks = []
    for idx, b in enumerate(beats):
        key = f"scene_{idx + 1:02d}"
        sp = _find_scene_file(scenes_dir, idx)
        sha = compute_file_sha256(sp) if sp else ""
        if sp is None:
            missing.append(key)
        else:
            hashes[key] = sha
        nar_disp = _cue_text(cues[idx], "display") if idx < len(cues) else ""
        rows.append(
            {
                "beatIndex": idx + 1,
                "id": b.get("id"),
                "narrationDisplay": nar_disp,
                "imagePrompt": b.get("imagePrompt"),
                "scenePath": str(sp) if sp else None,
                "sceneSha256": sha,
            }
        )
        beat_checks.append(
            {
                "beatIndex": idx + 1,
                "observedSubject": "",
                "subjectMatch": True,
                "noFillerProp": True,
                "noTextOrAnachronism": True,
            }
        )

    ep_sha = compute_manifest_sha256(ep)
    template = {
        "decision": "approve",
        "reviewerModel": "inherit",
        "episodeSha256": ep_sha,
        "sceneSha256s": hashes,
        "beatChecks": beat_checks,
        "summary": "",
    }
    return {
        "auditPacket": {
            "episodeId": ep.get("episodeId"),
            "channelId": ep.get("channelId"),
            "visualMode": ep.get("visualMode"),
            "episodeSha256": ep_sha,
            "missingScenes": missing,
            "scenes": rows,
        },
        "critiqueTemplate": template,
    }


def submit_scene_critique(ep_path: pathlib.Path, scenes_dir: pathlib.Path, critique_path: pathlib.Path) -> dict[str, Any]:
    rules = load_rules()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    crit = json.loads(critique_path.read_text(encoding="utf-8-sig"))

    err_m = _check_lightweight_model(str(crit.get("reviewerModel", "")), rules)
    if err_m:
        raise RuntimeError(err_m)
    if crit.get("episodeSha256") != compute_manifest_sha256(ep):
        raise RuntimeError("episodeSha256 mismatch")

    beats = ep.get("beats", [])
    provided_hashes = crit.get("sceneSha256s") or {}
    disk_hashes: dict[str, str] = {}
    for idx in range(len(beats)):
        key = f"scene_{idx + 1:02d}"
        sp = _find_scene_file(scenes_dir, idx)
        if sp is None:
            raise RuntimeError(f"Missing raw scene image {key} in {scenes_dir}")
        sha = compute_file_sha256(sp)
        if provided_hashes.get(key) != sha:
            raise RuntimeError(f"{key} SHA-256 mismatch (regenerate/re-inspect scenes first)")
        disk_hashes[key] = sha

    if str(crit.get("decision", "")).lower() != "approve":
        raise RuntimeError("Scene critique decision must be 'approve'; regenerate failed scenes via Gemini or SDXL and re-submit.")

    checks = crit.get("beatChecks", [])
    if len(checks) != len(beats):
        raise RuntimeError(f"beatChecks count ({len(checks)}) must match beats count ({len(beats)})")
    for chk in checks:
        bi = chk.get("beatIndex")
        if not str(chk.get("observedSubject", "")).strip():
            raise RuntimeError(f"Beat {bi}: observedSubject cannot be empty")
        if not chk.get("subjectMatch"):
            raise RuntimeError(f"Beat {bi}: subjectMatch=false (image does not match beat narration); regenerate scene")
        if not chk.get("noFillerProp"):
            raise RuntimeError(f"Beat {bi}: noFillerProp=false (generic diya/candle/empty room substituted for story subject); regenerate scene")
        if not chk.get("noTextOrAnachronism"):
            raise RuntimeError(f"Beat {bi}: noTextOrAnachronism=false; regenerate scene")

    out_p = scene_review_path(ep_path)
    out = {
        "approved": True,
        "approvedAt": datetime.now().isoformat(),
        "reviewerModel": crit["reviewerModel"],
        "episodeSha256": crit["episodeSha256"],
        "sceneSha256s": disk_hashes,
        "beatChecks": checks,
        "summary": crit.get("summary", ""),
    }
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"status": "approved", "sceneReviewFile": str(out_p)}


def verify_scene_review_artifact(
    ep_path: pathlib.Path, scenes_dir: pathlib.Path, rules: dict[str, Any] | None = None
) -> tuple[bool, str, dict[str, Any] | None]:
    rules = rules or load_rules()
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    rev_p = scene_review_path(ep_path)
    if not rev_p.exists():
        return False, f"Missing pre-render scene review file: {rev_p.name}", None
    rev = json.loads(rev_p.read_text(encoding="utf-8-sig"))
    if not rev.get("approved"):
        return False, f"{rev_p.name} not approved", rev
    if rev.get("episodeSha256") != compute_manifest_sha256(ep):
        return False, "Episode manifest changed after scene review", rev
    err_m = _check_lightweight_model(str(rev.get("reviewerModel", "")), rules)
    if err_m:
        return False, err_m, rev
    hashes = rev.get("sceneSha256s") or {}
    for idx in range(len(ep.get("beats", []))):
        key = f"scene_{idx + 1:02d}"
        sp = _find_scene_file(scenes_dir, idx)
        if sp is None:
            return False, f"Missing scene image {key}", rev
        if hashes.get(key) != compute_file_sha256(sp):
            return False, f"Scene image {key} changed after scene review", rev
    return True, str(rev_p), rev


def main() -> None:
    parser = argparse.ArgumentParser(description="Hash-locked Script, Raw Scene & Visual QA gate for MPT channels")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("script", help="Inspect script audit packet or submit critique")
    sc.add_argument("episode")
    sc.add_argument("--submit-critique", default="")

    sn = sub.add_parser("scenes", help="Inspect pre-render raw scenes against beat narration or submit approval")
    sn.add_argument("--episode", required=True)
    sn.add_argument("--scenes-dir", required=True)
    sn.add_argument("--submit-critique", default="")

    fr = sub.add_parser("frames", help="Extract rendered frames for visual inspection or submit approval")
    fr.add_argument("--mp4", required=True)
    fr.add_argument("--props", required=True)
    fr.add_argument("--episode", required=True)
    fr.add_argument("--submit-critique", default="")

    args = parser.parse_args()
    if args.cmd == "script":
        ep_p = pathlib.Path(args.episode)
        if args.submit_critique:
            print(json.dumps(submit_script_critique(ep_p, pathlib.Path(args.submit_critique)), indent=2))
        else:
            ep = json.loads(ep_p.read_text(encoding="utf-8-sig"))
            print(json.dumps({"auditPacket": build_script_audit_packet(ep), "critiqueTemplate": _script_template(ep)}, indent=2, ensure_ascii=False))
    elif args.cmd == "scenes":
        ep_p, sc_dir = pathlib.Path(args.episode), pathlib.Path(args.scenes_dir)
        if args.submit_critique:
            print(json.dumps(submit_scene_critique(ep_p, sc_dir, pathlib.Path(args.submit_critique)), indent=2))
        else:
            print(json.dumps(build_scenes_audit_packet(ep_p, sc_dir), indent=2, ensure_ascii=False))
    elif args.cmd == "frames":
        mp4_p, props_p, ep_p = pathlib.Path(args.mp4), pathlib.Path(args.props), pathlib.Path(args.episode)
        if args.submit_critique:
            print(json.dumps(submit_visual_critique(mp4_p, props_p, ep_p, pathlib.Path(args.submit_critique)), indent=2))
        else:
            print(json.dumps(extract_visual_frames(mp4_p, props_p, ep_p), indent=2))


if __name__ == "__main__":
    main()
