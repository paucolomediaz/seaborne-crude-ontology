# MIT License — Copyright (c) 2026 Pau Colomé
"""End-to-end SPARQL competency question tests over HermiT-materialized F01-F03."""

from rdflib import Graph, URIRef

from conftest import QUERIES_DIR


def _run_cq(graph: Graph, filename: str) -> list[tuple[str | None, ...]]:
    query = (QUERIES_DIR / filename).read_text(encoding="utf-8")
    rows = []
    for row in graph.query(query):
        cleaned = tuple(
            str(cell).rsplit("#", 1)[-1]
            if isinstance(cell, URIRef)
            else (str(cell) if cell is not None else None)
            for cell in row
        )
        rows.append(cleaned)
    return rows


def test_cq01_sea_transit_risk(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq01.rq") == [
        ("SC-2026-F01", "f01-sweet-crude-cargo", "FOB", "f01-buyer", "OnBoardAtLoadPort"),
        ("SC-2026-F02A", "f02a-cargo", "CFR", "f02a-buyer", "OnBoardAtLoadPort"),
        ("SC-2026-F02B", "f02b-cargo", "CIF", "f02b-buyer", "OnBoardAtLoadPort"),
        ("SC-2026-F03A", "f03a-cargo", "DAP", "f03a-seller", "ArrivalAtDestination"),
        ("SC-2026-F03B", "f03b-cargo", "DAP", "f03b-seller", "ArrivalAtDestination"),
    ]


def test_cq02_freight_and_insurance(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq02.rq") == [
        ("SC-2026-F01", "FOB", "f01-buyer", None),
        ("SC-2026-F02A", "CFR", "f02a-seller", None),
        ("SC-2026-F02B", "CIF", "f02b-seller", "f02b-seller"),
        ("SC-2026-F03A", "DAP", "f03a-seller", None),
        ("SC-2026-F03B", "DAP", "f03b-seller", None),
    ]


def test_cq03_incoterms_edition_and_override(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq03.rq") == [
        ("SC-2026-F01", "Incoterms2020", "Incoterms2020", "false"),
        ("SC-2026-F02A", "Incoterms2020", "Incoterms2010", "true"),
        ("SC-2026-F02B", "Incoterms2010", "Incoterms2010", "false"),
        ("SC-2026-F03A", "Incoterms2020", "Incoterms2020", "false"),
        ("SC-2026-F03B", "Incoterms2020", "Incoterms2020", "false"),
    ]


def test_cq04_recaps_and_gtcs(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq04.rq") == [
        ("SC-2026-F01", "SpotContract", "f01-sweet-crude-recap", "f01-gtc"),
        ("SC-2026-F02A", "SpotContract", "f02a-recap", "f02a-gtc"),
        ("SC-2026-F02B", "SpotContract", "f02b-recap", "f02b-gtc"),
        ("SC-2026-F03A", "TermContract", "f03a-recap-1", "f03a-gtc"),
        ("SC-2026-F03A", "TermContract", "f03a-recap-2", "f03a-gtc"),
        ("SC-2026-F03B", "SpotContract", "f03b-recap", "f03b-gtc"),
    ]


def test_cq05_seller_freight_and_transit_risk(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq05.rq") == [
        ("SC-2026-F03A", "DAP"),
        ("SC-2026-F03B", "DAP"),
    ]


def test_cq07_vessel_nominator(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq07.rq") == [
        ("SC-2026-F01", "FOB", "f01-buyer"),
        ("SC-2026-F02A", "CFR", "f02a-seller"),
        ("SC-2026-F02B", "CIF", "f02b-seller"),
        ("SC-2026-F03A", "DAP", "f03a-seller"),
        ("SC-2026-F03B", "DAP", "f03b-seller"),
    ]


def test_cq09_afra_classes_and_ports(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq09.rq") == [
        ("SC-2026-F01", "f01-sweet-crude-cargo", "f01-fob-afra-vessel", "Aframax", "80000.0", "f01-rott-port", "f01-beanr-port"),
        ("SC-2026-F02A", "f02a-cargo", "f02a-suez-vessel", "Suezmax", "156400.0", "f02a-iqbsr-port", "f02a-escar-port"),
        ("SC-2026-F02B", "f02b-cargo", "f02b-vlcc-vessel", "VLCC", "308500.0", "f02b-sarta-port", "f02b-ittrs-port"),
        ("SC-2026-F03A", "f03a-cargo", "f03a-afra-vessel", "Aframax", "114500.0", "f03a-trcey-port", "f03a-frfos-port"),
        ("SC-2026-F03B", "f03b-cargo", "f03b-afra-vessel", "Aframax", "108200.0", "f03b-ushou-port", "f03b-esbil-port"),
    ]


def test_cq13_typical_deviation_within_guarantees(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq13.rq") == [
        ("SC-2026-F02A", "f02a-cargo", "31.0", "32.5", "1.45", "1.10"),
    ]


def test_cq14_eia_classification(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq14.rq") == [
        ("SC-2026-F01", "f01-sweet-crude-cargo", "LightCrudeCargo", "SweetCrudeCargo"),
        ("SC-2026-F02A", "f02a-cargo", "IntermediateCrudeCargo", "SourCrudeCargo"),
        ("SC-2026-F02B", "f02b-cargo", "HeavyCrudeCargo", "SourCrudeCargo"),
        ("SC-2026-F03A", "f03a-cargo", "IntermediateCrudeCargo", "SweetCrudeCargo"),
    ]

def test_cq15_corporate_groups_active_contracts_and_volume(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq15.rq") == [
        ("f02-corporate-group", "Barrel", "2", "3000000.0"),
        ("f03-corporate-group", "Barrel", "1", "950000.0"),
        ("f03-corporate-group", "MetricTonne", "1", "130000.0"),
    ]


def test_cq16_hormuz_exposed_imports(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq16.rq") == [
        ("f02-corporate-group", "2026-07-31", "ExclusiveExposure", "Barrel", "450000.0"),
        ("f02-corporate-group", "2026-07-31", "PartialExposure", "Barrel", "600000.0"),
    ]


def test_cq17_contracts_entities_same_corporate_group(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq17.rq") == [
        ("f03-corporate-group", "f03a-dap-term-contract", "f03a-seller", "f03a-buyer"),
    ]


def test_cq18_active_sea_transit_risk_chokepoint_origins(inferred_all_datasets: Graph) -> None:
    assert _run_cq(inferred_all_datasets, "cq18.rq") == [
        ("f02-corporate-group", "hormuz-strait", "Barrel", "2", "3000000.0"),
    ]
