#!/usr/bin/env python3
"""Format all Turtle (.ttl) files in ontology/, data/fixtures/, and shapes/ using rdflib."""

from pathlib import Path
from rdflib import Graph

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    for directory in ["ontology", "data/fixtures", "shapes"]:
        target_dir = WORKSPACE_ROOT / directory

        for path in sorted(target_dir.glob("*.ttl")):
            g = Graph().parse(path, format="turtle")
            g.serialize(destination=str(path), format="turtle")
            print(f"Formatted {path.relative_to(WORKSPACE_ROOT)}")


if __name__ == "__main__":
    main()
