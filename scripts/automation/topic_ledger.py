#!/usr/bin/env python3
"""Manage deduplicated topic history and balanced category rotation across all 3 channels."""

from __future__ import annotations

import argparse
import difflib
import json
import pathlib
from datetime import datetime
from typing import Any

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
LEDGER_PATH = PROJECT_ROOT / "automation" / "state" / "topic-history.json"
CHANNELS_PATH = PROJECT_ROOT / "automation" / "config" / "channels.json"


def load_ledger(path: pathlib.Path = LEDGER_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"entries": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_ledger(data: dict[str, Any], path: pathlib.Path = LEDGER_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def next_categories(ledger: dict[str, Any]) -> dict[str, str]:
    cfg = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))
    cur_cats: list[str] = cfg.get(
        "curiosityCategories", ["history", "science", "engineering", "technology", "sports"]
    )
    myth_srcs: list[str] = cfg.get("mythologySources", ["Ramayana", "Mahabharata", "Vedas"])
    whatif_cats: list[str] = cfg.get(
        "whatifCategories",
        ["space_physics", "human_biology", "earth_geophysics", "tech_society", "time_quantum", "extreme_engineering"],
    )
    concept_cats: list[str] = cfg.get(
        "conceptCategories",
        ["mental_models", "cognitive_biases", "learning_science", "systems_thinking", "decision_theory", "economics_strategy"],
    )

    entries = ledger.get("entries", [])

    def _pick(track_name: str, cats: list[str]) -> str:
        t_entries = [e for e in entries if e.get("track") == track_name]
        counts = {c: sum(1 for e in t_entries if e.get("category") == c) for c in cats}
        last_c = t_entries[-1].get("category") if t_entries else None
        return sorted(cats, key=lambda c: (counts.get(c, 0), 1 if c == last_c else 0))[0]

    return {
        "curiosity": _pick("curiosity", cur_cats),
        "mythology": _pick("mythology", myth_srcs),
        "whatif": _pick("whatif", whatif_cats),
        "concept": _pick("concept", concept_cats),
    }


def check_duplicate(title: str, slug: str, ledger: dict[str, Any]) -> tuple[bool, str | None]:
    norm_t = title.strip().lower()
    norm_s = slug.strip().lower()
    for e in ledger.get("entries", []):
        et = str(e.get("title", "")).strip().lower()
        es = str(e.get("slug", "")).strip().lower()
        if norm_s and es and norm_s == es:
            return True, e.get("title")
        ratio = difflib.SequenceMatcher(None, norm_t, et).ratio()
        if ratio >= 0.72 or (norm_t and norm_t in et) or (et and et in norm_t):
            return True, e.get("title")
    return False, None


def main() -> None:
    parser = argparse.ArgumentParser(description="Curiosity & Mythology topic ledger CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("next", help="Recommend least-recently-used categories for today")
    sub.add_parser("recent", help="List recent covered topics")

    chk = sub.add_parser("check", help="Check whether a proposed topic duplicates history")
    chk.add_argument("--title", required=True)
    chk.add_argument("--slug", default="")

    rec = sub.add_parser("record", help="Record a published/rendered topic")
    rec.add_argument("--track", required=True, choices=["curiosity", "mythology", "whatif", "concept"])
    rec.add_argument("--category", required=True)
    rec.add_argument("--title", required=True)
    rec.add_argument("--slug", required=True)
    rec.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"))

    args = parser.parse_args()
    ledger = load_ledger()

    if args.cmd == "next":
        print(json.dumps(next_categories(ledger), indent=2))
    elif args.cmd == "recent":
        for e in ledger.get("entries", [])[-30:]:
            print(f"[{e.get('date')}] ({e.get('track')}/{e.get('category')}) {e.get('title')}")
    elif args.cmd == "check":
        dup, matched = check_duplicate(args.title, args.slug, ledger)
        print(json.dumps({"duplicate": dup, "matchedTitle": matched}))
        if dup:
            raise SystemExit(2)
    elif args.cmd == "record":
        dup, matched = check_duplicate(args.title, args.slug, ledger)
        if dup:
            print(f"Already recorded (matches {matched!r})")
            return
        ledger.setdefault("entries", []).append(
            {
                "date": args.date,
                "track": args.track,
                "category": args.category,
                "title": args.title,
                "slug": args.slug,
            }
        )
        save_ledger(ledger)
        print(f"Recorded {args.track}/{args.category}: {args.title}")


if __name__ == "__main__":
    main()
