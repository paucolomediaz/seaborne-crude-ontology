# Archived releases

One folder per published version that is no longer current, named after its `owl:versionInfo` (for example `releases/0.2.0/`). Each holds the ontology modules exactly as they were released. `scripts/build_pages.py` publishes them under `/<version>/`, so their version IRIs keep resolving after a bump.

The current version lives in `ontology/`, not here. To release a new version:

1. Copy the module files `ontology/*.ttl` (not `external/` or the catalog) to `releases/<current version>/`.
2. In `ontology/`, bump `owl:versionInfo` and `owl:versionIRI` in every module, and set `owl:priorVersion` on the root (`seaborne-crude.ttl`) to the version you just archived.

The build fails if a published version's `owl:priorVersion` has no folder here.
