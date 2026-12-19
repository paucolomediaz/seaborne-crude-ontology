# MIT License — Copyright (c) 2026 Pau Colomé
"""Shared repository paths, IRIs, and ontology module constants."""

from pathlib import Path
from typing import Final

from rdflib import Namespace

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
ONTOLOGY_DIR: Final[Path] = REPO_ROOT / "ontology"
CATALOG_PATH: Final[Path] = ONTOLOGY_DIR / "catalog-v001.xml"
SHAPES_DIR: Final[Path] = REPO_ROOT / "shapes"
FIXTURES_DIR: Final[Path] = REPO_ROOT / "data" / "fixtures"
REFERENCE_DIR: Final[Path] = REPO_ROOT / "data" / "reference"
ROBOT_BIN: Final[Path] = REPO_ROOT / "tools" / "robot"

# exclude CANADA imports (pipelines)
CANADA_CODE: Final[str] = "025"
CANADA_NAME: Final[str] = "CANADA"

BASE_IRI: Final[str] = "https://w3id.org/seaborne-crude"
SC: Final[Namespace] = Namespace(f"{BASE_IRI}#")

DOMAIN_MODULES: Final[tuple[str, ...]] = (
    "core-contract.ttl",
    "incoterms.ttl",
    "logistics.ttl",
    "quality.ttl",
    "entities.ttl",
)
