#!/usr/bin/env python3
"""
Samourai ArchiKit — Convertisseur Draw.io → PNG

Convertit les fichiers .drawio (XML mxGraph) en images PNG via un rendu
SVG intermédiaire. Supporte les shapes de base, edges, groupes, labels HTML.

Usage:
    python drawio_to_png.py --input diagrammes/ --output diagrammes/
    python drawio_to_png.py --input file.drawio --output file.png
    python drawio_to_png.py --mission-dir /path/to/mission
"""

import argparse
import html
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import cairosvg
except ImportError:
    print("ERREUR: cairosvg requis. pip install cairosvg Pillow", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# Style Parsing
# ---------------------------------------------------------------------------

def parse_style(style_str):
    """Parse a semicolon-separated Draw.io style string into a dict."""
    if not style_str:
        return {}
    props = {}
    for part in style_str.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            props[k.strip()] = v.strip()
        elif part:
            props[part] = True
    return props


def hex_color(color_str, default="#333333"):
    """Normalize a color string to a valid hex color."""
    if not color_str or color_str == "none":
        return None
    if color_str.startswith("#"):
        return color_str
    color_map = {
        "white": "#ffffff", "black": "#000000", "red": "#ff0000",
        "blue": "#0000ff", "green": "#00ff00", "gray": "#888888",
        "grey": "#888888", "orange": "#ffa500", "yellow": "#ffff00",
    }
    return color_map.get(color_str.lower(), default)


def strip_html(text):
    """Strip HTML tags and decode entities for SVG text."""
    if not text:
        return ""
    text = text.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    text = re.sub(r'<[^>]+>', '', text)
    text = html.unescape(text)
    return text.strip()


# ---------------------------------------------------------------------------
# mxGraph XML Parsing
# ---------------------------------------------------------------------------

def parse_drawio(filepath):
    """Parse a .drawio file and extract cells with geometry."""
    tree = ET.parse(filepath)
    root = tree.getroot()

    cells = []
    for diagram in root.findall(".//diagram"):
        model = diagram.find("mxGraphModel")
        if model is None:
            continue
        for cell in model.findall(".//mxCell"):
            cell_data = {
                "id": cell.get("id", ""),
                "value": cell.get("value", ""),
                "style": parse_style(cell.get("style", "")),
                "style_raw": cell.get("style", ""),
                "vertex": cell.get("vertex") == "1",
                "edge": cell.get("edge") == "1",
                "parent": cell.get("parent", ""),
                "source": cell.get("source", ""),
                "target": cell.get("target", ""),
            }
            geo = cell.find("mxGeometry")
            if geo is not None:
                cell_data["x"] = float(geo.get("x", 0))
                cell_data["y"] = float(geo.get("y", 0))
                cell_data["width"] = float(geo.get("width", 0))
                cell_data["height"] = float(geo.get("height", 0))
                cell_data["relative"] = geo.get("relative") == "1"
                # Parse points for edges
                points = []
                for pt in geo.findall(".//mxPoint"):
                    px = float(pt.get("x", 0))
                    py = float(pt.get("y", 0))
                    points.append((px, py))
                cell_data["points"] = points
            else:
                cell_data["x"] = 0
                cell_data["y"] = 0
                cell_data["width"] = 0
                cell_data["height"] = 0
                cell_data["relative"] = False
                cell_data["points"] = []
            cells.append(cell_data)
    return cells


def compute_bounds(cells):
    """Compute the bounding box of all cells."""
    min_x, min_y = float('inf'), float('inf')
    max_x, max_y = float('-inf'), float('-inf')

    for c in cells:
        if c["vertex"] and c["width"] > 0:
            min_x = min(min_x, c["x"])
            min_y = min(min_y, c["y"])
            max_x = max(max_x, c["x"] + c["width"])
            max_y = max(max_y, c["y"] + c["height"])

    if min_x == float('inf'):
        return 0, 0, 800, 600

    padding = 40
    return min_x - padding, min_y - padding, max_x + padding, max_y + padding


# ---------------------------------------------------------------------------
# SVG Rendering
# ---------------------------------------------------------------------------

def render_shape_svg(cell, offset_x, offset_y):
    """Render a vertex cell as SVG elements."""
    style = cell["style"]
    x = cell["x"] - offset_x
    y = cell["y"] - offset_y
    w = cell["width"]
    h = cell["height"]

    if w == 0 or h == 0:
        return ""

    fill = hex_color(style.get("fillColor", "#dae8fc"))
    stroke = hex_color(style.get("strokeColor", "#6c8ebf"))
    font_color = hex_color(style.get("fontColor", "#333333"), "#333333")
    font_size = int(style.get("fontSize", "11"))
    opacity = float(style.get("opacity", "100")) / 100
    dashed = "1" if style.get("dashed") in ("1", True) else "0"
    rounded = style.get("rounded") == "1" or "rounded" in style

    svg = ""

    # Determine shape type
    is_text_only = "text" in style
    is_person = "person" in style.get("shape", "") or "person" in cell.get("style_raw", "")
    is_cylinder = "shape=cylinder" in cell.get("style_raw", "") or "cylinder" in style
    is_cloud = "shape=cloud" in cell.get("style_raw", "") or "cloud" in style

    fill_attr = f'fill="{fill}"' if fill else 'fill="none"'
    stroke_attr = f'stroke="{stroke}" stroke-width="1.5"' if stroke else 'stroke="none"'
    dash_attr = f'stroke-dasharray="6,3"' if dashed == "1" else ""
    opacity_attr = f'opacity="{opacity}"' if opacity < 1 else ""

    if is_text_only:
        pass  # Text only, no shape
    elif is_person:
        # Person shape: circle head + body
        cx = x + w / 2
        head_r = min(w, h) * 0.18
        head_cy = y + head_r + 5
        svg += f'<circle cx="{cx}" cy="{head_cy}" r="{head_r}" {fill_attr} {stroke_attr} {opacity_attr}/>\n'
        body_y = head_cy + head_r + 2
        body_h = h - (head_r * 2) - 10
        rx = 10
        svg += f'<rect x="{x + w*0.15}" y="{body_y}" width="{w*0.7}" height="{body_h}" rx="{rx}" {fill_attr} {stroke_attr} {opacity_attr}/>\n'
    elif is_cylinder:
        ry = min(15, h * 0.15)
        svg += f'<ellipse cx="{x + w/2}" cy="{y + ry}" rx="{w/2}" ry="{ry}" {fill_attr} {stroke_attr} {opacity_attr}/>\n'
        svg += f'<rect x="{x}" y="{y + ry}" width="{w}" height="{h - 2*ry}" {fill_attr} stroke="none" {opacity_attr}/>\n'
        svg += f'<line x1="{x}" y1="{y + ry}" x2="{x}" y2="{y + h - ry}" {stroke_attr} {opacity_attr}/>\n'
        svg += f'<line x1="{x + w}" y1="{y + ry}" x2="{x + w}" y2="{y + h - ry}" {stroke_attr} {opacity_attr}/>\n'
        svg += f'<ellipse cx="{x + w/2}" cy="{y + h - ry}" rx="{w/2}" ry="{ry}" {fill_attr} {stroke_attr} {opacity_attr}/>\n'
    else:
        # Rectangle (rounded or not)
        rx = "10" if rounded else "0"
        svg += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {fill_attr} {stroke_attr} {dash_attr} {opacity_attr}/>\n'

    # Label
    label = strip_html(cell["value"])
    if label:
        lines = label.split("\n")
        lines = [l for l in lines if l.strip()]
        total_height = len(lines) * (font_size + 4)
        start_y = y + (h - total_height) / 2 + font_size

        for i, line in enumerate(lines):
            ly = start_y + i * (font_size + 4)
            escaped = html.escape(line)
            weight = "bold" if i == 0 and len(lines) > 1 else "normal"
            fs = font_size if i > 0 else min(font_size + 1, 14)
            svg += (
                f'<text x="{x + w/2}" y="{ly}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="{fs}" '
                f'font-weight="{weight}" fill="{font_color or "#333"}">'
                f'{escaped}</text>\n'
            )

    return svg


def get_cell_center(cell, cells_by_id, offset_x, offset_y):
    """Get the center point of a cell."""
    c = cells_by_id.get(cell, {})
    if not c:
        return None
    x = c.get("x", 0) - offset_x + c.get("width", 0) / 2
    y = c.get("y", 0) - offset_y + c.get("height", 0) / 2
    return x, y


def get_edge_connection_point(source_cell, target_point, offset_x, offset_y):
    """Get the connection point on a cell's border closest to the target."""
    x = source_cell["x"] - offset_x
    y = source_cell["y"] - offset_y
    w = source_cell["width"]
    h = source_cell["height"]

    cx, cy = x + w / 2, y + h / 2
    tx, ty = target_point

    dx = tx - cx
    dy = ty - cy

    if abs(dx) < 1 and abs(dy) < 1:
        return cx, y  # default: top

    angle = math.atan2(dy, dx)

    # Check intersection with each side
    candidates = []
    # Right
    if dx > 0:
        t = (w / 2) / dx
        iy = cy + t * dy
        if y <= iy <= y + h:
            candidates.append((x + w, iy))
    # Left
    if dx < 0:
        t = (-w / 2) / dx
        iy = cy + t * dy
        if y <= iy <= y + h:
            candidates.append((x, iy))
    # Bottom
    if dy > 0:
        t = (h / 2) / dy
        ix = cx + t * dx
        if x <= ix <= x + w:
            candidates.append((ix, y + h))
    # Top
    if dy < 0:
        t = (-h / 2) / dy
        ix = cx + t * dx
        if x <= ix <= x + w:
            candidates.append((ix, y))

    if candidates:
        return min(candidates, key=lambda p: (p[0] - tx)**2 + (p[1] - ty)**2)
    return cx, cy


def render_edge_svg(cell, cells_by_id, offset_x, offset_y):
    """Render an edge as SVG path with optional label."""
    source_id = cell["source"]
    target_id = cell["target"]

    source_center = get_cell_center(source_id, cells_by_id, offset_x, offset_y)
    target_center = get_cell_center(target_id, cells_by_id, offset_x, offset_y)

    if not source_center or not target_center:
        return ""

    source_cell = cells_by_id.get(source_id, {})
    target_cell = cells_by_id.get(target_id, {})

    # Compute edge points on borders
    sp = get_edge_connection_point(source_cell, target_center, offset_x, offset_y)
    tp = get_edge_connection_point(target_cell, source_center, offset_x, offset_y)

    style = cell["style"]
    stroke = hex_color(style.get("strokeColor", "#333333"), "#333333")
    dashed = style.get("dashed") in ("1", True)
    font_size = int(style.get("fontSize", "10"))

    dash_attr = 'stroke-dasharray="6,3"' if dashed else ""

    # Arrow marker id
    marker_id = f"arrow-{cell['id']}"

    svg = f'<defs><marker id="{marker_id}" markerWidth="10" markerHeight="7" refX="10" refY="3.5" orient="auto">'
    svg += f'<polygon points="0 0, 10 3.5, 0 7" fill="{stroke}" /></marker></defs>\n'

    svg += (
        f'<line x1="{sp[0]}" y1="{sp[1]}" x2="{tp[0]}" y2="{tp[1]}" '
        f'stroke="{stroke}" stroke-width="1.2" {dash_attr} '
        f'marker-end="url(#{marker_id})" />\n'
    )

    # Edge label
    label = strip_html(cell["value"])
    if label:
        mid_x = (sp[0] + tp[0]) / 2
        mid_y = (sp[1] + tp[1]) / 2
        lines = [l for l in label.split("\n") if l.strip()]
        # Background for readability
        bg_w = max(len(l) for l in lines) * font_size * 0.55 + 12
        bg_h = len(lines) * (font_size + 3) + 8
        svg += (
            f'<rect x="{mid_x - bg_w/2}" y="{mid_y - bg_h/2}" '
            f'width="{bg_w}" height="{bg_h}" fill="white" opacity="0.85" rx="3" />\n'
        )
        for i, line in enumerate(lines):
            ly = mid_y - bg_h / 2 + 12 + i * (font_size + 3)
            escaped = html.escape(line)
            svg += (
                f'<text x="{mid_x}" y="{ly}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="{font_size}" '
                f'fill="#333">{escaped}</text>\n'
            )

    return svg


def drawio_to_svg(cells):
    """Convert parsed cells to an SVG string."""
    min_x, min_y, max_x, max_y = compute_bounds(cells)
    width = max_x - min_x
    height = max_y - min_y

    cells_by_id = {c["id"]: c for c in cells}

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" '
        f'style="background: white;">\n',
        f'<rect width="{width}" height="{height}" fill="white" />\n',
    ]

    # Render vertices first (back to front)
    for cell in cells:
        if cell["vertex"] and cell["width"] > 0:
            svg_parts.append(render_shape_svg(cell, min_x, min_y))

    # Then edges
    for cell in cells:
        if cell["edge"]:
            svg_parts.append(render_edge_svg(cell, cells_by_id, min_x, min_y))

    svg_parts.append("</svg>")
    return "".join(svg_parts)


