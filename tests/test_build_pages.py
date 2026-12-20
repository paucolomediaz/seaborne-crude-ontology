# MIT License — Copyright (c) 2026 Pau Colomé
"""GitHub Pages build: term dereferencing, merged root documents and archived release snapshots."""

from html.parser import HTMLParser
from pathlib import Path
import re
import shutil

import pytest
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF

import build_pages
from scripts import constants as C

FORMATS = (("ttl", "turtle"), ("rdf", "xml"), ("jsonld", "json-ld"))
OWL_TIME = URIRef("http://www.w3.org/2006/time")
ARCHIVED = "0.0.1"


class _PageIndex(HTMLParser):
    """Collects element ids and relative links of an HTML page."""

    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.local_links: set[str] = set()

    def handle_starttag(self, tag, attrs) -> None:
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.append(attributes["id"])
        href = attributes.get("href") or ""
        if href.startswith("./"):
            self.local_links.add(href[2:])


def _page(path: Path) -> _PageIndex:
    index = _PageIndex()
    index.feed(path.read_text(encoding="utf-8"))
    return index


def _declared_terms(src_dir: Path) -> set[str]:
    """Local names of every namespace term any module in src_dir declares with rdf:type."""
    terms = set()
    for ttl in src_dir.glob("*.ttl"):
        terms |= {str(s)[len(build_pages.TERM_NS) :] for s in build_pages._typed_terms(Graph().parse(ttl))}
    return terms


@pytest.fixture(scope="module")
def current_version() -> str:
    return build_pages._load_modules(C.ONTOLOGY_DIR)[0].info["version"]


def _make_release(releases: Path, version: str, current_version: str) -> Path:
    """A copy of ontology/ relabelled as version, filed under releases/<version>/."""
    target = releases / version
    target.mkdir(parents=True)
    for ttl in C.ONTOLOGY_DIR.glob("*.ttl"):
        text = ttl.read_text(encoding="utf-8")
        text = text.replace(f'"{current_version}"', f'"{version}"').replace(f"/{current_version}>", f"/{version}>")
        (target / ttl.name).write_text(text, encoding="utf-8")
    return target


def _ontology_with_prior(tmp: Path, prior: str) -> Path:
    """A copy of ontology/ whose root declares owl:priorVersion <BASE/prior>."""
    target = tmp / "ontology"
    shutil.copytree(C.ONTOLOGY_DIR, target)
    root = target / f"{build_pages.ROOT_MODULE}.ttl"
    text = root.read_text(encoding="utf-8")
    assert "    owl:versionIRI" in text
    root.write_text(
        text.replace("    owl:versionIRI", f"    owl:priorVersion <{C.BASE_IRI}/{prior}> ;\n    owl:versionIRI", 1),
        encoding="utf-8",
    )
    return target


@pytest.fixture(scope="module")
def site(tmp_path_factory, current_version: str):
    """The site built from ontology/ plus one synthetic archived release it names as prior version."""
    tmp = tmp_path_factory.mktemp("pages")
    releases = tmp / "releases"
    _make_release(releases, ARCHIVED, current_version)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(build_pages, "ONTOLOGY_DIR", _ontology_with_prior(tmp, ARCHIVED))
        mp.setattr(build_pages, "RELEASES_DIR", releases)
        build_pages.build_pages(tmp / "site")
    return tmp / "site", releases


def _version_dirs(site, current_version: str) -> list[tuple[Path, str, Path]]:
    """(site dir, version, source dir) for the latest page, the current snapshot and the archived release."""
    out, releases = site
    return [
        (out, current_version, C.ONTOLOGY_DIR),
        (out / current_version, current_version, C.ONTOLOGY_DIR),
        (out / ARCHIVED, ARCHIVED, releases / ARCHIVED),
    ]


def test_repository_build_succeeds(tmp_path: Path) -> None:
    """The real build, with the repository's own releases/, as the Pages workflow runs it."""
    build_pages.build_pages(tmp_path / "site")
    assert (tmp_path / "site" / "index.html").is_file()


@pytest.mark.parametrize("ext,fmt", FORMATS)
def test_root_document_defines_every_term(site, current_version: str, ext: str, fmt: str) -> None:
    """Dereferencing any sc: term resolves to the root document, which must define it."""
    for target, _, src in _version_dirs(site, current_version):
        graph = Graph().parse(target / f"seaborne-crude.{ext}", format=fmt)
        missing = {t for t in _declared_terms(src) if (C.SC[t], RDF.type, None) not in graph}
        assert not missing, f"{target}/seaborne-crude.{ext} lacks definitions for {sorted(missing)[:10]}"


