#!/usr/bin/env python3
# MIT License — Copyright (c) 2026 Pau Colomé
"""Materialize RDF knowledge graphs from YARRRML/RML mappings using Morph-KGC.

Usage: uv run python scripts/materialize_kg.py
"""

import argparse
from configparser import ConfigParser, ExtendedInterpolation
import os
from pathlib import Path

import morph_kgc
from rdflib import Dataset

import constants as C

DEFAULT_CONFIG = C.REPO_ROOT / "mappings" / "config.ini"
DEFAULT_OUTPUT = C.REPO_ROOT / "build" / "kg" / "knowledge-graph.nq"


def _resolve_output_path(config_path: Path) -> Path:
    parser = ConfigParser(interpolation=ExtendedInterpolation())
    parser.read(config_path, encoding="utf-8")
    if parser.has_option("CONFIGURATION", "output_file"):
        raw = Path(parser.get("CONFIGURATION", "output_file"))
        out = raw if raw.is_absolute() else C.REPO_ROOT / raw
        return out.with_suffix(".nq")
    return DEFAULT_OUTPUT


def materialize_kg(config_path: Path = DEFAULT_CONFIG) -> tuple[Dataset, Path]:
    """Run Morph-KGC against ``config_path`` from the repository root and write N-Quads."""
    resolved_config = config_path.resolve()
    output_path = _resolve_output_path(resolved_config)

    previous_cwd = Path.cwd()
    os.chdir(C.REPO_ROOT)
    try:
        quads = morph_kgc.materialize_set(str(resolved_config))
    finally:
        os.chdir(previous_cwd)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    nquads_text = ".\n".join(sorted(quads)) + ".\n" if quads else ""
    output_path.write_text(nquads_text, encoding="utf-8")

    dataset = Dataset()
    if nquads_text:
        dataset.parse(data=nquads_text, format="nquads")
    return dataset, output_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Path to Morph-KGC INI config (default: mappings/config.ini)",
    )
    args = parser.parse_args(argv)

    dataset, output_path = materialize_kg(args.config)
    named_graphs = [g.identifier for g in dataset.graphs() if len(g) > 0]
    try:
        shown = output_path.relative_to(C.REPO_ROOT)
    except ValueError:
        shown = output_path.resolve()
    print(
        f"Wrote {shown}: "
        f"{len(dataset)} quads across {len(named_graphs)} graph(s)."
    )


if __name__ == "__main__":
    main()
