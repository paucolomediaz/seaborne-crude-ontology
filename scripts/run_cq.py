#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Run a SPARQL competency query against the HermiT-inferred F01-F03 graph.

Usage: .venv/bin/python scripts/run_cq.py queries/cq01.rq
"""

import hashlib
from pathlib import Path
import subprocess
import sys

import constants as C

from rdflib import Graph, Literal, OWL, RDF, URIRef


def _cache_digest() -> str:
    h = hashlib.sha256()
    for p in (
        *sorted(C.ONTOLOGY_DIR.glob("*.ttl")),
        C.CATALOG_PATH,
        *sorted(C.FIXTURES_DIR.glob("*.ttl")),
        *sorted(C.REFERENCE_DIR.glob("*.ttl")),
    ):
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


INFERRED = Path(f"/tmp/seaborne-crude-inferred-{_cache_digest()}.ttl")

if not INFERRED.exists():
    wrap = Graph()
    for f in (*sorted(C.FIXTURES_DIR.glob("*.ttl")), *sorted(C.REFERENCE_DIR.glob("*.ttl"))):
        wrap.parse(f, format="turtle")
    onto = URIRef(f"{C.BASE_IRI}/examples/all")
    wrap.add((onto, RDF.type, OWL.Ontology))
    wrap.add((onto, OWL.imports, URIRef(C.BASE_IRI)))
    wrap.serialize("/tmp/seaborne-crude-wrap.ttl", format="turtle")
    subprocess.run(
        [
            str(C.ROBOT_BIN), "reason",
            "--catalog", str(C.CATALOG_PATH),
            "--reasoner", "hermit",
            "--axiom-generators", "SubClass EquivalentClass ClassAssertion PropertyAssertion",
            "--include-indirect", "true",
            "--input", "/tmp/seaborne-crude-wrap.ttl",
            "--output", str(INFERRED),
        ],
        check=True,
    )

g = Graph().parse(INFERRED, format="turtle")
anon_dt = URIRef("internal:anonymous-constants")
for s, p, o in list(g):
    if isinstance(o, Literal) and o.datatype == anon_dt:
        g.remove((s, p, o))
for mod in C.DOMAIN_MODULES:
    g.parse(C.ONTOLOGY_DIR / mod, format="turtle")

res = g.query(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(" | ".join(str(v) for v in res.vars))
for row in res:
    print(" | ".join(str(v).rsplit("#", 1)[-1] if v is not None else "—" for v in row))
