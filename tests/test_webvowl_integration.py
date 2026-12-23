# MIT License — Copyright (c) 2026 Pau Colomé
"""Integration and HTTP end-to-end tests for WebVOWL and the KG explorer."""

from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from urllib.request import urlopen

import pytest
from rdflib import Graph

import build_pages
from scripts import constants as C

WIDOCO_JAR = build_pages.DEFAULT_WIDOCO_JAR
KG_PATH = build_pages.DEFAULT_KG_PATH
FALLBACK_KG = C.REPO_ROOT.parent.parent / "build" / "kg" / "knowledge-graph-inferred.ttl"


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


def _resolve_kg() -> Path | None:
    if KG_PATH.is_file():
        return KG_PATH
    if FALLBACK_KG.is_file():
        return FALLBACK_KG
    return None


@pytest.mark.skipif(not WIDOCO_JAR.is_file(), reason="tools/widoco.jar not installed")
def test_tbox_only_site_has_single_panel(tmp_path: Path) -> None:
    out = tmp_path / "site-tbox"
    build_pages.build_pages(out, widoco_jar=WIDOCO_JAR, kg_path=tmp_path / "missing-kg.ttl")

    index_html = (out / "index.html").read_text(encoding="utf-8")
    assert "T-Box (WebVOWL)" not in index_html
    assert 'class="viz-tabs"' not in index_html
    assert "./webvowl/index.html" in index_html
    assert not (out / "kg-explorer.html").exists()

    idx = _AssetParser()
    idx.feed(index_html)
    assert len(idx.ids) == len(set(idx.ids))
    assert _declared_terms(C.ONTOLOGY_DIR) <= set(idx.ids)
    assert not {r for r in idx.local_refs if not (out / r).exists()}


@pytest.mark.skipif(
    not (WIDOCO_JAR.is_file() and _resolve_kg() is not None),
    reason="tools/widoco.jar or inferred KG not available",
)
def test_webvowl_and_kg_site_end_to_end_http(tmp_path: Path) -> None:
    out = tmp_path / "site-full"
    build_pages.build_pages(out, widoco_jar=WIDOCO_JAR, kg_path=_resolve_kg())

    declared = _declared_terms(C.ONTOLOGY_DIR)
    version = build_pages._load_modules(C.ONTOLOGY_DIR)[0].info["version"]

    for target in (out, out / version):
        index_text = (target / "index.html").read_text(encoding="utf-8")
        assert "T-Box (WebVOWL)" in index_text
        assert "A-Box (Materialized KG)" in index_text
        assert not (target / "webvowl" / "kg.html").exists()
        assert not (target / "webvowl" / "data" / "kg-populated.json").exists()

        idx = _AssetParser()
        idx.feed(index_text)
        assert len(idx.ids) == len(set(idx.ids))
        assert declared <= set(idx.ids)
        assert not {r for r in idx.local_refs if not (target / r).exists()}

        exp = _AssetParser()
        exp.feed((target / "kg-explorer.html").read_text(encoding="utf-8"))
        assert not exp.external_refs
        assert not {r for r in exp.local_refs if not (target / r).exists()}

    # Serve the built directory over HTTP and verify every published asset resolves.
    handler = partial(SimpleHTTPRequestHandler, directory=str(out))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}"
        paths = [
            "/",
            "/style.css",
            "/seaborne-crude.ttl",
            "/seaborne-crude.rdf",
            "/seaborne-crude.jsonld",
            "/webvowl/index.html",
            "/webvowl/js/d3.min.js",
            "/webvowl/js/webvowl.js",
            "/webvowl/js/webvowl.app.js",
            "/webvowl/data/ontology.json",
            "/kg-explorer.html",
            "/webvowl/data/kg-graph.json",
            f"/{version}/",
            f"/{version}/webvowl/index.html",
            f"/{version}/kg-explorer.html",
        ]
        for rel in paths:
            with urlopen(base + rel) as resp:
                assert resp.status == 200, f"Unexpected status for {rel}: {resp.status}"
                assert resp.read(), f"Empty response body for {rel}"

        with urlopen(f"{base}/webvowl/data/ontology.json") as resp:
            tbox = json.loads(resp.read().decode("utf-8"))
        tbox_by_iri = {a["iri"]: a for a in tbox["classAttribute"] if "iri" in a}
        pcc = tbox_by_iri[str(C.SC.PhysicalCrudeContract)]
        assert "en" in pcc["label"] and "es" in pcc["label"]
        assert str(C.SC.IncotermRule) in tbox_by_iri

        with urlopen(f"{base}/webvowl/data/kg-graph.json") as resp:
            abox = json.loads(resp.read().decode("utf-8"))
        nodes, edges = abox["nodes"], abox["edges"]
        assert abox["stats"]["eia_shipments_aggregated"] == 967
        by_cat: dict[str, int] = {}
        for n in nodes:
            by_cat[n["category"]] = by_cat.get(n["category"], 0) + 1
        assert by_cat["contract"] == 7
        assert by_cat["entity"] == 38
        assert by_cat["group"] == 20
        assert any("hormuz" in n["label"].lower() for n in nodes if n["category"] == "chokepoint")
        for e in edges:
            assert 0 <= e["source"] < len(nodes)
            assert 0 <= e["target"] < len(nodes)
    finally:
        server.shutdown()
        server.server_close()