@pytest.mark.parametrize("ext,fmt", FORMATS)
def test_root_document_is_a_single_ontology(site, current_version: str, ext: str, fmt: str) -> None:
    """One owl:Ontology per document, with the first-party import closure collapsed."""
    root = URIRef(C.BASE_IRI)
    for target, version, _ in _version_dirs(site, current_version):
        graph = Graph().parse(target / f"seaborne-crude.{ext}", format=fmt)
        assert set(graph.subjects(RDF.type, OWL.Ontology)) == {root}
        imports = set(graph.objects(root, OWL.imports))
        assert OWL_TIME in imports
        assert not {i for i in imports if str(i).startswith(build_pages.MODULE_IRI_PREFIX)}
        assert (root, OWL.versionIRI, URIRef(f"{C.BASE_IRI}/{version}")) in graph
        assert (root, OWL.versionInfo, Literal(version)) in graph


def test_module_documents_keep_their_version(site, current_version: str) -> None:
    """Each module serialization carries the version IRI of the snapshot it is filed under."""
    for target, version, src in _version_dirs(site, current_version):
        for module in build_pages._load_modules(src)[1:]:
            iri = URIRef(module.info["iri"])
            for ext, fmt in FORMATS:
                graph = Graph().parse(target / f"{module.name}.{ext}", format=fmt)
                assert (iri, OWL.versionIRI, URIRef(f"{iri}/{version}")) in graph, f"{target}/{module.name}.{ext}"


def test_every_term_has_an_html_anchor(site, current_version: str) -> None:
    """A browser following a term IRI lands on that term's entry."""
    for target, _, src in _version_dirs(site, current_version):
        page = _page(target / "index.html")
        assert len(page.ids) == len(set(page.ids)), f"duplicate ids in {target}/index.html"
        missing = _declared_terms(src) - set(page.ids)
        assert not missing, f"{target}/index.html has no anchor for {sorted(missing)[:10]}"


def test_page_links_resolve(site, current_version: str) -> None:
    """Every relative link and in-page anchor on a page resolves."""
    for target, _, _ in _version_dirs(site, current_version):
        page = _page(target / "index.html")
        assert page.local_links
        broken = {link for link in page.local_links if not (target / link).is_file()}
        assert not broken, f"{target}/index.html links to missing files {sorted(broken)}"
        text = (target / "index.html").read_text(encoding="utf-8")
        fragments = {f for f in re.findall(r'href="#([^"]+)"', text)}
        assert not fragments - set(page.ids), f"{target}/index.html has dangling #links"


def test_release_must_declare_its_directory_version(tmp_path: Path, monkeypatch, current_version: str) -> None:
    target = _make_release(tmp_path, "9.9.9", current_version)
    target.rename(tmp_path / "9.9.8")
    monkeypatch.setattr(build_pages, "RELEASES_DIR", tmp_path)
    with pytest.raises(ValueError, match="declares owl:versionInfo"):
        build_pages._archived_releases(current_version)


def test_release_must_not_duplicate_current_version(tmp_path: Path, monkeypatch, current_version: str) -> None:
    shutil.copytree(C.ONTOLOGY_DIR, tmp_path / current_version, ignore=shutil.ignore_patterns("external", "*.xml"))
    monkeypatch.setattr(build_pages, "RELEASES_DIR", tmp_path)
    with pytest.raises(ValueError, match="duplicates the current version"):
        build_pages._archived_releases(current_version)


def test_release_directory_must_be_a_version(tmp_path: Path, monkeypatch, current_version: str) -> None:
    (tmp_path / "latest").mkdir()
    monkeypatch.setattr(build_pages, "RELEASES_DIR", tmp_path)
    with pytest.raises(ValueError, match="not a semantic version"):
        build_pages._archived_releases(current_version)


