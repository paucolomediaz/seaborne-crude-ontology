#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Run a SPARQL competency query against the HermiT-inferred F01-F03 graph.

Usage: .venv/bin/python scripts/run_cq.py queries/cq01.rq
"""

from pathlib import Path
import subprocess
import sys

from constants import DOMAIN_MODULES

from rdflib import Graph, OWL, RDF, URIRef

ROOT = Path(__file__).resolve().parent.parent
INFERRED = Path("/tmp/seaborne-crude-inferred.ttl")

if not INFERRED.exists():
    wrap = Graph()
    for f in sorted((ROOT / "data" / "fixtures").glob("*.ttl")):
        wrap.parse(f, format="turtle")
    onto = URIRef("https://w3id.org/seaborne-crude/examples/all")
    wrap.add((onto, RDF.type, OWL.Ontology))
    wrap.add((onto, OWL.imports, URIRef("https://w3id.org/seaborne-crude")))
    wrap.serialize("/tmp/seaborne-crude-wrap.ttl", format="turtle")
    subprocess.run(
        [
            str(ROOT / "tools" / "robot"), "reason",
            "--catalog", str(ROOT / "ontology" / "catalog-v001.xml"),
            "--reasoner", "hermit",
            "--axiom-generators", "SubClass EquivalentClass ClassAssertion",
            "--include-indirect", "true",
            "--input", "/tmp/seaborne-crude-wrap.ttl",
            "--output", str(INFERRED),
        ],
        check=True,
    )

g = Graph().parse(INFERRED, format="turtle")
for mod in DOMAIN_MODULES:
    g.parse(ROOT / "ontology" / mod, format="turtle")

res = g.query(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(" | ".join(str(v) for v in res.vars))
for row in res:
    print(" | ".join(str(v).rsplit("#", 1)[-1] if v is not None else "—" for v in row))
