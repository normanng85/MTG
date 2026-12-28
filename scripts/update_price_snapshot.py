#!/usr/bin/env python3
"""Fetch current Scryfall prices for all inventory cards and write price_snapshot.json.

Used by the weekly GitHub Action (and runnable locally) to build the rolling price
baseline that powers the "Top Drops / Top Risers" sections on the storefront.
Stdlib only.
"""
import json
import time
import urllib.request
from datetime import date, datetime, timezone

import os

CARDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cards_data.json")
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "price_snapshot.json")
ENDPOINT = "https://api.scryfall.com/cards/collection"
BATCH = 75
PRICE_FIELDS = ("usd", "usd_foil", "usd_etched")


def post_batch(ids):
    payload = json.dumps({"identifiers": [{"id": i} for i in ids]}).encode()
    req = urllib.request.Request(
        ENDPOINT, data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "mtg-storefront-snapshot/1.0 (github.com/normanng85/MTG)"},
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read().decode())


def main():
    with open(CARDS_FILE, encoding="utf-8") as fh:
        cards = json.load(fh)

    ids = sorted({c["scryfallId"] for c in cards if c.get("scryfallId")})
    print(f"{len(ids)} unique Scryfall IDs")

    prices = {}
    for b in range(0, len(ids), BATCH):
        chunk = ids[b:b + BATCH]
        for attempt in range(3):
            try:
                data = post_batch(chunk)
                break
            except Exception as e:
                if attempt == 2:
                    raise
                print(f"  retrying batch after error: {e}")
                time.sleep(2 * (attempt + 1))
        for card in data.get("data", []):
            p = card.get("prices") or {}
            entry = {f: p.get(f) for f in PRICE_FIELDS if p.get(f)}
            if entry:
                prices[card["id"]] = entry
        print(f"  batch {b // BATCH + 1}: {len(prices)} priced so far")
        time.sleep(0.15)  # be polite to the API

    snapshot = {
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prices": prices,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, separators=(",", ":"))
    print(f"Wrote {OUT_FILE} with {len(prices)} price entries (date={snapshot['date']})")


if __name__ == "__main__":
    main()