def test_imported_module_must_exist(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    (target / "quality.ttl").unlink()
    with pytest.raises(FileNotFoundError, match="quality is imported"):
        build_pages._load_modules(target)


def test_unimported_module_is_rejected(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    shutil.copy(target / "quality.ttl", target / "orphan.ttl")
    with pytest.raises(ValueError, match="not imported"):
        build_pages._load_modules(target)


def _with_prior(modules: list[build_pages.Module], prior: str) -> list[build_pages.Module]:
    modules[0].graph.add((URIRef(C.BASE_IRI), OWL.priorVersion, URIRef(f"{C.BASE_IRI}/{prior}")))
    return modules


def _fresh() -> list[build_pages.Module]:
    return build_pages._load_modules(C.ONTOLOGY_DIR)


def test_first_release_needs_no_prior_version() -> None:
    build_pages._check_prior_versions(build_pages.FIRST_RELEASE, _fresh(), [])


def test_current_version_is_not_a_published_predecessor() -> None:
    with pytest.raises(ValueError, match="archive the previous release"):
        build_pages._check_prior_versions("9.0.0", _with_prior(_fresh(), "9.0.0"), [])


def test_invalid_input_leaves_existing_output_unchanged(tmp_path: Path) -> None:
    out = tmp_path / "site"
    out.mkdir()
    (out / "keep.txt").write_text("x", encoding="utf-8")
    modules = _modules_with_term("terms")
    with pytest.raises(ValueError, match="clashes with a page id"):
        build_pages._preflight(modules)
    assert (out / "keep.txt").read_text(encoding="utf-8") == "x"


def test_later_version_must_declare_prior_version() -> None:
    with pytest.raises(ValueError, match="declares no owl:priorVersion"):
        build_pages._check_prior_versions("9.0.0", _fresh(), [])


def test_prior_version_must_be_archived() -> None:
    with pytest.raises(ValueError, match="archive the previous release"):
        build_pages._check_prior_versions("9.0.0", _with_prior(_fresh(), "8.0.0"), [])
    first = build_pages.FIRST_RELEASE
    archived = [(first, _fresh()), ("8.0.0", _with_prior(_fresh(), first))]
    build_pages._check_prior_versions("9.0.0", _with_prior(_fresh(), "8.0.0"), archived)


def test_prior_version_must_be_newest_archive() -> None:
    first = build_pages.FIRST_RELEASE
    archived = [(first, _fresh()), ("8.0.0", _with_prior(_fresh(), first))]
    with pytest.raises(ValueError, match="newest archived release 8.0.0"):
        build_pages._check_prior_versions("9.0.0", _with_prior(_fresh(), first), archived)


def test_prior_version_iri_must_be_a_version() -> None:
    with pytest.raises(ValueError, match="is not"):
        build_pages._check_prior_versions("9.0.0", _with_prior(_fresh(), "latest"), [])


def test_current_version_must_be_semantic(tmp_path: Path, monkeypatch, current_version: str) -> None:
    ontology = tmp_path / "ontology"
    shutil.copytree(C.ONTOLOGY_DIR, ontology)
    for ttl in ontology.glob("*.ttl"):
        ttl.write_text(ttl.read_text(encoding="utf-8").replace(f'"{current_version}"', '"dev"'), encoding="utf-8")
    monkeypatch.setattr(build_pages, "ONTOLOGY_DIR", ontology)
    with pytest.raises(ValueError, match="not a semantic version"):
        build_pages.build_pages(tmp_path / "site")


def test_modules_must_agree_on_version(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    quality = target / "quality.ttl"
    quality.write_text(quality.read_text(encoding="utf-8").replace(f'"{ARCHIVED}"', '"0.0.2"'), encoding="utf-8")
    with pytest.raises(ValueError, match="disagree on owl:versionInfo"):
        build_pages._load_modules(target)


def test_root_iri_must_be_canonical(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    root = target / f"{build_pages.ROOT_MODULE}.ttl"
    root.write_text(
        root.read_text(encoding="utf-8").replace(f"<{C.BASE_IRI}> a owl:Ontology", f"<{C.BASE_IRI}-x> a owl:Ontology"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="expected"):
        build_pages._load_modules(target)


def test_module_iri_must_match_file(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    shutil.copy(target / "incoterms.ttl", target / "quality.ttl")
    with pytest.raises(ValueError, match="declares ontology IRI"):
        build_pages._load_modules(target)


def test_versioned_first_party_import_is_rejected(tmp_path: Path, current_version: str) -> None:
    target = _make_release(tmp_path, ARCHIVED, current_version)
    root = target / f"{build_pages.ROOT_MODULE}.ttl"
    root.write_text(
        root.read_text(encoding="utf-8").replace(f"<{C.BASE_IRI}/quality>", f"<{C.BASE_IRI}/quality/{ARCHIVED}>"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unversioned module IRIs"):
        build_pages._load_modules(target)


def test_module_header_blank_node_is_rejected() -> None:
    modules = _fresh()
    modules[1].graph.add((URIRef(modules[1].info["iri"]), DCTERMS.creator, BNode()))
    with pytest.raises(ValueError, match="must not be blank nodes"):
        build_pages._merged_graph(modules)


def _modules_with_term(local: str, label: str = "x") -> list[build_pages.Module]:
    modules = build_pages._load_modules(C.ONTOLOGY_DIR)
    term = C.SC[local]
    modules[1].graph.add((term, RDF.type, OWL.Class))
    modules[1].graph.add((term, build_pages.RDFS.label, Literal(label, lang="en")))
    return modules


def test_term_typed_in_two_modules_is_listed_once() -> None:
    modules = _modules_with_term("SharedTerm")
    modules[2].graph.add((C.SC.SharedTerm, RDF.type, OWL.Class))
    terms = build_pages._collect_terms(modules, build_pages._merged_graph(modules))
    owners = [m.name for m, ts in terms for t in ts if t.local == "SharedTerm"]
    assert owners == [modules[1].name]


@pytest.mark.parametrize(
    "local,message",
    [("terms", "clashes with a page id"), ("module-quality", "clashes with a page id"), ("1st", "not a valid HTML id")],
)
def test_term_anchor_is_validated(local: str, message: str) -> None:
    modules = _modules_with_term(local)
    with pytest.raises(ValueError, match=message):
        build_pages._validate_anchors(build_pages._collect_terms(modules, build_pages._merged_graph(modules)))


def test_term_text_is_escaped() -> None:
    modules = _modules_with_term("Hostile", label='<script>alert("x")</script>')
    merged = build_pages._merged_graph(modules)
    page = build_pages._render_terms_html(build_pages._collect_terms(modules, merged), "sc")
    assert "<script>" not in page and "&lt;script&gt;" in page
