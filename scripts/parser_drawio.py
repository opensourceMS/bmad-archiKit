#!/usr/bin/env python3
"""parser_drawio.py — Parse a .drawio XML file and extract diagram elements.

Called by the samourai-orchestrator during Phase 2.5 (ingestion):

    python3 parser_drawio.py --input "<file>.drawio" --output "<extracts_dir>/"

Produces a JSON file in the output directory containing nodes, edges,
labels, and page structure from the Draw.io diagram.

No external dependencies required (uses xml.etree from stdlib).
"""

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse a .drawio XML file and extract diagram elements as JSON.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the .drawio file to parse.",
    )
    parser.add_argument(
        "--output",
        default=".",
        help="Output directory for the extracted JSON (default: current dir).",
    )
    return parser.parse_args()


def build_stub_output(input_path: str) -> Dict[str, Any]:
    """Return a skeleton JSON structure for a .drawio parse result."""
    return {
        "_stub": True,
        "_parser": "parser_drawio",
        "_version": "0.1.0",
        "source_file": os.path.basename(input_path),
        "source_path": str(input_path),
        "format": "drawio",
        "pages": [],
        "nodes": [],
        "edges": [],
        "labels": [],
        "layers": [],
        "summary": "Stub output -- actual parsing not yet implemented.",
    }


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output)

    # Validate input file
    if not input_path.exists():
        print(
            json.dumps({"error": "Input file not found: {}".format(input_path)}),
            file=sys.stderr,
        )
        sys.exit(1)

    if input_path.suffix.lower() not in (".drawio", ".xml"):
        print(
            json.dumps({"error": "Expected .drawio or .xml file, got: {}".format(input_path.suffix)}),
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # TODO: Replace stub with actual mxGraph XML parsing:
    #   tree = ET.parse(str(input_path))
    #   root = tree.getroot()  # <mxfile>
    #   For each <diagram> (page):
    #     Decode the <mxGraphModel> content
    #     For each <mxCell>:
    #       - If vertex=1: extract as node (id, value/label, style, geometry)
    #       - If edge=1: extract as edge (id, source, target, value/label, style)
    #       - Extract layer info from parent relationships
    #     Build adjacency and containment structures

    result = build_stub_output(str(input_path))

    # Write JSON to output directory
    output_file = output_dir / "{}.json".format(input_path.stem)
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also print to stdout for pipeline consumption
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
