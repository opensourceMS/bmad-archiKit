#!/usr/bin/env python3
"""parser_xlsx.py — Parse a .xlsx file and extract structured data.

Called by the samourai-orchestrator during Phase 2.5 (ingestion):

    python3 parser_xlsx.py --input "<file>.xlsx" --output "<extracts_dir>/"

Produces a JSON file in the output directory containing sheet names,
headers, and data rows from the Excel workbook.

Dependencies (to be installed for full implementation):
    pip install openpyxl
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse a .xlsx file and extract structured data as JSON.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the .xlsx file to parse.",
    )
    parser.add_argument(
        "--output",
        default=".",
        help="Output directory for the extracted JSON (default: current dir).",
    )
    return parser.parse_args()


def build_stub_output(input_path: str) -> Dict[str, Any]:
    """Return a skeleton JSON structure for a .xlsx parse result."""
    return {
        "_stub": True,
        "_parser": "parser_xlsx",
        "_version": "0.1.0",
        "source_file": os.path.basename(input_path),
        "source_path": str(input_path),
        "format": "xlsx",
        "metadata": {
            "title": None,
            "author": None,
            "created": None,
            "modified": None,
            "sheet_count": 0,
        },
        "sheets": [],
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

    if input_path.suffix.lower() not in (".xlsx", ".xls"):
        print(
            json.dumps({"error": "Expected .xlsx file, got: {}".format(input_path.suffix)}),
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # TODO: Replace stub with actual openpyxl parsing:
    #   from openpyxl import load_workbook
    #   wb = load_workbook(str(input_path), data_only=True)
    #   For each sheet in wb.sheetnames:
    #     ws = wb[sheet]
    #     - Extract headers from first row
    #     - Extract data rows as list of dicts keyed by headers
    #     - Detect merged cells and named ranges
    #     - Handle date/number formatting

    result = build_stub_output(str(input_path))

    # Write JSON to output directory
    output_file = output_dir / "{}.json".format(input_path.stem)
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also print to stdout for pipeline consumption
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
