# Seaborne Crude Ontology

OWL 2 DL ontology for seaborne-traded physical crude oil, with SHACL shapes, SPARQL competency questions and a pipeline that builds a knowledge graph from real data: EIA-814 company-level imports, GLEIF legal entity records and contract recaps.

## In scope
- Physical trading with Incoterms FOB, CIF, CFR and DAP
- Crude commodity
- U.S. Imports through EIA agency and monthly EIA-814 reports comprising June-September 2026.

## Out of scope
- Other 7 Incoterms
- Other commodities
- Canadian oil imports to the U.S. due to 85% of volume carried through pipelines (excluded by code `025` in `scripts/prepare_eia.py`)

Namespace: `https://w3id.org/seaborne-crude#` (prefix `sc:`)

## What it answers

The ontology models contracts, Incoterms, cargoes, ports, vessels, quality specifications, legal entities and corporate groups. Nineteen competency questions (`queries/`, `shapes/`) define its scope. Examples:

| Scope | CQs covering |
| --- | --- |
| *Which contracts put sea-transit risk on the buyer, and which on the seller?* | CQ01, CQ05 |
| *Which corporate groups hold active contracts, and in what volume?* | CQ15 |
| *Which groups carry transit risk on cargoes from Hormuz-exposed origins?* | CQ18 |

The full list is in [docs/competency_questions.md](docs/competency_questions.md).
