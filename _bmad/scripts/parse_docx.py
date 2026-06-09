#!/usr/bin/env python3
"""FR-2: Parse .docx files into structured markdown."""

import sys
import os
from datetime import datetime, timezone
from pathlib import Path

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 parse_docx.py <input.docx> <output_dir>", file=sys.stderr)
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_file.exists():
        print(f"Error: file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    if input_file.suffix.lower() != ".docx":
        print(f"Error: expected .docx file, got {input_file.suffix}", file=sys.stderr)
        sys.exit(1)

    try:
        from docx import Document
    except ImportError:
        print("Error: python-docx is not installed. Run: pip install python-docx", file=sys.stderr)
        sys.exit(1)

    try:
        doc = Document(str(input_file))
    except Exception as e:
        print(f"Error: cannot open document: {e}", file=sys.stderr)
        sys.exit(1)

    extracts_dir = output_dir / "extracts"
    extracts_dir.mkdir(parents=True, exist_ok=True)

    out_path = extracts_dir / f"source-{input_file.stem}.md"
    lines = []
    element_count = 0

    lines.append(f"# Extraction: {input_file.name}\n")
    lines.append("## Metadata\n")
    lines.append(f"- **Source file:** `{input_file.name}`")
    lines.append(f"- **Extraction date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # Process body elements in document order
    content_lines = []
    for element in doc.element.body:
        tag = element.tag.split("}")[-1] if "}" in element.tag else element.tag

        if tag == "p":
            # Find matching paragraph object
            for para in doc.paragraphs:
                if para._element is element:
                    text = para.text.strip()
                    if not text:
                        break
                    style = para.style.name if para.style else ""
                    if "Heading 1" in style or "Title" in style:
                        content_lines.append(f"\n## {text}\n")
                    elif "Heading 2" in style:
                        content_lines.append(f"\n### {text}\n")
                    elif "Heading 3" in style:
                        content_lines.append(f"\n#### {text}\n")
                    elif "Heading" in style:
                        content_lines.append(f"\n##### {text}\n")
                    else:
                        content_lines.append(f"{text}\n")
                    element_count += 1
                    break

        elif tag == "tbl":
            for table in doc.tables:
                if table._element is element:
                    rows = table.rows
                    if not rows:
                        break
                    content_lines.append("")
                    # Header row
                    header_cells = [cell.text.strip().replace("|", "\\|") for cell in rows[0].cells]
                    content_lines.append("| " + " | ".join(header_cells) + " |")
                    content_lines.append("| " + " | ".join(["---"] * len(header_cells)) + " |")
                    # Data rows
                    for row in rows[1:]:
                        cells = [cell.text.strip().replace("|", "\\|") for cell in row.cells]
                        # Pad/trim to match header length
                        while len(cells) < len(header_cells):
                            cells.append("")
                        content_lines.append("| " + " | ".join(cells[:len(header_cells)]) + " |")
                    content_lines.append("")
                    element_count += 1
                    break

    if element_count == 0:
        content_lines.append("\n*Document is empty or contains no extractable content.*\n")

    lines.append(f"- **Elements extracted:** {element_count}\n")
    lines.append("## Content\n")
    lines.extend(content_lines)

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
