# PoC 2: Integración de WebVOWL (T-Box final) y del grafo de conocimiento generado

Fecha: 22/12/2026. Rama de PoC: `poc/webvowl-integration` (worktree `.worktrees/webvowl-poc`).

## 1. Arquitectura

Esta prueba de concepto mantiene intacto el generador ad-hoc (`scripts/build_pages.py`) y su contrato de publicación con `w3id.org` + GitHub Pages (157/157 anclas `#<LocalName>`, 6 módulos colapsables bilingües, serializaciones `seaborne-crude.{ttl,rdf,jsonld}` + módulos y validación de `owl:priorVersion`), pero incrusta una sección **Interactive Visualization** con tres pestañas (carga perezosa para las pestañas 2 y 3):

1. **T-Box final (WebVOWL)** — `./webvowl/index.html` + `./webvowl/data/ontology.json` (**208 KB**):
   - Se extrae únicamente `webvowl_1.1.7_patched/` de `tools/widoco.jar` y se invoca `it.gov.innovazione.owl2vowl.Owl2Vowl` mediante un wrapper mínimo de un solo fichero (`scripts/ExportVowl.java`, ejecutado con `java -cp tools/widoco.jar scripts/ExportVowl.java`), sin generar HTML de LODE ni `.htaccess` de WIDOCO.
2. **T-Box + KG inferido (WebVOWL)** — `./webvowl/kg.html` + `./webvowl/data/kg-populated.json` (**2,39 MB**):
   - **Limitación de VOWL 2:** WebVOWL está diseñado para esquemas (T-Box) y **no dibuja individuos A-Box como nodos conectados por aristas**. Representa las instancias como conteos y listas laterales dentro de cada clase (`classAttribute.individuals`).
   - `scripts/export_webvowl.py` superpone las **3.055** instancias tipadas de `knowledge-graph-inferred.ttl` (**28.533** tripletas) sobre las clases VOWL, incluyendo las inferencias de HermiT (`Cargo`: 974, `SourCrudeCargo`: 678, `PhysicalCrudeContract`: 7, `BuyerTransitRiskContract`: 5, `LegalEntity`: 38, `CorporateGroup`: 20, `ChokepointExposedOrigin`: 6).
3. **Grafo generado A-Box (D3)** — `./kg-explorer.html` + `./webvowl/data/kg-graph.json` (**73 KB**):
   - Reutiliza `webvowl/js/d3.min.js` (cero CDNs externos) para visualizar el subgrafo relacional del KG: **110 nodos** (7 contratos, 38 entidades GLEIF, 20 grupos corporativos, 4 Incoterms, pasos estratégicos, países de origen, puertos y cargamentos de contrato), **282 aristas directas `sc:`** (marcando `belongsToCorporateGroup` inferidos) y **86 aristas agregadas `eiaImportsFrom`** que resumen exactamente los **967 embarques** de EIA-814 sin saturar el lienzo.
   - Incluye filtros por categoría, interruptor de flujos EIA-814, buscador, reinicio de zoom y panel lateral inspector con clases afirmadas vs. inferidas por HermiT.

Si `tools/widoco.jar` no existe (por ejemplo, en CI sin Java), `scripts/build_pages.py` omite limpiamente la sección de visualización sin fallar.

## 2. Comparativa de las tres aproximaciones (`0.2.0`, 157 términos `sc:`)

| Criterio | `build_pages.py` (original) | PoC 1: WIDOCO (`poc/widoco-docs`) | PoC 2: WebVOWL + KG (`poc/webvowl-integration`) |
|---|---|---|---|
| Anclas exactas `id="<LocalName>"` | **157 / 157** | 157 / 157 | **157 / 157** |
| IDs HTML duplicados | **0** | 1 (`namedindividuals`) | **0** |
| Enlaces locales rotos | **0** | 0 | **0** |
| Agrupación modular y bilingüe limpio | **Sí** | No | **Sí** |
| Vista T-Box en WebVOWL | No | Sí | **Sí** |
| Vista del KG generado | No | No | **Sí** (overlay en WebVOWL + explorador A-Box D3) |
| `.htaccess` / nombres compatibles w3id | **Sí** (`seaborne-crude.*`) | No (`ontology.*`, `index-es.html`) | **Sí** (`seaborne-crude.*`) |
| Tiempo de build (`/` + `/0.2.0/`) | **0,33 s** | 6,23 s | **1,73 s** (reutiliza `webvowl/` en `/0.2.0/`) |
| Archivos totales | **47** | 113 | **73** |
| Tamaño total (`/` + `/0.2.0/`) | **2,07 MB** | 8,57 MB | **9,82 MB** (incluye 2 × 2,39 MB de `kg-populated.json`) |
| Pruebas automatizadas | 33 / 33 | 35 / 35 | **34 / 34** (33 originales sin cambios + integración) |

## 3. Vista previa local

Los navegadores bloquean las peticiones `d3.xhr` / `d3.json` sobre `file://` por CORS, por lo que debe servirse por HTTP:

```bash
python3 -m http.server -d .worktrees/webvowl-poc/build/pages-webvowl 8080
```

Después abrir <http://localhost:8080/> (y probar las tres pestañas en la sección **Interactive Visualization**).

## 4. Reproducción

```bash
bash scripts/install_webvowl.sh
.venv/bin/python scripts/build_pages.py \
  --out build/pages-webvowl \
  --kg /ruta/a/knowledge-graph-inferred.ttl
.venv/bin/pytest tests/test_build_pages.py tests/test_webvowl_integration.py -v
```
