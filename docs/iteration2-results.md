# Iteration 2 results

2026-12-19

Ran the full pipeline on real data: 967 EIA-814 import rows (May–Sep 2026), 38 GLEIF entities with 18 parent links, 21 aliases and 7 contract recaps. The data is mapped with Morph-KGC, reasoned over with ROBOT + HermiT, queried with SPARQL and checked with `pyshacl`.

Versions: Python 3.12.7, rdflib 7.6.0, pyshacl 0.40.2, pytest 9.2.0, morph-kgc 2.8.1, ROBOT 1.9.11, OpenJDK 21.0.10.

## Model changes

`sc:hasImportedCargo` (import record → `Cargo`, functional) was added, and `sc:importAPIGravity` and `sc:importSulfurContent` were removed. Gravity and sulfur now sit on the `Cargo` as `sc:measuredAPIGravity` and `sc:measuredSulfurContent`, so HermiT can classify each import by density and sulfur.

The chokepoints file is merged in at reasoning time, since Morph-KGC can't read RDF.

## Size

- T-Box: 2,320 axioms (661 logical), 90 classes, 104 object properties, 52 data properties, 31 individuals.
- KG: 14,047 asserted quads, 28,533 triples after reasoning; 20 corporate groups, 34 ports, 974 cargos and quantities (967 EIA, 7 recap), 7 contracts (4 spot, 3 term).

## Reasoning

`scripts/reason_kg.py` takes about 7 minutes. The KG is consistent and no `sc:` class is unsatisfiable.

Only the 20 root entities assert a corporate group. After reasoning all 38 have one, via the ancestor chain. The Incoterm rules also fire: the FOB contract `SC-2026-P01` is classed as buyer freight, transit-risk and vessel-nomination, and the DAP contract `SC-2026-P04` as seller freight and transit-risk.

## Competency questions

- CQ05: `SC-2026-P04` and `SC-2026-P06` (both DAP).
- CQ15: 8 group/unit rows, e.g. Saudi Aramco's group with 3 contracts and 3,400,000 barrels.
- CQ16: 20 rows of Hormuz-exposed imports per group, month and exposure level.
- CQ17: three same-group contracts, `P05`, `P06` and `P07`.
- CQ18: 5 group rows (Citgo, Marathon, PBF, Valero, Shell). P06 (Brazil) and P07 (Nigeria) are missing because those origins aren't near a chokepoint.

The CQ15 totals match `pec4_recaps.csv` when summed by hand: Marathon is P02 + P05 and Aramco is P01 + P03 + P07. The remaining questions (CQ01–04, CQ06–14, CQ19) are tested only on the iteration 1 fixtures.

## Validation

`pyshacl` reports no violations, and `pytest` passes (51 tests, plus a slow full-pipeline test that takes 7:26 and keeps the reasoning step out of the unit suite).

The SHACL result is weaker than it looks. The contract and quantity shapes fire and pass, but the cargo and event shapes never fire because the real data has no notices of readiness, vessel nominations, guaranteed quality specs or loaded quantities.

## Known gaps

- EIA has no UN/LOCODE. Five ports are matched to the recaps by city name and not verified against the UNECE list. The other 22 use `eia-<code>` keys and don't link to recap ports.
- `sc:incorporatesGTC` and `sc:backedByRecap` are empty since the recaps have no GT&C data, so CQ03 and CQ04 return nothing.
- Only the six chokepoint countries are typed `sc:OriginCountry`.
- EIA `pcomp_name` and named graphs aren't mapped.
- `measuredAPIGravity` and `measuredSulfurContent` are meant for authoritative measurements, but the EIA values come from the importer.

## Reproducing

```bash
.venv/bin/python scripts/prepare_eia.py
.venv/bin/python scripts/materialize_kg.py
.venv/bin/python scripts/reason_kg.py
.venv/bin/python scripts/run_cq.py queries/cq15.rq
cat shapes/*.ttl > build/shapes-all.ttl
.venv/bin/pyshacl -s build/shapes-all.ttl -e ontology/seaborne-crude.ttl build/kg/knowledge-graph-inferred.ttl
.venv/bin/pytest -v
```
