#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Export WebVOWL assets (T-Box) and relational A-Box JSON for the KG explorer.

Uses only OWL2VOWL and the static ``webvowl_1.1.7_patched/`` assets bundled
inside ``tools/widoco.jar``, keeping the HTML specification and w3id publishing
contract of ``scripts/build_pages.py`` intact.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import subprocess
import zipfile

from rdflib import Graph, Namespace, RDF, RDFS, URIRef

import constants as C

WEBVOWL_ZIP_PREFIX = "webvowl_1.1.7_patched/"
EXPORT_VOWL_JAVA = Path(__file__).resolve().parent / "ExportVowl.java"
SC = C.SC
SC_NS = str(SC)
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")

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

CATEGORY_RULES: tuple[tuple[URIRef, str], ...] = (
    (SC.PhysicalCrudeContract, "contract"),
    (SC.CorporateGroup, "group"),
    (SC.LegalEntity, "entity"),
    (SC.IncotermRule, "incoterm"),
    (SC.MaritimeChokepoint, "chokepoint"),
    (SC.OriginCountry, "country"),
)

# Classes typically inferred by HermiT (highlighted in the KG explorer UI).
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
    """Extract static WebVOWL 1.1.7 assets from widoco.jar into webvowl_dir."""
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


def _node_props(graph: Graph, subject: URIRef) -> dict[str, str]:
    props: dict[str, str] = {}
    for prop_name in NODE_PROPS:
        values = sorted({str(v) for v in graph.objects(subject, SC[prop_name])})
        if values:
            props[prop_name] = ", ".join(values)
    return props


def _sc_types(graph: Graph, subject: URIRef) -> list[str]:
    return sorted(
        str(t)[len(SC_NS) :]
        for t in graph.objects(subject, RDF.type)
        if isinstance(t, URIRef) and str(t).startswith(SC_NS)
    )


def export_kg_graph(kg_graph: Graph, output_json: Path) -> dict:
    """Export the core relational A-Box and aggregated EIA-814 flows as JSON."""
    node_categories: dict[URIRef, str] = {}
    for cls, cat in CATEGORY_RULES:
        for subj in kg_graph.subjects(RDF.type, cls):
            if isinstance(subj, URIRef) and subj not in node_categories:
                node_categories[subj] = cat

    for contract in kg_graph.subjects(RDF.type, SC.PhysicalCrudeContract):
        if not isinstance(contract, URIRef):
            continue
        for pred, obj in kg_graph.predicate_objects(contract):
            if not isinstance(obj, URIRef) or not str(pred).startswith(SC_NS) or obj in node_categories:
                continue
            obj_types = set(kg_graph.objects(obj, RDF.type))
            if SC.Port in obj_types:
                node_categories[obj] = "port"
            elif SC.Cargo in obj_types or SC.CargoQuantity in obj_types:
                node_categories[obj] = "cargo"

    ordered_nodes = sorted(node_categories, key=lambda u: (node_categories[u], str(u)))
    node_index = {uri: idx for idx, uri in enumerate(ordered_nodes)}

    nodes = []
    for uri in ordered_nodes:
        types = _sc_types(kg_graph, uri)
        label = _best_label(kg_graph, uri)
        if node_categories[uri] == "cargo":
            qty = next(kg_graph.objects(uri, SC.quantityValue), None)
            if qty is not None:
                label = f"{qty} bbl"
        nodes.append(
            {
                "iri": str(uri),
                "label": label,
                "category": node_categories[uri],
                "types": types,
                "inferredTypes": [t for t in types if t in INFERRED_CLASS_NAMES],
                "props": _node_props(kg_graph, uri),
            }
        )

    edges = []
    seen_edges: set[tuple[int, int, str]] = set()
    for src in ordered_nodes:
        s_idx = node_index[src]
        has_parent = bool(
            next(kg_graph.objects(src, SC.hasDirectParent), None)
            or next(kg_graph.objects(src, SC.hasUltimateParent), None)
        )
        for pred, obj in kg_graph.predicate_objects(src):
            pred_str = str(pred)
            if not isinstance(obj, URIRef) or obj not in node_index or not pred_str.startswith(SC_NS):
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

    # Aggregate EIA-814 monthly import records into (importer, origin) flows.
    eia_records = [s for s in kg_graph.subjects(RDF.type, SC.CrudeImportMonthlyRecord) if isinstance(s, URIRef)]
    flow_stats: dict[tuple[URIRef, URIRef], dict[str, float | int]] = defaultdict(
        lambda: {"shipments": 0, "totalBarrels": 0.0, "sour": 0, "sweet": 0}
    )
    for rec in eia_records:
        importer = next((o for o in kg_graph.objects(rec, SC.importedBy) if isinstance(o, URIRef)), None)
        origin = next((o for o in kg_graph.objects(rec, SC.hasOriginCountry) if isinstance(o, URIRef)), None)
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

    flow_edges = [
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
        for (imp, orig), info in sorted(flow_stats.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1])))
    ]

    typed_instances = {
        s
        for s, t in kg_graph.subject_objects(RDF.type)
        if isinstance(s, URIRef) and isinstance(t, URIRef) and str(t).startswith(SC_NS)
    }

    payload = {
        "stats": {
            "total_triples": len(kg_graph),
            "total_typed_instances": len(typed_instances),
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
