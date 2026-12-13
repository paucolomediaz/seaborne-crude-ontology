#!/usr/bin/env python3
"""Fetch frozen GLEIF L1 & L2 CSVs from entity_aliases.csv."""

from collections import deque
import csv
import json
from pathlib import Path
import re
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


def _parent_lei(rec: dict, lei: str, rel: str) -> str:
    """Follow a GLEIF L2 parent relationship link if present, ignoring self-loops."""
    url = rec["data"].get("relationships", {}).get(rel, {}).get("links", {}).get("lei-record")
    parent = (_get(url) or {}).get("data", {}).get("id", "") if url else ""
    return "" if parent == lei else parent


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    with ALIASES_CSV.open(newline="", encoding="utf-8-sig") as f:
        raw_leis = []
        for row in csv.DictReader(f):
            lei = row["lei"].strip()
            if not lei:
                raise ValueError(f"Missing LEI in row: {row}")
            raw_leis.append(lei)
    seed_leis = list(dict.fromkeys(raw_leis))
    print(f"Found {len(seed_leis)} unique LEIs.")

    queue, seen = deque(seed_leis), set()
    l1: dict[str, tuple[str, str, str]] = {}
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
        l1[lei] = (
            ent["legalName"]["name"],
            ent.get("jurisdiction", ""),
            ent.get("status", ""),
        )

        direct = _parent_lei(rec, lei, "direct-parent")
        ultimate = _parent_lei(rec, lei, "ultimate-parent")
        if direct or ultimate:
            l2[lei] = (direct, ultimate)
            for parent_lei in (direct, ultimate):
                if parent_lei and parent_lei not in seen:
                    queue.append(parent_lei)

    print(f"Fetched {len(l1)} L1 entities and {len(l2)} L2 parent links.")

    GLEIF_DIR.mkdir(parents=True, exist_ok=True)
    l1_rows = [
        [lei, name, jur, status, "" if lei in l2 else _slug(name), "" if lei in l2 else name]
        for lei, (name, jur, status) in sorted(l1.items())
    ]
    _write_csv(
        GLEIF_DIR / "gleif_l1.csv",
        ["lei", "legal_name", "jurisdiction", "entity_status", "corporate_group_slug", "corporate_group_name"],
        l1_rows,
    )
    _write_csv(
        GLEIF_DIR / "gleif_l2.csv",
        ["child_lei", "direct_parent_lei", "ultimate_parent_lei"],
        [[child, direct, ultimate] for child, (direct, ultimate) in sorted(l2.items())],
    )

    roots = [(lei, name) for lei, (name, _, _) in sorted(l1.items()) if lei not in l2]
    print(f"Wrote gleif_l1.csv ({len(l1_rows)} rows), gleif_l2.csv ({len(l2)} rows), {len(roots)} root groups:")
    for root_lei, name in roots:
        print(f"  - {root_lei}: {name}")


if __name__ == "__main__":
    main()
