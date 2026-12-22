#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Build static GitHub Pages output for the Seaborne-Traded Crude Oil Ontology.

For the current version (``ontology/``) and every archived release
(``releases/<version>/``) this writes Turtle (.ttl), RDF/XML (.rdf) and JSON-LD
(.jsonld) serializations plus an HTML specification page:

- ``<out>/``            latest version
- ``<out>/<version>/``  one snapshot per version, current and archived

All terms share the hash namespace ``https://w3id.org/seaborne-crude#``, so
dereferencing any term resolves to the root ontology document. The root
serializations are therefore the merge of every module, and the HTML page
carries one anchor per term.

Usage: .venv/bin/python scripts/build_pages.py [--out DIR]
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from string import Template

import constants as C
from rdflib import BNode, Graph, Namespace, OWL, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, SKOS

import export_webvowl as vowl

ONTOLOGY_DIR = C.ONTOLOGY_DIR
RELEASES_DIR = C.REPO_ROOT / "releases"
REPO_ROOT = C.REPO_ROOT
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
DEFAULT_WIDOCO_JAR = REPO_ROOT / "tools" / "widoco.jar"
DEFAULT_KG_PATH = REPO_ROOT / "build" / "kg" / "knowledge-graph-inferred.ttl"
VANN = Namespace("http://purl.org/vocab/vann/")
CANONICAL_IRI = C.BASE_IRI
MODULE_IRI_PREFIX = f"{CANONICAL_IRI}/"
TERM_NS = str(C.SC)

ROOT_MODULE = "seaborne-crude"
# display order on the page; modules not listed here follow alphabetically
MODULE_ORDER = [
    ROOT_MODULE,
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
    "releases",
    "scripts",
    "shapes",
    "tests",
    "tools",
)
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")

# first version published behind w3id
FIRST_RELEASE = "0.2.0"
RESERVED_IDS = frozenset({"abstract", "visualization", "modules", "terms"})
ANCHOR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")

TERM_KINDS: tuple[tuple[URIRef, str], ...] = (
    (OWL.Class, "Class"),
    (OWL.ObjectProperty, "Object property"),
    (OWL.DatatypeProperty, "Datatype property"),
    (OWL.AnnotationProperty, "Annotation property"),
    (RDF.Property, "Property"),
    (RDFS.Datatype, "Datatype"),
)
INDIVIDUAL_KIND = "Individual"
KIND_RANK = {label: i for i, (_, label) in enumerate(TERM_KINDS)} | {INDIVIDUAL_KIND: len(TERM_KINDS)}


@dataclass(frozen=True)
class Module:
    """One parsed ontology module and its header metadata."""

    path: Path
    graph: Graph
    info: dict[str, str]

    @property
    def name(self) -> str:
        return self.info["name"]


@dataclass(frozen=True)
class Term:
    """A term of the shared namespace, as rendered on the HTML page."""

    local: str
    kind: str
    types: tuple[str, ...]
    label_en: str
    definition_en: str
    definition_es: str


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
    if ont_iri is None:
        raise ValueError(f"No owl:Ontology header in {ttl_path}")
    titles = _pick_lang_map(graph, ont_iri, DCTERMS.title)
    descs = _pick_lang_map(graph, ont_iri, DCTERMS.description)

    def _first(pred, default: str = "") -> str:
        return str(next(graph.objects(ont_iri, pred), default))

    return graph, {
        "name": ttl_path.stem,
        "iri": str(ont_iri),
        "version": _first(OWL.versionInfo),
        "version_iri": _first(OWL.versionIRI),
        "title_en": titles.get("en", titles.get("", ttl_path.stem)),
        "title_es": titles.get("es", ""),
        "desc_en": descs.get("en", descs.get("", "")),
        "desc_es": descs.get("es", ""),
        "creator": _first(DCTERMS.creator, "Pau Colomé Diaz"),
        "license_iri": _first(DCTERMS.license, "https://creativecommons.org/licenses/by/4.0/"),
        "prefix": _first(VANN.preferredNamespacePrefix, "sc"),
        "ns_uri": _first(VANN.preferredNamespaceUri, TERM_NS),
    }


def _first_party_imports(module: Module) -> set[str]:
    """IRIs of the modules of this ontology that module imports."""
    return {
        str(iri)
        for iri in module.graph.objects(URIRef(module.info["iri"]), OWL.imports)
        if str(iri).startswith(MODULE_IRI_PREFIX)
    }


