#!/usr/bin/env python3
"""build_index.py — Build an index of all parsed input documents for a mission.

Called by the samourai-orchestrator during Phase 2.5 (ingestion):

    python3 build_index.py --extracts "<mission_dir>/input/extracts/" \
                           --output "<mission_dir>/input/index.md"

Scans the extracts directory for parsed JSON files and generates a Markdown
index listing all input documents with summaries and metadata.

No external dependencies required (stdlib only).
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a Markdown index of all parsed input documents.",
    )
    parser.add_argument(
        "--extracts",
        required=True,
        help="Directory containing parsed JSON extract files.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output path for the generated index.md file.",
    )
    return parser.parse_args()


def load_extract(path: Path) -> Optional[Dict[str, Any]]:
    """Load and return a parsed extract JSON, or None on error."""
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text)
    except (json.JSONDecodeError, OSError) as exc:
        print(
            "Warning: could not load {}: {}".format(path, exc),
            file=sys.stderr,
        )
        return None


def format_entry(data: Dict[str, Any]) -> str:
    """Format a single extract entry as a Markdown list item."""
    source = data.get("source_file", "unknown")
    fmt = data.get("format", "unknown")
    parser_name = data.get("_parser", "unknown")
    is_stub = data.get("_stub", False)
    summary = data.get("summary", "No summary available.")

    status = "(stub)" if is_stub else "(parsed)"

    lines = [
        "### {}".format(source),
        "",
        "- **Format**: {}".format(fmt),
        "- **Parser**: {}".format(parser_name),
        "- **Status**: {}".format(status),
        "- **Summary**: {}".format(summary),
    ]

    # Add format-specific details
    if fmt == "docx":
        sections = data.get("sections", [])
        tables = data.get("tables", [])
        lines.append("- **Sections**: {}".format(len(sections)))
        lines.append("- **Tables**: {}".format(len(tables)))
    elif fmt == "xlsx":
        sheets = data.get("sheets", [])
        lines.append("- **Sheets**: {}".format(len(sheets)))
    elif fmt == "drawio":
        nodes = data.get("nodes", [])
        edges = data.get("edges", [])
        pages = data.get("pages", [])
        lines.append("- **Pages**: {}".format(len(pages)))
        lines.append("- **Nodes**: {}".format(len(nodes)))
        lines.append("- **Edges**: {}".format(len(edges)))
    elif fmt == "archimate":
        elements = data.get("elements", [])
        relationships = data.get("relationships", [])
        views = data.get("views", [])
        lines.append("- **Elements**: {}".format(len(elements)))
        lines.append("- **Relationships**: {}".format(len(relationships)))
        lines.append("- **Views**: {}".format(len(views)))

    return "\n".join(lines)


def main() -> None:
    args = parse_args()
    extracts_dir = Path(args.extracts)
    output_path = Path(args.output)

    # Validate extracts directory
    if not extracts_dir.exists():
        print(
            json.dumps({"error": "Extracts directory not found: {}".format(extracts_dir)}),
            file=sys.stderr,
        )
        sys.exit(1)

    if not extracts_dir.is_dir():
        print(
            json.dumps({"error": "Not a directory: {}".format(extracts_dir)}),
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure output parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Scan for JSON extract files
    json_files = sorted(extracts_dir.glob("*.json"))

    entries = []  # type: List[str]
    loaded_count = 0
    stub_count = 0
    error_count = 0

    for jf in json_files:
        data = load_extract(jf)
        if data is None:
            error_count += 1
            continue
        loaded_count += 1
        if data.get("_stub", False):
            stub_count += 1
        entries.append(format_entry(data))

    # Build the index markdown
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    header = [
        "# Index des documents ingeres",
        "",
        "> Genere automatiquement par `build_index.py` le {}".format(now),
        "",
        "## Resume",
        "",
        "| Metrique | Valeur |",
        "|----------|--------|",
        "| Documents parses | {} |".format(loaded_count),
        "| Stubs (non implementes) | {} |".format(stub_count),
        "| Erreurs de chargement | {} |".format(error_count),
        "",
        "---",
        "",
        "## Documents",
        "",
    ]

    if entries:
        body = "\n\n".join(entries)
    else:
        body = "_Aucun document parse trouve dans le repertoire d'extraits._"

    index_content = "\n".join(header) + body + "\n"

    # Write index file
    output_path.write_text(index_content, encoding="utf-8")

    # Print summary to stdout as JSON for pipeline consumption
    summary = {
        "status": "success",
        "index_path": str(output_path),
        "documents_indexed": loaded_count,
        "stubs": stub_count,
        "errors": error_count,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
