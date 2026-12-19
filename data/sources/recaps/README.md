# Contract Recaps

Physical crude oil contract recaps used for the PEC4 knowledge graph. One row per contract, `SC-2026-P01` to `SC-2026-P07`.

## Explanation of codes

| Code | Description |
| --- | --- |
| `contract_id` | Contract identifier |
| `contract_type` | `SpotContract` or `TermContract` |
| `contract_date` | Contract date (YYYY-MM-DD) |
| `buyer_lei` | LEI of the buyer, found in `../gleif/gleif_l1.csv` |
| `seller_lei` | LEI of the seller, found in `../gleif/gleif_l1.csv` |
| `incoterm` | Incoterms rule: `FOB`, `CFR`, `CIF` or `DAP` |
| `quantity_value` | Contracted quantity |
| `quantity_unit` | Unit of the quantity: `Barrel` or `MetricTonne` |
| `cargo_id` | Cargo identifier |
| `load_port_code` | UN/LOCODE of the load port |
| `load_port_name` | Name of the load port |
| `origin_iso3` | ISO 3166-1 alpha-3 code of the crude's country of origin |
| `discharge_port_code` | UN/LOCODE of the discharge port |
| `discharge_port_name` | Name of the discharge port |

`contract_type`, `incoterm` and `quantity_unit` hold the exact names of the matching terms in the ontology.

Port codes follow the same UN/LOCODE key used in `../ports/eia_port_crosswalk.csv`.
