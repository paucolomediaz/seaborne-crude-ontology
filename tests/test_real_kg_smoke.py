# MIT License — Copyright (c) 2026 Pau Colomé
"""Slow smoke test: materialize, reason and query the real knowledge graph.

Takes about 10 minutes (HermiT). Run with: .venv/bin/pytest -m slow
"""

import re

import pytest
from rdflib import Graph

from conftest import QUERIES_DIR
import constants as C
from materialize_kg import materialize_kg
from prepare_eia import main as prepare_eia
from reason_kg import reason_kg

pytestmark = pytest.mark.slow


def _rows(graph: Graph, filename: str) -> set[tuple[str, ...]]:
    query = (QUERIES_DIR / filename).read_text(encoding="utf-8")
    return {tuple(re.split(r"[/#]", str(cell))[-1] for cell in row) for row in graph.query(query)}


def test_real_kg_pipeline() -> None:
    prepare_eia()
    materialize_kg()
    g = reason_kg()

    for module in C.DOMAIN_MODULES:
        g.parse(C.ONTOLOGY_DIR / module, format="turtle")

    assert _rows(g, "cq15.rq") == {
        ("saudi-arabian-oil-company", "Barrel", "3", "3400000.0"),
        ("marathon-petroleum-corporation", "Barrel", "2", "2200000.5"),
        ("pbf-holding-company-llc", "Barrel", "1", "1500000.0"),
        ("citgo-holding-inc", "Barrel", "1", "1250000.5"),
        ("valero-energy-corporation", "Barrel", "1", "1000000.0"),
        ("valero-energy-corporation", "MetricTonne", "1", "130000.0"),
        ("chevron-u-s-a-inc", "MetricTonne", "1", "140000.0"),
        ("shell-plc", "MetricTonne", "1", "140000.0"),
    }

    assert {row[1] for row in _rows(g, "cq17.rq")} == {"SC-2026-P05", "SC-2026-P06", "SC-2026-P07"}

    assert _rows(g, "cq18.rq") == {
        ("citgo-holding-inc", "hormuz-strait", "Barrel", "1", "1250000.5"),
        ("marathon-petroleum-corporation", "hormuz-strait", "Barrel", "1", "950000.0"),
        ("pbf-holding-company-llc", "hormuz-strait", "Barrel", "1", "1500000.0"),
        ("valero-energy-corporation", "hormuz-strait", "Barrel", "1", "1000000.0"),
        ("shell-plc", "hormuz-strait", "MetricTonne", "1", "140000.0"),
    }
