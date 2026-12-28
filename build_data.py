#!/usr/bin/env python3
"""Build cards_data.json from the two ManaBox CSV exports and embed it into index.html.

Tiers:
  new.csv                     -> 0.815 ("81.5% TCG Low")
  manabox-scan-2026-12-27.csv -> 0.86  ("86% TCG Low")
"""
import csv
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent

SOURCES = [
    ("new.csv", 0.815, "81.5% TCG Low"),
    ("manabox-scan-2026-12-27.csv", 0.86, "86% TCG Low"),
]

MARKER_RE = re.compile(
    r"const BUILTIN_CARDS = .*?; // __BUILTIN_CARDS__", re.DOTALL
)


def build_cards():
    cards = []
    counts = {}
    for filename, mult, label in SOURCES:
        path = BASE / filename
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        counts[filename] = len(rows)
        for row in rows:
            cards.append({
                "name": (row.get("Name") or "").strip(),
                "setCode": (row.get("Set code") or "").strip().upper(),
                "setName": (row.get("Set name") or "").strip(),
                "collectorNumber": (row.get("Collector number") or "").strip(),
                "foil": (row.get("Foil") or "normal").strip().lower(),
                "rarity": (row.get("Rarity") or "common").strip().lower(),
                "quantity": max(1, int(row.get("Quantity") or 1)),
                "scryfallId": (row.get("Scryfall ID") or "").strip(),
                "condition": (row.get("Condition") or "NM").strip().upper(),
                "language": (row.get("Language") or "en").strip(),
                "discountMultiplier": mult,
                "tierLabel": label,
            })
    return cards, counts


def main():
    cards, counts = build_cards()
    total = sum(counts.values())
    print("Row counts:", counts, "=> total:", total)
    assert total == 761, f"Expected 761 entries, got {total}"

    # 1) Write clean backup JSON (minified)
    json_path = BASE / "cards_data.json"
    json_path.write_text(json.dumps(cards, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {json_path.name} ({json_path.stat().st_size:,} bytes, {len(cards)} entries)")

    # 2) Embed into index.html at the BUILTIN_CARDS marker
    index_path = BASE / "index.html"
    html = index_path.read_text(encoding="utf-8")
    inline = "const BUILTIN_CARDS = " + json.dumps(cards, separators=(",", ":")) + "; // __BUILTIN_CARDS__"
    new_html, n = MARKER_RE.subn(lambda _: inline, html, count=1)
    if n != 1:
        raise SystemExit("ERROR: BUILTIN_CARDS marker not found in index.html")
    index_path.write_text(new_html, encoding="utf-8")
    print(f"Embedded BUILTIN_CARDS into index.html ({index_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
