#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Build static GitHub Pages output for the Seaborne-Traded Crude Oil Ontology.

Generates Turtle (.ttl), RDF/XML (.rdf), JSON-LD (.jsonld), and an HTML
specification page at both the root and the versioned (<version>/) directory.

Usage: .venv/bin/python scripts/build_pages.py [--out DIR]
"""

from __future__ import annotations

import argparse
import html
import shutil
from pathlib import Path
from string import Template

import constants as C
from rdflib import Graph, Namespace, OWL, RDF
from rdflib.namespace import DCTERMS

ONTOLOGY_DIR = C.ONTOLOGY_DIR
REPO_ROOT = C.REPO_ROOT
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
VANN = Namespace("http://purl.org/vocab/vann/")
CANONICAL_IRI = C.BASE_IRI

MODULE_ORDER = [
    "seaborne-crude",
    "core-contract",
    "incoterms",
    "logistics",
    "quality",
    "alignments",
    "entities",
]
PROTECTED_DIRS = (
    ".git",
    ".github",
    ".venv",
    "citations",
    "data",
    "docs",
    "mappings",
    "ontology",
    "queries",
    "scripts",
    "shapes",
    "tests",
    "tools",
)


def _pick_lang_map(graph: Graph, subject, predicate) -> dict[str, str]:
    """Return {lang: literal_text} for a subject/predicate pair."""
    return {
        (getattr(obj, "language", None) or ""): str(obj)
        for obj in graph.objects(subject, predicate)
    }


def _short_module_title(title: str) -> str:
    """Strip redundant ontology name prefix from module titles."""
    for prefix in (
        "Seaborne-Traded Crude Oil Ontology: ",
        "Seaborne-Traded Crude Oil Ontology — ",
        "Seaborne-Traded Crude Oil Ontology - ",
    ):
        if title.startswith(prefix):
            return title[len(prefix) :]
    return title


def _extract_module_info(ttl_path: Path) -> tuple[Graph, dict[str, str]]:
    """Parse a module Turtle file and extract ontology metadata."""
    graph = Graph()
    graph.parse(ttl_path, format="turtle")

    ont_iri = next(graph.subjects(RDF.type, OWL.Ontology), None)
    titles = _pick_lang_map(graph, ont_iri, DCTERMS.title) if ont_iri else {}
    descs = _pick_lang_map(graph, ont_iri, DCTERMS.description) if ont_iri else {}

    def _first(pred, default: str = "") -> str:
        return str(next(graph.objects(ont_iri, pred), default)) if ont_iri else default

    return graph, {
        "name": ttl_path.stem,
        "iri": str(ont_iri or f"https://w3id.org/seaborne-crude/{ttl_path.stem}"),
        "version": _first(OWL.versionInfo, "0.1.0"),
        "version_iri": _first(OWL.versionIRI),
        "title_en": titles.get("en", titles.get("", ttl_path.stem)),
        "title_es": titles.get("es", ""),
        "desc_en": descs.get("en", descs.get("", "")),
        "desc_es": descs.get("es", ""),
        "creator": _first(DCTERMS.creator, "Pau Colomé Diaz"),
        "license_iri": _first(DCTERMS.license, "https://creativecommons.org/licenses/by/4.0/"),
        "prefix": _first(VANN.preferredNamespacePrefix, "sc"),
        "ns_uri": _first(VANN.preferredNamespaceUri, "https://w3id.org/seaborne-crude#"),
    }


def _render_html(template: Template, modules: list[dict[str, str]], version: str, is_snapshot: bool) -> str:
    """Render the HTML specification template for a release or snapshot."""
    root = modules[0]
    kind = "Snapshot" if is_snapshot else "Version"
    rows_html = "\n".join(
        f'          <tr>\n'
        f'            <td class="col-module"><span class="mod-title">{html.escape(_short_module_title(m["title_en"]))}</span>'
        f'<code class="mod-iri">{html.escape(m["iri"])}</code></td>\n'
        f'            <td class="col-desc">{html.escape(m["desc_en"])}</td>\n'
        f'            <td class="col-fmt"><a href="./{html.escape(m["name"])}.ttl">Turtle</a> / '
        f'<a href="./{html.escape(m["name"])}.rdf">RDF/XML</a> / '
        f'<a href="./{html.escape(m["name"])}.jsonld">JSON-LD</a></td>\n'
        f'          </tr>'
        for m in modules
    )
    version_iri_row = (
        f'      <div class="meta-row">\n'
        f'        <dt>Version IRI</dt>\n'
        f'        <dd><code>{html.escape(root["version_iri"])}</code></dd>\n'
        f'      </div>\n'
        if root["version_iri"]
        else ""
    )

    return template.substitute(
        spec_label=f"OWL 2 DL Ontology Specification, {kind} {html.escape(version)}",
        title_en=html.escape(root["title_en"]),
        title_es=html.escape(root["title_es"]),
        version_iri_row=version_iri_row,
        canonical_iri=CANONICAL_IRI,
        ns_uri=html.escape(root["ns_uri"]),
        prefix=html.escape(root["prefix"]),
        version=html.escape(version),
        creator=html.escape(root["creator"]),
        license_iri=html.escape(root["license_iri"]),
        desc_en=html.escape(root["desc_en"]),
        desc_es=html.escape(root["desc_es"]),
        rows_html=rows_html,
    )


def _validate_out_dir(out_dir: Path) -> Path:
    """Resolve out_dir and reject the repo root, its ancestors, and source dirs."""
    resolved = out_dir.resolve()
    repo_root = REPO_ROOT.resolve()
    if repo_root.is_relative_to(resolved):
        raise ValueError(f"Refusing to overwrite repository root or ancestor: {resolved}")
    for name in PROTECTED_DIRS:
        protected = (repo_root / name).resolve()
        if resolved.is_relative_to(protected):
            raise ValueError(f"Refusing to overwrite protected directory: {resolved}")
    return resolved


def build_pages(out_dir: Path) -> None:
    """Build serializations and landing pages into out_dir."""
    out_dir = _validate_out_dir(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    parsed = []
    for name in MODULE_ORDER:
        ttl_path = ONTOLOGY_DIR / f"{name}.ttl"
        if not ttl_path.is_file():
            raise FileNotFoundError(f"Expected ontology module not found: {ttl_path}")
        parsed.append((ttl_path, *_extract_module_info(ttl_path)))

    version = parsed[0][2]["version"]
    version_dir = out_dir / version
    version_dir.mkdir(parents=True, exist_ok=True)

    template = Template((TEMPLATE_DIR / "index.html").read_text(encoding="utf-8"))
    css_path = TEMPLATE_DIR / "style.css"
    modules = [info for _, _, info in parsed]

    for target_dir, is_snapshot in ((out_dir, False), (version_dir, True)):
        shutil.copy2(css_path, target_dir / "style.css")
        (target_dir / "index.html").write_text(
            _render_html(template, modules, version, is_snapshot=is_snapshot),
            encoding="utf-8",
        )
        for ttl_path, graph, info in parsed:
            stem = info["name"]
            shutil.copy2(ttl_path, target_dir / f"{stem}.ttl")
            graph.serialize(destination=str(target_dir / f"{stem}.rdf"), format="xml")
            graph.serialize(destination=str(target_dir / f"{stem}.jsonld"), format="json-ld")

    print(f"Built {len(parsed)} modules (version {version}) -> {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages site for seaborne-crude-ontology.")
    parser.add_argument("--out", default="build/pages", help="Output directory (default: build/pages)")
    args = parser.parse_args()
    build_pages(REPO_ROOT / args.out)


if __name__ == "__main__":
    main()
