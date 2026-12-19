#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Run ROBOT + HermiT over the materialized knowledge graph plus reference data.

Usage: .venv/bin/python scripts/reason_kg.py [--kg build/kg/knowledge-graph.nq]
"""

import argparse
from pathlib import Path
import subprocess
import sys

from rdflib import Dataset, Graph, Literal, OWL, RDF, RDFS, URIRef

import constants as C

DEFAULT_KG = C.REPO_ROOT / "build" / "kg" / "knowledge-graph.nq"
DEFAULT_OUT = C.REPO_ROOT / "build" / "kg" / "knowledge-graph-inferred.ttl"
AXIOM_GENERATORS = "SubClass EquivalentClass ClassAssertion PropertyAssertion"


def reason(input_path: Path, output_path: Path, axiom_generators: str = AXIOM_GENERATORS) -> Graph:
    """Run ROBOT + HermiT on input_path, write the cleaned result to output_path and return it.

    Raises RuntimeError if ROBOT fails or any sc: class is unsatisfiable.
    """
    result = subprocess.run(
        [
            str(C.ROBOT_BIN), "reason",
            "--catalog", str(C.CATALOG_PATH),
            "--reasoner", "hermit",
            "--axiom-generators", axiom_generators,
            "--include-indirect", "true",
            "--input", str(input_path),
            "--output", str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"ROBOT HermiT failed on {input_path.name} (rc={result.returncode}):\n{result.stdout}\n{result.stderr}"
        )

    inferred = Graph().parse(output_path, format="turtle")
    anon_dt = URIRef("internal:anonymous-constants")
    for s, p, o in list(inferred):
        if isinstance(o, Literal) and o.datatype == anon_dt:
            inferred.remove((s, p, o))
    inferred.serialize(destination=str(output_path), format="turtle")

    sc_prefix = str(C.SC)
    unsat = sorted(
        str(s)
        for s in set(inferred.subjects(OWL.equivalentClass, OWL.Nothing))
        | set(inferred.subjects(RDFS.subClassOf, OWL.Nothing))
        if isinstance(s, URIRef) and str(s).startswith(sc_prefix)
    )
    if unsat:
        raise RuntimeError(f"Unsatisfiable sc: classes in {input_path.name}: {unsat}")
    return inferred


def reason_kg(kg_path: Path = DEFAULT_KG, out_path: Path = DEFAULT_OUT) -> Graph:
    """Merge the materialized KG with reference data, then reason over it."""
    wrap = Graph()
    _flatten_nquads(wrap, kg_path)
    for ref in sorted(C.REFERENCE_DIR.glob("*.ttl")):
        wrap.parse(ref, format="turtle")

    onto = URIRef(f"{C.BASE_IRI}/kg")
    wrap.add((onto, RDF.type, OWL.Ontology))
    wrap.add((onto, OWL.imports, URIRef(C.BASE_IRI)))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wrap_path = out_path.with_name(out_path.stem + "-input.ttl")
    wrap.serialize(destination=str(wrap_path), format="turtle")
    return reason(wrap_path, out_path)


def _flatten_nquads(graph: Graph, path: Path) -> None:
    """Copy all quads into one graph, dropping graph names (ROBOT reads triples only)."""
    ds = Dataset()
    ds.parse(path, format="nquads")
    for s, p, o, _ in ds.quads((None, None, None, None)):
        graph.add((s, p, o))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kg", type=Path, default=DEFAULT_KG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    try:
        inferred = reason_kg(args.kg, args.out)
    except RuntimeError as err:
        sys.exit(str(err))
    print(f"Consistent, 0 unsatisfiable sc: classes. {len(inferred)} triples -> {args.out}")


if __name__ == "__main__":
    main()