def _module_sort_key(name: str) -> tuple[int, str]:
    return (MODULE_ORDER.index(name) if name in MODULE_ORDER else len(MODULE_ORDER), name)


def _load_modules(src_dir: Path) -> list[Module]:
    """Parse the root in src_dir and its first-party import closure, root first.

    Every imported module needs a file named after the last segment of its IRI,
    and every Turtle file in src_dir must be part of the closure.
    """
    root_path = src_dir / f"{ROOT_MODULE}.ttl"
    if not root_path.is_file():
        raise FileNotFoundError(f"Expected root module {ROOT_MODULE}.ttl in {src_dir}")
    root = Module(root_path, *_extract_module_info(root_path))
    if root.info["iri"] != CANONICAL_IRI:
        raise ValueError(f"{root_path} declares ontology IRI {root.info['iri']!r}, expected {CANONICAL_IRI!r}")

    loaded = {root.info["iri"]: root}
    pending = sorted(_first_party_imports(root))
    while pending:
        iri = pending.pop()
        if iri in loaded:
            continue
        name = iri[len(MODULE_IRI_PREFIX) :]
        if not name or "/" in name:
            raise ValueError(f"{src_dir}: imports {iri}; first-party imports must be unversioned module IRIs")
        path = src_dir / f"{name}.ttl"
        if not path.is_file():
            raise FileNotFoundError(f"{src_dir}: {iri} is imported but {path.name} does not exist")
        module = Module(path, *_extract_module_info(path))
        if module.info["iri"] != iri:
            raise ValueError(f"{path} declares ontology IRI {module.info['iri']!r}, expected {iri!r}")
        loaded[iri] = module
        pending.extend(sorted(_first_party_imports(module) - loaded.keys()))

    stray = sorted(p.name for p in src_dir.glob("*.ttl") if p.stem not in {m.name for m in loaded.values()})
    if stray:
        raise ValueError(f"{src_dir}: {stray} not imported by {ROOT_MODULE}.ttl")

    modules = sorted(loaded.values(), key=lambda m: _module_sort_key(m.name))
    versions = {m.info["version"] for m in modules}
    if len(versions) != 1:
        raise ValueError(f"{src_dir}: modules disagree on owl:versionInfo: {sorted(versions)}")
    return modules


def _merged_graph(modules: list[Module]) -> Graph:
    """The root ontology with its first-party import closure collapsed into one document.

    An RDF document holds a single OWL ontology, so only the root header is
    kept: module headers are dropped, imports of the merged modules are
    removed, and imports of external ontologies move to the root header.
    """
    merged = Graph()
    root_iri = URIRef(modules[0].info["iri"])
    merged_iris = {URIRef(m.info["iri"]) for m in modules}
    external_imports = set()
    for module in modules:
        header = URIRef(module.info["iri"])
        external_imports.update(set(module.graph.objects(header, OWL.imports)) - merged_iris)
        if header != root_iri and any(isinstance(o, BNode) for o in module.graph.objects(header, None)):
            # dropping the header would leave the blank node's triples behind
            raise ValueError(f"{module.path}: ontology header values must not be blank nodes")
        for triple in module.graph:
            if triple[0] == header and header != root_iri:
                continue
            merged.add(triple)
        for prefix, namespace in module.graph.namespaces():
            merged.bind(prefix, namespace, override=False)

    merged.remove((root_iri, OWL.imports, None))
    for iri in sorted(external_imports):
        merged.add((root_iri, OWL.imports, iri))
    if set(merged.subjects(RDF.type, OWL.Ontology)) != {root_iri}:
        raise ValueError("Merged root document must declare exactly one owl:Ontology")
    return merged


def _first_literal(graph: Graph, subject, predicates, lang: str) -> str:
    """First literal in lang across predicates, in priority order; untagged counts as English."""
    for predicate in predicates:
        values = _pick_lang_map(graph, subject, predicate)
        if lang in values:
            return values[lang]
        if lang == "en" and "" in values:
            return values[""]
    return ""


def _typed_terms(graph: Graph) -> set[URIRef]:
    """IRIs of the shared namespace that graph declares with rdf:type."""
    return {
        s
        for s in graph.subjects(RDF.type, None)
        if isinstance(s, URIRef) and str(s).startswith(TERM_NS) and len(str(s)) > len(TERM_NS)
    }


