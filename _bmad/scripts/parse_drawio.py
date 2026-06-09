#!/usr/bin/env python3
"""FR-4: Parse .drawio files into structured markdown."""

import sys
from datetime import datetime, timezone
from pathlib import Path

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 parse_drawio.py <input.drawio> <output_dir>", file=sys.stderr)
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_file.exists():
        print(f"Error: file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    try:
        from lxml import etree
    except ImportError:
        print("Error: lxml is not installed. Run: pip install lxml", file=sys.stderr)
        sys.exit(1)

    try:
        tree = etree.parse(str(input_file))
    except Exception as e:
        print(f"Error: cannot parse file: {e}", file=sys.stderr)
        sys.exit(1)

    extracts_dir = output_dir / "extracts"
    extracts_dir.mkdir(parents=True, exist_ok=True)

    out_path = extracts_dir / f"source-{input_file.stem}.md"
    root = tree.getroot()

    # Collect components (vertices with a value/label) and edges
    components = {}  # id -> label
    edges = []  # (source_label, target_label, label)

    for cell in root.iter("mxCell"):
        cell_id = cell.get("id", "")
        value = cell.get("value", "").strip()
        source = cell.get("source")
        target = cell.get("target")
        edge = cell.get("edge")

        if edge == "1" or (source and target):
            edges.append((source, target, value))
        elif value:
            components[cell_id] = value

    # Also check object elements (drawio sometimes wraps cells in <object>)
    for obj in root.iter("object"):
        obj_id = obj.get("id", "")
        label = obj.get("label", "").strip()
        if label:
            components[obj_id] = label

    element_count = len(components) + len(edges)

    lines = []
    lines.append(f"# Extraction: {input_file.name}\n")
    lines.append("## Metadata\n")
    lines.append(f"- **Source file:** `{input_file.name}`")
    lines.append(f"- **Extraction date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append(f"- **Elements extracted:** {element_count}")
    lines.append(f"- **Components:** {len(components)}")
    lines.append(f"- **Connections:** {len(edges)}\n")

    lines.append("## Components\n")
    if components:
        for cid, label in components.items():
            lines.append(f"- **{label}** (id: `{cid}`)")
    else:
        lines.append("*No components found.*")

    lines.append("\n## Connections\n")
    if edges:
        for source_id, target_id, label in edges:
            src = components.get(source_id, source_id or "?")
            tgt = components.get(target_id, target_id or "?")
            arrow = f" — *{label}*" if label else ""
            lines.append(f"- {src} → {tgt}{arrow}")
    else:
        lines.append("*No connections found.*")

    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
