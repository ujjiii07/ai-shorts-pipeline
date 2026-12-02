#!/usr/bin/env python3
"""Strict episode manifest validator for Hidden Ledger, Cold Case History, and Niti Vault."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
RULES_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "editorial_rules_mpt.json"
CHANNELS_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "channels_mpt.json"
BGM_CATALOG_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "bgm_catalog.json"

CURIOSITY_HOOK_PATTERNS = re.compile(
    r"(\?|^(why|how|what if|ever wondered|nobody|why did|how did|did you know|one free|one tiny|one decision|kyun|kaise|socho|aakhir|kya aapko|kya apko|kya aap|kya aapne|rahasya))",
    re.IGNORECASE,
)
DATE_FIRST_PATTERN = re.compile(r"^(in\s+\d{3,4}|during\s+the\s+\d|on\s+[a-z]+\s+\d|\d{3,4}\s+mein\b)", re.IGNORECASE)
SPOKEN_RAW_SYMBOL_PATTERN = re.compile(r"(\d|[$€£₹%])")


def compute_manifest_sha256(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_file_sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_ffmpeg() -> str:
    venv_ff = (
        PROJECT_ROOT
        / "MoneyPrinterTurbo"
        / ".venv"
        / "Lib"
        / "site-packages"
        / "imageio_ffmpeg"
        / "binaries"
        / "ffmpeg-win-x86_64-v7.1.exe"
    )
    if venv_ff.exists():
        return str(venv_ff)
    return "ffmpeg"


def load_rules() -> dict[str, Any]:
    return json.loads(RULES_PATH.read_text(encoding="utf-8-sig"))


def load_channels() -> dict[str, Any]:
    return json.loads(CHANNELS_PATH.read_text(encoding="utf-8-sig"))["channels"]


def find_banned_sfx_reason(sfx_file: str, rules: dict[str, Any]) -> str | None:
    audio_rules = rules.get("audio", {})
    low = sfx_file.strip().lower()
    base = pathlib.Path(low).name
    for sub in audio_rules.get("bannedSfxSubstrings", ["shankh", "conch"]):
        if str(sub).lower() in low:
            return f"forbidden SFX {sfx_file!r} matches banned pattern {sub!r}"
    allowed = {str(x).lower() for x in audio_rules.get("allowedSfxFiles", [])}
    if allowed and base not in allowed:
        return f"unsupported SFX {sfx_file!r} (allowed: {sorted(allowed)})"
    return None


def _non_empty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def validate_widget_spec(bid: str, w: dict[str, Any], valid_widgets: set[str]) -> list[str]:
    errs: list[str] = []
    kind = str(w.get("kind", "")).strip()
    if kind not in valid_widgets:
        return [f"{bid}: invalid widget kind {kind!r} (expected one of {sorted(valid_widgets)})"]

    if kind == "stat_bars":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: stat_bars widget requires non-empty 'title'")
        rows = w.get("rows")
        if not isinstance(rows, list) or not rows:
            errs.append(f"{bid}: stat_bars widget requires non-empty 'rows' list")
        else:
            for idx, r in enumerate(rows[:4]):
                if not isinstance(r, dict) or not _non_empty_str(r.get("label")):
                    errs.append(f"{bid}: stat_bars.rows[{idx}] requires non-empty 'label'")
                elif not _non_empty_str(r.get("valueLabel")) and not isinstance(r.get("ratio"), (int, float)):
                    errs.append(f"{bid}: stat_bars.rows[{idx}] requires 'valueLabel' or numeric 'ratio'")
    elif kind == "dossier_card":
        if not _non_empty_str(w.get("subjectName")):
            errs.append(f"{bid}: dossier_card widget requires non-empty 'subjectName'")
        if not _non_empty_str(w.get("highlight")) and not _non_empty_str(w.get("subtitle")):
            errs.append(f"{bid}: dossier_card widget requires non-empty 'highlight' or 'subtitle'")
    elif kind == "step_grid_2x2":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: step_grid_2x2 widget requires non-empty 'title'")
        cards = w.get("cards")
        if not isinstance(cards, list) or not cards:
            errs.append(f"{bid}: step_grid_2x2 widget requires non-empty 'cards' list")
        else:
            for idx, card in enumerate(cards[:4]):
                if not isinstance(card, dict) or not _non_empty_str(card.get("title")):
                    errs.append(f"{bid}: step_grid_2x2.cards[{idx}] requires non-empty 'title'")
    elif kind == "quote_highlighter":
        lines = w.get("lines")
        if not isinstance(lines, list) or not [x for x in lines if _non_empty_str(x)]:
            errs.append(f"{bid}: quote_highlighter widget requires non-empty 'lines' list of strings")
    elif kind == "running_receipt":
        if not _non_empty_str(w.get("header")):
            errs.append(f"{bid}: running_receipt widget requires non-empty 'header'")
        items = w.get("items")
        if not isinstance(items, list) or not items:
            errs.append(f"{bid}: running_receipt widget requires non-empty 'items' list")
        else:
            for idx, it in enumerate(items[:4]):
                if not isinstance(it, dict) or not _non_empty_str(it.get("label")) or not _non_empty_str(it.get("price")):
                    errs.append(f"{bid}: running_receipt.items[{idx}] requires non-empty 'label' and 'price'")
    elif kind == "multiplier_columns":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: multiplier_columns widget requires non-empty 'title'")
        for side in ("left", "right"):
            col = w.get(side)
            if not isinstance(col, dict) or not _non_empty_str(col.get("label")) or not _non_empty_str(col.get("valueLabel")):
                errs.append(f"{bid}: multiplier_columns.{side} requires non-empty 'label' and 'valueLabel'")
    elif kind == "radial_protocol":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: radial_protocol widget requires non-empty 'title'")
        if not _non_empty_str(w.get("valueText")):
            errs.append(f"{bid}: radial_protocol widget requires non-empty 'valueText'")
        pr_rules = w.get("rules")
        if not isinstance(pr_rules, list) or not pr_rules:
            errs.append(f"{bid}: radial_protocol widget requires non-empty 'rules' list")
        else:
            for idx, item in enumerate(pr_rules[:3]):
                if not isinstance(item, dict) or not _non_empty_str(item.get("text")):
                    errs.append(f"{bid}: radial_protocol.rules[{idx}] requires non-empty 'text'")
    elif kind == "split_versus":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: split_versus widget requires non-empty 'title'")
        l_title = w.get("leftTitle") or w.get("leftHeader")
        r_title = w.get("rightTitle") or w.get("rightHeader")
        if not _non_empty_str(l_title) or not _non_empty_str(r_title):
            errs.append(f"{bid}: split_versus widget requires non-empty left/right titles ('leftTitle'/'leftHeader' and 'rightTitle'/'rightHeader')")
        l_pts = [x for x in (w.get("leftPoints") or []) if _non_empty_str(x)] if isinstance(w.get("leftPoints"), list) else []
        r_pts = [x for x in (w.get("rightPoints") or []) if _non_empty_str(x)] if isinstance(w.get("rightPoints"), list) else []
        if not l_pts and not _non_empty_str(w.get("leftSub")):
            errs.append(f"{bid}: split_versus widget requires non-empty 'leftPoints' or 'leftSub'")
        if not r_pts and not _non_empty_str(w.get("rightSub")):
            errs.append(f"{bid}: split_versus widget requires non-empty 'rightPoints' or 'rightSub'")
    elif kind == "timeline_ribbon":
        if not _non_empty_str(w.get("title")):
            errs.append(f"{bid}: timeline_ribbon widget requires non-empty 'title'")
        events = w.get("events")
        if not isinstance(events, list) or not events:
            errs.append(f"{bid}: timeline_ribbon widget requires non-empty 'events' list")
        else:
            for idx, ev in enumerate(events[:4]):
                if not isinstance(ev, dict) or not _non_empty_str(ev.get("step")) or not _non_empty_str(ev.get("label")):
                    errs.append(f"{bid}: timeline_ribbon.events[{idx}] requires non-empty 'step' and 'label'")
    elif kind == "question_cta":
        if not _non_empty_str(w.get("pill")):
            errs.append(f"{bid}: question_cta widget requires non-empty 'pill'")
        if not any(_non_empty_str(w.get(k)) for k in ("line1", "line2", "line3")):
            errs.append(f"{bid}: question_cta widget requires at least one non-empty line ('line1'/'line2'/'line3')")

    return errs


def _cue_text(cue: dict[str, Any], field: str = "display") -> str:
    out: list[str] = []
    for tok in cue.get("tokens", []):
        if isinstance(tok, dict):
            val = str(tok.get(field, tok.get("display", ""))).strip()
        else:
            val = str(tok).strip()
        if val:
            out.append(val)
    return " ".join(out)


def validate_episode_data(data: dict[str, Any], rules: dict[str, Any] | None = None) -> list[str]:
    rules = rules or load_rules()
    channels = load_channels()
    bgm_cfg = json.loads(BGM_CATALOG_PATH.read_text(encoding="utf-8-sig")) if BGM_CATALOG_PATH.exists() else {}
    tracks_map = bgm_cfg.get("tracks", {})

    errors: list[str] = []
    for req in ("episodeId", "channelId", "category", "language", "topicTitle", "visualMode", "beats", "bgmSpec", "narration", "seo"):
        if req not in data:
            errors.append(f"Missing required field: {req}")

    ch_id = str(data.get("channelId", "")).strip()
    if ch_id not in channels:
        errors.append(f"Unknown channelId {ch_id!r} (valid: {sorted(channels.keys())})")
        ch_cfg: dict[str, Any] = {}
    else:
        ch_cfg = channels[ch_id]
        cat = str(data.get("category", "")).strip()
        if cat and cat not in ch_cfg.get("categories", []):
            errors.append(f"category {cat!r} invalid for {ch_id} (valid: {ch_cfg.get('categories')})")

    lang = str(data.get("language", "")).strip()
    if lang not in ("en", "hinglish"):
        errors.append(f"Invalid language {lang!r} (expected 'en' or 'hinglish')")
    elif ch_cfg:
        pol = ch_cfg.get("languagePolicy", "fixed_en")
        if pol == "fixed_en" and lang != "en":
            errors.append(f"Channel {ch_id} enforces fixed_en languagePolicy, got {lang!r}")
        elif pol == "fixed_hinglish" and lang != "hinglish":
            errors.append(f"Channel {ch_id} enforces fixed_hinglish languagePolicy, got {lang!r}")
        elif pol == "auto_by_topic":
            expected_lang = ch_cfg.get("autoLanguageByCategory", {}).get(str(data.get("category", "")), lang)
            if lang != expected_lang:
                errors.append(f"Channel {ch_id} auto_by_topic expects {expected_lang!r} for category {data.get('category')!r}, got {lang!r}")

    vis_rules = rules.get("visuals", {})
    valid_modes = set(vis_rules.get("validVisualModes", ["option-a", "option-d", "option-ad"]))
    visual_mode = str(data.get("visualMode", "")).strip()
    if visual_mode not in valid_modes:
        errors.append(f"Invalid visualMode {visual_mode!r} (expected one of {sorted(valid_modes)})")
    elif ch_cfg and ch_cfg.get("allowedVisualModes"):
        allowed_ch_modes = [str(m).strip() for m in ch_cfg.get("allowedVisualModes", []) if str(m).strip()]
        if allowed_ch_modes and visual_mode not in allowed_ch_modes:
            errors.append(f"Channel {ch_id} enforces allowedVisualModes={allowed_ch_modes}, got {visual_mode!r}")

    dur_rules = rules.get("duration", {})
    min_beats = int(dur_rules.get("minBeats", 6))
    max_beats = int(dur_rules.get("maxBeats", 10))
    beats = data.get("beats", [])
    if not isinstance(beats, list) or not (min_beats <= len(beats) <= max_beats):
        errors.append(f"beats must contain {min_beats}..{max_beats} beats (45-60s target, max 80s)")
        beats = [] if not isinstance(beats, list) else beats

    valid_motions = set(vis_rules.get("validMotionPresets", []))
    valid_widgets = set(vis_rules.get("validWidgetKinds", []))
    forbid_prompt_words = [str(w).lower() for w in vis_rules.get("forbidPromptTextKeywords", [])]
    ancient_cats = set(vis_rules.get("ancientMythCategories", []))
    is_ancient = str(data.get("category", "")) in ancient_cats
    anachronisms = [str(w).lower() for w in vis_rules.get("modernAnachronismWords", [])]

    cues = (data.get("narration") or {}).get("cues", [])
    if len(cues) != len(beats):
        errors.append(f"narration.cues count ({len(cues)}) must match beats count ({len(beats)})")

    prev_motion = ""
    widget_count = 0
    total_words = 0

    for i, b in enumerate(beats):
        bid = str(b.get("id") or f"beat-{i+1:02d}")
        mp = str(b.get("motionPreset", "")).strip()
        if valid_motions and mp not in valid_motions:
            errors.append(f"{bid}: invalid motionPreset {mp!r}")
        if prev_motion and mp == prev_motion and visual_mode in ("option-a", "option-ad"):
            errors.append(f"{bid}: motionPreset {mp!r} repeats previous beat; alternate camera motion across cuts")
        prev_motion = mp

        if visual_mode in ("option-a", "option-ad"):
            ip = str(b.get("imagePrompt", "")).strip()
            if len(ip) < 35:
                errors.append(f"{bid}: imagePrompt too short (<35 chars) for high-detail 9:16 scene generation")
            low_ip = ip.lower()
            for fw in forbid_prompt_words:
                if fw in low_ip:
                    errors.append(f"{bid}: imagePrompt contains forbidden text-in-image term {fw!r}")
            if is_ancient:
                for an in anachronisms:
                    if an in low_ip:
                        errors.append(f"{bid}: anachronistic modern term {an!r} inside ancient myth scene")

        w = b.get("widget")
        if w is not None:
            if not isinstance(w, dict):
                errors.append(f"{bid}: widget must be a dict or null")
            else:
                w_errs = validate_widget_spec(bid, w, valid_widgets)
                if w_errs:
                    errors.extend(w_errs)
                else:
                    widget_count += 1
        elif visual_mode == "option-d":
            errors.append(f"{bid}: visualMode 'option-d' requires a motion-graphic widget on every beat")

        for sfx in b.get("sfx", []):
            sf = str(sfx.get("file", "")).strip()
            if not sf:
                errors.append(f"{bid}: empty SFX file")
                continue
            reason = find_banned_sfx_reason(sf, rules)
            if reason:
                errors.append(f"{bid}: {reason}")

    if visual_mode == "option-ad" and beats and widget_count == 0:
        errors.append("visualMode 'option-ad' must include at least one glass HUD widget")

    # Validate BGM spec against audited catalog (or procedural tanpura moods)
    bgm_spec = data.get("bgmSpec") or {}
    track_ref = str(bgm_spec.get("track", "")).strip()
    if not track_ref:
        errors.append("bgmSpec.track cannot be empty")
    elif not track_ref.startswith("procedural:"):
        if track_ref not in tracks_map:
            errors.append(f"bgmSpec.track {track_ref!r} not found in bgm_catalog.json")
        elif tracks_map[track_ref].get("exclude"):
            errors.append(f"bgmSpec.track {track_ref!r} is marked excluded in bgm_catalog.json")

    # Validate narration tokens & length guardrails (45-60s target, 80s hard max)
    hook_rules = rules.get("hooks", {})
    banned_hi = {str(w).lower() for w in hook_rules.get("bannedHinglishFirstWords", ["ruko", "wait"])}
    min_words = int(dur_rules.get("minWordsProduction", 120))
    max_words = int(dur_rules.get("maxWordsProduction", 230))

    for ci, cue in enumerate(cues):
        toks = cue.get("tokens", [])
        if not toks:
            errors.append(f"narration.cues[{ci}]: empty tokens")
            continue
        for tok in toks:
            if not isinstance(tok, dict) or not str(tok.get("display", "")).strip():
                errors.append(f"narration.cues[{ci}]: every token must be {{display, spoken}}")
                break
            sp = str(tok.get("spoken", tok.get("display", ""))).strip()
            disp = str(tok.get("display", "")).strip()
            if SPOKEN_RAW_SYMBOL_PATTERN.search(sp):
                errors.append(
                    f"narration.cues[{ci}]: spoken token {sp!r} contains raw digits/currency/% — spell words out in 'spoken' so Edge WordBoundary stays aligned"
                )
            total_words += len([x for x in disp.split() if x])

    if cues:
        if total_words < min_words:
            errors.append(f"Total narration has {total_words} words (< {min_words} min for 45-60s runtime)")
        elif total_words > max_words:
            errors.append(f"Total narration has {total_words} words (> {max_words} max to stay safely under 80s / 1'20\")")

        hook_text = _cue_text(cues[0], "display")
        if hook_rules.get("rejectDateFirstOpeners", True) and DATE_FIRST_PATTERN.match(hook_text):
            errors.append(f"Beat 1 opens with a textbook date ({hook_text!r}); open with tension/question first")
        if hook_rules.get("requireCuriosityGapHook", True) and not CURIOSITY_HOOK_PATTERNS.search(hook_text):
            errors.append(f"Beat 1 must open with a curiosity-gap question or tension hook ({hook_text!r})")
        if lang == "hinglish":
            first_w = re.sub(r"^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$", "", hook_text.split()[0] if hook_text.split() else "").lower()
            if first_w in banned_hi:
                errors.append(f"Hinglish Beat 1 starts with banned word {first_w!r}; open with 'Kya aapko pata hai...'")

    # Validate SEO across YT, IG, FB
    seo = data.get("seo") or {}
    if not seo.get("coverHeadline"):
        errors.append("seo.coverHeadline cannot be empty")
    for plat in ("youtube", "instagram", "facebook"):
        p = seo.get(plat) or {}
        if plat == "youtube":
            t = str(p.get("title", "")).strip()
            if not t or len(t) > 100:
                errors.append(f"seo.youtube.title must be 1..100 chars (got {len(t)})")
        if not str(p.get("description", p.get("caption", ""))).strip():
            errors.append(f"seo.{plat}: description/caption cannot be empty")
        tags = p.get("hashtags", [])
        if not isinstance(tags, list) or len(tags) < 3:
            errors.append(f"seo.{plat}.hashtags must contain at least 3 tags")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an MPT 3-channel episode JSON manifest")
    parser.add_argument("episode", help="Path to episode JSON")
    args = parser.parse_args()

    path = pathlib.Path(args.episode)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    errors = validate_episode_data(data)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
    print(
        f"VALID: {path.name} (channel={data['channelId']}, mode={data['visualMode']}, "
        f"lang={data['language']}, beats={len(data['beats'])})"
    )


if __name__ == "__main__":
    main()
