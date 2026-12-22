#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Export WebVOWL (T-Box & KG-populated overlay) and A-Box graph JSON assets.

Uses ONLY the OWL2VOWL converter and static ``webvowl_1.1.7_patched/`` assets
bundled inside ``tools/widoco.jar``, keeping the ad-hoc HTML specification and
w3id publishing contract of ``scripts/build_pages.py`` intact.
"""

from __future__ import annotations

from collections import defaultdict
import copy
import json
from pathlib import Path
import subprocess
import zipfile

from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef

import constants as C

WEBVOWL_ZIP_PREFIX = "webvowl_1.1.7_patched/"
EXPORT_VOWL_JAVA = Path(__file__).resolve().parent / "ExportVowl.java"
SC = C.SC
SC_NS = str(SC)
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")

# T-Box rdf:type values that should never be treated as A-Box KG instances.
TBOX_META_TYPES = frozenset(
    {
        OWL.Ontology,
        OWL.Class,
        OWL.ObjectProperty,
        OWL.DatatypeProperty,
        OWL.AnnotationProperty,
        OWL.FunctionalProperty,
        OWL.InverseFunctionalProperty,
        OWL.TransitiveProperty,
        OWL.SymmetricProperty,
        OWL.AsymmetricProperty,
        OWL.ReflexiveProperty,
        OWL.IrreflexiveProperty,
        RDF.Property,
        RDFS.Class,
        RDFS.Datatype,
    }
)

# Priority order for picking a readable label for an individual.
LABEL_PREDICATES = (
    RDFS.label,
    SC.contractId,
    SC.legalName,
    SC.groupName,
    SC.portName,
    SC.countryName,
    SC.chokepointName,
    SKOS.prefLabel,
)

# Datatype properties surfaced in the A-Box explorer inspector.
NODE_PROPS = (
    "contractId",
    "contractDate",
    "leiCode",
    "legalName",
    "jurisdiction",
    "entityStatus",
    "groupName",
    "portName",
    "unlocode",
    "countryCode",
    "countryName",
    "chokepointName",
    "quantityValue",
    "measuredAPIGravity",
    "measuredSulfurContent",
    "knownAlias",
)

# Classes whose instances are drawn as nodes in the relational A-Box view.
CATEGORY_RULES: tuple[tuple[URIRef, str], ...] = (
    (SC.PhysicalCrudeContract, "contract"),
    (SC.CorporateGroup, "group"),
    (SC.LegalEntity, "entity"),
    (SC.IncotermRule, "incoterm"),
    (SC.MaritimeChokepoint, "chokepoint"),
    (SC.OriginCountry, "country"),
)

# Classes commonly inferred by HermiT (highlighted visually in the explorer).
INFERRED_CLASS_NAMES = frozenset(
    {
        "BuyerTransitRiskContract",
        "SellerTransitRiskContract",
        "BuyerFreightContract",
        "SellerFreightContract",
        "SellerMandatoryInsuranceContract",
        "BuyerVesselNominationContract",
        "SellerVesselNominationContract",
        "LightCrudeCargo",
        "IntermediateCrudeCargo",
        "HeavyCrudeCargo",
        "SweetCrudeCargo",
        "SourCrudeCargo",
        "ChokepointExposedOrigin",
        "ExclusiveChokepointOrigin",
        "PartialChokepointOrigin",
    }
)


def _local_name(iri: str) -> str:
    if "#" in iri:
        return iri.rsplit("#", 1)[1]
    return iri.rstrip("/").rsplit("/", 1)[-1]


def _base_iri(iri: str) -> str:
    if "#" in iri:
        return iri.rsplit("#", 1)[0]
    return iri.rstrip("/").rsplit("/", 1)[0]


def _best_label(graph: Graph, subject: URIRef) -> str:
    for pred in LABEL_PREDICATES:
        literals = list(graph.objects(subject, pred))
        if not literals:
            continue
        for lit in literals:
            if getattr(lit, "language", None) == "en":
                return str(lit)
        for lit in literals:
            if getattr(lit, "language", None) in (None, ""):
                return str(lit)
        return str(literals[0])
    return _local_name(str(subject))


def extract_webvowl_assets(jar_path: Path, webvowl_dir: Path) -> None:
    """Extract static WebVOWL 1.1.7 assets from widoco.jar and create kg.html."""
    if not jar_path.is_file():
        raise FileNotFoundError(
            f"WIDOCO JAR not found at {jar_path}; run bash scripts/install_webvowl.sh first"
        )
    webvowl_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(jar_path, "r") as zf:
        for member in zf.infolist():
            if not member.filename.startswith(WEBVOWL_ZIP_PREFIX):
                continue
            rel = member.filename[len(WEBVOWL_ZIP_PREFIX) :]
            if not rel:
                continue
            dest = webvowl_dir / rel
            if member.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(zf.read(member.filename))

    (webvowl_dir / "data").mkdir(parents=True, exist_ok=True)
    index_html = webvowl_dir / "index.html"
    if not index_html.is_file():
        raise FileNotFoundError(f"Expected {index_html} after extracting WebVOWL assets")

    html_text = index_html.read_text(encoding="utf-8")
    hook = '<script>if (!location.hash) { location.hash = "#kg-populated"; }</script>\n'
    marker = '<script src="js/webvowl.app.js"></script>'
    if marker in html_text:
        kg_html = html_text.replace(marker, hook + marker, 1)
    else:
        kg_html = html_text.replace("</head>", hook + "</head>", 1)
    kg_html = kg_html.replace("<title>WebVOWL</title>", "<title>WebVOWL — T-Box + KG</title>", 1)
    (webvowl_dir / "kg.html").write_text(kg_html, encoding="utf-8")


def export_tbox_vowl(merged_ttl: Path, output_json: Path, jar_path: Path) -> dict:
    """Convert a merged T-Box Turtle file to WebVOWL JSON using ExportVowl.java."""
    if not jar_path.is_file():
        raise FileNotFoundError(
            f"WIDOCO JAR not found at {jar_path}; run bash scripts/install_webvowl.sh first"
        )
    if not EXPORT_VOWL_JAVA.is_file():
        raise FileNotFoundError(f"Missing Java wrapper: {EXPORT_VOWL_JAVA}")

    output_json.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["java", "-cp", str(jar_path), str(EXPORT_VOWL_JAVA), str(merged_ttl), str(output_json)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"ExportVowl failed (exit {result.returncode}):\n"
            f"--- stdout ---\n{result.stdout[-1500:]}\n"
            f"--- stderr ---\n{result.stderr[-1500:]}"
        )
    data = json.loads(output_json.read_text(encoding="utf-8"))
    for key in ("class", "classAttribute", "property", "propertyAttribute"):
        if key not in data:
            raise ValueError(f"Invalid VOWL JSON generated in {output_json}: missing {key!r}")
    return data


def export_kg_populated_vowl(tbox_vowl: dict, kg_graph: Graph, output_json: Path) -> dict:
    """Overlay inferred KG individuals onto T-Box WebVOWL classAttribute entries.

    VOWL 2 visualizes T-Box schema elements and renders A-Box individuals as
    class instance counts and sidebar entries.
    """
    populated = copy.deepcopy(tbox_vowl)
    attrs_by_iri: dict[str, dict] = {}
    for attr in populated.get("classAttribute", []):
        iri = attr.get("iri")
        if iri:
            attrs_by_iri[iri] = attr

    label_cache: dict[URIRef, str] = {}

    def get_label(uri: URIRef) -> str:
        if uri not in label_cache:
            label_cache[uri] = _best_label(kg_graph, uri)
        return label_cache[uri]

    by_class: dict[str, dict[str, dict]] = defaultdict(dict)
    typed_instances: set[str] = set()

    for subj, cls in kg_graph.subject_objects(RDF.type):
        if not isinstance(subj, URIRef) or not isinstance(cls, URIRef):
            continue
        cls_iri = str(cls)
        if cls_iri not in attrs_by_iri:
            continue
        subj_types = set(kg_graph.objects(subj, RDF.type))
        if subj_types & TBOX_META_TYPES:
            continue
        subj_iri = str(subj)
        typed_instances.add(subj_iri)
        local = _local_name(subj_iri)
        by_class[cls_iri][subj_iri] = {
            "iri": subj_iri,
            "baseIri": _base_iri(subj_iri),
            "labels": {"IRI-based": local, "en": get_label(subj)},
        }

    populated_classes = 0
    for cls_iri, attr in attrs_by_iri.items():
        if cls_iri not in by_class:
            continue
        existing = {ind["iri"]: ind for ind in attr.get("individuals", []) if "iri" in ind}
        existing.update(by_class[cls_iri])
        merged = sorted(existing.values(), key=lambda x: x["labels"].get("en", x["iri"]).lower())
        attr["individuals"] = merged
        attr["instances"] = len(merged)
        populated_classes += 1

    header = populated.setdefault("header", {})
    title = header.setdefault("title", {})
    title["en"] = f"{title.get('en', 'Seaborne-Traded Crude Oil Ontology')} (T-Box + Inferred KG)"
    title["es"] = f"{title.get('es', 'Ontología de Crudo Marítimo')} (T-Box + KG inferido)"
    desc = header.setdefault("description", {})
    summary_en = (
        f"Overlay of the inferred Knowledge Graph ({len(kg_graph):,} triples, "
        f"{len(typed_instances):,} typed instances across {populated_classes} classes)."
    )
    summary_es = (
        f"Superposición del grafo de conocimiento inferido ({len(kg_graph):,} tripletas, "
        f"{len(typed_instances):,} instancias tipadas en {populated_classes} clases)."
    )
    desc["en"] = f"{desc.get('en', '')} {summary_en}".strip()
    desc["es"] = f"{desc.get('es', '')} {summary_es}".strip()

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(populated, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return populated


def _node_props(graph: Graph, subject: URIRef) -> dict[str, str]:
    props: dict[str, str] = {}
    for prop_name in NODE_PROPS:
        pred = SC[prop_name]
        values = sorted({str(v) for v in graph.objects(subject, pred)})
        if values:
            props[prop_name] = ", ".join(values)
    return props


def _sc_types(graph: Graph, subject: URIRef) -> list[str]:
    names = {
        str(t)[len(SC_NS) :]
        for t in graph.objects(subject, RDF.type)
        if isinstance(t, URIRef) and str(t).startswith(SC_NS)
    }
    return sorted(names)


def export_kg_abox_graph(kg_graph: Graph, output_json: Path) -> dict:
    """Export the core relational A-Box + aggregated EIA-814 flows for D3 exploration."""
    node_categories: dict[URIRef, str] = {}
    for cls, cat in CATEGORY_RULES:
        for subj in kg_graph.subjects(RDF.type, cls):
            if isinstance(subj, URIRef) and subj not in node_categories:
                node_categories[subj] = cat

    # Include ports, cargoes and quantities directly connected to contracts.
    contracts = [s for s in kg_graph.subjects(RDF.type, SC.PhysicalCrudeContract) if isinstance(s, URIRef)]
    for c in contracts:
        for pred, obj in kg_graph.predicate_objects(c):
            if not isinstance(obj, URIRef) or not str(pred).startswith(SC_NS):
                continue
            if obj in node_categories:
                continue
            obj_types = set(kg_graph.objects(obj, RDF.type))
            if SC.Port in obj_types:
                node_categories[obj] = "port"
            elif SC.Cargo in obj_types or SC.CargoQuantity in obj_types:
                node_categories[obj] = "cargo_contract"

    ordered_nodes = sorted(node_categories.keys(), key=lambda u: (node_categories[u], str(u)))
    node_index = {uri: idx for idx, uri in enumerate(ordered_nodes)}

    nodes = []
    for uri in ordered_nodes:
        types = _sc_types(kg_graph, uri)
        inferred_types = [t for t in types if t in INFERRED_CLASS_NAMES]
        label = _best_label(kg_graph, uri)
        if node_categories[uri] == "cargo_contract":
            qty = next(kg_graph.objects(uri, SC.quantityValue), None)
            if qty is not None:
                label = f"{qty} qty"
        nodes.append(
            {
                "id": str(uri),
                "iri": str(uri),
                "label": label,
                "category": node_categories[uri],
                "types": types,
                "inferredTypes": inferred_types,
                "props": _node_props(kg_graph, uri),
            }
        )

    # Direct sc: object property edges between included A-Box nodes.
    edges = []
    seen_edges: set[tuple[int, int, str]] = set()
    for src in ordered_nodes:
        s_idx = node_index[src]
        has_parent = bool(
            list(kg_graph.objects(src, SC.hasDirectParent))
            or list(kg_graph.objects(src, SC.hasUltimateParent))
        )
        for pred, obj in kg_graph.predicate_objects(src):
            if not isinstance(obj, URIRef) or obj not in node_index:
                continue
            pred_str = str(pred)
            if not pred_str.startswith(SC_NS) or pred == RDF.type:
                continue
            t_idx = node_index[obj]
            if s_idx == t_idx:
                continue
            pred_name = pred_str[len(SC_NS) :]
            key = (s_idx, t_idx, pred_name)
            if key in seen_edges:
                continue
            seen_edges.add(key)
            edges.append(
                {
                    "source": s_idx,
                    "target": t_idx,
                    "predicate": pred_name,
                    "inferred": pred_name == "belongsToCorporateGroup" and has_parent,
                    "aggregated": False,
                }
            )

    # Aggregate the 967 EIA-814 monthly import records into (importer, origin) flows.
    eia_records = [s for s in kg_graph.subjects(RDF.type, SC.CrudeImportMonthlyRecord) if isinstance(s, URIRef)]
    flow_stats: dict[tuple[URIRef, URIRef], dict[str, float | int]] = defaultdict(
        lambda: {"shipments": 0, "totalBarrels": 0.0, "sour": 0, "sweet": 0}
    )
    for rec in eia_records:
        importer = next(
            (o for o in kg_graph.objects(rec, SC.hasImporterEntity) if isinstance(o, URIRef)),
            None,
        )
        if importer is None:
            importer = next(
                (o for o in kg_graph.objects(rec, SC.importedBy) if isinstance(o, URIRef)),
                None,
            )
        origin = next(
            (o for o in kg_graph.objects(rec, SC.hasOriginCountry) if isinstance(o, URIRef)),
            None,
        )
        if origin is None:
            origin = next(
                (o for o in kg_graph.objects(rec, SC.originCountry) if isinstance(o, URIRef)),
                None,
            )
        if importer not in node_index or origin not in node_index:
            continue
        bucket = flow_stats[(importer, origin)]
        bucket["shipments"] += 1
        qty_node = next(kg_graph.objects(rec, SC.hasImportedQuantity), None)
        if qty_node is not None:
            val = next(kg_graph.objects(qty_node, SC.quantityValue), None)
            if val is not None:
                try:
                    bucket["totalBarrels"] += float(val)
                except ValueError:
                    pass
        cargo_node = next(kg_graph.objects(rec, SC.hasImportedCargo), None)
        if cargo_node is not None:
            c_types = set(kg_graph.objects(cargo_node, RDF.type))
            if SC.SourCrudeCargo in c_types:
                bucket["sour"] += 1
            elif SC.SweetCrudeCargo in c_types:
                bucket["sweet"] += 1

    flow_edges = []
    for (imp, orig), info in sorted(flow_stats.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        flow_edges.append(
            {
                "source": node_index[imp],
                "target": node_index[orig],
                "predicate": "eiaImportsFrom",
                "inferred": False,
                "aggregated": True,
                "shipments": int(info["shipments"]),
                "totalBarrels": round(float(info["totalBarrels"]), 2),
                "sour": int(info["sour"]),
                "sweet": int(info["sweet"]),
            }
        )

    all_typed = {
        s
        for s, t in kg_graph.subject_objects(RDF.type)
        if isinstance(s, URIRef)
        and isinstance(t, URIRef)
        and str(t).startswith(SC_NS)
        and not (set(kg_graph.objects(s, RDF.type)) & TBOX_META_TYPES)
    }

    payload = {
        "stats": {
            "total_triples": len(kg_graph),
            "total_typed_instances": len(all_typed),
            "eia_records": len(eia_records),
            "nodes_shown": len(nodes),
            "edges_shown": len(edges),
            "eia_flow_edges": len(flow_edges),
            "eia_shipments_aggregated": sum(e["shipments"] for e in flow_edges),
        },
        "nodes": nodes,
        "edges": edges + flow_edges,
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload
