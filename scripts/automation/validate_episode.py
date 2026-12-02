#!/usr/bin/env python3
"""Strict validator for structured Curiosity (EN/Hinglish) and Mythology episode manifests."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import re
import sys
from typing import Any


def compute_manifest_sha256(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_file_sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
EDITORIAL_RULES_PATH = PROJECT_ROOT / "automation" / "config" / "editorial_rules.json"

DEFAULT_EDITORIAL_RULES: dict[str, Any] = {
    "audio": {
        "bannedSfxSubstrings": ["shankh", "conch"],
        "allowedSfxFiles": ["whoosh.wav", "ding.wav", "bow-twang.wav", "boom.wav"],
    },
    "hooks": {
        "requireCuriosityGapHook": True,
        "bannedHinglishFirstWords": ["ruko", "wait"],
        "rejectDateFirstOpeners": True,
        "requireClosingCommentCta": True,
        "preferredEnglishCommentCta": "Comment below!",
        "preferredHinglishCommentCta": "Comment kijiye!",
    },
    "duration": {
        "minBeats": 5,
        "maxBeats": 9,
        "targetMinSec": 45,
        "targetIdealMaxSec": 60,
        "hardMaxSec": 80,
        "minWordsProduction": 92,
        "maxWordsProduction": 195,
        "estimatedWps": 2.35,
    },
    "visuals": {
        "forbidAnachronisticPropsInAncientEpics": True,
        "ancientEpicCategories": ["Ramayana", "Mahabharata"],
        "modernPropKindsForbiddenInAncientEpics": [
            "cannon_battery",
            "rocket",
            "atom_model",
            "modern_ship",
            "steam_locomotive",
            "steel_truss_crane",
            "gear_system",
        ],
        "modernCharPropsForbiddenInAncientEpics": [
            "cannonball",
            "tablet",
            "flask",
            "telescope",
        ],
        "modernRolesForbiddenInAncientEpics": [
            "engineer",
            "scientist",
            "boss",
            "naval_captain",
        ],
        "unmodeledPhysicalSubjects": [
            "airplane",
            "aircraft",
            "jetliner",
            "airliner",
            "aeroplane",
            "plane",
            "jet",
            "helicopter",
            "submarine",
            "car",
            "automobile",
            "tank",
            "motorcycle",
            "bicycle",
            "smartphone",
            "microscope",
            "telescope",
            "drone",
        ],
        "requireDomainMatchedHeroProps": True,
    },
    "critic": {
        "minScoreToApprove": 8,
        "maxScoreWithoutIssuesCap": 9,
        "requireAdversarialRevisionPass": True,
        "minRound1Improvements": 2,
    },
    "publishing": {
        "youtubeSelfDeclaredMadeForKids": False,
        "requireCriticApprovalBeforePublish": True,
        "requireCleanupAfterPublish": True,
    },
}


def load_editorial_rules() -> dict[str, Any]:
    if not EDITORIAL_RULES_PATH.exists():
        return DEFAULT_EDITORIAL_RULES
    loaded = json.loads(EDITORIAL_RULES_PATH.read_text(encoding="utf-8"))
    merged = json.loads(json.dumps(DEFAULT_EDITORIAL_RULES))
    for k, v in loaded.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update(v)
        else:
            merged[k] = v
    return merged


VALID_ENVIRONMENTS = {
    "canyon_gorge",
    "workshop_lab",
    "science_lab",
    "colorado_springs",
    "city_skyline",
    "stadium_arena",
    "space_cosmos",
    "ocean_coast",
    "harbor_port",
    "shipyard_dock",
    "railroad_tracks",
    "factory_industrial",
    "aviation_runway",
    "airport_hangar",
    "arctic_tundra",
    "desert_dunes",
    "underground_mine",
    "medical_clinic",
    "control_room",
    "deep_ocean_abyss",
    "royal_hall",
    "myth_palace",
    "myth_forest",
    "myth_battlefield",
}

VALID_SKY_MOODS = {
    "daylight",
    "sunset",
    "dusk_crimson",
    "night_cosmos",
    "golden_divine",
    "storm",
}

VALID_CAMERAS = {
    "wide_establishing",
    "track_push_in",
    "low_hero",
    "two_shot_dialogue",
    "close_detail",
    "overhead_reveal",
    "dramatic_orbit",
}

VALID_ROLES = {
    "narrator",
    "engineer",
    "boss",
    "scientist",
    "athlete",
    "explorer",
    "royal_king",
    "naval_captain",
    "warrior_prince",
    "divine_guide",
    "vanara_hero",
    "sage",
    "demon_king",
}

VALID_MOODS = {
    "neutral",
    "excited",
    "smirk",
    "angry",
    "rage",
    "worried",
    "determined",
    "serene",
}

VALID_CHAR_PROPS = {
    "none",
    "saw",
    "cane",
    "flask",
    "scroll",
    "tablet",
    "trophy",
    "bow",
    "flute",
    "gada",
    "trident",
    "crown",
    "telescope",
    "hammer",
    "cannonball",
}

VALID_PROPS = {
    "arch_bridge",
    "steam_locomotive",
    "steel_truss_crane",
    "gear_system",
    "rocket",
    "atom_model",
    "tesla_coil",
    "stadium_goal",
    "sports_ball",
    "divine_chakra",
    "divine_bow_Stand",
    "palace_throne",
    "chariot",
    "explosion_cloud",
    "comparison_gauge",
    "monument_pillar",
    "earth_globe",
    "warship_galleon",
    "modern_ship",
    "balance_scale",
    "story_banner",
    "cannon_battery",
    "planted_foot_aura",
    "yagna_fire_altar",
    "copper_kalash",
    "vedic_manuscript",
}

GENERIC_FALLBACK_PROPS = {
    "comparison_gauge",
    "monument_pillar",
    "story_banner",
    "balance_scale",
}

VALID_PROP_ACTIONS = {
    "static",
    "drive_across",
    "spin",
    "launch",
    "pulse",
    "shake",
    "explode",
    "flex_gap",
    "sail",
    "tilt_test",
    "rock",
    "sink",
    "submerged",
    "tip_over",
}

CURIOSITY_HOOK_PATTERNS = re.compile(
    r"(\?|^(why|how|wait|imagine|what if|ever wondered|nobody|why did|how did|did you know|kyun|kaise|socho|aakhir|kya aapko|kya apko|kya aap|kya aapne|rahasya|yeh sach|purane zamane))",
    re.IGNORECASE,
)

DATE_FIRST_PATTERN = re.compile(
    r"^(in\s+\d{3,4}|during\s+the\s+\d|on\s+[a-z]+\s+\d|\d{3,4}\s+mein\b)",
    re.IGNORECASE,
)

CLOSING_EN_COMMENT_CTA_PATTERN = re.compile(
    r"\?\s*[^?]*\b(comment\s+below|drop\s+(?:your\s+)?(?:thoughts|answer|view|reply)\s+below|tell\s+us\s+in\s+the\s+comments)\b",
    re.IGNORECASE,
)

CLOSING_HI_COMMENT_CTA_PATTERN = re.compile(
    r"\?\s*[^?]*\b(comment\s+(?:kijye|kijiye|karein|karo|batao|bataiye|zaroor\s+(?:kijye|kijiye)|below))\b",
    re.IGNORECASE,
)


def _find_banned_sfx_reason(sfx_file: str, rules: dict[str, Any]) -> str | None:
    audio_rules = rules.get("audio", {})
    low = sfx_file.strip().lower()
    base = pathlib.Path(low).name
    for sub in audio_rules.get("bannedSfxSubstrings", []):
        if str(sub).lower() in low:
            return f"forbidden SFX {sfx_file!r} matches banned pattern {sub!r}"
    allowed = {str(x).lower() for x in audio_rules.get("allowedSfxFiles", [])}
    if allowed and base not in allowed:
        return f"unsupported SFX {sfx_file!r} (allowed: {sorted(allowed)})"
    return None


def validate_episode_data(data: dict[str, Any], rules: dict[str, Any] | None = None) -> list[str]:
    rules = rules or load_editorial_rules()
    errors: list[str] = []

    for req in ("episodeId", "track", "category", "topicTitle", "beats", "variants"):
        if req not in data:
            errors.append(f"Missing top-level field: {req}")

    ep_id = str(data.get("episodeId", ""))
    is_sample = ep_id.startswith("sample-")
    track = data.get("track")
    category = str(data.get("category", ""))
    if track not in ("curiosity", "mythology"):
        errors.append(f"Invalid track: {track!r} (expected 'curiosity' or 'mythology')")

    dur_rules = rules.get("duration", {})
    min_beats = 3 if is_sample else int(dur_rules.get("minBeats", 5))
    max_beats = 10 if is_sample else int(dur_rules.get("maxBeats", 9))

    beats = data.get("beats", [])
    if not isinstance(beats, list) or not (min_beats <= len(beats) <= max_beats):
        errors.append(
            f"beats must contain {min_beats} to {max_beats} scenes matching beat cues (target 45-60s, max 80s)"
        )

    vis_rules = rules.get("visuals", {})
    is_ancient_epic = (
        vis_rules.get("forbidAnachronisticPropsInAncientEpics", True)
        and track == "mythology"
        and category in set(vis_rules.get("ancientEpicCategories", []))
    )
    forbidden_epic_props = set(vis_rules.get("modernPropKindsForbiddenInAncientEpics", []))
    forbidden_epic_char_props = set(vis_rules.get("modernCharPropsForbiddenInAncientEpics", []))
    forbidden_epic_roles = set(vis_rules.get("modernRolesForbiddenInAncientEpics", []))

    for i, beat in enumerate(beats):
        bid = beat.get("id", f"beat[{i}]")
        if beat.get("environment") not in VALID_ENVIRONMENTS:
            errors.append(f"{bid}: invalid environment {beat.get('environment')!r}")
        if beat.get("skyMood") not in VALID_SKY_MOODS:
            errors.append(f"{bid}: invalid skyMood {beat.get('skyMood')!r}")
        if beat.get("camera") not in VALID_CAMERAS:
            errors.append(f"{bid}: invalid camera {beat.get('camera')!r}")

        for ch in beat.get("characters", []):
            role = ch.get("role")
            mood = ch.get("mood")
            cprop = ch.get("prop")
            if role not in VALID_ROLES:
                errors.append(f"{bid}: invalid character role {role!r}")
            if mood not in VALID_MOODS:
                errors.append(f"{bid}: invalid character mood {mood!r}")
            if cprop and cprop not in VALID_CHAR_PROPS:
                errors.append(f"{bid}: invalid character prop {cprop!r}")
            if is_ancient_epic:
                if role in forbidden_epic_roles:
                    errors.append(
                        f"{bid}: anachronistic modern character role {role!r} inside {category} epic"
                    )
                if cprop and cprop in forbidden_epic_char_props:
                    errors.append(
                        f"{bid}: anachronistic modern character prop {cprop!r} inside {category} epic"
                    )

        for pr in beat.get("props", []):
            pkind = pr.get("kind")
            if pkind not in VALID_PROPS:
                errors.append(f"{bid}: invalid prop kind {pkind!r}")
            if pr.get("action") and pr.get("action") not in VALID_PROP_ACTIONS:
                errors.append(f"{bid}: invalid prop action {pr.get('action')!r}")
            if is_ancient_epic and pkind in forbidden_epic_props:
                errors.append(
                    f"{bid}: anachronistic modern prop {pkind!r} inside ancient {category} episode"
                )

        for sfx in beat.get("sfx", []):
            sfx_file = str(sfx.get("file", "")).strip()
            if not sfx_file:
                errors.append(f"{bid}: empty SFX filename")
                continue
            reason = _find_banned_sfx_reason(sfx_file, rules)
            if reason:
                errors.append(f"{bid}: {reason}")

    # Subject-to-visual coherence checks
    all_prop_kinds = {pr.get("kind") for b in beats for pr in b.get("props", [])}
    all_char_roles = {ch.get("role") for b in beats for ch in b.get("characters", [])}
    all_envs = {b.get("environment") for b in beats}
    topic_lower = str(data.get("topicTitle", "")).lower()

    if any(w in topic_lower for w in ("ship", "warship", "galleon", "titanic", "vessel", "boat")):
        if not (all_prop_kinds & {"warship_galleon", "modern_ship"}):
            errors.append(
                "Topic mentions a ship/warship/vessel, so at least one beat MUST render 'warship_galleon' or 'modern_ship'"
            )
        if not (all_envs & {"ocean_coast", "harbor_port", "shipyard_dock"}):
            errors.append(
                "Maritime/ship topic must use at least one maritime environment ('harbor_port', 'ocean_coast', or 'shipyard_dock')"
            )
    if any(w in topic_lower for w in ("train", "railroad", "locomotive", "railway")):
        if "steam_locomotive" not in all_prop_kinds:
            errors.append("Topic mentions trains/railroads, so at least one beat should include 'steam_locomotive'")
        if not (all_envs & {"railroad_tracks", "factory_industrial", "workshop_lab"}):
            errors.append(
                "Railway topic must use at least one railway/industrial environment ('railroad_tracks', 'factory_industrial', or 'workshop_lab')"
            )
    if any(w in topic_lower for w in ("aviation", "airplane", "aeroplane", "aircraft", "runway", "flight", "pilot", "hangar")):
        if not (all_envs & {"aviation_runway", "airport_hangar", "workshop_lab", "city_skyline"}):
            errors.append(
                "Aviation topic must use at least one aviation environment ('aviation_runway', 'airport_hangar', 'workshop_lab', or 'city_skyline')"
            )
    if any(w in topic_lower for w in ("mine", "mining", "underground", "cave", "tunnel", "subterranean")):
        if not (all_envs & {"underground_mine", "canyon_gorge", "workshop_lab"}):
            errors.append(
                "Underground/mining topic must use at least one subterranean environment ('underground_mine', 'canyon_gorge', or 'workshop_lab')"
            )
    if any(w in topic_lower for w in ("arctic", "antarctica", "polar", "glacier", "tundra", "frost", "subzero")):
        if not (all_envs & {"arctic_tundra"}):
            errors.append("Polar/arctic topic must use 'arctic_tundra'")
    if any(w in topic_lower for w in ("desert", "dune", "sahara", "arid", "sandstorm")):
        if not (all_envs & {"desert_dunes", "canyon_gorge"}):
            errors.append("Desert topic must use 'desert_dunes' or 'canyon_gorge'")
    if any(w in topic_lower for w in ("medical", "clinic", "hospital", "surgery", "doctor", "medicine", "vaccine", "pathogen", "virus")):
        if not (all_envs & {"medical_clinic", "science_lab"}):
            errors.append("Medical topic must use 'medical_clinic' or 'science_lab'")
    if any(w in topic_lower for w in ("control room", "bunker", "telemetry", "radar", "early warning", "nuclear alarm")):
        if not (all_envs & {"control_room", "science_lab"}):
            errors.append("Control room/radar/alarm topic must use 'control_room' or 'science_lab'")
    if any(w in topic_lower for w in ("deep sea", "ocean abyss", "mariana trench", "underwater abyss")):
        if not (all_envs & {"deep_ocean_abyss", "ocean_coast"}):
            errors.append("Deep ocean topic must use 'deep_ocean_abyss' or 'ocean_coast'")
    if "bridge" in topic_lower and "arch_bridge" not in all_prop_kinds:
        errors.append("Topic mentions a bridge, so at least one beat should include 'arch_bridge'")
    if any(w in topic_lower for w in ("rocket", "spacecraft", "apollo", "saturn", "mars", "moon landing", "orbit")):
        if not (all_prop_kinds & {"rocket", "earth_globe"}) and "space_cosmos" not in all_envs:
            errors.append("Space/rocket topic must render 'rocket'/'earth_globe' or 'space_cosmos'")
    if any(w in topic_lower for w in ("stadium", "football", "soccer", "goal", "olympic", "marathon", "cricket")):
        if "stadium_goal" not in all_prop_kinds and "athlete" not in all_char_roles and "stadium_arena" not in all_envs:
            errors.append("Sports topic must feature 'athlete', 'stadium_goal', or 'stadium_arena'")
    if category == "Vedas" or any(w in topic_lower for w in ("veda", "rigveda", "atharvaveda", "kalash", "surya arghya", "yagna")):
        if not (all_prop_kinds & {"copper_kalash", "yagna_fire_altar", "vedic_manuscript"}):
            errors.append(
                "Vedic topic must include at least one authentic Vedic 3D prop ('copper_kalash', 'yagna_fire_altar', or 'vedic_manuscript')"
            )

    if track == "curiosity" and len(beats) >= 4 and vis_rules.get("requireScriptDrivenDiverseEnvironments", True):
        min_envs = int(vis_rules.get("minDistinctEnvironments", 2))
        distinct_envs = {b.get("environment") for b in beats if b.get("environment")}
        if len(distinct_envs) < min_envs:
            errors.append(
                f"Curiosity episode has only {len(distinct_envs)} distinct environment(s) across {len(beats)} beats {sorted(distinct_envs)}; require >= {min_envs} distinct environments to avoid repetitive backgrounds."
            )

    if not is_sample and vis_rules.get("requireDomainMatchedHeroProps", True):
        non_generic_props = {
            p for p in all_prop_kinds if p and p not in (GENERIC_FALLBACK_PROPS | {"explosion_cloud"})
        }
        if not non_generic_props:
            errors.append(
                "Episode uses only generic fallback props (comparison_gauge/monument_pillar/story_banner/balance_scale); include real domain-specific 3D props matching the story."
            )
        if beats:
            beat1_non_generic = {
                pr.get("kind")
                for pr in beats[0].get("props", [])
                if pr.get("kind") and pr.get("kind") not in (GENERIC_FALLBACK_PROPS | {"explosion_cloud"})
            }
            if not beat1_non_generic:
                errors.append(
                    "Beat 1 (hook/cover frame) must showcase a domain-specific 3D hero prop (not solely comparison_gauge/monument_pillar/story_banner/balance_scale)."
                )
            beats_with_hero = sum(
                1
                for b in beats
                if any(
                    pr.get("kind") and pr.get("kind") not in (GENERIC_FALLBACK_PROPS | {"explosion_cloud"})
                    for pr in b.get("props", [])
                )
            )
            min_hero_beats = max(1, math.ceil(len(beats) * 0.5))
            if beats_with_hero < min_hero_beats:
                errors.append(
                    f"Only {beats_with_hero}/{len(beats)} beats include a domain-specific 3D hero prop (require >= {min_hero_beats}); avoid relying on generic banners/gauges."
                )

    variants = data.get("variants", {})
    if track == "curiosity":
        for req_var in ("en", "hinglish"):
            if req_var not in variants:
                errors.append(f"Curiosity episodes must include variant {req_var!r} so EN & Hinglish share animation")
    elif track == "mythology":
        if not variants:
            errors.append("Mythology episode must include at least one language variant ('hinglish' or 'en')")

    hook_rules = rules.get("hooks", {})
    banned_hi_words = {str(w).lower() for w in hook_rules.get("bannedHinglishFirstWords", ["ruko", "wait"])}
    min_words = int(dur_rules.get("minWordsProduction", 92))
    max_words = int(dur_rules.get("maxWordsProduction", 195))

    for var_name, vdata in variants.items():
        if not vdata.get("coverHeadline"):
            errors.append(f"variant.{var_name}: missing coverHeadline")
        cues = vdata.get("cues", [])
        if len(cues) != len(beats):
            errors.append(
                f"variant.{var_name}: cues count ({len(cues)}) must match beats count ({len(beats)}) for locked shared visual animation"
            )
        word_count = 0
        for ci, cue in enumerate(cues):
            tokens = cue.get("tokens", [])
            if not tokens:
                errors.append(f"variant.{var_name}.cues[{ci}]: empty tokens list")
            for tok in tokens:
                txt = str(tok.get("display", "") if isinstance(tok, dict) else tok).strip()
                word_count += len([w for w in txt.split() if w])

        if not is_sample and cues:
            if word_count < min_words:
                errors.append(
                    f"variant.{var_name}: only {word_count} words (< {min_words} min for 45-60s runtime)"
                )
            elif word_count > max_words:
                errors.append(
                    f"variant.{var_name}: {word_count} words (> {max_words} max for <=80s runtime)"
                )

        if cues and track in ("curiosity", "mythology"):
            hook_text = " ".join(
                str(t.get("display", "") if isinstance(t, dict) else t)
                for t in cues[0].get("tokens", [])
            ).strip()
            if hook_rules.get("rejectDateFirstOpeners", True) and DATE_FIRST_PATTERN.match(hook_text):
                errors.append(
                    f"variant.{var_name}.cues[0]: opens with a textbook date/timestamp ({hook_text!r}); open with curiosity gap first!"
                )
            if not CURIOSITY_HOOK_PATTERNS.search(hook_text):
                errors.append(
                    f"variant.{var_name}.cues[0]: Beat 1 for {track} MUST open with a curiosity-gap hook (e.g. 'Kya aapko pata hai...', 'Did you know...', or '?') rather than stating a dry fact directly ({hook_text!r})"
                )
            if var_name == "hinglish":
                first_token = re.sub(r"^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$", "", hook_text.split()[0] if hook_text.split() else "").lower()
                if first_token in banned_hi_words:
                    errors.append(
                        f"variant.hinglish.cues[0]: forbidden Hinglish opener starting with {first_token!r} ({hook_text!r}); use 'Kya aapko pata hai...' instead!"
                    )

            if not is_sample and hook_rules.get("requireClosingCommentCta", True):
                closing_text = " ".join(
                    str(t.get("display", "") if isinstance(t, dict) else t)
                    for t in cues[-1].get("tokens", [])
                ).strip()
                if var_name == "hinglish":
                    if not CLOSING_HI_COMMENT_CTA_PATTERN.search(closing_text):
                        errors.append(
                            f"variant.hinglish.cues[-1]: final beat must ask an engaging question followed by 'Comment kijiye!' / 'Comment kijye!' / 'Comment below!' ({closing_text!r})"
                        )
                else:
                    if not CLOSING_EN_COMMENT_CTA_PATTERN.search(closing_text):
                        errors.append(
                            f"variant.{var_name}.cues[-1]: final beat must ask an engaging question followed by 'Comment below!' ({closing_text!r})"
                        )

        seo = vdata.get("seo", {})
        for platform in ("youtube", "instagram", "facebook"):
            p_seo = seo.get(platform)
            if not p_seo:
                errors.append(f"variant.{var_name}.seo: missing {platform} block")
                continue
            title = str(p_seo.get("title", "")).strip()
            desc = str(p_seo.get("description", "")).strip()
            tags = p_seo.get("hashtags", [])
            if platform == "youtube" and (not title or len(title) > 100):
                errors.append(f"variant.{var_name}.seo.youtube.title must be 1..100 chars (got {len(title)})")
            if not desc:
                errors.append(f"variant.{var_name}.seo.{platform}.description cannot be empty")
            if not isinstance(tags, list) or len(tags) < 3:
                errors.append(f"variant.{var_name}.seo.{platform}.hashtags must list at least 3 hashtags")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an automation episode JSON file")
    parser.add_argument("episode", help="Path to episode JSON")
    args = parser.parse_args()

    path = pathlib.Path(args.episode)
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_episode_data(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        raise SystemExit(1)
    print(f"VALID: {path.name} ({len(data['beats'])} beats, variants={list(data['variants'].keys())})")


if __name__ == "__main__":
    main()
