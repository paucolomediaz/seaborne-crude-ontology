#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Run a SPARQL competency query against the HermiT-inferred F01-F03 graph.

Usage: .venv/bin/python scripts/run_cq.py queries/cq01.rq
"""

from pathlib import Path
import subprocess
import sys

import constants as C

from rdflib import Graph, OWL, RDF, URIRef

INFERRED = Path("/tmp/seaborne-crude-inferred.ttl")

if not INFERRED.exists():
    wrap = Graph()
    for f in sorted(C.FIXTURES_DIR.glob("*.ttl")):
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
            "--axiom-generators", "SubClass EquivalentClass ClassAssertion",
            "--include-indirect", "true",
            "--input", "/tmp/seaborne-crude-wrap.ttl",
            "--output", str(INFERRED),
        ],
        check=True,
    )

g = Graph().parse(INFERRED, format="turtle")
for mod in C.DOMAIN_MODULES:
    g.parse(C.ONTOLOGY_DIR / mod, format="turtle")

res = g.query(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(" | ".join(str(v) for v in res.vars))
for row in res:
    print(" | ".join(str(v).rsplit("#", 1)[-1] if v is not None else "—" for v in row))
