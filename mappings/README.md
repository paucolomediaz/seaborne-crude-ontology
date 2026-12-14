# Mappings

RML mappings that materialize the CSV data sources into RDF Turtle graphs using [Morph-KGC](https://morph-kgc.readthedocs.io/).

| Mapping | Source CSV(s) | Target Graph |
| --- | --- | --- |
| `gleif.rml.ttl` | `data/sources/gleif/gleif_l1.csv`, `gleif_l2.csv` | `G_GLEIF` |
| `aliases.rml.ttl` | `data/sources/aliases/entity_aliases.csv` | `G_GLEIF` |
| `eia.rml.ttl` | `build/staging/eia_seaborne_crude.csv` | `G_EIA` |
| `recaps.rml.ttl` | `data/sources/recaps/pec4_recaps.csv` | `G_RECAPS` |

Configured via `config.ini` and executed by `scripts/materialize_kg.py`.

## Morph-KGC

Morph-KGC is an engine that constructs RDF knowledge graphs from heterogeneous data sources with the R2RML and RML mapping languages:
- User-friendly mappings with [YARRRML](https://rml.io/yarrrml/).
- RML views over tabular data sources like CSV or hierarchical JSON.
- Transformation functions with RML-FNML, including Python user-defined functions.
- **Optimized** to materialize large knowledge graphs.

## YARRRML
YARRRML is a human-readable text-based representation for declarative Linked Data generation rules. It is a subset of YAML, a widely used data serialization language designed to be human-friendly.
It can be used to represent R2RML, RML, and SPARQL-Generate rules.

### Running YARRRML mappings
`mappings/` ships with latest version of the YARRRML parser.
