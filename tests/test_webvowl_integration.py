# MIT License — Copyright (c) 2026 Pau Colomé
"""Integration tests for WebVOWL (T-Box & KG overlay) and the D3 A-Box explorer."""

from html.parser import HTMLParser
import json
from pathlib import Path
import re

import pytest
from rdflib import Graph

import build_pages
from scripts import constants as C

WIDOCO_JAR = build_pages.DEFAULT_WIDOCO_JAR
MAIN_KG = C.REPO_ROOT.parent.parent / "build" / "kg" / "knowledge-graph-inferred.ttl"


class _AssetParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.local_refs: set[str] = set()
        self.external_refs: set[str] = set()

    def handle_starttag(self, tag, attrs) -> None:
        d = dict(attrs)
        if "id" in d:
            self.ids.append(d["id"])
        for attr in ("href", "src", "data-src"):
            val = d.get(attr) or ""
            if not val or val.startswith(("#", "mailto:", "javascript:", "data:")):
                continue
            if val.startswith(("http://", "https://")):
                self.external_refs.add(val)
                continue
            clean = val.split("#", 1)[0].split("?", 1)[0]
            if clean:
                self.local_refs.add(clean)


def _declared_terms(src_dir: Path) -> set[str]:
    terms = set()
    for ttl in src_dir.glob("*.ttl"):
        terms |= {str(s)[len(build_pages.TERM_NS) :] for s in build_pages._typed_terms(Graph().parse(ttl))}
    return terms


@pytest.mark.skipif(
    not (WIDOCO_JAR.is_file() and MAIN_KG.is_file()),
    reason="tools/widoco.jar or inferred KG not available",
)
def test_webvowl_and_kg_site_build(tmp_path: Path) -> None:
    out = tmp_path / "site-webvowl"
    build_pages.build_pages(out, widoco_jar=WIDOCO_JAR, kg_path=MAIN_KG)

    declared = _declared_terms(C.ONTOLOGY_DIR)
    current_version = build_pages._load_modules(C.ONTOLOGY_DIR)[0].info["version"]

    for target in (out, out / current_version):
        assert (target / "index.html").is_file()
        assert (target / "webvowl" / "index.html").is_file()
        assert (target / "webvowl" / "kg.html").is_file()
        assert (target / "kg-explorer.html").is_file()

        # Verify 157/157 sc: anchors, zero duplicate ids, and zero broken local refs.
        idx = _AssetParser()
        idx.feed((target / "index.html").read_text(encoding="utf-8"))
        assert len(idx.ids) == len(set(idx.ids)), f"Duplicate ids in {target}/index.html"
        assert declared <= set(idx.ids)
        broken = {r for r in idx.local_refs if not (target / r).exists()}
        assert not broken, f"Broken refs in {target}/index.html: {sorted(broken)}"

        # Zero external CDN dependencies in kg-explorer.html.
        exp = _AssetParser()
        exp.feed((target / "kg-explorer.html").read_text(encoding="utf-8"))
        assert not exp.external_refs, f"External refs in kg-explorer.html: {sorted(exp.external_refs)}"
        broken_exp = {r for r in exp.local_refs if not (target / r).exists()}
        assert not broken_exp, f"Broken refs in kg-explorer.html: {sorted(broken_exp)}"

        # Check T-Box VOWL JSON.
        tbox = json.loads((target / "webvowl" / "data" / "ontology.json").read_text(encoding="utf-8"))
        tbox_by_iri = {a["iri"]: a for a in tbox["classAttribute"] if "iri" in a}
        pcc = tbox_by_iri[str(C.SC.PhysicalCrudeContract)]
        assert "en" in pcc["label"] and "es" in pcc["label"]
        assert str(C.SC.IncotermRule) in tbox_by_iri

        # Check KG-populated VOWL JSON matches HermiT-inferred counts.
        kg_vowl = json.loads((target / "webvowl" / "data" / "kg-populated.json").read_text(encoding="utf-8"))
        kg_by_iri = {a["iri"]: a for a in kg_vowl["classAttribute"] if "iri" in a}
        assert kg_by_iri[str(C.SC.Cargo)]["instances"] == 974
        assert kg_by_iri[str(C.SC.SourCrudeCargo)]["instances"] == 678
        assert kg_by_iri[str(C.SC.PhysicalCrudeContract)]["instances"] == 7
        assert kg_by_iri[str(C.SC.BuyerTransitRiskContract)]["instances"] == 5
        assert kg_by_iri[str(C.SC.LegalEntity)]["instances"] == 38
        assert kg_by_iri[str(C.SC.CorporateGroup)]["instances"] == 20
        assert kg_by_iri[str(C.SC.ChokepointExposedOrigin)]["instances"] == 6

        # Check A-Box explorer JSON integrity.
        abox = json.loads((target / "webvowl" / "data" / "kg-graph.json").read_text(encoding="utf-8"))
        nodes = abox["nodes"]
        edges = abox["edges"]
        assert abox["stats"]["eia_shipments_aggregated"] == 967
        by_cat = {}
        for n in nodes:
            by_cat[n["category"]] = by_cat.get(n["category"], 0) + 1
        assert by_cat["contract"] == 7
        assert by_cat["entity"] == 38
        assert by_cat["group"] == 20
        assert any("hormuz" in n["label"].lower() for n in nodes if n["category"] == "chokepoint")
        for e in edges:
            assert 0 <= e["source"] < len(nodes)
            assert 0 <= e["target"] < len(nodes)