def _collect_terms(modules: list[Module], merged: Graph) -> list[tuple[Module, list[Term]]]:
    """Terms grouped under the first module (in display order) that types them.

    Types, labels and definitions come from the merged graph, so a term typed
    in several modules is listed once with everything said about it.
    """
    owner: dict[URIRef, Module] = {}
    for module in modules:
        for subject in _typed_terms(module.graph):
            owner.setdefault(subject, module)

    grouped: dict[str, list[Term]] = {m.name: [] for m in modules}
    for subject, module in owner.items():
        types = set(merged.objects(subject, RDF.type))
        kind = next((label for rdf_type, label in TERM_KINDS if rdf_type in types), INDIVIDUAL_KIND)
        domain_types = tuple(sorted(str(t)[len(TERM_NS) :] for t in types if str(t).startswith(TERM_NS)))
        grouped[module.name].append(
            Term(
                local=str(subject)[len(TERM_NS) :],
                kind=kind,
                types=domain_types if kind == INDIVIDUAL_KIND else (),
                label_en=_first_literal(merged, subject, (RDFS.label, SKOS.prefLabel), "en"),
                definition_en=_first_literal(merged, subject, (SKOS.definition, RDFS.comment), "en"),
                definition_es=_first_literal(merged, subject, (SKOS.definition, RDFS.comment), "es"),
            )
        )
    return [
        (m, sorted(grouped[m.name], key=lambda t: (KIND_RANK[t.kind], t.local.lower())))
        for m in modules
    ]


def _validate_anchors(terms_by_module: list[tuple[Module, list[Term]]]) -> None:
    """Each term's local name must be a valid HTML id that does not clash with the page's own ids."""
    page_ids = RESERVED_IDS | {f"module-{m.name}" for m, _ in terms_by_module}
    for module, terms in terms_by_module:
        for term in terms:
            if not ANCHOR_RE.match(term.local):
                raise ValueError(f"Term {term.local!r} in {module.name} is not a valid HTML id")
            if term.local in page_ids:
                raise ValueError(f"Term {term.local!r} in {module.name} clashes with a page id")


def _term_ref(local: str, prefix: str) -> str:
    """Prefixed name of a term as inline code."""
    return f"<code>{html.escape(prefix)}:{html.escape(local)}</code>"


def _render_term(term: Term, prefix: str, anchored: set[str]) -> str:
    """HTML block for one term, anchored by its local name."""
    anchor = html.escape(term.local)
    kind = html.escape(term.kind)
    if term.types:
        kind += " of " + ", ".join(
            f'<a href="#{html.escape(t)}">{_term_ref(t, prefix)}</a>' if t in anchored else _term_ref(t, prefix)
            for t in term.types
        )
    lines = [
        f'        <div class="term" id="{anchor}">',
        f'          <h4><a class="term-link" href="#{anchor}">{_term_ref(term.local, prefix)}</a>'
        f' <span class="term-kind">{kind}</span></h4>',
    ]
    if term.label_en:
        lines.append(f'          <p class="term-label">{html.escape(term.label_en)}</p>')
    if term.definition_en:
        lines.append(f"          <p>{html.escape(term.definition_en)}</p>")
    if term.definition_es:
        lines.append(f'          <p class="lang-es" lang="es">{html.escape(term.definition_es)}</p>')
    lines.append("        </div>")
    return "\n".join(lines)


def _render_terms_html(terms_by_module: list[tuple[Module, list[Term]]], prefix: str) -> str:
    """Body of the Terms section: one sub-section per module that declares terms."""
    anchored = {t.local for _, terms in terms_by_module for t in terms}
    blocks = []
    for module, terms in terms_by_module:
        if not terms:
            continue
        section_id = f"module-{html.escape(module.name)}"
        title = html.escape(_short_module_title(module.info["title_en"]))
        body = "\n".join(_render_term(t, prefix, anchored) for t in terms)
        blocks.append(
            f'      <details class="module-terms" aria-labelledby="{section_id}">\n'
            f'        <summary><h3 id="{section_id}">{title}</h3>'
            f'<span class="term-count">{len(terms)}</span></summary>\n'
            f"{body}\n"
            f"      </details>"
        )
    return "\n".join(blocks)


