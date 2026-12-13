#!/usr/bin/env python3
"""Fetch frozen GLEIF L1 & L2 CSVs from entity_aliases.csv."""

from collections import deque
import csv
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import constants as C

ALIASES_CSV = C.REPO_ROOT / "data/sources/aliases/entity_aliases.csv"
GLEIF_DIR = C.REPO_ROOT / "data/sources/gleif"
GLEIF_API = "https://api.gleif.org/api/v1/lei-records"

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

if __name__ == "__main__":
    main()
