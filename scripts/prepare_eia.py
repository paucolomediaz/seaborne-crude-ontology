#!/usr/bin/env python3
"""
Filter non-Canada EIA-814 crude imports (PROD_CODE = 025) and stage for RML.

Canada is filtered due to 85% of the volume travelling through crude oil pipelines, which is explicitly out of scope and excluded from the study.
"""

import csv

import constants as C

EIA_DIR = C.REPO_ROOT / "data/sources/eia"
ALIASES_CSV = C.REPO_ROOT / "data/sources/aliases/entity_aliases.csv"
OUT_CSV = C.REPO_ROOT / "build/staging/eia_seaborne_crude.csv"
PORT_CROSSWALK_CSV = C.REPO_ROOT / "data/sources/ports/eia_port_crosswalk.csv"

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

    with PORT_CROSSWALK_CSV.open(newline="", encoding="utf-8") as f:
        port_keys = {r["eia_code"].strip(): r["unlocode"].strip() for r in csv.DictReader(f)}

    rows: list[list[object]] = []
    seen_ids: set[str] = set()
    for csv_path in sorted(EIA_DIR.glob("*-26.csv")):
        with csv_path.open(newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                country = r["CNTRY_NAME"].strip().upper()
                if r["PROD_CODE"].strip() != "025" or country == "CANADA":
                    continue
                period = r["RPT_PERIOD"].strip()
                line_num = r["LINE_NUM"].strip()
                port_code = r["PORT_CODE"].strip()
                lei = aliases[r["R_S_NAME"].strip()]
                iso3 = COUNTRY_ISO3[country]
                record_id = f"{period}-{lei}-{line_num}"
                if record_id in seen_ids:
                    raise ValueError(f"Duplicate record_id: {record_id}")
                seen_ids.add(record_id)
                rows.append([
                    record_id,
                    period,
                    line_num,
                    lei,
                    port_code,
                    r["PORT_CITY"].strip(),
                    iso3,
                    country,
                    round(float(r["QUANTITY"]) * 1000),
                    r["APIGRAVITY"].strip(),
                    r["SULFUR"].strip(),
                    r["PCOMP_RNAM"].strip(),
                    # unlocode where crosswalked, else eia-<code> so ports stay distinct
                    port_keys.get(port_code, f"eia-{port_code}"),
                ])

    rows.sort(key=lambda row: row[0])
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    header = [
        "record_id", "rpt_period", "line_num", "importer_lei",
        "port_code", "port_city", "country_iso3", "country_name",
        "quantity_bbl", "api_gravity", "sulfur", "pcomp_name", "port_key",
    ]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    importers = {r[3] for r in rows}
    countries = {r[6] for r in rows}
    hormuz = [r for r in rows if r[6] in HORMUZ_ISO3]
    print(
        f"Wrote {OUT_CSV.relative_to(C.REPO_ROOT)}: {len(rows)} rows, "
        f"{len(importers)} importers, {len(countries)} countries, "
        f"{len(hormuz)} Hormuz rows ({sum(r[8] for r in hormuz):,} bbl)."
    )


if __name__ == "__main__":
    main()