def _render_module_row(module: Module) -> str:
    """One row of the Modules table."""
    name = html.escape(module.name)
    note = '<br><span class="fmt-note">all modules merged</span>' if module.name == ROOT_MODULE else ""
    return (
        f"          <tr>\n"
        f'            <td class="col-module"><span class="mod-title">'
        f'{html.escape(_short_module_title(module.info["title_en"]))}</span>'
        f'<code class="mod-iri">{html.escape(module.info["iri"])}</code></td>\n'
        f'            <td class="col-desc">{html.escape(module.info["desc_en"])}</td>\n'
        f'            <td class="col-fmt"><a href="./{name}.ttl">Turtle</a> / '
        f'<a href="./{name}.rdf">RDF/XML</a> / '
        f'<a href="./{name}.jsonld">JSON-LD</a>{note}</td>\n'
        f"          </tr>"
    )


def _render_visualization_section(has_webvowl: bool, has_kg: bool) -> str:
    """Render the interactive WebVOWL + optional KG explorer tabs."""
    if not has_webvowl:
        return ""
    tabs = [
        '<button type="button" class="viz-tab active" role="tab" aria-selected="true" '
        'data-viz-target="tbox">T-Box final (WebVOWL)</button>'
    ]
    panels = [
        '      <div class="viz-panel" data-viz-panel="tbox">\n'
        '        <div class="viz-meta">\n'
        '          <p>Merged T-Box schema rendered with WebVOWL 1.1.7 (OWL2VOWL).</p>\n'
        '          <span class="viz-links"><a href="./webvowl/index.html">Fullscreen</a> / '
        '<a href="./webvowl/data/ontology.json">JSON</a></span>\n'
        '        </div>\n'
        '        <iframe class="viz-frame" title="WebVOWL T-Box" src="./webvowl/index.html" loading="lazy"></iframe>\n'
        '      </div>'
    ]
    if has_kg:
        tabs.append(
            '<button type="button" class="viz-tab" role="tab" aria-selected="false" '
            'data-viz-target="tbox-kg">T-Box + KG inferido (WebVOWL)</button>'
        )
        tabs.append(
            '<button type="button" class="viz-tab" role="tab" aria-selected="false" '
            'data-viz-target="abox">Grafo generado A-Box (D3)</button>'
        )
        panels.append(
            '      <div class="viz-panel" data-viz-panel="tbox-kg" hidden>\n'
            '        <div class="viz-meta">\n'
            '          <p>VOWL 2 displays A-Box individuals as class instance counts and sidebar lists.</p>\n'
            '          <span class="viz-links"><a href="./webvowl/kg.html">Fullscreen</a> / '
            '<a href="./webvowl/data/kg-populated.json">JSON</a></span>\n'
            '        </div>\n'
            '        <iframe class="viz-frame" title="WebVOWL T-Box + KG" data-src="./webvowl/kg.html"></iframe>\n'
            '      </div>'
        )
        panels.append(
            '      <div class="viz-panel" data-viz-panel="abox" hidden>\n'
            '        <div class="viz-meta">\n'
            '          <p>Relational A-Box view (contracts, GLEIF entities/groups, chokepoints) plus aggregated EIA-814 maritime flows.</p>\n'
            '          <span class="viz-links"><a href="./kg-explorer.html">Fullscreen</a> / '
            '<a href="./webvowl/data/kg-graph.json">JSON</a></span>\n'
            '        </div>\n'
            '        <iframe class="viz-frame" title="A-Box KG Explorer" data-src="./kg-explorer.html"></iframe>\n'
            '      </div>'
        )
    tabs_html = "\n        ".join(tabs)
    panels_html = "\n".join(panels)
    return (
        '\n    <section aria-labelledby="visualization">\n'
        '      <h2 id="visualization">Interactive Visualization</h2>\n'
        '      <div class="viz-tabs" role="tablist">\n'
        f"        {tabs_html}\n"
        "      </div>\n"
        f"{panels_html}\n"
        "    </section>\n"
    )


def _render_html(
    template: Template,
    modules: list[Module],
    merged: Graph,
    is_snapshot: bool,
    has_webvowl: bool = False,
    has_kg: bool = False,
) -> str:
    """Render the HTML specification template for a release or snapshot."""
    root = modules[0].info
    version = root["version"]
    kind = "Snapshot" if is_snapshot else "Version"
    version_iri_row = (
        f'      <div class="meta-row">\n'
        f"        <dt>Version IRI</dt>\n"
        f'        <dd><code>{html.escape(root["version_iri"])}</code></dd>\n'
        f"      </div>\n"
        if root["version_iri"]
        else ""
    )
    terms_by_module = _collect_terms(modules, merged)
    _validate_anchors(terms_by_module)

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
        visualization_section=_render_visualization_section(has_webvowl=has_webvowl, has_kg=has_kg),
        rows_html="\n".join(_render_module_row(m) for m in modules),
        terms_html=_render_terms_html(terms_by_module, root["prefix"]),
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