def convert_drawio_to_png(input_path, output_path, scale=2):
    """Convert a .drawio file to PNG."""
    cells = parse_drawio(input_path)
    svg_str = drawio_to_svg(cells)

    # Convert SVG to PNG via cairosvg
    cairosvg.svg2png(
        bytestring=svg_str.encode("utf-8"),
        write_to=str(output_path),
        scale=scale,
    )
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Convertir Draw.io en PNG")
    parser.add_argument("--input", help="Fichier .drawio ou répertoire contenant des .drawio")
    parser.add_argument("--output", help="Fichier .png ou répertoire de sortie")
    parser.add_argument("--mission-dir", help="Répertoire mission (cherche dans diagrammes/)")
    parser.add_argument("--scale", type=float, default=2, help="Facteur d'échelle (défaut: 2)")
    args = parser.parse_args()

    files_to_convert = []

    if args.mission_dir:
        diag_dir = Path(args.mission_dir) / "diagrammes"
        if diag_dir.is_dir():
            for f in sorted(diag_dir.glob("*.drawio")):
                out = f.with_suffix(".png")
                files_to_convert.append((f, out))
    elif args.input:
        inp = Path(args.input)
        if inp.is_dir():
            out_dir = Path(args.output) if args.output else inp
            for f in sorted(inp.glob("*.drawio")):
                out = out_dir / f.with_suffix(".png").name
                files_to_convert.append((f, out))
        elif inp.is_file():
            out = Path(args.output) if args.output else inp.with_suffix(".png")
            files_to_convert.append((inp, out))

    if not files_to_convert:
        print("Aucun fichier .drawio trouvé.", file=sys.stderr)
        sys.exit(1)

    success = 0
    errors = 0
    for inp, out in files_to_convert:
        try:
            convert_drawio_to_png(inp, out, args.scale)
            size_kb = out.stat().st_size / 1024
            print(f"  OK  {inp.name} → {out.name} ({size_kb:.0f} Ko)")
            success += 1
        except Exception as e:
            print(f"  ERR {inp.name} : {e}", file=sys.stderr)
            errors += 1

    print(f"\n{success} converti(s), {errors} erreur(s)")


if __name__ == "__main__":
    main()
