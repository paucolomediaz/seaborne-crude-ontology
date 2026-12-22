# WebVOWL + Generated Knowledge Graph Integration (PoC)

Date: 2026-12-22. Branch: `poc/webvowl-integration` (worktree `.worktrees/webvowl-poc`).

## 1. Architecture

This PoC keeps `scripts/build_pages.py` as the canonical `w3id.org` + GitHub Pages generator (157/157 `#<LocalName>` anchors, collapsible bilingual module sections, `seaborne-crude.{ttl,rdf,jsonld}` plus all 6 module serializations, and `owl:priorVersion` validation) and embeds a simplified **Interactive Visualization** section with at most **two tabs**:

1. **Ontology (WebVOWL)** — `./webvowl/index.html` + `./webvowl/data/ontology.json` (**208 KB**):
   - Extracts only `webvowl_1.1.7_patched/` from `tools/widoco.jar` and runs `it.gov.innovazione.owl2vowl.Owl2Vowl` through the minimal single-file wrapper `scripts/ExportVowl.java`.
   - WIDOCO's LODE HTML and `.htaccess` generators are not used.
2. **Knowledge Graph** — `./kg-explorer.html` + `./webvowl/data/kg-graph.json` (**73 KB**, lazy-loaded on tab click):
   - Because VOWL 2 models schema classes/properties rather than A-Box relational graphs, the generated Knowledge Graph is rendered in a compact, self-contained D3 explorer reusing `./webvowl/js/d3.min.js` (zero external CDNs).
   - Displays **110** core A-Box nodes (7 contracts, 38 GLEIF legal entities, 20 corporate groups, 4 Incoterms, chokepoints, origin countries, contract ports, and cargoes), **282** direct `sc:` edges (flagging inferred `belongsToCorporateGroup` links), and **86** aggregated `eiaImportsFrom` edges summarizing all **967** EIA-814 maritime shipments.
   - Provides category filters, an EIA-814 flow toggle, live node search, zoom reset, and a click-to-inspect sidebar highlighting HermiT-inferred classes.

When `build/kg/knowledge-graph-inferred.ttl` is absent, the page omits the tab bar and renders only the WebVOWL T-Box panel. When `tools/widoco.jar` is absent, the visualization section is omitted cleanly.

The earlier redundant `kg-populated.json` / `webvowl/kg.html` overlay was removed, cutting total output size by **47%** (**9.82 MB → 5.18 MB**).

## 2. GitHub Actions workflow (`.github/workflows/pages.yml`)

The workflow was updated to build and verify the full site on GitHub Pages:

- Sets up Temurin **Java 21** and **uv + Python 3.12** (`uv sync --frozen`).
- Caches `tools/` (ROBOT + `widoco.jar`) and installs any missing tool idempotently via `scripts/install_robot.sh` and `scripts/install_webvowl.sh`.
- Caches `build/kg/knowledge-graph-inferred.ttl` keyed on `ontology/`, `data/sources/`, `data/reference/`, `mappings/`, and the KG scripts; rebuilds the KG (`prepare_eia.py` → `materialize_kg.py` → `reason_kg.py`) only on cache miss.
- Runs `uv run python scripts/build_pages.py` and verifies with `uv run pytest tests/test_build_pages.py tests/test_webvowl_integration.py` before deploying `build/pages`.

## 3. Measured comparison (`0.2.0`, 157 `sc:` terms)

| Criterion | `build_pages.py` (baseline) | WIDOCO PoC | WebVOWL + KG PoC (simplified) |
|---|---|---|---|
| Exact `#<LocalName>` anchors | **157 / 157** | 157 / 157 | **157 / 157** |
| Duplicate HTML IDs / broken links | **0 / 0** | 1 (`namedindividuals`) / 0 | **0 / 0** |
| Modular & clean bilingual spec | **Yes** | No | **Yes** |
| WebVOWL T-Box view | No | Yes | **Yes** |
| Generated KG explorer | No | No | **Yes** (D3 A-Box + aggregated EIA flows) |
| `w3id.org` serialization names | **Yes** (`seaborne-crude.*`) | No (`ontology.*`, `index-es.html`) | **Yes** (`seaborne-crude.*`) |
| Build time (`/` + `/0.2.0/`) | **0.33 s** | 6.23 s | **1.63 s** |
| Files / total disk size | **47** / **2.07 MB** | 113 / 8.57 MB | **69** / **5.18 MB** |
| Automated tests | 33 / 33 | 35 / 35 | **86 / 86** (incl. HTTP E2E) |

## 4. Local preview & reproduction

Serve over HTTP (browsers block `d3.xhr` / `d3.json` from `file://`):

```bash
python3 -m http.server -d .worktrees/webvowl-poc/build/pages 8080
```

Open <http://127.0.0.1:8080/>.

To rebuild from scratch:

```bash
bash scripts/install_robot.sh
bash scripts/install_webvowl.sh
.venv/bin/python scripts/prepare_eia.py
.venv/bin/python scripts/materialize_kg.py
.venv/bin/python scripts/reason_kg.py
.venv/bin/python scripts/build_pages.py
.venv/bin/pytest -v
```
