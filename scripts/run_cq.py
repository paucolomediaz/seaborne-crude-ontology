#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Run a SPARQL competency query against the HermiT-inferred knowledge graph.

Usage: .venv/bin/python scripts/run_cq.py queries/cq15.rq [--graph build/kg/knowledge-graph-inferred.ttl]

Produce the graph first with scripts/reason_kg.py.
"""

import argparse
from pathlib import Path
import sys

from rdflib import Graph

import constants as C

DEFAULT_GRAPH = C.REPO_ROOT / "build" / "kg" / "knowledge-graph-inferred.ttl"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", type=Path)
    parser.add_argument("--graph", type=Path, default=DEFAULT_GRAPH)
    args = parser.parse_args(argv)

    if not args.graph.exists():
        sys.exit(f"{args.graph} not found; run scripts/reason_kg.py first")

    g = Graph().parse(args.graph, format="turtle")
    for module in C.DOMAIN_MODULES:
        g.parse(C.ONTOLOGY_DIR / module, format="turtle")

    res = g.query(args.query.read_text(encoding="utf-8"))
    print(" | ".join(str(v) for v in res.vars))
    for row in res:
        print(" | ".join(str(v).rsplit("#", 1)[-1] if v is not None else "—" for v in row))


if __name__ == "__main__":
    main()
