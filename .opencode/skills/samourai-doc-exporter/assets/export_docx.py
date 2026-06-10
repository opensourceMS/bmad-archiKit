#!/usr/bin/env python3
"""
Samourai ArchiKit — Export DOCX consolidé.

Génère un document Word professionnel à partir de tous les livrables
Markdown d'une mission Samourai ArchiKit.

Usage:
    python export_docx.py --mission-dir /path/to/mission [--output out.docx] [--reference ref.docx]
"""

import argparse
import os
import re
import sys
try:
    import yaml
except ImportError:  # Le parsing minimal suffit pour les métadonnées d'export.
    yaml = None
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT


# ---------------------------------------------------------------------------
# Markdown Parsing Utilities
# ---------------------------------------------------------------------------

def strip_frontmatter(text):
    """Remove YAML frontmatter and return (frontmatter_dict, body)."""
    if text.startswith("---"):
        end = text.find("---", 3)
        if end != -1:
            fm_text = text[3:end].strip()
            body = text[end + 3:].strip()
            try:
                if yaml is not None:
                    fm = yaml.safe_load(fm_text) or {}
                else:
                    fm = {}
                    for line in fm_text.splitlines():
                        if ":" not in line or line.startswith((" ", "-")):
                            continue
                        key, value = line.split(":", 1)
                        value = value.strip().strip('"\'')
                        if value.isdigit():
                            value = int(value)
                        fm[key.strip()] = value
            except Exception:
                fm = {}
            return fm, body
    return {}, text


def parse_table(lines, start_idx):
    """Parse a markdown table. Returns (rows, end_idx)."""
    rows = []
    i = start_idx
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = [c.strip() for c in lines[i].strip().split("|")[1:-1]]
        if cells and all(re.match(r'^[-:]+$', c) for c in cells):
            i += 1
            continue
        rows.append(cells)
        i += 1
    return rows, i


def clean_inline_md(text):
    """Strip bold, italic, inline code markers."""
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'`(.*?)`', r'\1', text)
    return text


# ---------------------------------------------------------------------------
# Document Building
# ---------------------------------------------------------------------------

def add_table(doc, rows):
    """Add a formatted table to the document."""
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=0, cols=ncols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, row_data in enumerate(rows):
        row = table.add_row()
        for j, cell_text in enumerate(row_data):
            if j < ncols:
                cell = row.cells[j]
                cell.text = clean_inline_md(cell_text)
                for paragraph in cell.paragraphs:
                    paragraph.style = doc.styles['Normal']
                    for run in paragraph.runs:
                        run.font.size = Pt(9)
                        if i == 0:
                            run.bold = True
    doc.add_paragraph()


