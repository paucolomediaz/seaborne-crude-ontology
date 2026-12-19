# Mappings

[YARRRML](https://rml.io/yarrrml/) / RML mappings that materialize the CSV data sources into RDF N-Quads (`build/kg/knowledge-graph.nq`) using [Morph-KGC](https://morph-kgc.readthedocs.io/). Morph-KGC parses `.yaml` / `.yml` / `.yarrrml` files natively in Python, so no external YARRRML parser (Node.js) is required.

All mappings live in a single file, `mapping.csv.yaml`, and write to the default graph (no named graphs).

| Source CSV | Used for |
| --- | --- |
| `data/sources/aliases/entity_aliases.csv` | entity aliases |
| `data/sources/gleif/gleif_l1.csv`, `gleif_l2.csv` | legal entities, corporate groups, parent links |
| `build/staging/eia_seaborne_crude.csv` | EIA-814 import records, cargos, quantities, ports |
| `data/sources/ports/eia_port_crosswalk.csv` | EIA port to UN/LOCODE crosswalk |
| `data/sources/recaps/pec4_recaps.csv` | contracts, quantities, cargos, load and discharge ports |

Configured via [config.ini](config.ini) and executed by [scripts/materialize_kg.py](../scripts/materialize_kg.py).

## Mappings
Morph-KGC models YARRRML mappings in `mapping.csv.yaml`. [Followed example from the library for CSV](https://github.com/morph-kgc/morph-kgc/tree/85933595633297adb91c93761699b0f455291f4f/examples/csv).

## Reproducing materialization

1. Install Python dependencies (from the repository root):

   ```bash
   uv sync
   ```

2. Stage any derived inputs (when running EIA mappings):

   ```bash
   uv run python scripts/prepare_eia.py
   ```

3. Materialize the knowledge graph:

   ```bash
   uv run python scripts/materialize_kg.py
   ```

   Or invoke Morph-KGC directly from the repository root:

   ```bash
   uv run python -m morph_kgc mappings/config.ini
   ```

Both commands read [config.ini](config.ini) and write N-Quads to `build/kg/knowledge-graph.nq`. 
Note that Morph-KGC requires YARRRML mapping files to be local files and resolves relative paths in `config.ini` and `sources` from the repository root (handled automatically by `scripts/materialize_kg.py`).
