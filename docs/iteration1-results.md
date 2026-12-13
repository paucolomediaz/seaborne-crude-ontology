# Iteration 1 (PEC3) Verification Results

**Date:** 2026-11-28  

**Active modules:**
- `https://w3id.org/seaborne-crude` (`0.1.0`)
- `https://w3id.org/seaborne-crude/quality` (`0.1.0`)
- `https://w3id.org/seaborne-crude/logistics` (`0.1.0`)
- `https://w3id.org/seaborne-crude/incoterms` (`0.1.0`)
- `https://w3id.org/seaborne-crude/alignments` (`0.1.0`)
- `https://w3id.org/seaborne-crude/core-contract` (`0.1.0`)

---

## 1. Environment & Tooling

| Tool | Version |
|---|---|
| Python | 3.12.7 |
| `rdflib` | 7.6.0 |
| `pyshacl` | 0.40.2 |
| `pytest` | 9.2.0 |
| ROBOT (with HermiT) | 1.9.11 |
| OpenJDK | 21.0.10 LTS |

---

## 2. T-Box Metrics & Quality Checks

Measured over the merged import closure of `ontology/seaborne-crude.ttl` via:

```bash
tools/robot merge --catalog ontology/catalog-v001.xml --input ontology/seaborne-crude.ttl \
  measure --metrics extended --format tsv --output /tmp/sc-iter1-metrics-full.tsv
```

| Metric | Value |
|---|---|
| Total axioms | 1,842 |
| Logical axioms | 484 |
| Classes | 78 |
| Object properties | 57 |
| Data properties | 41 |
| Named individuals | 29 |
| `EquivalentClasses` axioms | 17 |
| `DisjointClasses` axioms | 12 |
| `DifferentIndividuals` axioms | 5 |
| `DisjointUnion` axioms | 1 |
| `FunctionalObjectProperty` axioms | 21 |
| `FunctionalDataProperty` axioms | 16 |

- **HermiT satisfiability:** 0 unsatisfiable classes, verified via:
  ```bash
  tools/robot merge --catalog ontology/catalog-v001.xml --input ontology/seaborne-crude.ttl \
    reason --reasoner HermiT --output /tmp/sc-reasoned.ttl
  ```
- **Offline resolution:** All `owl:imports` resolve offline through `ontology/catalog-v001.xml`.
- **Bilingual metadata:** 100% of `sc` classes carry `@en` and `@es` `rdfs:label` and/or `skos:definition`.

---

## 3. Synthetic Datasets & SHACL Validation (`F01`–`F03`)

Each dataset is materialized and checked for consistency with ROBOT + HermiT and validated with `pyshacl` against materialized SHACL shapes in `shapes/*.ttl`:

```bash
tools/robot merge --catalog ontology/catalog-v001.xml \
  --input ontology/seaborne-crude.ttl --input data/fixtures/<dataset>.ttl \
  reason --reasoner HermiT --output /tmp/sc-dataset-reasoned.ttl
```

| Dataset | Trades | Expected Violations | Actual Violations | Breaches Verified |
|---|---|---|---|---|
| `data/fixtures/f01_fob_spot_compliant.ttl` | 1 (`SC-2026-F01`, FOB Spot) | 0 | **0** | Early NOR and post-laycan `LoadingEvent` excluded |
| `data/fixtures/f02_cfr_cif_operational_breaches.ttl` | 2 (`SC-2026-F02A` CFR, `SC-2026-F02B` CIF) | 5 | **5** | `CQ06` (`f02a-vessel-nor`), `CQ08` (`f02b-vessel-nomination`), `CQ10`/`CQ11`/`CQ12` (`f02b-cargo`); `f02a` Recap notice override and typical-only deviation pass |
| `data/fixtures/f03_dap_term_outturn_dwt.ttl` | 2 (`SC-2026-F03A` DAP Term, `SC-2026-F03B` DAP Spot) | 4 | **4** | `CQ10` outturn + `CQ19` direct MT (`f03a-cargo`), `CQ10` unit mismatch + `CQ19` bbl fallback (`f03b-cargo`); prompt deal `f03a` excluded from `CQ08` |

---

## 4. Competency Question Verification (`CQ01`–`CQ19`)

| ID | Layer | Artifact | Status |
|---|---|---|---|
| CQ01 | OWL 2 DL + SPARQL | `queries/cq01.rq` | Pass |
| CQ02 | OWL 2 DL + SPARQL | `queries/cq02.rq` | Pass |
| CQ03 | SPARQL | `queries/cq03.rq` | Pass |
| CQ04 | SPARQL | `queries/cq04.rq` | Pass |
| CQ05 | OWL 2 DL + SPARQL | `queries/cq05.rq` | Pass |
| CQ06 | SHACL-SPARQL | `shapes/logistics-shapes.ttl` | Pass |
| CQ07 | OWL 2 DL + SPARQL | `queries/cq07.rq` | Pass |
| CQ08 | SHACL-SPARQL | `shapes/logistics-shapes.ttl` | Pass |
| CQ09 | OWL 2 DL + SPARQL | `queries/cq09.rq` | Pass |
| CQ10 | SHACL-SPARQL | `shapes/logistics-shapes.ttl` | Pass |
| CQ11 | SHACL-SPARQL | `shapes/quality-shapes.ttl` | Pass |
| CQ12 | SHACL-SPARQL | `shapes/quality-shapes.ttl` | Pass |
| CQ13 | SPARQL | `queries/cq13.rq` | Pass |
| CQ14 | OWL 2 DL + SPARQL | `queries/cq14.rq` | Pass |
| CQ15 | OWL 2 DL + SPARQL | — | Deferred to Iteration 2 (PEC4: GLEIF/LEI) |
| CQ16 | OWL 2 DL + SPARQL | — | Deferred to Iteration 2 (PEC4: EIA-814) |
| CQ17 | OWL 2 DL + SPARQL | — | Deferred to Iteration 2 (PEC4: GLEIF L2) |
| CQ18 | OWL 2 DL + SPARQL | — | Deferred to Iteration 2 (PEC4: GLEIF + EIA-814) |
| CQ19 | SHACL-SPARQL | `shapes/logistics-shapes.ttl` | Pass |

**Iteration 1:** 15 / 15 in-scope Competency Questions passing.


---

## 5. Automated Test Suite

```bash
.venv/bin/pytest -v
```

- **Result:** **45 passed**.

### Inspecting individual SPARQL queries

This script `scripts/run_cq.py` can be used to verify individual queries persisted here `queries/*.rq`.

**Usage**
```sh
.venv/bin/python scripts/run_cq.py <path_to_query>
```

**Example output**
```sh
.venv/bin/python scripts/run_cq.py queries/cq01.rq

contractId | cargo | rule | riskBearer | riskTransferPoint
SC-2026-F01 | f01-sweet-crude-cargo | FOB | f01-buyer | OnBoardAtLoadPort
SC-2026-F02A | f02a-cargo | CFR | f02a-buyer | OnBoardAtLoadPort
SC-2026-F02B | f02b-cargo | CIF | f02b-buyer | OnBoardAtLoadPort
SC-2026-F03A | f03a-cargo | DAP | f03a-seller | ArrivalAtDestination
SC-2026-F03B | f03b-cargo | DAP | f03b-seller | ArrivalAtDestination
```

