# Seaborne Crude Ontology

[![Code license: MIT](https://img.shields.io/github/license/paucolomediaz/seaborne-crude-ontology?label=code%20license)](LICENSE)
[![Ontology license: CC BY 4.0](https://img.shields.io/badge/ontology%20license-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![OWL 2 DL](https://img.shields.io/badge/OWL%202-DL-0b7285.svg)](https://www.w3.org/TR/owl2-overview/)
[![SHACL](https://img.shields.io/badge/validation-SHACL-0b7285.svg)](https://www.w3.org/TR/shacl/)
[![Pages](https://github.com/paucolomediaz/seaborne-crude-ontology/actions/workflows/pages.yml/badge.svg)](https://github.com/paucolomediaz/seaborne-crude-ontology/actions/workflows/pages.yml)

OWL 2 DL ontology for seaborne-traded physical crude oil, with SHACL shapes, SPARQL competency questions and a pipeline that builds a knowledge graph from real data: EIA-814 company-level imports, GLEIF legal entity records and contract recaps.

**Documentation:** <https://paucolomediaz.github.io/seaborne-crude-ontology/><br/>
**Namespace:** `https://w3id.org/seaborne-crude#` (prefix `sc:`)

## Contents

- [Scope](#scope)
- [What it answers](#what-it-answers)
- [Architecture](#architecture)
- [Setup](#setup)
- [Usage](#usage)
- [Results](#results)
- [Known limitations](#known-limitations)
- [License](#license)

## Scope

### In scope

- Physical trading with Incoterms FOB, CIF, CFR and DAP.
- Crude oil as the commodity.
- U.S. imports reported to the EIA, using the monthly EIA-814 reports for May–September 2026.

### Out of scope

- The other 7 Incoterms.
- Other commodities.
- Canadian oil imports to the U.S., because 85% of the volume moves through pipelines (excluded by code `025` in `scripts/prepare_eia.py`).

## What it answers

The ontology models contracts, Incoterms, cargoes, ports, vessels, quality specifications, legal entities and corporate groups. Nineteen competency questions (`queries/`, `shapes/`) define its scope. Examples:

| Question | CQs covering |
| --- | --- |
| *Which contracts put sea-transit risk on the buyer, and which on the seller?* | CQ01, CQ05 |
| *Which corporate groups hold active contracts, and in what volume?* | CQ15 |
| *Which groups carry transit risk on cargoes from Hormuz-exposed origins?* | CQ18 |

The full list is in [docs/competency_questions.md](docs/competency_questions.md).

## Architecture

| Layer | Files |
| --- | --- |
| T-Box (6 modules, hub-only `owl:imports`) | `ontology/seaborne-crude.ttl` imports `core-contract`, `incoterms`, `logistics`, `quality`, `entities`, `alignments` |
| Validation | `shapes/*.ttl` (SHACL and SHACL-SPARQL) |
| Reference data | `data/reference/chokepoints.ttl` |
| Synthetic fixtures | `data/fixtures/f01`–`f03` |
| Source data | `data/sources/{eia,gleif,aliases,recaps,ports}` |
| Mappings | `mappings/mapping.csv.yaml` (YARRRML, run by Morph-KGC) |
| Queries | `queries/cq*.rq` |
| Published site | `scripts/build_pages.py` (GitHub Pages behind `https://w3id.org/seaborne-crude`), archived releases in `releases/<version>/` |

The pipeline runs without a triplestore:

```text
data/sources ─ prepare_eia.py ─▶ build/staging/*.csv
mappings/mapping.csv.yaml ─ materialize_kg.py ─▶ build/kg/knowledge-graph.nq
+ ontology + data/reference ─ reason_kg.py (ROBOT + HermiT) ─▶ build/kg/knowledge-graph-inferred.ttl
queries/*.rq ─ run_cq.py ─▶ results
```

Diagrams live in [docs/diagrams](docs/diagrams).

## Setup

Requirements: Python 3.11 or later, Java 21 (for ROBOT), [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # python deps
bash scripts/install_robot.sh    # installs ROBOT
```

## Usage

```bash
# run tests
.venv/bin/pytest -v

# build the real knowledge graph
.venv/bin/python scripts/prepare_eia.py       # stage EIA-814 CSVs
.venv/bin/python scripts/materialize_kg.py    # Morph-KGC → build/kg/knowledge-graph.nq
.venv/bin/python scripts/reason_kg.py         # HermiT → build/kg/knowledge-graph-inferred.ttl (several minutes)

# query it
.venv/bin/python scripts/run_cq.py queries/cq15.rq

# end-to-end check over the real KG (about 8 minutes)
.venv/bin/pytest -m slow

# build the documentation site → build/pages
.venv/bin/python scripts/build_pages.py
```

Every term shares the hash namespace, so a term IRI dereferences to the root ontology. The site therefore serves the root as the merge of all modules (`seaborne-crude.{ttl,rdf,jsonld}`), and the HTML page has one anchor per term.

`0.2.0` is the first published release. Before bumping the version, archive the current one as [releases/README.md](releases/README.md) describes. The build then keeps publishing it under `/<version>/`, so its version IRIs keep resolving.

## Results

- [Iteration 1](docs/iteration1-results.md): T-Box, fixtures, 15 competency questions.
- [Iteration 2](docs/iteration2-results.md): real-data pipeline, 14,047 asserted quads, consistent under HermiT, CQ15–CQ18 on real data.
- [Design decisions](docs/decisions.md) and [OOPS! validation](docs/oops-validation.md).

## Known limitations

- Five EIA ports are linked to UN/LOCODE by city name and are not verified against the official list.
- The contract recaps carry no GT&C data, so CQ03 and CQ04 return rows on the fixtures only.
- Operational shapes (CQ06, CQ08, CQ10–CQ12, CQ19) have no real events to check, so they are validated on the fixtures only.

The full list is in [Known gaps](docs/iteration2-results.md#known-gaps) in the iteration 2 results.

## License

MIT. See [LICENSE](LICENSE).
