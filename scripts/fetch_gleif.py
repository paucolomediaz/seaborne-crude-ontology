#!/usr/bin/env python3
"""Fetch frozen GLEIF L1 & L2 CSVs from entity_aliases.csv."""

from collections import deque
import csv
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import constants as C

ALIASES_CSV = C.REPO_ROOT / "data/sources/aliases/entity_aliases.csv"
GLEIF_DIR = C.REPO_ROOT / "data/sources/gleif"
GLEIF_API = "https://api.gleif.org/api/v1/lei-records"


def _get(url: str) -> dict | None:
    """GET a GLEIF JSON:API URL; return None on 404 and backoff on 429."""
    req = Request(url, headers={"Accept": "application/vnd.api+json"})
    for attempt in range(5):
        try:
            with urlopen(req, timeout=20) as resp:
                return json.load(resp)
        except HTTPError as err:
            if err.code == 404:
                return None
            if err.code == 429 and attempt < 4:
                wait = int(err.headers.get("Retry-After") or 10)
                time.sleep(max(1, wait))
                continue
            raise
    return None

def main() -> None:
    # reads unique LEIs from ALIASES_CSV
    seed_leis: list[str] = []

    alias_csv = ALIASES_CSV.open(newline="", encoding="utf-8-sig")
    
    for row in csv.DictReader(alias_csv):
        if row["lei"]:
            seed_leis.append(row["lei"])
        else:
            raise Exception(f"Missing LEI in row: {row}")
    print(f"Found {len(seed_leis)} unique LEIs.")

    # BFS across L1 + L2
    queue, seen = deque(dict.fromkeys(seed_leis)), set()
    l1: dict[str, dict[str, str]] = {}
    l2: dict[str, tuple[str, str]] = {}

    while queue:
        lei = queue.popleft()
        if lei in seen:
            continue
        seen.add(lei)

        rec = _get(f"{GLEIF_API}/{lei}")
        if not rec:
            continue
        ent = rec["data"]["attributes"]["entity"]
        l1[lei] = {
            "lei": lei,
            "legal_name": ent["legalName"]["name"],
            "jurisdiction": ent.get("jurisdiction", ""),
            "entity_status": ent.get("status", ""),
        }

        direct_rec = _get(f"{GLEIF_API}/{lei}/direct-parent")
        ultimate_rec = _get(f"{GLEIF_API}/{lei}/ultimate-parent")
        direct = direct_rec["data"]["id"] if direct_rec else ""
        ultimate = ultimate_rec["data"]["id"] if ultimate_rec else ""

        if (direct and direct != lei) or (ultimate and ultimate != lei):
            l2[lei] = (direct, ultimate)
            for parent_lei in (direct, ultimate):
                if parent_lei and parent_lei not in seen:
                    queue.append(parent_lei)

    print(f"Fetched {len(l1)} L1 entities and {len(l2)} L2 parent links.")
    

if __name__ == "__main__":
    main()
