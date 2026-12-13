#!/usr/bin/env python3
"""Filter non-Canada EIA-814 crude imports (PROD_CODE = 025) and stage for RML."""

import csv

import constants as C

EIA_DIR = C.REPO_ROOT / "data/sources/eia"
ALIASES_CSV = C.REPO_ROOT / "data/sources/aliases/entity_aliases.csv"
OUT_CSV = C.REPO_ROOT / "build/staging/eia_seaborne_crude.csv"

COUNTRY_ISO3 = {
    "ALGERIA": "DZA",
    "ANGOLA": "AGO",
    "ARGENTINA": "ARG",
    "BRAZIL": "BRA",
    "CAMEROON": "CMR",
    "COLOMBIA": "COL",
    "COTE D'IVOIRE (IVORY COAST)": "CIV",
    "ECUADOR": "ECU",
    "GHANA": "GHA",
    "GUYANA": "GUY",
    "IRAQ": "IRQ",
    "KUWAIT": "KWT",
    "LIBYA": "LBY",
    "MEXICO": "MEX",
    "NIGER": "NER",
    "NIGERIA": "NGA",
    "PANAMA": "PAN",
    "PERU": "PER",
    "SAUDI ARABIA": "SAU",
    "SENEGAL": "SEN",
    "TRINIDAD AND TOBAGO": "TTO",
    "UNITED ARAB EMIRATES": "ARE",
    "UNITED KINGDOM": "GBR",
    "VENEZUELA": "VEN",
}
HORMUZ_ISO3 = {"KWT", "BHR", "QAT", "SAU", "ARE", "IRQ"}


def main() -> None:
    with ALIASES_CSV.open(newline="", encoding="utf-8-sig") as f:
        aliases = {
            r["raw_name"].strip(): r["lei"].strip()
            for r in csv.DictReader(f)
            if r["source"].strip() == "EIA-814"
        }


if __name__ == "__main__":
    main()
