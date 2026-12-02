#!/usr/bin/env python3
"""Cross-ledger deduplication and category balancer for Hidden Ledger, Cold Case History, and Niti Vault."""

from __future__ import annotations

import argparse
import difflib
import json
import pathlib
from datetime import datetime
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
MPT_LEDGER_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "topic-history.json"
LEGACY_LEDGER_PATH = PROJECT_ROOT / "automation" / "state" / "topic-history.json"
CHANNELS_PATH = PROJECT_ROOT / "automation_mpt" / "config" / "channels_mpt.json"


def _read_entries(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return [e for e in data.get("entries", []) if isinstance(e, dict)]
    except Exception:
        return []


def load_mpt_ledger() -> dict[str, Any]:
    if not MPT_LEDGER_PATH.exists():
        return {"entries": []}
    return json.loads(MPT_LEDGER_PATH.read_text(encoding="utf-8-sig"))


def save_mpt_ledger(data: dict[str, Any]) -> None:
    MPT_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    MPT_LEDGER_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _norm_tags(tags: list[str] | None) -> set[str]:
    return {t.strip().lower().replace(" ", "-") for t in (tags or []) if t and t.strip()}


def next_categories(slot: str = "morning") -> dict[str, Any]:
    cfg = json.loads(CHANNELS_PATH.read_text(encoding="utf-8-sig"))["channels"]
    entries = _read_entries(MPT_LEDGER_PATH)
    recs: dict[str, Any] = {}

    for cid, ch in cfg.items():
        cats = ch.get("categories", [])
        ch_entries = [e for e in entries if e.get("channelId") == cid]
        counts = {c: sum(1 for e in ch_entries if e.get("category") == c) for c in cats}
        last_cat = ch_entries[-1].get("category") if ch_entries else None
        # Encourage balanced rotation; on Niti Vault alternate mythology vs dark-persuasion when equal
        sorted_cats = sorted(cats, key=lambda c: (counts.get(c, 0), 1 if c == last_cat else 0))
        chosen = sorted_cats[0] if sorted_cats else ""
        lang_policy = ch.get("languagePolicy", "fixed_en")
        lang = ch.get("defaultLanguage", "en")
        if lang_policy == "auto_by_topic":
            lang = ch.get("autoLanguageByCategory", {}).get(chosen, lang)
        rec_item: dict[str, Any] = {
            "channelName": ch["displayName"],
            "recommendedCategory": chosen,
            "language": lang,
            "preferredVisualModes": ch.get("preferredVisualModes", ["option-ad"]),
        }
        if ch.get("allowedVisualModes"):
            rec_item["allowedVisualModes"] = ch["allowedVisualModes"]
        recs[cid] = rec_item
    return {"slot": slot, "recommendations": recs}


def check_duplicate(
    title: str,
    slug: str,
    entity_tags: list[str] | None = None,
) -> tuple[bool, str | None, str | None]:
    norm_t = title.strip().lower()
    norm_s = slug.strip().lower()
    want_tags = _norm_tags(entity_tags)

    sources = [("mpt", _read_entries(MPT_LEDGER_PATH)), ("legacy", _read_entries(LEGACY_LEDGER_PATH))]
    for source_name, rows in sources:
        for e in rows:
            et = str(e.get("title", "")).strip().lower()
            es = str(e.get("slug", "")).strip().lower()
            if norm_s and es and norm_s == es:
                return True, e.get("title"), f"{source_name}:exact_slug"
            ratio = difflib.SequenceMatcher(None, norm_t, et).ratio()
            if ratio >= 0.72 or (norm_t and norm_t in et) or (et and et in norm_t):
                return True, e.get("title"), f"{source_name}:title_similarity({ratio:.2f})"
            etags = _norm_tags(e.get("entityTags", []))
            overlap = want_tags & etags
            # If >=2 canonical entities overlap (e.g. ["enron", "accounting-fraud"]), flag as semantic duplicate
            if len(overlap) >= 2:
                return True, e.get("title"), f"{source_name}:entity_overlap({sorted(overlap)})"
    return False, None, None


def main() -> None:
    cfg = json.loads(CHANNELS_PATH.read_text(encoding="utf-8-sig"))["channels"]
    parser = argparse.ArgumentParser(description="Cross-ledger topic deduplication and balancer for MPT channels")
    sub = parser.add_subparsers(dest="cmd", required=True)

    nxt = sub.add_parser("next", help="Recommend least-used categories across all 3 new channels")
    nxt.add_argument("--slot", default="morning", choices=["morning", "evening"])

    sub.add_parser("recent", help="List recent covered topics across MPT + legacy ledgers")

    chk = sub.add_parser("check", help="Check topic uniqueness against both MPT and legacy topic histories")
    chk.add_argument("--title", required=True)
    chk.add_argument("--slug", default="")
    chk.add_argument("--tags", nargs="*", default=[], help="Canonical entity tags e.g. diderot luxury-spending")

    rec = sub.add_parser("record", help="Record a published/rendered MPT episode")
    rec.add_argument("--channel", required=True, choices=list(cfg.keys()))
    rec.add_argument("--category", required=True)
    rec.add_argument("--title", required=True)
    rec.add_argument("--slug", required=True)
    rec.add_argument("--language", required=True, choices=["en", "hinglish"])
    rec.add_argument("--visual-mode", required=True, choices=["option-a", "option-ad"])
    rec.add_argument("--tags", nargs="*", default=[])
    rec.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"))

    args = parser.parse_args()
    if args.cmd == "next":
        print(json.dumps(next_categories(args.slot), indent=2))
    elif args.cmd == "recent":
        for label, rows in [("legacy", _read_entries(LEGACY_LEDGER_PATH)[-15:]), ("mpt", _read_entries(MPT_LEDGER_PATH)[-20:])]:
            print(f"=== {label} ===")
            for e in rows:
                print(f"[{e.get('date')}] ({e.get('channelId') or e.get('track')}/{e.get('category')}) {e.get('title')}")
    elif args.cmd == "check":
        dup, matched, reason = check_duplicate(args.title, args.slug, args.tags)
        print(json.dumps({"duplicate": dup, "matchedTitle": matched, "reason": reason}))
        if dup:
            raise SystemExit(2)
    elif args.cmd == "record":
        dup, matched, reason = check_duplicate(args.title, args.slug, args.tags)
        if dup:
            print(f"Already recorded (matches {matched!r} via {reason})")
            return
        ledger = load_mpt_ledger()
        ledger.setdefault("entries", []).append(
            {
                "date": args.date,
                "channelId": args.channel,
                "category": args.category,
                "language": args.language,
                "visualMode": args.visual_mode,
                "title": args.title,
                "slug": args.slug,
                "entityTags": sorted(_norm_tags(args.tags)),
            }
        )
        save_mpt_ledger(ledger)
        print(f"Recorded {args.channel}/{args.category} ({args.visual_mode}): {args.title}")


if __name__ == "__main__":
    main()
