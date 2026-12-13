# EIA-814 Monthly Petroleum Imports Recaps

Extracted and transformed from [company level import data from EIA](https://www.eia.gov/petroleum/imports/companylevel/), comprising 5 files for months June-September 2026. The files comprise petroleum/crude oil imports.

## Status
Metadata of the current snapshot extracted from the same website:

```
With Data for September 2026 Release Date: November 30, 2026 Next Release Date: December 31, 2026
```

## Explanation of codes

The following table is an exact copy of the [explanation of codes table from the EIA](https://www.eia.gov/petroleum/imports/companylevel/cli_note.php):

### Explanation of Codes Used in Imports Database Files

| Code | Description |
| --- | --- |
| `SURVEY_ID` | EIA-814 Survey Form Number for Collecting Petroleum Import Statistics |
| `RPT_PERIOD` | Report Period in YYMM Format |
| `R_S_NAME` | Importing Company Name |
| `LINE_NUM` | Line Number Reported by Importer of Record |
| `PROD_CODE` | Internal EIA Product Code |
| `PROD_NAME` | Product Name |
| `PORT_CODE` | Port Code |
| `PORT_CITY` | Port of Entry |
| `PORT_STATE` | State Abbreviation |
| `PORT_PADD` | Petroleum Administration for Defense District (PADD) for the Port of Entry |
| `GCTRY_CODE` | Country Code |
| `CNTRY_NAME` | Country Name |
| `QUANTITY` | Import Quantity (thousand barrels) |
| `SULFUR` | Sulfur Percent |
| `APIGRAVITY` | API Gravity |
| `PCOMP_RNAM` | Processing Company Name |
| `PCOMP_SNAM` | Processing Facility Name |
| `PCOMP_STAT` | Processing Company State Code |
| `STATE_NAME` | Processing Company State |
| `PCOMP_PADD` | Processing Company PADD |

## Unique importers

Query unique importers for GLEIF LEI code entity matching and aliases.

```bash
.venv/bin/python scripts/list_importers.py
```

### Result

```text
ARAMCO TRADING AMERICAS LLC
ATLANTIC TRADING & MARKETING
BP PRODUCTS NORTH AMERICA INC
CHEVRON USA INC
CITGO PETROLEUM CORP
DEER PARK REFG LIMITED PARTN
ERGON OIL PURCHASING INC
EXXONMOBIL OIL CORP
GLENCORE LTD
GUNVOR USA LLC
HUNT CRUDE OIL SUPPLY CO
MARATHON PETRO SPLY & TRDG LLC
MARATHON PETROLEUM CO LLC
MONROE ENERGY LLC
MOTIVA ENTERPRISES LLC
PAR HAWAII REFINING LLC
PAULSBORO REFINING CO LLC
PHILLIPS 66 CO
SHELL US TRADING CO
TRAFIGURA AG
VALERO MARKETING & SUPPLY CO

Total: 21
```
