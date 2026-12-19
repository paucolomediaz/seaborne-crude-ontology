#!/usr/bin/env python3
"""Print unique US/non-Canada EIA-814 crude oil importer names (PROD_CODE = 025).

Canada imports (PROD_CODE = 025) are filtered out due to most imports from Canada to the U.S. traveling through crude oil pipelines, not maritime freight.

These constitute ~76% of all U.S. crude imports, so including them would introduce a bias toward the U.S. domestic oil industry's primary crude supply source entity, which we're not covering in iterations 1 and 2 of
"""

import csv
from pathlib import Path
import constants as C

EIA_DIR = Path(__file__).resolve().parent.parent / "data" / "sources" / "eia"

names = set()
for csv_path in sorted(EIA_DIR.glob("*-26.csv")):
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["PROD_CODE"].strip() == C.CANADA_CODE and row["CNTRY_NAME"].strip().upper() != C.CANADA_NAME:
                names.add(row["R_S_NAME"].strip())

for name in sorted(names):
    print(name)
print(f"\nTotal: {len(names)}")
