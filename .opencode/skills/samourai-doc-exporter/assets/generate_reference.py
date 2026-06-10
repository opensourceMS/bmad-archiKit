#!/usr/bin/env python3
"""
Génère un fichier reference.docx avec les styles custom Samourai ArchiKit.

Ce template est utilisé par export_docx.py pour appliquer des styles
professionnels cohérents aux documents exportés.

Usage:
    python generate_reference.py [--output reference.docx]
"""

import argparse
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


# Palette Samourai ArchiKit
COLORS = {
    "primary": RGBColor(0x1A, 0x3C, 0x5E),      # Bleu marine profond
    "secondary": RGBColor(0x2E, 0x86, 0xAB),     # Bleu teal
    "accent": RGBColor(0xE8, 0x4D, 0x0E),        # Orange vif
    "text": RGBColor(0x2C, 0x2C, 0x2C),          # Gris foncé
    "text_light": RGBColor(0x66, 0x66, 0x66),    # Gris moyen
    "bg_light": RGBColor(0xF5, 0xF5, 0xF5),      # Fond gris clair
}

FONT_BODY = "Calibri"
FONT_HEADING = "Calibri"
FONT_CODE = "Courier New"


def configure_styles(doc):
    """Configure all document styles."""

    # --- Normal ---
    style = doc.styles['Normal']
    style.font.name = FONT_BODY
    style.font.size = Pt(11)
    style.font.color.rgb = COLORS["text"]
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.line_spacing = 1.15

    # --- Heading styles ---
    heading_configs = [
        # (level, size, color, bold, space_before, space_after)
        (0, 28, COLORS["primary"], True, 0, 12),   # Title
        (1, 20, COLORS["primary"], True, 24, 8),    # H1
        (2, 16, COLORS["secondary"], True, 18, 6),  # H2
        (3, 13, COLORS["primary"], True, 12, 4),    # H3
        (4, 12, COLORS["text"], True, 10, 4),       # H4
    ]

    for level, size, color, bold, sp_before, sp_after in heading_configs:
        style_name = f'Heading {level}' if level > 0 else 'Title'
        try:
            style = doc.styles[style_name]
        except KeyError:
            continue
        style.font.name = FONT_HEADING
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.font.bold = bold
        style.paragraph_format.space_before = Pt(sp_before)
        style.paragraph_format.space_after = Pt(sp_after)
        style.paragraph_format.keep_with_next = True

    # --- List Bullet ---
    try:
        style = doc.styles['List Bullet']
        style.font.name = FONT_BODY
        style.font.size = Pt(11)
        style.font.color.rgb = COLORS["text"]
        style.paragraph_format.space_after = Pt(2)
    except KeyError:
        pass

    # --- List Number ---
    try:
        style = doc.styles['List Number']
        style.font.name = FONT_BODY
        style.font.size = Pt(11)
        style.font.color.rgb = COLORS["text"]
        style.paragraph_format.space_after = Pt(2)
    except KeyError:
        pass


def main():
    parser = argparse.ArgumentParser(description="Génère reference.docx avec styles Samourai")
    parser.add_argument("--output", default=None, help="Chemin de sortie")
    args = parser.parse_args()

    output = Path(args.output) if args.output else Path(__file__).parent / "reference.docx"

    doc = Document()
    configure_styles(doc)

    # Set page margins
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    # Add minimal placeholder content so Word recognizes the styles
    doc.add_heading("Style Reference", level=0)
    doc.add_heading("Heading 1 Sample", level=1)
    doc.add_heading("Heading 2 Sample", level=2)
    doc.add_heading("Heading 3 Sample", level=3)
    doc.add_heading("Heading 4 Sample", level=4)
    doc.add_paragraph("Normal paragraph sample text.")
    doc.add_paragraph("Bullet item sample", style='List Bullet')
    doc.add_paragraph("Numbered item sample", style='List Number')

    # Clear body content but preserve section properties (sectPr)
    from docx.oxml.ns import qn
    for element in list(doc.element.body):
        if element.tag != qn('w:sectPr'):
            doc.element.body.remove(element)

    doc.save(str(output))
    print(f"reference.docx généré : {output}")
    print(f"Taille : {output.stat().st_size / 1024:.0f} Ko")


if __name__ == "__main__":
    main()