def add_markdown_content(doc, md_text):
    """Parse markdown and add formatted content to the document."""
    _, body = strip_frontmatter(md_text)
    lines = body.split("\n")
    i = 0
    in_code_block = False
    code_lines = []
    stats = {"tables": 0}

    while i < len(lines):
        line = lines[i]

        # Code blocks
        if line.strip().startswith("```"):
            if in_code_block:
                code_text = "\n".join(code_lines)
                p = doc.add_paragraph()
                run = p.add_run(code_text)
                run.font.name = 'Courier New'
                run.font.size = Pt(8)
                p.paragraph_format.left_indent = Inches(0.3)
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
                code_lines = []
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # Tables
        if line.strip().startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            rows, end_i = parse_table(lines, i)
            add_table(doc, rows)
            stats["tables"] += 1
            i = end_i
            continue

        # Headings
        heading_match = re.match(r'^(#{1,6})\s+(.*)', line)
        if heading_match:
            level = len(heading_match.group(1))
            text = clean_inline_md(heading_match.group(2).strip())
            heading_level = min(level, 4)
            doc.add_heading(text, level=heading_level)
            i += 1
            continue

        # Blockquotes
        if line.strip().startswith(">"):
            quote_text = line.strip().lstrip("> ").strip()
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith(">"):
                quote_text += " " + lines[j].strip().lstrip("> ").strip()
                j += 1
            p = doc.add_paragraph()
            run = p.add_run(clean_inline_md(quote_text))
            run.italic = True
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x8B, 0x00, 0x00)
            p.paragraph_format.left_indent = Inches(0.5)
            i = j
            continue

        # Bullet points
        bullet_match = re.match(r'^(\s*)[-*]\s+(.*)', line)
        if bullet_match:
            indent = len(bullet_match.group(1))
            text = clean_inline_md(bullet_match.group(2))
            level = min(indent // 2, 2)
            p = doc.add_paragraph(text, style='List Bullet')
            if level > 0:
                p.paragraph_format.left_indent = Inches(0.5 * level)
            i += 1
            continue

        # Numbered list
        num_match = re.match(r'^(\s*)\d+\.\s+(.*)', line)
        if num_match:
            text = clean_inline_md(num_match.group(2))
            doc.add_paragraph(text, style='List Number')
            i += 1
            continue

        # Regular paragraph
        text = line.strip()
        if text:
            doc.add_paragraph(clean_inline_md(text))
        i += 1

    return stats


def build_cover_page(
    doc,
    mission_meta,
    title_override=None,
    subtitle_override=None,
    validation_notice=None,
):
    """Generate a professional cover page."""
    title = title_override or mission_meta.get("title", "Dossier d'Architecture")
    mission_name = mission_meta.get("mission", "")
    date = mission_meta.get("created", "")
    status = mission_meta.get("status", "draft")

    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph()

    h = doc.add_heading(title, level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if subtitle_override:
        sub = doc.add_heading(subtitle_override, level=1)
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if validation_notice:
        warning = doc.add_paragraph()
        warning.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = warning.add_run(validation_notice)
        run.bold = True
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0xB0, 0x00, 0x20)

    doc.add_paragraph()
    doc.add_paragraph()

    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = info.add_run(f"Mission : {mission_name}\nDate : {date}\nStatut : {status}")
    run.font.size = Pt(12)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Generé par Samourai ArchiKit")
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.add_page_break()


def build_toc_placeholder(doc, section_titles):
    """Insert a TOC placeholder page."""
    doc.add_heading("Table des matieres", level=1)
    doc.add_paragraph(
        "[Table des matieres a generer dans Word : References > Table des matieres]"
    )
    doc.add_paragraph()
    for item in section_titles:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(2)
    doc.add_page_break()


# ---------------------------------------------------------------------------
# Mission Discovery
# ---------------------------------------------------------------------------

def discover_sections(mission_dir):
    """Discover all exportable sections in order. Returns [(title, filepath_or_None)]."""
    md = mission_dir
    sections = []

    # Note de cadrage
    for f in sorted((md / "note-cadrage").glob("*.md")) if (md / "note-cadrage").is_dir() else []:
        sections.append((f"Note de cadrage — {f.stem}", f))

    # Analyses
    analysis_order = [
        ("contexte-metier", "Contexte metier"),
        ("options-solution", "Options d'architecture solution"),
        ("options-securite", "Options de securite"),
        ("options-cloud-infra", "Options cloud et infrastructure"),
        ("options-donnees", "Options donnees"),
    ]
    analyses_dir = md / "analyses"
    if analyses_dir.is_dir():
        for stem, label in analysis_order:
            f = analyses_dir / f"{stem}.md"
            if f.exists():
                sections.append((label, f))
        # Any other analysis files not in the order list
        known = {s for s, _ in analysis_order}
        known.add("rapport-revue")  # handled separately
        for f in sorted(analyses_dir.glob("*.md")):
            if f.stem not in known:
                sections.append((f.stem.replace("-", " ").title(), f))

    # Risques
    if (md / "risques").is_dir():
        for f in sorted((md / "risques").glob("*.md")):
            sections.append((f"Analyse des risques — {f.stem}", f))

    # DAT
    if (md / "dat").is_dir():
        for f in sorted((md / "dat").glob("*.md")):
            sections.append(("Dossier d'Architecture Technique (DAT)", f))

    # HLD
    if (md / "hld").is_dir():
        for f in sorted((md / "hld").glob("*.md")):
            sections.append(("High Level Design (HLD)", f))

    # LLD
    if (md / "lld").is_dir():
        for f in sorted((md / "lld").glob("*.md")):
            sections.append(("Low Level Design (LLD)", f))

    # Matrices
    if (md / "matrices").is_dir():
        for f in sorted((md / "matrices").glob("*.md")):
            sections.append((f"Matrice — {f.stem.replace('-', ' ').title()}", f))

    # Backlog
    if (md / "backlog").is_dir():
        for f in sorted((md / "backlog").glob("*.md")):
            sections.append(("Backlog de transformation", f))

    # Plan transformation
    if (md / "plan-transformation").is_dir():
        for f in sorted((md / "plan-transformation").glob("*.md")):
            sections.append(("Plan de transformation", f))

    # Rapport de revue (last analysis)
    revue = md / "revue" / "rapport-revue.md"
    if revue.exists():
        sections.append(("Rapport de validation", revue))

    return sections


def load_review_gate(mission_dir):
    """Return the review gate metadata used to authorize a final export."""
    review_path = mission_dir / "revue" / "rapport-revue.md"
    if not review_path.is_file():
        return {
            "path": review_path,
            "verdict": "ABSENT",
            "blockers": None,
            "major_uncovered_risks": None,
            "final_allowed": False,
        }

    frontmatter, _ = strip_frontmatter(review_path.read_text(encoding="utf-8"))
    verdict = str(frontmatter.get("verdict", "ABSENT")).strip().upper()
    blockers = frontmatter.get("blockers")
    major_uncovered = frontmatter.get("major_uncovered_risks")
    final_allowed = (
        verdict in {"VALIDE", "VALIDE SOUS CONDITIONS"}
        and blockers == 0
        and major_uncovered == 0
    )
    return {
        "path": review_path,
        "verdict": verdict,
        "blockers": blockers,
        "major_uncovered_risks": major_uncovered,
        "final_allowed": final_allowed,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Samourai ArchiKit — Export DOCX consolidé")
    parser.add_argument("--mission-dir", required=True, help="Chemin du répertoire mission")
    parser.add_argument("--output", help="Chemin du fichier DOCX de sortie")
    parser.add_argument("--reference", help="Template DOCX pour les styles")
    parser.add_argument("--title", help="Titre de la page de garde")
    parser.add_argument("--subtitle", help="Sous-titre de la page de garde")
    parser.add_argument("--no-adr", action="store_true", help="Exclure les ADR")
    parser.add_argument("--no-diagrams", action="store_true", help="Exclure les diagrammes")
    parser.add_argument("--no-changelog", action="store_true", help="Exclure le changelog")
    parser.add_argument(
        "--draft",
        action="store_true",
        help="Autoriser un export de travail explicitement marqué non validé",
    )
    args = parser.parse_args()

    mission_dir = Path(args.mission_dir).resolve()
    if not mission_dir.is_dir():
        print(f"ERREUR: Répertoire mission introuvable : {mission_dir}", file=sys.stderr)
        sys.exit(1)

    # Load mission metadata
    mission_file = mission_dir / "mission.md"
    mission_meta = {}
    if mission_file.exists():
        fm, _ = strip_frontmatter(mission_file.read_text(encoding="utf-8"))
        mission_meta = fm

    mission_name = mission_meta.get("mission", mission_dir.name)
    review_gate = load_review_gate(mission_dir)
    if not review_gate["final_allowed"] and not args.draft:
        print(
            "ERREUR: export final refusé. "
            f"Verdict={review_gate['verdict']}, bloqueurs={review_gate['blockers']}, "
            f"risques_majeurs_non_couverts={review_gate['major_uncovered_risks']}. "
            "Utiliser --draft uniquement pour un document de travail non validé.",
            file=sys.stderr,
        )
        sys.exit(2)

    default_name = (
        f"{mission_name}-BROUILLON-NON-VALIDE.docx"
        if args.draft
        else f"{mission_name}-Complet.docx"
    )
    output_path = Path(args.output) if args.output else mission_dir / default_name
    if args.draft and "BROUILLON-NON-VALIDE" not in output_path.stem.upper():
        output_path = output_path.with_name(
            f"{output_path.stem}-BROUILLON-NON-VALIDE{output_path.suffix or '.docx'}"
        )

    # Create document (with reference template if provided)
    if args.reference and Path(args.reference).exists():
        doc = Document(args.reference)
        # Clear content but preserve section properties
        from docx.oxml.ns import qn
        for element in list(doc.element.body):
            if element.tag != qn('w:sectPr'):
                doc.element.body.remove(element)
    else:
        doc = Document()

    # Configure default style
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(4)

    # Discover sections
    sections = discover_sections(mission_dir)
    section_num = 0

    # Build section title list for TOC
    toc_titles = []
    for i, (title, _) in enumerate(sections, 1):
        toc_titles.append(f"{i}. {title}")

    adr_dir = mission_dir / "adr"
    adr_files = sorted(adr_dir.glob("[Aa][Dd][Rr]-*.md")) if adr_dir.is_dir() else []
    diag_dir = mission_dir / "diagrammes"
    mmd_files = sorted(diag_dir.glob("*.mmd")) if diag_dir.is_dir() else []
    drawio_files = sorted(diag_dir.glob("*.drawio")) if diag_dir.is_dir() else []

    next_num = len(sections) + 1
    if not args.no_adr and adr_files:
        toc_titles.append(f"{next_num}. Architecture Decision Records (ADR)")
        next_num += 1
    if not args.no_diagrams and mmd_files:
        toc_titles.append(f"{next_num}. Diagrammes d'architecture")
        next_num += 1
    if not args.no_diagrams and drawio_files:
        toc_titles.append(f"{next_num}. Diagrammes Draw.io")
        next_num += 1
    if not args.no_changelog and (mission_dir / "changelog.md").exists():
        toc_titles.append(f"{next_num}. Changelog")

    # --- Cover page ---
    validation_notice = None
    if args.draft:
        validation_notice = (
            "ARCHITECTURE NON VALIDÉE — DOCUMENT DE TRAVAIL\n"
            f"Verdict : {review_gate['verdict']}\n"
            f"Bloqueurs : {review_gate['blockers']} — "
            f"Risques majeurs non couverts : {review_gate['major_uncovered_risks']}"
        )
    build_cover_page(
        doc,
        mission_meta,
        args.title,
        args.subtitle,
        validation_notice=validation_notice,
    )

    # --- TOC ---
    build_toc_placeholder(doc, toc_titles)

    # --- Main sections ---
    total_tables = 0
    for i, (title, filepath) in enumerate(sections, 1):
        doc.add_heading(f"{i}. {title}", level=1)
        if filepath and filepath.exists():
            md_content = filepath.read_text(encoding="utf-8")
            stats = add_markdown_content(doc, md_content)
            total_tables += stats.get("tables", 0)
        else:
            doc.add_paragraph(f"[Fichier non trouvé : {filepath}]")
        doc.add_page_break()
        section_num += 1

    # --- ADR ---
    if not args.no_adr and adr_files:
        section_num += 1
        doc.add_heading(f"{section_num}. Architecture Decision Records (ADR)", level=1)
        for adr_file in adr_files:
            md_content = adr_file.read_text(encoding="utf-8")
            stats = add_markdown_content(doc, md_content)
            total_tables += stats.get("tables", 0)
            doc.add_paragraph()
            p = doc.add_paragraph("─" * 60)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if p.runs:
                p.runs[0].font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
            doc.add_paragraph()
        doc.add_page_break()

    # --- Diagrams (Mermaid) ---
    if not args.no_diagrams and mmd_files:
        section_num += 1
        doc.add_heading(f"{section_num}. Diagrammes d'architecture (Mermaid)", level=1)
        doc.add_paragraph(
            "Les diagrammes ci-dessous sont au format Mermaid. "
            "Pour les visualiser, utiliser un editeur Mermaid (mermaid.live) "
            "ou un plugin Word/browser compatible."
        )
        doc.add_paragraph()
        for mmd_file in mmd_files:
            name = mmd_file.stem.replace("-", " ").title()
            doc.add_heading(f"Diagramme : {name}", level=2)
            content = mmd_file.read_text(encoding="utf-8")
            p = doc.add_paragraph()
            run = p.add_run(content)
            run.font.name = 'Courier New'
            run.font.size = Pt(8)
            doc.add_paragraph()
        doc.add_page_break()

    # --- Diagrams (Draw.io) ---
    if not args.no_diagrams and drawio_files:
        section_num += 1
        doc.add_heading(f"{section_num}. Diagrammes Draw.io", level=1)
        doc.add_paragraph(
            "Les diagrammes ci-dessous sont issus des fichiers Draw.io (.drawio) "
            "de la mission et exportés en images."
        )
        doc.add_paragraph()
        drawio_images_found = 0
        for drawio_file in drawio_files:
            name = drawio_file.stem.replace("-", " ").title()
            doc.add_heading(f"Diagramme : {name}", level=2)

            # Look for exported image: same stem, .png or .svg in same directory
            img_path = drawio_file.with_suffix(".png")
            if not img_path.exists():
                img_path = drawio_file.with_suffix(".svg")

            if img_path.exists() and img_path.suffix == ".png":
                try:
                    doc.add_picture(str(img_path), width=Inches(6.0))
                    last_paragraph = doc.paragraphs[-1]
                    last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    drawio_images_found += 1
                except Exception as e:
                    doc.add_paragraph(
                        f"[Erreur lors de l'insertion de l'image : {e}]"
                    )
            else:
                doc.add_paragraph(f"Fichier : {drawio_file.name}")
                doc.add_paragraph(
                    "Image non disponible. Pour générer l'image, exporter le "
                    f"fichier '{drawio_file.name}' en PNG depuis draw.io."
                )

            # Caption
            caption = doc.add_paragraph(f"Figure : {name}")
            caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
            caption.style = doc.styles['Normal']
            for run in caption.runs:
                run.italic = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            doc.add_paragraph()
        doc.add_page_break()

    # --- Changelog ---
    if not args.no_changelog:
        changelog_path = mission_dir / "changelog.md"
        if changelog_path.exists():
            section_num += 1
            doc.add_heading(f"{section_num}. Changelog", level=1)
            md_content = changelog_path.read_text(encoding="utf-8")
            stats = add_markdown_content(doc, md_content)
            total_tables += stats.get("tables", 0)

    # --- Save ---
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    size_kb = output_path.stat().st_size / 1024

    # --- Report ---
    print(f"Export terminé")
    print(f"")
    print(f"| Métrique     | Valeur |")
    print(f"|--------------|--------|")
    print(f"| Fichier      | {output_path} |")
    print(f"| Taille       | {size_kb:.0f} Ko |")
    print(f"| Sections     | {section_num} |")
    print(f"| ADR          | {len(adr_files)} |")
    print(f"| Diagrammes Mermaid | {len(mmd_files)} |")
    print(f"| Diagrammes Draw.io | {len(drawio_files)} ({drawio_images_found if 'drawio_images_found' in dir() else 0} en image) |")
    print(f"| Tableaux     | {total_tables} |")


if __name__ == "__main__":
    main()
