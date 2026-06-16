#!/usr/bin/env python3
"""parser_docx.py — Parse a .docx file and extract structured content.

Called by the samourai-orchestrator during Phase 2.5 (ingestion):

    python3 parser_docx.py --input "<file>.docx" --output "<extracts_dir>/"

Produces a JSON file in the output directory containing extracted sections,
tables, and text blocks from the Word document.

Dependencies (to be installed for full implementation):
    pip install python-docx
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse a .docx file and extract structured content as JSON.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the .docx file to parse.",
    )
    parser.add_argument(
        "--output",
        default=".",
        help="Output directory for the extracted JSON (default: current dir).",
    )
    return parser.parse_args()


def build_stub_output(input_path: str) -> Dict[str, Any]:
    """Return a skeleton JSON structure for a .docx parse result."""
    return {
        "_stub": True,
        "_parser": "parser_docx",
        "_version": "0.1.0",
        "source_file": os.path.basename(input_path),
        "source_path": str(input_path),
        "format": "docx",
        "metadata": {
            "title": None,
            "author": None,
            "created": None,
            "modified": None,
        },
        "sections": [],
        "tables": [],
        "text_blocks": [],
        "images": [],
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

    if not input_path.suffix.lower() == ".docx":
        print(
            json.dumps({"error": "Expected .docx file, got: {}".format(input_path.suffix)}),
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # TODO: Replace stub with actual python-docx parsing:
    #   from docx import Document
    #   doc = Document(str(input_path))
    #   - Iterate doc.paragraphs for text blocks and headings (build sections)
    #   - Iterate doc.tables for table extraction
    #   - Extract doc.core_properties for metadata
    #   - Extract images from doc.inline_shapes / doc.part.rels

    result = build_stub_output(str(input_path))

    # Write JSON to output directory
    output_file = output_dir / "{}.json".format(input_path.stem)
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also print to stdout for pipeline consumption
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
