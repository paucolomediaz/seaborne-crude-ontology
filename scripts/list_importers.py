#!/usr/bin/env python3
"""Print unique US/non-Canada EIA-814 crude oil importer names (PROD_CODE = 025)."""

import csv
from pathlib import Path

EIA_DIR = Path(__file__).resolve().parent.parent / "data" / "sources" / "eia"

names = set()
for csv_path in sorted(EIA_DIR.glob("*-26.csv")):
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["PROD_CODE"].strip() == "025" and row["CNTRY_NAME"].strip().upper() != "CANADA":
                names.add(row["R_S_NAME"].strip())

for name in sorted(names):
    print(name)
print(f"\nTotal: {len(names)}")
