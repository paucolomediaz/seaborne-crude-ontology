# MIT License — Copyright (c) 2026 Pau Colomé
"""Session-scoped HermiT materialization and SHACL fixtures for end-to-end tests."""

from pathlib import Path
import subprocess

import pytest
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef

from scripts import constants as C

QUERIES_DIR = C.REPO_ROOT / "queries"
SC = C.SC
EX = Namespace(f"{C.BASE_IRI}/examples#")


def reason_hermit(
    input_path: Path,
    output_path: Path,
    *,
    axiom_generators: str = "SubClass EquivalentClass ClassAssertion PropertyAssertion",
) -> Graph:
    """Run ROBOT HermiT on input_path, assert zero unsatisfiable sc: classes, and return the graph."""
    result = subprocess.run(
        [
            str(C.ROBOT_BIN),
            "reason",
            "--catalog",
            str(C.CATALOG_PATH),
            "--reasoner",
            "hermit",
            "--axiom-generators",
            axiom_generators,
            "--include-indirect",
            "true",
            "--input",
            str(input_path),
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"ROBOT HermiT failed on {input_path.name} (rc={result.returncode}):\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )

    g = Graph().parse(output_path, format="turtle")
    anon_dt = URIRef("internal:anonymous-constants")
    for s, p, o in list(g):
        if isinstance(o, Literal) and o.datatype == anon_dt:
            g.remove((s, p, o))
    sc_prefix = str(C.SC)
    unsat = [
        str(s)
        for s in set(g.subjects(OWL.equivalentClass, OWL.Nothing))
        | set(g.subjects(RDFS.subClassOf, OWL.Nothing))
        if isinstance(s, URIRef) and str(s).startswith(sc_prefix)
    ]
    assert unsat == [], f"Unsatisfiable sc: classes in {input_path.name}: {unsat}"
    return g


def _materialize(data_files: list[Path], tmp_dir: Path, name: str) -> Graph:
    wrap_path = tmp_dir / f"{name}_wrap.ttl"
    inferred_path = tmp_dir / f"{name}_inferred.ttl"

    wrap = Graph()
    for path in data_files:
        wrap.parse(path, format="turtle")
    onto = URIRef(f"{C.BASE_IRI}/test/{name}")
    wrap.add((onto, RDF.type, OWL.Ontology))
    wrap.add((onto, OWL.imports, URIRef(C.BASE_IRI)))
    wrap.serialize(destination=str(wrap_path), format="turtle")

    g = reason_hermit(wrap_path, inferred_path)
    for mod in C.DOMAIN_MODULES:
        g.parse(C.ONTOLOGY_DIR / mod, format="turtle")
    return g


@pytest.fixture(scope="session")
def shacl_shapes() -> Graph:
    g = Graph()
    for path in sorted(C.SHAPES_DIR.glob("*.ttl")):
        g.parse(path, format="turtle")
    return g


@pytest.fixture(scope="session")
def inferred_f01(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f01")
    return _materialize([C.FIXTURES_DIR / "f01_fob_spot_compliant.ttl"], tmp, "f01")


@pytest.fixture(scope="session")
def inferred_f02(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f02")
    return _materialize([C.FIXTURES_DIR / "f02_cfr_cif_operational_breaches.ttl"], tmp, "f02")


@pytest.fixture(scope="session")
def inferred_f03(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f03")
    return _materialize([C.FIXTURES_DIR / "f03_dap_term_outturn_dwt.ttl"], tmp, "f03")


@pytest.fixture(scope="session")
def inferred_all_datasets(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_all")
    data_files = [
        *sorted(C.FIXTURES_DIR.glob("*.ttl")),
        *sorted(C.REFERENCE_DIR.glob("*.ttl")),
    ]
    return _materialize(data_files, tmp, "all")
