#!/usr/bin/env python3
"""Adversarial Multi-Pass Hash-Locked Script & Visual Frame Critic Gate."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
from datetime import datetime
from typing import Any

from audio_gen import find_ffmpeg
from validate_episode import (
    CLOSING_EN_COMMENT_CTA_PATTERN,
    CLOSING_HI_COMMENT_CTA_PATTERN,
    CURIOSITY_HOOK_PATTERNS,
    DATE_FIRST_PATTERN,
    _find_banned_sfx_reason,
    compute_file_sha256,
    compute_manifest_sha256,
    load_editorial_rules,
    validate_episode_data,
)

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def _cue_text(cue: dict[str, Any], field: str = "display") -> str:
    tokens = cue.get("tokens", [])
    parts = [
        str(t.get(field, t.get("display", "")) if isinstance(t, dict) else t).strip()
        for t in tokens
    ]
    return " ".join(p for p in parts if p)


def script_review_path(ep_path: pathlib.Path) -> pathlib.Path:
    return ep_path.with_name(ep_path.stem.replace(".episode", "") + ".script-review.json")


def script_session_path(ep_path: pathlib.Path) -> pathlib.Path:
    return ep_path.with_name(ep_path.stem.replace(".episode", "") + ".script-session.json")


def visual_review_path(mp4_path: pathlib.Path) -> pathlib.Path:
    return mp4_path.with_name(mp4_path.stem + ".visual-review.json")


def visual_session_path(mp4_path: pathlib.Path) -> pathlib.Path:
    return mp4_path.with_name(mp4_path.stem + ".visual-session.json")


def _load_dotenv_keys(env_path: pathlib.Path = PROJECT_ROOT / ".env") -> None:
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _call_gemini_if_configured(prompt: str, image_paths: list[pathlib.Path] | None = None) -> dict[str, Any] | None:
    _load_dotenv_keys()
    if os.environ.get("USE_GEMINI_REVIEW", "").strip() != "1":
        from ollama_llm import call_ollama_json

        local_res = call_ollama_json(prompt, image_paths=image_paths)
        if local_res is not None:
            return local_res

    api_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not api_key:
        return None

    import google.generativeai as genai  # type: ignore

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-pro")
    content: list[Any] = [prompt]
    for img_p in image_paths or []:
        if img_p.exists():
            content.append({"mime_type": "image/png", "data": img_p.read_bytes()})

    resp = model.generate_content(
        content,
        generation_config={"response_mime_type": "application/json"},
    )
    text = (resp.text or "").strip()
    return json.loads(text)


TEMPLATE_PLACEHOLDER_MARKERS = (
    "Describe exact 3D objects",
    "Describe exact hero props",
    "Concrete flaw or weak tension",
    "Exact rewrite or scene change",
    "Specific note (>=15 chars)",
    "Confirm props & roles fit",
    "Evaluate Beat 1 EN/Hinglish hook + closing",
    "Specific overall editorial verdict",
    "Overall rendered frame inspection verdict",
    "Confirm active captions are clear",
    "Confirm speaker framing, margin clearance",
    "Confirm props.json sfxCues contain zero",
)


def _assert_not_template_placeholder(text: str, field_name: str) -> None:
    for marker in TEMPLATE_PLACEHOLDER_MARKERS:
        if marker.lower() in text.lower():
            raise ValueError(
                f"{field_name} still contains template placeholder text ({marker!r}); replace with actual inspection findings."
            )


def _check_lightweight_model(reviewer_model: str, rules: dict[str, Any]) -> str | None:
    if not rules.get("critic", {}).get("forbidLightweightCriticModels", True):
        return None
    low = reviewer_model.strip().lower()
    if not low:
        return "reviewerModel cannot be empty"
    if "flash" in low or "lite" in low:
        return (
            f"Lightweight model {reviewer_model!r} is forbidden for adversarial critique; "
            "run Critic subagents with Model omitted ('inherit') or 'pro'."
        )
    return None


def build_script_audit_packet(
    episode: dict[str, Any], rules: dict[str, Any] | None = None
) -> dict[str, Any]:
    rules = rules or load_editorial_rules()
    beats = episode.get("beats", [])
    variants = episode.get("variants", {})
    primary_var = "en" if "en" in variants else next(iter(variants.keys()))
    cues = variants[primary_var].get("cues", [])

    beat_rows = []
    observed_sfx: list[str] = []
    for idx, beat in enumerate(beats):
        beat_sfx = [
            {
                "file": s.get("file"),
                "offsetProgress": s.get("offsetProgress"),
                "volume": s.get("volume"),
            }
            for s in beat.get("sfx", [])
        ]
        for s in beat_sfx:
            if s.get("file"):
                observed_sfx.append(str(s["file"]))

        beat_rows.append(
            {
                "beatIndex": idx + 1,
                "id": beat.get("id"),
                "environment": beat.get("environment"),
                "skyMood": beat.get("skyMood"),
                "camera": beat.get("camera"),
                "headlineBadge": beat.get("headlineBadge"),
                "characters": [
                    {
                        "id": ch.get("id"),
                        "role": ch.get("role"),
                        "mood": ch.get("mood"),
                        "prop": ch.get("prop", "none"),
                    }
                    for ch in beat.get("characters", [])
                ],
                "props": [
                    {
                        "kind": pr.get("kind"),
                        "action": pr.get("action", "static"),
                        "label": pr.get("label"),
                    }
                    for pr in beat.get("props", [])
                ],
                "sfx": beat_sfx,
                "narration": {
                    var_name: {
                        "display": _cue_text(vdata["cues"][idx], "display"),
                        "spoken": _cue_text(vdata["cues"][idx], "spoken"),
                    }
                    for var_name, vdata in variants.items()
                    if idx < len(vdata.get("cues", []))
                },
            }
        )

    hook_text = _cue_text(cues[0]) if cues else ""
    hook_has_curiosity = bool(CURIOSITY_HOOK_PATTERNS.search(hook_text))
    warnings: list[str] = []
    if episode.get("track") in ("curiosity", "mythology") and not hook_has_curiosity:
        warnings.append(
            f"Beat 1 opens with a dry statement instead of a curiosity-gap question/hook: {hook_text!r}"
        )
    if DATE_FIRST_PATTERN.match(hook_text.strip()):
        warnings.append(
            "Beat 1 opens with a textbook date/timestamp. Lead with the mystery/paradox first!"
        )

    hi_cues = variants.get("hinglish", {}).get("cues", [])
    if hi_cues:
        hi_hook = _cue_text(hi_cues[0])
        if re.match(r"^\s*ruko\b", hi_hook, re.IGNORECASE):
            warnings.append(
                f"Hinglish Beat 1 starts with 'Ruko' ({hi_hook!r}). Use 'Kya aapko pata hai...' / 'Kya apko pta hai...' instead!"
            )

    if rules.get("hooks", {}).get("requireClosingCommentCta", True):
        for var_name, vdata in variants.items():
            v_cues = vdata.get("cues", [])
            if not v_cues:
                continue
            closing_text = _cue_text(v_cues[-1])
            pat = CLOSING_HI_COMMENT_CTA_PATTERN if var_name == "hinglish" else CLOSING_EN_COMMENT_CTA_PATTERN
            if not pat.search(closing_text):
                expected = "Comment kijiye!" if var_name == "hinglish" else "Comment below!"
                warnings.append(
                    f"variant.{var_name} final beat should end with a question followed by {expected!r} ({closing_text!r})."
                )

    est_durations: dict[str, float] = {}
    word_counts: dict[str, int] = {}
    wps = float(rules.get("duration", {}).get("estimatedWps", 2.35) or 2.35)
    for var_name, vdata in variants.items():
        all_words = sum(len(_cue_text(c).split()) for c in vdata.get("cues", []))
        word_counts[var_name] = all_words
        est_sec = round(all_words / wps, 1)
        est_durations[var_name] = est_sec
        if est_sec < 42.0:
            warnings.append(
                f"variant.{var_name} is ~{est_sec}s (< 45s target). Expand depth/takeaway so runtime lands in 45-60s (up to 80s if needed)."
            )
        elif est_sec > 82.0:
            warnings.append(
                f"variant.{var_name} is ~{est_sec}s (> 80s max). Trim wording under 1'20\" (80s)."
            )

    return {
        "episodeId": episode.get("episodeId"),
        "track": episode.get("track"),
        "category": episode.get("category"),
        "topicTitle": episode.get("topicTitle"),
        "bgmMood": episode.get("bgmMood"),
        "coverBeatIndex": episode.get("coverBeatIndex"),
        "coverHeadlines": {k: v.get("coverHeadline") for k, v in variants.items()},
        "manifestSha256": compute_manifest_sha256(episode),
        "wordCounts": word_counts,
        "estimatedDurationSec": est_durations,
        "durationTarget": "45-60s (up to 80s if needed)",
        "observedSfxFiles": sorted(set(observed_sfx)),
        "editorialRules": {
            "bannedSfxSubstrings": rules.get("audio", {}).get("bannedSfxSubstrings", []),
            "allowedSfxFiles": rules.get("audio", {}).get("allowedSfxFiles", []),
            "bannedHinglishFirstWords": rules.get("hooks", {}).get("bannedHinglishFirstWords", []),
            "requireClosingCommentCta": rules.get("hooks", {}).get("requireClosingCommentCta", True),
            "forbidAnachronisticPropsInAncientEpics": rules.get("visuals", {}).get(
                "forbidAnachronisticPropsInAncientEpics", True
            ),
            "requireAdversarialRevisionPass": rules.get("critic", {}).get(
                "requireAdversarialRevisionPass", True
            ),
            "minRound1Improvements": rules.get("critic", {}).get("minRound1Improvements", 2),
        },
        "heuristicWarnings": warnings,
        "beats": beat_rows,
    }


def _script_critique_template(packet: dict[str, Any]) -> dict[str, Any]:
    return {
        "round": 1,
        "reviewedManifestSha256": packet["manifestSha256"],
        "reviewerRole": "topic-hunter-adversarial-critic",
        "reviewerModel": "inherit",
        "scores": {
            "curiosityHook": 7,
            "topicWorthiness": 8,
            "pacingAndDepth": 7,
            "visualLogicAndProps": 7,
            "audioAndSfxCompliance": 9,
        },
        "sfxAudit": {
            "observedSfxFiles": packet["observedSfxFiles"],
            "bannedSfxFound": False,
            "notes": "Confirm each beat SFX is allowed (no shankh/conch) and fits beat emotion.",
        },
        "anachronismCheck": "Confirm props & roles fit historical/Vedic/modern era (no cannon_battery in Ramayana/Mahabharata, etc.).",
        "hookAnalysis": "Evaluate Beat 1 EN/Hinglish hook + closing question with 'Comment below!'/'Comment kijiye!' CTA.",
        "beatCritiques": [
            {
                "beatIndex": b["beatIndex"],
                "beatId": b["id"],
                "visualLogicOk": True,
                "critiqueNote": "Specific note (>=15 chars) inspecting props, camera, framing risk, and spoken Hinglish/EN phrasing.",
            }
            for b in packet["beats"]
        ],
        "issuesFound": [
            {
                "beatId": "beat-01-hook",
                "category": "hook|value|pacing|visual_logic|anachronism|sfx|caption",
                "severity": "major",
                "problem": "Concrete flaw or weak tension point found in Draft v1.",
                "requiredFix": "Exact rewrite or scene change required for Draft v2.",
            }
        ],
        "addressedPriorIssues": [],
        "decision": "revise",
        "summary": "Specific overall editorial verdict (>=25 chars).",
    }


def _validate_and_apply_script_critique(
    ep_path: pathlib.Path,
    episode: dict[str, Any],
    critique: dict[str, Any],
    rules: dict[str, Any],
) -> dict[str, Any]:
    val_errors = validate_episode_data(episode, rules)
    if val_errors:
        raise ValueError(f"Cannot record script critique on invalid manifest: {val_errors}")

    cur_hash = compute_manifest_sha256(episode)
    rev_hash = str(critique.get("reviewedManifestSha256", "")).strip()
    if rev_hash != cur_hash:
        raise ValueError(
            f"Hash mismatch: critique reviewedManifestSha256={rev_hash!r} does not match current episode hash {cur_hash!r}"
        )

    model_err = _check_lightweight_model(str(critique.get("reviewerModel", "")), rules)
    if model_err:
        raise ValueError(model_err)

    if not str(critique.get("reviewerRole", "")).strip():
        raise ValueError("Missing reviewerRole in script critique JSON")

    round_num = int(critique.get("round", 0) or 0)
    if round_num < 1:
        raise ValueError(f"round must be >= 1 (got {round_num!r})")

    decision = str(critique.get("decision", "")).strip().lower()
    if decision not in ("revise", "approve"):
        raise ValueError(f"decision must be 'revise' or 'approve' (got {decision!r})")

    req_scores = (
        "curiosityHook",
        "topicWorthiness",
        "pacingAndDepth",
        "visualLogicAndProps",
        "audioAndSfxCompliance",
    )
    scores = critique.get("scores", {})
    if not isinstance(scores, dict):
        raise ValueError("scores must be an object")
    for sk in req_scores:
        val = scores.get(sk)
        if not isinstance(val, (int, float)) or not (1 <= float(val) <= 10):
            raise ValueError(f"scores.{sk} must be a number in 1..10 (got {val!r})")

    # Validate SFX audit against actual manifest SFX
    actual_sfx = sorted(
        {
            str(s.get("file", "")).strip()
            for b in episode.get("beats", [])
            for s in b.get("sfx", [])
            if str(s.get("file", "")).strip()
        }
    )
    sfx_audit = critique.get("sfxAudit", {})
    if not isinstance(sfx_audit, dict):
        raise ValueError("sfxAudit must be an object")
    reported_sfx = sorted({str(x).strip() for x in sfx_audit.get("observedSfxFiles", []) if str(x).strip()})
    if reported_sfx != actual_sfx:
        raise ValueError(
            f"sfxAudit.observedSfxFiles {reported_sfx} does not match manifest beat SFX {actual_sfx}"
        )
    if sfx_audit.get("bannedSfxFound") is not False:
        raise ValueError("sfxAudit.bannedSfxFound must be false")
    for sf_name in actual_sfx:
        reason = _find_banned_sfx_reason(sf_name, rules)
        if reason:
            raise ValueError(f"Manifest SFX fails editorial rule: {reason}")
    if len(str(sfx_audit.get("notes", "")).strip()) < 10:
        raise ValueError("sfxAudit.notes must explain SFX verification (>=10 chars)")
    _assert_not_template_placeholder(str(sfx_audit.get("notes", "")), "sfxAudit.notes")

    if len(str(critique.get("anachronismCheck", "")).strip()) < 15:
        raise ValueError("anachronismCheck must provide explicit epoch/prop verification (>=15 chars)")
    _assert_not_template_placeholder(str(critique.get("anachronismCheck", "")), "anachronismCheck")
    if len(str(critique.get("hookAnalysis", "")).strip()) < 15:
        raise ValueError("hookAnalysis must evaluate Beat 1 EN/Hinglish hook explicitly (>=15 chars)")
    _assert_not_template_placeholder(str(critique.get("hookAnalysis", "")), "hookAnalysis")

    beat_critiques = critique.get("beatCritiques", [])
    beats = episode.get("beats", [])
    if not isinstance(beat_critiques, list) or len(beat_critiques) != len(beats):
        raise ValueError(
            f"beatCritiques must contain exactly {len(beats)} entries (1 per beat); got {len(beat_critiques) if isinstance(beat_critiques, list) else type(beat_critiques)}"
        )
    for idx, bc in enumerate(beat_critiques):
        if not isinstance(bc, dict) or len(str(bc.get("critiqueNote", "")).strip()) < 15:
            raise ValueError(f"beatCritiques[{idx}].critiqueNote must be at least 15 chars")
        _assert_not_template_placeholder(str(bc.get("critiqueNote", "")), f"beatCritiques[{idx}].critiqueNote")

    issues = critique.get("issuesFound", [])
    if not isinstance(issues, list):
        raise ValueError("issuesFound must be a list")

    summary = str(critique.get("summary", "")).strip()
    if len(summary) < 25:
        raise ValueError("summary must be at least 25 characters")
    _assert_not_template_placeholder(summary, "summary")

    sess_p = script_session_path(ep_path)
    session: dict[str, Any] = (
        json.loads(sess_p.read_text(encoding="utf-8"))
        if sess_p.exists()
        else {"episodeId": episode.get("episodeId"), "draftHistory": [], "critiqueHistory": []}
    )

    critic_cfg = rules.get("critic", {})
    require_rev = bool(critic_cfg.get("requireAdversarialRevisionPass", True))
    min_r1_issues = int(critic_cfg.get("minRound1Improvements", 2))
    min_score = int(critic_cfg.get("minScoreToApprove", 8))

    if round_num == 1:
        if len(issues) < min_r1_issues:
            raise ValueError(
                f"Anti-rubber-stamp rule: Round 1 Critic must identify at least {min_r1_issues} concrete issues/improvements in issuesFound (got {len(issues)})."
            )
        if require_rev and decision == "approve":
            raise ValueError(
                "Anti-rubber-stamp rule: Round 1 decision cannot immediately 'approve'. Set decision='revise', update the manifest for Draft v2, and verify fixes in Round 2."
            )
        session["round1ManifestSha256"] = cur_hash
        session.setdefault("draftV1Sha256", cur_hash)
    else:
        if require_rev:
            prior_rounds = [c for c in session.get("critiqueHistory", []) if c.get("round") == 1]
            if not prior_rounds:
                raise ValueError(
                    "Round >= 2 critique requires an earlier Round 1 critique recorded in .script-session.json"
                )
            r1_hashes = {
                h
                for h in [session.get("round1ManifestSha256"), session.get("draftV1Sha256")]
                + [c.get("manifestSha256") for c in prior_rounds]
                if h
            }
            if decision == "approve" and cur_hash in r1_hashes:
                raise ValueError(
                    "Draft v2 has the EXACT same manifestSha256 as Draft v1 / Round 1! You must actually apply edits to the episode JSON addressing Round 1 critique before Round 2 approval."
                )

    session.setdefault("critiqueHistory", []).append(
        {
            "round": round_num,
            "recordedAt": datetime.now().isoformat(),
            "manifestSha256": cur_hash,
            "decision": decision,
            "scores": scores,
            "issuesFound": issues,
            "addressedPriorIssues": critique.get("addressedPriorIssues", []),
            "summary": summary,
        }
    )
    sess_p.write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding="utf-8")

    rev_p = script_review_path(ep_path)
    if decision == "revise":
        # Remove any stale approval if revised or sent back for edits
        if rev_p.exists():
            rev_p.unlink()
        return {
            "status": "revision_required",
            "round": round_num,
            "manifestSha256": cur_hash,
            "issuesFoundCount": len(issues),
            "sessionPath": str(sess_p),
            "nextAction": "Apply all required fixes in the episode JSON, re-run validate_episode.py & llm_review.py script, then submit Round 2 Critic verification JSON.",
        }

    # Final approval checks
    for sk, sv in scores.items():
        if float(sv) < min_score:
            raise ValueError(f"Cannot approve: scores.{sk}={sv} is below minimum {min_score}")
    open_blockers = [i for i in issues if isinstance(i, dict) and i.get("severity") in ("blocker", "major")]
    if open_blockers:
        raise ValueError(f"Cannot approve with unresolved blocker/major issues: {open_blockers}")

    addressed = critique.get("addressedPriorIssues", [])
    if require_rev and (not isinstance(addressed, list) or len(addressed) < 1):
        raise ValueError(
            "Final approval critique must include non-empty addressedPriorIssues explaining what edits resolved Round 1 feedback."
        )

    round1_entries = [c for c in session.get("critiqueHistory", []) if c.get("round") == 1]
    r1_count = len(round1_entries[-1].get("issuesFound", [])) if round1_entries else len(issues)

    verdict = {
        "status": "approved",
        "reviewedAt": datetime.now().isoformat(),
        "criticRounds": round_num,
        "reviewer": critique["reviewerRole"],
        "reviewerModel": critique["reviewerModel"],
        "draftV1Sha256": session.get("round1ManifestSha256") or session.get("draftV1Sha256", cur_hash),
        "approvedManifestSha256": cur_hash,
        "curiosityScore": scores["curiosityHook"],
        "topicWorthinessScore": scores["topicWorthiness"],
        "pacingScore": scores["pacingAndDepth"],
        "visualLogicScore": scores["visualLogicAndProps"],
        "audioSfxScore": scores["audioAndSfxCompliance"],
        "sfxVerified": True,
        "observedSfxFiles": actual_sfx,
        "round1IssuesCount": r1_count,
        "revisionsApplied": addressed,
        "beatCritiques": beat_critiques,
        "notes": summary,
        "episodeId": episode.get("episodeId"),
        "topicTitle": episode.get("topicTitle"),
    }
    rev_p.write_text(json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"reviewPath": str(rev_p), **verdict}


def verify_script_review_artifact(
    ep_path: pathlib.Path, rules: dict[str, Any] | None = None
) -> tuple[bool, str, dict[str, Any]]:
    rules = rules or load_editorial_rules()
    if not ep_path.exists():
        return False, f"Episode JSON not found: {ep_path}", {}
    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    val_errors = validate_episode_data(episode, rules)
    if val_errors:
        return False, f"Episode manifest failed editorial validation: {val_errors[0]}", {"validationErrors": val_errors}

    rev_p = script_review_path(ep_path)
    if not rev_p.exists():
        return False, f"Missing approved .script-review.json ({rev_p.name}); run multi-pass llm_review.py script critique first", {}
    try:
        review = json.loads(rev_p.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"Unreadable script review ({rev_p.name}): {exc}", {}

    if review.get("status") != "approved":
        return False, f"Script review status is {review.get('status')!r}, not 'approved'", review

    cur_hash = compute_manifest_sha256(episode)
    if review.get("approvedManifestSha256") != cur_hash:
        return (
            False,
            f"Script review hash mismatch ({review.get('approvedManifestSha256')!r} != current {cur_hash!r}); episode was modified after approval!",
            review,
        )

    model_err = _check_lightweight_model(str(review.get("reviewerModel", "")), rules)
    if model_err:
        return False, model_err, review

    critic_cfg = rules.get("critic", {})
    if critic_cfg.get("requireAdversarialRevisionPass", True):
        if int(review.get("criticRounds", 0) or 0) < 2:
            return False, "Script review must complete >= 2 critic rounds (Draft v1 -> Revise -> Verify v2)", review
        if review.get("draftV1Sha256") == cur_hash:
            return False, "Script review shows no manifest change between Draft v1 and final approved Draft", review
        if not review.get("revisionsApplied"):
            return False, "Script review missing revisionsApplied log", review

    if not review.get("sfxVerified"):
        return False, "Script review missing sfxVerified=true confirmation", review

    min_score = int(critic_cfg.get("minScoreToApprove", 8))
    for k in ("curiosityScore", "visualLogicScore", "topicWorthinessScore", "pacingScore", "audioSfxScore"):
        if float(review.get(k, 0) or 0) < min_score:
            return False, f"Script review score {k}={review.get(k)!r} < {min_score}", review

    return True, str(rev_p), review


def cmd_script(args: argparse.Namespace) -> None:
    rules = load_editorial_rules()
    ep_path = pathlib.Path(args.episode)
    episode = json.loads(ep_path.read_text(encoding="utf-8"))

    if args.submit_critique:
        critique = json.loads(pathlib.Path(args.submit_critique).read_text(encoding="utf-8"))
        try:
            res = _validate_and_apply_script_critique(ep_path, episode, critique, rules)
        except Exception as exc:
            print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
            raise SystemExit(1)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.approve or args.reject:
        if args.reject:
            rev_p = script_review_path(ep_path)
            verdict = {
                "status": "rejected",
                "reviewedAt": datetime.now().isoformat(),
                "reviewer": args.reviewer,
                "notes": args.notes or "Rejected by reviewer",
                "episodeId": episode.get("episodeId"),
            }
            rev_p.write_text(json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
            print(json.dumps({"reviewPath": str(rev_p), **verdict}, indent=2, ensure_ascii=False))
            return
        print(
            json.dumps(
                {
                    "error": (
                        "Direct --approve without --submit-critique is disabled. "
                        "Write Draft v1, submit Round 1 adversarial critique JSON (decision='revise'), "
                        "apply edits to Draft v2, and submit Round 2 verification JSON via --submit-critique."
                    )
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        raise SystemExit(1)

    val_errors = validate_episode_data(episode, rules)
    packet = build_script_audit_packet(episode, rules)
    ep_hash = packet["manifestSha256"]

    # Register observation in session ledger
    sess_p = script_session_path(ep_path)
    session = (
        json.loads(sess_p.read_text(encoding="utf-8"))
        if sess_p.exists()
        else {"episodeId": episode.get("episodeId"), "draftHistory": [], "critiqueHistory": []}
    )
    if not session["draftHistory"] or session["draftHistory"][-1].get("sha256") != ep_hash:
        session["draftHistory"].append(
            {
                "sha256": ep_hash,
                "observedAt": datetime.now().isoformat(),
                "validationErrors": val_errors,
            }
        )
        if not val_errors:
            session.setdefault("draftV1Sha256", ep_hash)
        sess_p.write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding="utf-8")

    # Optional external API fallback if user configures GEMINI_API_KEY
    prompt = (
        "You are a ruthless Viral YouTube Shorts & Reels Topic Hunter and Visual Director auditing BOTH curiosity and mythology episodes.\n"
        + json.dumps(packet, indent=2, ensure_ascii=False)
    )
    llm_verdict = _call_gemini_if_configured(prompt) if not val_errors else None

    out: dict[str, Any] = {
        "mode": "gemini_api" if llm_verdict else "adversarial_agent_critic_required",
        "manifestSha256": ep_hash,
        "validationErrors": val_errors,
        "auditPacket": packet,
        "sessionPath": str(sess_p),
        "reviewPath": str(script_review_path(ep_path)),
        "critiqueTemplate": _script_critique_template(packet),
    }
    if llm_verdict:
        out["llmReview"] = llm_verdict
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if val_errors:
        raise SystemExit(1)


def extract_beat_frames(
    mp4_path: pathlib.Path,
    props: dict[str, Any],
    episode: dict[str, Any],
    out_dir: pathlib.Path,
) -> list[dict[str, Any]]:
    ffmpeg = find_ffmpeg()
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = float(props.get("fps", 30) or 30)
    audio_beats = props.get("audioBeats", [])
    beats = episode.get("beats", [])
    variants = episode.get("variants", {})
    lang = props.get("language", "en")
    cues = variants.get(lang, next(iter(variants.values()))).get("cues", [])

    extracted: list[dict[str, Any]] = []
    for idx, beat in enumerate(beats):
        ab = audio_beats[idx] if idx < len(audio_beats) else None
        if ab:
            from_f = int(ab["fromFrame"])
            dur_f = max(1, int(ab["durationInFrames"]))
        else:
            total_f = int(props.get("totalFrames", 180))
            per_f = max(1, total_f // max(1, len(beats)))
            from_f = idx * per_f
            dur_f = per_f

        mid_sec = (from_f + dur_f * 0.48) / fps
        late_sec = (from_f + dur_f * 0.82) / fps
        stem = mp4_path.stem
        mid_png = out_dir / f"{stem}-beat-{idx + 1:02d}-mid.png"
        late_png = out_dir / f"{stem}-beat-{idx + 1:02d}-late.png"

        for ts, target_png in ((mid_sec, mid_png), (late_sec, late_png)):
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-v",
                    "error",
                    "-ss",
                    f"{max(0.0, ts):.3f}",
                    "-i",
                    str(mp4_path),
                    "-vframes",
                    "1",
                    "-vf",
                    "scale=540:960",
                    str(target_png),
                ],
                check=True,
            )

        extracted.append(
            {
                "beatIndex": idx + 1,
                "beatId": beat.get("id"),
                "environment": beat.get("environment"),
                "skyMood": beat.get("skyMood"),
                "headlineBadge": beat.get("headlineBadge"),
                "props": beat.get("props", []),
                "characters": beat.get("characters", []),
                "sfx": beat.get("sfx", []),
                "narration": _cue_text(cues[idx]) if idx < len(cues) else "",
                "midFramePath": str(mid_png),
                "lateFramePath": str(late_png),
            }
        )
    return extracted


def _visual_critique_template(
    mp4_sha: str,
    props_sha: str,
    ep_sha: str,
    cover_path: pathlib.Path,
    frames: list[dict[str, Any]],
    sfx_files: list[str],
) -> dict[str, Any]:
    return {
        "round": 1,
        "mp4Sha256": mp4_sha,
        "propsSha256": props_sha,
        "episodeSha256": ep_sha,
        "reviewerRole": "visual-qa-adversarial-critic",
        "reviewerModel": "inherit",
        "scores": {
            "propFidelity": 8,
            "framingAndComposition": 8,
            "captionReadability": 8,
            "visualSenseScore": 8,
        },
        "sfxVerification": {
            "observedSfxCues": sfx_files,
            "bannedSfxFound": False,
            "notes": "Confirm props.json sfxCues contain zero shankh/conch files.",
        },
        "coverInspection": {
            "imagePath": str(cover_path),
            "headlineReadable": True,
            "visibleObjectsObserved": "Describe exact hero props & characters visible in cover PNG (>=20 chars).",
            "issues": [],
        },
        "beatInspections": [
            {
                "beatIndex": f["beatIndex"],
                "beatId": f["beatId"],
                "visiblePropsObserved": "Describe exact 3D objects actually seen in beat mid/late PNG (>=20 chars).",
                "characterFraming": "Confirm speaker framing, margin clearance, zero overlapping/clipping.",
                "captionLegibility": "Confirm active captions are clear and unobstructed.",
                "defects": [],
            }
            for f in frames
        ],
        "issuesFound": [],
        "decision": "approve",
        "summary": "Overall rendered frame inspection verdict (>=25 chars).",
    }


def _validate_and_apply_visual_critique(
    mp4_path: pathlib.Path,
    props_path: pathlib.Path,
    ep_path: pathlib.Path,
    out_dir: pathlib.Path,
    critique: dict[str, Any],
    rules: dict[str, Any],
) -> dict[str, Any]:
    ok_script, msg_script, _ = verify_script_review_artifact(ep_path, rules)
    if not ok_script:
        raise ValueError(f"Cannot approve visual QA before valid approved script review: {msg_script}")

    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    props = json.loads(props_path.read_text(encoding="utf-8"))

    # Block any banned SFX inside props.json
    sfx_files = sorted({str(s.get("file", "")).strip() for s in props.get("sfxCues", []) if s.get("file")})
    for sf in sfx_files:
        reason = _find_banned_sfx_reason(sf, rules)
        if reason:
            raise ValueError(f"Rendered props contain forbidden SFX: {reason}")

    cur_mp4_sha = compute_file_sha256(mp4_path)
    cur_props_sha = compute_file_sha256(props_path)
    cur_ep_sha = compute_manifest_sha256(episode)

    if str(critique.get("mp4Sha256", "")).strip() != cur_mp4_sha:
        raise ValueError(
            f"mp4Sha256 mismatch: critique={critique.get('mp4Sha256')!r} != actual {cur_mp4_sha!r}"
        )
    if str(critique.get("propsSha256", "")).strip() != cur_props_sha:
        raise ValueError(
            f"propsSha256 mismatch: critique={critique.get('propsSha256')!r} != actual {cur_props_sha!r}"
        )
    if str(critique.get("episodeSha256", "")).strip() != cur_ep_sha:
        raise ValueError(
            f"episodeSha256 mismatch: critique={critique.get('episodeSha256')!r} != actual {cur_ep_sha!r}"
        )

    model_err = _check_lightweight_model(str(critique.get("reviewerModel", "")), rules)
    if model_err:
        raise ValueError(model_err)
    if not str(critique.get("reviewerRole", "")).strip():
        raise ValueError("Missing reviewerRole in visual critique")

    decision = str(critique.get("decision", "")).strip().lower()
    if decision not in ("revise", "approve"):
        raise ValueError(f"decision must be 'revise' or 'approve' (got {decision!r})")

    scores = critique.get("scores", {})
    req_scores = ("propFidelity", "framingAndComposition", "captionReadability", "visualSenseScore")
    if not isinstance(scores, dict):
        raise ValueError("scores must be an object")
    for sk in req_scores:
        val = scores.get(sk)
        if not isinstance(val, (int, float)) or not (1 <= float(val) <= 10):
            raise ValueError(f"scores.{sk} must be in 1..10 (got {val!r})")

    sfx_ver = critique.get("sfxVerification", {})
    if not isinstance(sfx_ver, dict) or sfx_ver.get("bannedSfxFound") is not False:
        raise ValueError("sfxVerification.bannedSfxFound must be false")
    reported_cues = sorted({str(x).strip() for x in sfx_ver.get("observedSfxCues", []) if str(x).strip()})
    if reported_cues != sfx_files:
        raise ValueError(f"sfxVerification.observedSfxCues {reported_cues} != actual props sfxCues {sfx_files}")
    _assert_not_template_placeholder(str(sfx_ver.get("notes", "")), "sfxVerification.notes")

    cover_insp = critique.get("coverInspection", {})
    if not isinstance(cover_insp, dict) or len(str(cover_insp.get("visibleObjectsObserved", "")).strip()) < 20:
        raise ValueError("coverInspection.visibleObjectsObserved must describe cover PNG (>=20 chars)")
    _assert_not_template_placeholder(
        str(cover_insp.get("visibleObjectsObserved", "")), "coverInspection.visibleObjectsObserved"
    )

    beats = episode.get("beats", [])
    beat_insps = critique.get("beatInspections", [])
    if not isinstance(beat_insps, list) or len(beat_insps) != len(beats):
        raise ValueError(f"beatInspections must have 1 entry per beat ({len(beats)})")
    for idx, bi in enumerate(beat_insps):
        if not isinstance(bi, dict):
            raise ValueError(f"beatInspections[{idx}] must be an object")
        if len(str(bi.get("visiblePropsObserved", "")).strip()) < 20:
            raise ValueError(f"beatInspections[{idx}].visiblePropsObserved must be >=20 chars")
        _assert_not_template_placeholder(
            str(bi.get("visiblePropsObserved", "")), f"beatInspections[{idx}].visiblePropsObserved"
        )
        if len(str(bi.get("characterFraming", "")).strip()) < 10:
            raise ValueError(f"beatInspections[{idx}].characterFraming must be >=10 chars")
        _assert_not_template_placeholder(
            str(bi.get("characterFraming", "")), f"beatInspections[{idx}].characterFraming"
        )
        if len(str(bi.get("captionLegibility", "")).strip()) < 10:
            raise ValueError(f"beatInspections[{idx}].captionLegibility must be >=10 chars")
        _assert_not_template_placeholder(
            str(bi.get("captionLegibility", "")), f"beatInspections[{idx}].captionLegibility"
        )

    summary = str(critique.get("summary", "")).strip()
    if len(summary) < 25:
        raise ValueError("summary must be at least 25 characters")
    _assert_not_template_placeholder(summary, "summary")

    issues = critique.get("issuesFound", [])
    if not isinstance(issues, list):
        raise ValueError("issuesFound must be a list")

    sess_p = visual_session_path(mp4_path)
    vis_sess = (
        json.loads(sess_p.read_text(encoding="utf-8"))
        if sess_p.exists()
        else {"mp4Path": str(mp4_path), "rounds": []}
    )
    round_num = int(critique.get("round", len(vis_sess.get("rounds", [])) + 1))
    vis_sess.setdefault("rounds", []).append(
        {
            "round": round_num,
            "recordedAt": datetime.now().isoformat(),
            "mp4Sha256": cur_mp4_sha,
            "propsSha256": cur_props_sha,
            "decision": decision,
            "scores": scores,
            "issuesFound": issues,
            "summary": summary,
        }
    )
    sess_p.write_text(json.dumps(vis_sess, indent=2, ensure_ascii=False), encoding="utf-8")

    rev_p = visual_review_path(mp4_path)
    if decision == "revise":
        if rev_p.exists():
            rev_p.unlink()
        return {
            "status": "revision_required",
            "round": round_num,
            "mp4Sha256": cur_mp4_sha,
            "issuesFoundCount": len(issues),
            "nextAction": "Fix visual coordinates/props/manifest, re-render MP4/cover, re-extract frames, and re-submit visual critique.",
        }

    min_score = int(rules.get("critic", {}).get("minScoreToApprove", 8))
    for sk, sv in scores.items():
        if float(sv) < min_score:
            raise ValueError(f"Cannot approve visual QA: scores.{sk}={sv} < {min_score}")
    open_blockers = [i for i in issues if isinstance(i, dict) and i.get("severity") in ("blocker", "major")]
    if open_blockers:
        raise ValueError(f"Cannot approve visual QA with open blocker/major defects: {open_blockers}")

    verdict = {
        "status": "approved",
        "reviewedAt": datetime.now().isoformat(),
        "criticRounds": round_num,
        "reviewer": critique["reviewerRole"],
        "reviewerModel": critique["reviewerModel"],
        "mp4Sha256": cur_mp4_sha,
        "propsSha256": cur_props_sha,
        "episodeSha256": cur_ep_sha,
        "visualSenseScore": scores["visualSenseScore"],
        "scores": scores,
        "sfxVerified": True,
        "observedSfxCues": sfx_files,
        "coverInspected": True,
        "coverInspection": cover_insp,
        "beatInspections": beat_insps,
        "notes": summary,
        "mp4Path": str(mp4_path),
        "framesDir": str(out_dir),
    }
    rev_p.write_text(json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"reviewPath": str(rev_p), **verdict}


def verify_visual_review_artifact(
    mp4_path: pathlib.Path,
    props_path: pathlib.Path | None = None,
    ep_path: pathlib.Path | None = None,
    rules: dict[str, Any] | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    rules = rules or load_editorial_rules()
    if not mp4_path.exists():
        return False, f"Rendered MP4 missing: {mp4_path}", {}
    rev_p = visual_review_path(mp4_path)
    if not rev_p.exists():
        return False, f"Visual QA review missing ({rev_p.name}); run llm_review.py frames + critique first", {}
    try:
        review = json.loads(rev_p.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"Unreadable visual QA review ({rev_p.name}): {exc}", {}

    if review.get("status") != "approved":
        return False, f"Visual QA review status is {review.get('status')!r}, not 'approved'", review

    model_err = _check_lightweight_model(str(review.get("reviewerModel", "")), rules)
    if model_err:
        return False, model_err, review

    cur_mp4_sha = compute_file_sha256(mp4_path)
    if review.get("mp4Sha256") != cur_mp4_sha:
        return (
            False,
            f"Visual review mp4Sha256 mismatch ({review.get('mp4Sha256')!r} != rendered {cur_mp4_sha!r}); video was re-rendered without re-review!",
            review,
        )

    if props_path and props_path.exists():
        props = json.loads(props_path.read_text(encoding="utf-8"))
        for sf in {str(s.get("file", "")).strip() for s in props.get("sfxCues", []) if s.get("file")}:
            reason = _find_banned_sfx_reason(sf, rules)
            if reason:
                return False, f"Props contain forbidden SFX: {reason}", review
        cur_props_sha = compute_file_sha256(props_path)
        if review.get("propsSha256") != cur_props_sha:
            return (
                False,
                f"Visual review propsSha256 mismatch ({review.get('propsSha256')!r} != {cur_props_sha!r})",
                review,
            )

    if ep_path and ep_path.exists():
        episode = json.loads(ep_path.read_text(encoding="utf-8"))
        cur_ep_sha = compute_manifest_sha256(episode)
        if review.get("episodeSha256") != cur_ep_sha:
            return False, "Visual review episodeSha256 does not match current episode JSON", review
        beat_insps = review.get("beatInspections", [])
        if len(beat_insps) != len(episode.get("beats", [])):
            return False, "Visual review beatInspections count does not match episode beats", review

    if not review.get("coverInspected") or not review.get("sfxVerified"):
        return False, "Visual review missing coverInspected or sfxVerified confirmation", review

    min_score = int(rules.get("critic", {}).get("minScoreToApprove", 8))
    if float(review.get("visualSenseScore", 0) or 0) < min_score:
        return False, f"Visual QA visualSenseScore={review.get('visualSenseScore')!r} < {min_score}", review
    review_scores = review.get("scores", {})
    if isinstance(review_scores, dict) and review_scores:
        for sk in ("propFidelity", "framingAndComposition", "captionReadability", "visualSenseScore"):
            if float(review_scores.get(sk, 0) or 0) < min_score:
                return False, f"Visual QA score {sk}={review_scores.get(sk)!r} < {min_score}", review

    return True, str(rev_p), review


def cmd_frames(args: argparse.Namespace) -> None:
    rules = load_editorial_rules()
    mp4_path = pathlib.Path(args.mp4)
    props_path = pathlib.Path(args.props)
    ep_path = pathlib.Path(args.episode)
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else mp4_path.parent / "frames" / mp4_path.stem

    if args.submit_critique:
        critique = json.loads(pathlib.Path(args.submit_critique).read_text(encoding="utf-8"))
        try:
            res = _validate_and_apply_visual_critique(mp4_path, props_path, ep_path, out_dir, critique, rules)
        except Exception as exc:
            print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
            raise SystemExit(1)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.approve or args.reject:
        if args.reject:
            rev_p = visual_review_path(mp4_path)
            verdict = {
                "status": "rejected",
                "reviewedAt": datetime.now().isoformat(),
                "reviewer": args.reviewer,
                "notes": args.notes or "Rejected by reviewer",
                "mp4Path": str(mp4_path),
            }
            rev_p.write_text(json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
            print(json.dumps({"reviewPath": str(rev_p), **verdict}, indent=2, ensure_ascii=False))
            return
        print(
            json.dumps(
                {
                    "error": (
                        "Direct --approve without --submit-critique is disabled. "
                        "Extract frames, inspect all -mid/-late/-cover PNGs with Visual QA Critic, "
                        "and submit structured JSON via --submit-critique."
                    )
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        raise SystemExit(1)

    ok_script, msg_script, _ = verify_script_review_artifact(ep_path, rules)
    if not ok_script:
        print(json.dumps({"error": f"Script QA prerequisite failed: {msg_script}"}), file=sys.stderr)
        raise SystemExit(1)

    props = json.loads(props_path.read_text(encoding="utf-8"))
    episode = json.loads(ep_path.read_text(encoding="utf-8"))

    # Verify SFX before even analyzing frames
    sfx_files = sorted({str(s.get("file", "")).strip() for s in props.get("sfxCues", []) if s.get("file")})
    for sf in sfx_files:
        reason = _find_banned_sfx_reason(sf, rules)
        if reason:
            print(json.dumps({"error": f"Rendered props contain banned SFX: {reason}"}), file=sys.stderr)
            raise SystemExit(1)

    frames = extract_beat_frames(mp4_path, props, episode, out_dir)
    cover_path = mp4_path.with_name(mp4_path.stem + "-cover.png")
    mp4_sha = compute_file_sha256(mp4_path)
    props_sha = compute_file_sha256(props_path)
    ep_sha = compute_manifest_sha256(episode)

    out: dict[str, Any] = {
        "mode": "adversarial_vision_critic_required",
        "mp4Path": str(mp4_path),
        "coverPath": str(cover_path),
        "coverExists": cover_path.exists(),
        "mp4Sha256": mp4_sha,
        "propsSha256": props_sha,
        "episodeSha256": ep_sha,
        "observedSfxCues": sfx_files,
        "reviewPath": str(visual_review_path(mp4_path)),
        "frames": frames,
        "critiqueTemplate": _visual_critique_template(mp4_sha, props_sha, ep_sha, cover_path, frames, sfx_files),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Adversarial Multi-Pass LLM Script Critic & Visual Frame Inspector")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("script", help="Audit episode script or submit multi-pass critic JSON")
    sc.add_argument("episode", help="Path to episode JSON")
    sc.add_argument("--submit-critique", default="", help="Path to structured script critique JSON from Adversarial Critic")
    sc.add_argument("--approve", action="store_true", help="Deprecated without --submit-critique")
    sc.add_argument("--reject", action="store_true")
    sc.add_argument("--reviewer", default="topic-hunter-adversarial-critic")
    sc.add_argument("--notes", default="")

    fr = sub.add_parser("frames", help="Extract beat frames from rendered MP4 or submit visual critic JSON")
    fr.add_argument("--mp4", required=True, help="Path to rendered MP4")
    fr.add_argument("--props", required=True, help="Path to rendered *.props.json")
    fr.add_argument("--episode", required=True, help="Path to source episode JSON")
    fr.add_argument("--out-dir", default="", help="Output directory for PNG frames")
    fr.add_argument("--submit-critique", default="", help="Path to structured visual critique JSON from Visual QA Critic")
    fr.add_argument("--approve", action="store_true", help="Deprecated without --submit-critique")
    fr.add_argument("--reject", action="store_true")
    fr.add_argument("--reviewer", default="visual-qa-adversarial-critic")
    fr.add_argument("--notes", default="")

    args = parser.parse_args()
    if args.cmd == "script":
        cmd_script(args)
    else:
        cmd_frames(args)


if __name__ == "__main__":
    main()
