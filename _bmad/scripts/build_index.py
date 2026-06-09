#!/usr/bin/env python3
"""Scan extracted files in input/extracts/ and produce input/index.md."""

import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def slugify(text: str) -> str:
    """Convert heading text to markdown anchor slug."""
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s]+", "-", s)
    return s.strip("-")


def parse_extract(filepath: Path) -> dict:
    """Parse a source-*.md extract file and return structured info."""
    content = filepath.read_text(encoding="utf-8")
    lines = content.splitlines()

    # Extract name from '# Extraction: {name}' header
    name = filepath.stem  # fallback
    for line in lines:
        m = re.match(r"^#\s+Extraction\s*:\s*(.+)$", line)
        if m:
            name = m.group(1).strip()
            break

    # Collect level-2 headings
    sections = []
    for line in lines:
        m = re.match(r"^##\s+(.+)$", line)
        if m:
            sections.append(m.group(1).strip())

    # Try to extract metadata
    source_path = ""
    element_count = 0
    doc_type = ""

    # Guess type from original source extension mentioned in metadata or filename
    for line in lines:
        pm = re.match(r"^-\s*\*\*(?:Source|Fichier source)\s*(?::\s*\*\*|:\*\*)\s*(.+)$", line)
        if not pm:
            pm = re.match(r"^-\s*\*\*(?:Source|Fichier source)\*\*\s*:\s*(.+)$", line)
        if pm:
            source_path = pm.group(1).strip().strip("`")

        em = re.match(r"^-\s*\*\*(?:[EeÉé]l[ée]ments?|Elements?)\s*(?::\s*\*\*|:\*\*)\s*(\d+)", line)
        if not em:
            em = re.match(r"^-\s*\*\*(?:[EeÉé]l[ée]ments?|Elements?)\*\*\s*:\s*(\d+)", line)
        if em:
            element_count = int(em.group(1))

        tm = re.match(r"^-\s*\*\*Type\s*(?::\s*\*\*|:\*\*)\s*(.+)$", line)
        if not tm:
            tm = re.match(r"^-\s*\*\*Type\*\*\s*:\s*(.+)$", line)
        if tm:
            doc_type = tm.group(1).strip()

    # Infer type from source path if not explicitly stated
    if not doc_type and source_path:
        ext = Path(source_path).suffix.lstrip(".").lower()
        if ext:
            doc_type = ext
    if not doc_type:
        doc_type = "md"

    return {
        "name": name,
        "filename": filepath.name,
        "stem": filepath.stem,
        "source_path": source_path,
        "type": doc_type,
        "sections": sections,
        "element_count": element_count,
    }


def build_index(mission_input_dir: Path) -> None:
    extracts_dir = mission_input_dir / "extracts"
    index_path = mission_input_dir / "index.md"

    # Derive mission name from parent directory
    mission_name = mission_input_dir.parent.name if mission_input_dir.name == "input" else mission_input_dir.name

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Scan extracts
    docs = []
    if extracts_dir.is_dir():
        for f in sorted(extracts_dir.glob("source-*.md")):
            if f.is_file():
                docs.append(parse_extract(f))

    # Build output
    lines = [
        "---",
        'title: "Index des documents d\'entrée"',
        f'mission: "{mission_name}"',
        'agent: "build_index.py"',
        f"created: {now}",
        f"updated: {now}",
        "---",
        "",
        "# Index des documents d'entrée",
        "",
    ]

    if not docs:
        lines.append("Aucun document extrait.")
        lines.append("")
    else:
        # Summary table
        lines.append("## Résumé")
        lines.append("")
        lines.append("| Document | Type | Sections | Éléments |")
        lines.append("|----------|------|----------|----------|")
        for doc in docs:
            lines.append(
                f"| {doc['name']} | {doc['type']} | {len(doc['sections'])} | {doc['element_count']} |"
            )
        lines.append("")

        # Per-document detail
        lines.append("## Documents")
        lines.append("")
        for doc in docs:
            lines.append(f"### {doc['name']}")
            lines.append("")
            source_display = doc["source_path"] if doc["source_path"] else doc["filename"]
            lines.append(f"- **Source :** {source_display}")
            lines.append(f"- **Type :** {doc['type']}")
            lines.append("- **Sections :**")
            if doc["sections"]:
                for section in doc["sections"]:
                    slug = slugify(section)
                    lines.append(f"  - {section} → `extracts/{doc['stem']}.md#{slug}`")
            else:
                lines.append("  - *(aucune section)*")
            lines.append("")

    index_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Index written to {index_path}")


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <mission_input_dir>", file=sys.stderr)
        return 1

    mission_input_dir = Path(sys.argv[1]).resolve()
    if not mission_input_dir.is_dir():
        print(f"Error: directory not found: {mission_input_dir}", file=sys.stderr)
        return 1

    try:
        build_index(mission_input_dir)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
