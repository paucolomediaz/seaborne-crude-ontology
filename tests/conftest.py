# MIT License — Copyright (c) 2026 Pau Colomé
"""Session-scoped HermiT materialization and SHACL fixtures for end-to-end tests."""

from pathlib import Path
import subprocess

import pytest
from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef

from scripts.constants import DOMAIN_MODULES

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_DIR = ROOT / "ontology"
DATA_DIR = ROOT / "data" / "fixtures"
SHAPES_DIR = ROOT / "shapes"
QUERIES_DIR = ROOT / "queries"
CATALOG_PATH = ONTOLOGY_DIR / "catalog-v001.xml"
ROBOT_BIN = ROOT / "tools" / "robot"

SC = Namespace("https://w3id.org/seaborne-crude#")
EX = Namespace("https://w3id.org/seaborne-crude/examples#")


def _materialize(data_files: list[Path], tmp_dir: Path, name: str) -> Graph:
    wrap_path = tmp_dir / f"{name}_wrap.ttl"
    inferred_path = tmp_dir / f"{name}_inferred.ttl"

    wrap = Graph()
    for path in data_files:
        wrap.parse(path, format="turtle")
    onto = URIRef(f"https://w3id.org/seaborne-crude/test/{name}")
    wrap.add((onto, RDF.type, OWL.Ontology))
    wrap.add((onto, OWL.imports, URIRef("https://w3id.org/seaborne-crude")))
    wrap.serialize(destination=str(wrap_path), format="turtle")

    result = subprocess.run(
        [
            str(ROBOT_BIN),
            "reason",
            "--catalog",
            str(CATALOG_PATH),
            "--reasoner",
            "hermit",
            "--axiom-generators",
            "SubClass EquivalentClass ClassAssertion",
            "--include-indirect",
            "true",
            "--input",
            str(wrap_path),
            "--output",
            str(inferred_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"ROBOT HermiT failed on {name} (rc={result.returncode}):\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )

    g = Graph().parse(inferred_path, format="turtle")
    sc_prefix = str(SC)
    unsat = [
        str(s)
        for s in set(g.subjects(OWL.equivalentClass, OWL.Nothing))
        | set(g.subjects(RDFS.subClassOf, OWL.Nothing))
        if isinstance(s, URIRef) and str(s).startswith(sc_prefix)
    ]
    assert unsat == [], f"Unsatisfiable sc: classes in {name}: {unsat}"

    for mod in DOMAIN_MODULES:
        g.parse(ONTOLOGY_DIR / mod, format="turtle")
    return g


@pytest.fixture(scope="session")
def shacl_shapes() -> Graph:
    g = Graph()
    for path in sorted(SHAPES_DIR.glob("*.ttl")):
        g.parse(path, format="turtle")
    return g


@pytest.fixture(scope="session")
def inferred_f01(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f01")
    return _materialize([DATA_DIR / "f01_fob_spot_compliant.ttl"], tmp, "f01")


@pytest.fixture(scope="session")
def inferred_f02(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f02")
    return _materialize([DATA_DIR / "f02_cfr_cif_operational_breaches.ttl"], tmp, "f02")


@pytest.fixture(scope="session")
def inferred_f03(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_f03")
    return _materialize([DATA_DIR / "f03_dap_term_outturn_dwt.ttl"], tmp, "f03")


@pytest.fixture(scope="session")
def inferred_all_datasets(tmp_path_factory: pytest.TempPathFactory) -> Graph:
    tmp = tmp_path_factory.mktemp("hermit_all")
    return _materialize(sorted(DATA_DIR.glob("*.ttl")), tmp, "all")