def _write_site(
    modules: list[Module],
    target_dir: Path,
    template: Template,
    is_snapshot: bool,
    widoco_jar: Path | None = None,
    kg_graph: Graph | None = None,
    copy_viz_from: Path | None = None,
) -> bool:
    """Write the page, stylesheet, serializations and optional WebVOWL/KG assets."""
    merged = _merged_graph(modules)
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATE_DIR / "style.css", target_dir / "style.css")

    has_webvowl = False
    has_kg = False
    if copy_viz_from is not None and (copy_viz_from / "webvowl").is_dir():
        shutil.copytree(copy_viz_from / "webvowl", target_dir / "webvowl")
        has_webvowl = True
        if (copy_viz_from / "kg-explorer.html").is_file():
            shutil.copy2(copy_viz_from / "kg-explorer.html", target_dir / "kg-explorer.html")
            has_kg = True

    for module in modules:
        stem = module.name
        if stem == ROOT_MODULE:
            graph = merged
            graph.serialize(destination=str(target_dir / f"{stem}.ttl"), format="turtle")
        else:
            graph = module.graph
            shutil.copy2(module.path, target_dir / f"{stem}.ttl")
        graph.serialize(destination=str(target_dir / f"{stem}.rdf"), format="xml")
        graph.serialize(destination=str(target_dir / f"{stem}.jsonld"), format="json-ld")

    if not has_webvowl and widoco_jar is not None and widoco_jar.is_file():
        webvowl_dir = target_dir / "webvowl"
        vowl.extract_webvowl_assets(widoco_jar, webvowl_dir)
        tbox_data = vowl.export_tbox_vowl(
            merged_ttl=target_dir / f"{ROOT_MODULE}.ttl",
            output_json=webvowl_dir / "data" / "ontology.json",
            jar_path=widoco_jar,
        )
        has_webvowl = True
        if kg_graph is not None:
            vowl.export_kg_populated_vowl(tbox_data, kg_graph, webvowl_dir / "data" / "kg-populated.json")
            vowl.export_kg_abox_graph(kg_graph, webvowl_dir / "data" / "kg-graph.json")
            shutil.copy2(TEMPLATE_DIR / "kg-explorer.html", target_dir / "kg-explorer.html")
            has_kg = True

    (target_dir / "index.html").write_text(
        _render_html(template, modules, merged, is_snapshot, has_webvowl=has_webvowl, has_kg=has_kg),
        encoding="utf-8",
    )
    return has_webvowl


def _archived_releases(current_version: str) -> list[tuple[str, list[Module]]]:
    """Load every releases/<version>/ snapshot, checking it declares the version it is filed under."""
    if not RELEASES_DIR.is_dir():
        return []
    releases = []
    for release_dir in sorted(p for p in RELEASES_DIR.iterdir() if p.is_dir()):
        version = release_dir.name
        if not VERSION_RE.match(version):
            raise ValueError(f"Release directory is not a semantic version: {release_dir}")
        if version == current_version:
            raise ValueError(f"releases/{version} duplicates the current version in ontology/")
        modules = _load_modules(release_dir)
        declared = modules[0].info["version"]
        if declared != version:
            raise ValueError(f"releases/{version} declares owl:versionInfo {declared!r}")
        releases.append((version, modules))
    return releases


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _prior_versions(modules: list[Module]) -> list[str]:
    """Versions named by the root's owl:priorVersion, which must be <BASE>/<x.y.z> IRIs."""
    root = modules[0]
    priors = []
    for prior in root.graph.objects(URIRef(root.info["iri"]), OWL.priorVersion):
        version = str(prior)[len(MODULE_IRI_PREFIX) :]
        if not str(prior).startswith(MODULE_IRI_PREFIX) or not VERSION_RE.match(version):
            raise ValueError(f"{root.path}: owl:priorVersion {prior} is not {MODULE_IRI_PREFIX}<x.y.z>")
        priors.append(version)
    return priors


