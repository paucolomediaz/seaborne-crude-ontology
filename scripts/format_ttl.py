#!/usr/bin/env python3
"""Format all Turtle (.ttl) files in ontology/, data/fixtures/, and shapes/ using rdflib."""

import constants as C
from rdflib import Graph


def main() -> None:
    for target_dir in (C.ONTOLOGY_DIR, C.FIXTURES_DIR, C.SHAPES_DIR):
        for path in sorted(target_dir.glob("*.ttl")):
            g = Graph().parse(path, format="turtle")
            g.serialize(destination=str(path), format="turtle")
            print(f"Formatted {path.relative_to(C.REPO_ROOT)}")


if __name__ == "__main__":
    main()
