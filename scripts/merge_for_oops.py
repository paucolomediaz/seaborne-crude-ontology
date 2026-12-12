#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Merge active first-party domain ontology modules into one RDF/XML file for OOPS!.

Usage: .venv/bin/python scripts/merge_for_oops.py [--root DIR] [--out DIR]
Writes merged.rdf (webapp/CLI input) and oops-request.xml (REST input).
"""

import argparse
from pathlib import Path

from constants import DOMAIN_MODULES

from rdflib import Graph, Namespace, OWL, RDF, RDFS, SKOS

REPO_ROOT = Path(__file__).resolve().parent.parent
TIME = Namespace("http://www.w3.org/2006/time#")

parser = argparse.ArgumentParser(
    description="Merge active first-party domain ontology modules into RDF/XML for OOPS!."
)
parser.add_argument("--root", default="ontology", help="Ontology directory (default: ontology)")
parser.add_argument("--out", default="build/oops", help="Output directory (default: build/oops)")
args = parser.parse_args()

ontology_dir = REPO_ROOT / args.root
out = REPO_ROOT / args.out
out.mkdir(parents=True, exist_ok=True)

g = Graph()
for mod in DOMAIN_MODULES:
    g.parse(ontology_dir / mod, format="turtle")


owl_time_path = ontology_dir / "external" / "owl-time.ttl"
if owl_time_path.is_file():
    time_g = Graph().parse(owl_time_path, format="turtle")
    for pred in (RDF.type, RDFS.label, RDFS.comment, SKOS.definition):
        for obj in time_g.objects(TIME.ProperInterval, pred):
            g.add((TIME.ProperInterval, pred, obj))

# oops cannot resolve w3id imports
g.remove((None, OWL.imports, None))

g.serialize(out / "merged.rdf", format="xml")
body = (out / "merged.rdf").read_text(encoding="utf-8")
(out / "oops-request.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?><OOPSRequest><OntologyUrl></OntologyUrl>'
    f"<OntologyContent><![CDATA[{body}]]></OntologyContent>"
    "<Pitfalls>2,3,4,5,7,8,10,11,12,13,19,20,21,22,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41</Pitfalls>"
    "</OOPSRequest>",
    encoding="utf-8",
)
print(f"{len(g)} triples -> {out}/merged.rdf, {out}/oops-request.xml")
