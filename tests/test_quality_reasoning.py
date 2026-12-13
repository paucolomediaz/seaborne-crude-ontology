# MIT License — Copyright (c) 2026 Pau Colomé
"""HermiT EIA classification boundary tests for quality.ttl (CQ14)."""

from pathlib import Path

from rdflib import Namespace, RDF

from conftest import reason_hermit
from scripts import constants as C

SC = C.SC
EX = Namespace("https://example.org/test-quality#")

API_CLASSES = {
    SC.HeavyCrudeCargo,
    SC.IntermediateCrudeCargo,
    SC.LightCrudeCargo,
}

SULFUR_CLASSES = {
    SC.SweetCrudeCargo,
    SC.SourCrudeCargo,
}


def test_quality_hermit_eia_classification(tmp_path: Path) -> None:
    """HermiT must classify cargoes into disjoint EIA API and sulfur classes at exact boundaries."""
    abox_path = tmp_path / "quality_abox.ttl"
    inferred_path = tmp_path / "quality_inferred.ttl"

    abox_ttl = """@prefix ex: <https://example.org/test-quality#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix sc: <https://w3id.org/seaborne-crude#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<https://example.org/test-quality> a owl:Ontology ;
    owl:imports <https://w3id.org/seaborne-crude> .

ex:cargo_heavy_21_9 a sc:Cargo ;
    sc:measuredAPIGravity "21.9"^^xsd:decimal ;
    sc:measuredSulfurContent "0.50"^^xsd:decimal .

ex:cargo_heavy_22_0 a sc:Cargo ;
    sc:measuredAPIGravity "22.0"^^xsd:decimal ;
    sc:measuredSulfurContent "0.51"^^xsd:decimal .

ex:cargo_inter_22_1 a sc:Cargo ;
    sc:measuredAPIGravity "22.1"^^xsd:decimal .

ex:cargo_inter_38_0 a sc:Cargo ;
    sc:measuredAPIGravity "38.0"^^xsd:decimal ;
    sc:measuredSulfurContent "0.14"^^xsd:decimal .

ex:cargo_light_38_1 a sc:Cargo ;
    sc:measuredAPIGravity "38.1"^^xsd:decimal ;
    sc:measuredSulfurContent "1.20"^^xsd:decimal .
"""
    abox_path.write_text(abox_ttl, encoding="utf-8")

    g = reason_hermit(abox_path, inferred_path)

    # API gravity boundary assertions
    expected_api = {
        EX.cargo_heavy_21_9: SC.HeavyCrudeCargo,
        EX.cargo_heavy_22_0: SC.HeavyCrudeCargo,
        EX.cargo_inter_22_1: SC.IntermediateCrudeCargo,
        EX.cargo_inter_38_0: SC.IntermediateCrudeCargo,
        EX.cargo_light_38_1: SC.LightCrudeCargo,
    }
    for cargo, expected_cls in expected_api.items():
        types = set(g.objects(cargo, RDF.type))
        assert expected_cls in types, f"{cargo} missing {expected_cls}: {types}"
        assert (types & API_CLASSES) == {expected_cls}, (
            f"{cargo} has unexpected API classes: {types & API_CLASSES}"
        )

    # Sulfur boundary assertions (orthogonal to API)
    expected_sulfur = {
        EX.cargo_heavy_21_9: SC.SweetCrudeCargo,
        EX.cargo_heavy_22_0: SC.SourCrudeCargo,
        EX.cargo_inter_38_0: SC.SweetCrudeCargo,
        EX.cargo_light_38_1: SC.SourCrudeCargo,
    }
    for cargo, expected_cls in expected_sulfur.items():
        types = set(g.objects(cargo, RDF.type))
        assert expected_cls in types, f"{cargo} missing {expected_cls}: {types}"
        assert (types & SULFUR_CLASSES) == {expected_cls}, (
            f"{cargo} has unexpected sulfur classes: {types & SULFUR_CLASSES}"
        )
