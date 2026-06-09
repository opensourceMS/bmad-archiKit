#!/usr/bin/env python3
"""FR-3: Parse .xlsx files into structured markdown."""

import sys
import os
from datetime import datetime, timezone
from pathlib import Path

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 parse_xlsx.py <input.xlsx> <output_dir>", file=sys.stderr)
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_file.exists():
        print(f"Error: file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    if input_file.suffix.lower() != ".xlsx":
        print(f"Error: expected .xlsx file, got {input_file.suffix}", file=sys.stderr)
        sys.exit(1)

    try:
        from openpyxl import load_workbook
    except ImportError:
        print("Error: openpyxl is not installed. Run: pip install openpyxl", file=sys.stderr)
        sys.exit(1)

    try:
        wb = load_workbook(str(input_file), read_only=True, data_only=True)
    except Exception as e:
        print(f"Error: cannot open workbook: {e}", file=sys.stderr)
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
    lines.append(f"- **Sheets:** {', '.join(wb.sheetnames)}")

    content_lines = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        content_lines.append(f"\n## Sheet: {sheet_name}\n")

        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            content_lines.append("*Empty sheet.*\n")
            continue

        # First row as headers
        headers = [str(c) if c is not None else "" for c in rows[0]]
        col_count = len(headers)
        if col_count == 0:
            content_lines.append("*Empty sheet.*\n")
            continue

        # Escape pipes
        headers = [h.replace("|", "\\|") for h in headers]
        content_lines.append("| " + " | ".join(headers) + " |")
        content_lines.append("| " + " | ".join(["---"] * col_count) + " |")

        for row in rows[1:]:
            cells = [str(c).replace("|", "\\|") if c is not None else "" for c in row]
            while len(cells) < col_count:
                cells.append("")
            content_lines.append("| " + " | ".join(cells[:col_count]) + " |")
            element_count += 1

        element_count += 1  # count the sheet itself

    wb.close()

    lines.append(f"- **Elements extracted:** {element_count}\n")
    lines.append("## Content")
    lines.extend(content_lines)

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