def _check_prior_versions(
    current_version: str, current: list[Module], archived: list[tuple[str, list[Module]]]
) -> None:
    """Catch a version bump that did not archive the release it replaced.

    Every published version after FIRST_RELEASE must name its predecessor with
    owl:priorVersion, the current version's predecessor must be the newest
    archived release, and every predecessor named anywhere must be archived.
    """
    published = {v for v, _ in archived}
    for version, modules in [(current_version, current), *archived]:
        priors = _prior_versions(modules)
        if not priors and _version_key(version) > _version_key(FIRST_RELEASE):
            raise ValueError(
                f"{version} declares no owl:priorVersion; archive the previous release in releases/ "
                "and point owl:priorVersion at it"
            )
        for prior in priors:
            if prior not in published:
                raise ValueError(
                    f"{version}: owl:priorVersion {MODULE_IRI_PREFIX}{prior} has no releases/{prior}/; "
                    "archive the previous release before bumping the version"
                )
    if archived:
        newest = max((v for v, _ in archived), key=_version_key)
        if newest not in _prior_versions(current):
            raise ValueError(f"{current_version}: owl:priorVersion must name the newest archived release {newest}")


def _preflight(modules: list[Module]) -> None:
    """Run the merge, blank-node header and anchor validations that page rendering performs."""
    merged = _merged_graph(modules)
    _validate_anchors(_collect_terms(modules, merged))


def build_pages(
    out_dir: Path,
    widoco_jar: Path | None = None,
    kg_path: Path | None = None,
    enable_webvowl: bool = True,
) -> None:
    """Build serializations, landing pages, and optional WebVOWL/KG views into out_dir."""
    out_dir = _validate_out_dir(out_dir)
    template = Template((TEMPLATE_DIR / "index.html").read_text(encoding="utf-8"))
    current = _load_modules(ONTOLOGY_DIR)
    version = current[0].info["version"]
    if not VERSION_RE.match(version):
        raise ValueError(f"Current owl:versionInfo is not a semantic version: {version!r}")
    archived = _archived_releases(version)
    _check_prior_versions(version, current, archived)
    # validate everything before touching existing output
    for modules in (current, *(m for _, m in archived)):
        _preflight(modules)

    resolved_jar: Path | None = None
    if enable_webvowl:
        candidate = DEFAULT_WIDOCO_JAR if widoco_jar is None else widoco_jar
        if candidate.is_file():
            resolved_jar = candidate

    kg_graph: Graph | None = None
    if resolved_jar is not None:
        candidate_kg = DEFAULT_KG_PATH if kg_path is None else kg_path
        if candidate_kg is not None and candidate_kg.is_file():
            kg_graph = Graph().parse(candidate_kg, format="turtle")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    has_viz = _write_site(
        current,
        out_dir,
        template,
        is_snapshot=False,
        widoco_jar=resolved_jar,
        kg_graph=kg_graph,
    )
    _write_site(
        current,
        out_dir / version,
        template,
        is_snapshot=True,
        copy_viz_from=out_dir if has_viz else None,
    )
    for archived_version, modules in archived:
        _write_site(
            modules,
            out_dir / archived_version,
            template,
            is_snapshot=True,
            widoco_jar=resolved_jar,
        )

    snapshots = ", ".join([version, *(v for v, _ in archived)])
    extra = ""
    if has_viz:
        extra = " + WebVOWL/KG" if kg_graph is not None else " + WebVOWL"
    print(f"Built {len(current)} modules (latest {version}; snapshots {snapshots}){extra} -> {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages site for seaborne-crude-ontology.")
    parser.add_argument("--out", default="build/pages", help="Output directory (default: build/pages)")
    parser.add_argument("--widoco-jar", default=None, help="Path to widoco.jar for OWL2VOWL/WebVOWL assets")
    parser.add_argument("--kg", default=None, help="Path to inferred knowledge graph Turtle file")
    parser.add_argument("--no-webvowl", action="store_true", help="Disable WebVOWL/KG visualization generation")
    args = parser.parse_args()
    widoco_jar = Path(args.widoco_jar) if args.widoco_jar else None
    kg_path = Path(args.kg) if args.kg else None
    build_pages(
        REPO_ROOT / args.out,
        widoco_jar=widoco_jar,
        kg_path=kg_path,
        enable_webvowl=not args.no_webvowl,
    )


if __name__ == "__main__":
    main()
