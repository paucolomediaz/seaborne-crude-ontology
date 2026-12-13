# MIT License — Copyright (c) 2026 Pau Colomé
"""HermiT classification tests for Incoterms defined contract classes (CQ01, CQ02, CQ05, CQ07)."""

from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, URIRef

from conftest import reason_hermit
from scripts import constants as C

SC = C.SC
EX = Namespace("https://example.org/test-incoterms#")

INCOTERM_DEFINED_CLASSES = {
    SC.BuyerTransitRiskContract,
    SC.SellerTransitRiskContract,
    SC.BuyerFreightContract,
    SC.SellerFreightContract,
    SC.SellerInsuredContract,
    SC.BuyerVesselNominationContract,
    SC.SellerVesselNominationContract,
    SC.SellerFreightRiskContract,
}


def test_incoterms_hermit_classification(tmp_path: Path) -> None:
    """HermiT must classify FOB, CFR, CIF, and DAP contracts into the exact obligation classes."""
    abox_path = tmp_path / "incoterms_abox.ttl"
    inferred_path = tmp_path / "incoterms_inferred.ttl"

    abox_ttl = """@prefix ex: <https://example.org/test-incoterms#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix sc: <https://w3id.org/seaborne-crude#> .

<https://example.org/test-incoterms> a owl:Ontology ;
    owl:imports <https://w3id.org/seaborne-crude> .

ex:contract_fob a sc:SpotContract ;
    sc:hasIncotermRule sc:FOB .

ex:contract_cfr a sc:SpotContract ;
    sc:hasIncotermRule sc:CFR .

ex:contract_cif a sc:SpotContract ;
    sc:hasIncotermRule sc:CIF .

ex:contract_dap a sc:SpotContract ;
    sc:hasIncotermRule sc:DAP .
"""
    abox_path.write_text(abox_ttl, encoding="utf-8")

    g = reason_hermit(abox_path, inferred_path)

    # Composite class subsumption (CQ05)
    assert (SC.SellerFreightRiskContract, RDFS.subClassOf, SC.SellerFreightContract) in g
    assert (SC.SellerFreightRiskContract, RDFS.subClassOf, SC.SellerTransitRiskContract) in g

    # Risk transfer point assertions per Incoterm rule (asserted in incoterms.ttl)
    incoterms_g = Graph().parse(C.ONTOLOGY_DIR / "incoterms.ttl", format="turtle")
    assert (SC.FOB, SC.riskTransferPoint, SC.OnBoardAtLoadPort) in incoterms_g
    assert (SC.CFR, SC.riskTransferPoint, SC.OnBoardAtLoadPort) in incoterms_g
    assert (SC.CIF, SC.riskTransferPoint, SC.OnBoardAtLoadPort) in incoterms_g
    assert (SC.DAP, SC.riskTransferPoint, SC.ArrivalAtDestination) in incoterms_g

    # Exact obligation matrix over the 8 defined classes
    expected: dict[URIRef, set[URIRef]] = {
        EX.contract_fob: {
            SC.BuyerTransitRiskContract,
            SC.BuyerFreightContract,
            SC.BuyerVesselNominationContract,
        },
        EX.contract_cfr: {
            SC.BuyerTransitRiskContract,
            SC.SellerFreightContract,
            SC.SellerVesselNominationContract,
        },
        EX.contract_cif: {
            SC.BuyerTransitRiskContract,
            SC.SellerFreightContract,
            SC.SellerVesselNominationContract,
            SC.SellerInsuredContract,
        },
        EX.contract_dap: {
            SC.SellerTransitRiskContract,
            SC.SellerFreightContract,
            SC.SellerVesselNominationContract,
            SC.SellerFreightRiskContract,
        },
    }

    for contract, expected_classes in expected.items():
        actual_classes = set(g.objects(contract, RDF.type)) & INCOTERM_DEFINED_CLASSES
        assert actual_classes == expected_classes, (
            f"Mismatch for {contract}: got {actual_classes}, expected {expected_classes}"
        )
