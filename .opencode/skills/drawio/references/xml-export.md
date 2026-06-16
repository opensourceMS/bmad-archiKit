# Draw.io XML and export reference

## Minimal document

```xml
<mxfile host="app.diagrams.net" modified="2026-01-01T00:00:00.000Z" agent="drawio-skill" version="24.7.17">
  <diagram id="page-1" name="Page-1">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1600" pageHeight="1200" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

Every visible cell uses a unique ID and a valid parent. Vertices use `vertex="1"`; edges use `edge="1"` and valid `source` and `target` IDs.

## Vertex

```xml
<mxCell id="service-a" value="Service A" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="1">
  <mxGeometry x="120" y="100" width="180" height="80" as="geometry"/>
</mxCell>
```

Required qualities:

- label fits within width and height;
- fill is opaque unless transparency is intentional;
- text/background contrast is readable;
- coordinates are non-negative and remain on the page;
- containers precede children and children use the container ID as parent.

Use `references/shapes.md` or `shapesearch.py` for vendor styles. Do not invent shape names.

## Edge

```xml
<mxCell id="edge-a-b" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=block;" edge="1" parent="1" source="service-a" target="service-b">
  <mxGeometry relative="1" as="geometry"/>
</mxCell>
```

Use orthogonal routing for architecture and network diagrams unless the selected preset says otherwise. Distribute entry and exit points when several edges share one shape:

```text
exitX=1;exitY=0.25;entryX=0;entryY=0.25;
exitX=1;exitY=0.50;entryX=0;entryY=0.50;
exitX=1;exitY=0.75;entryX=0;entryY=0.75;
```

Use explicit waypoints only when spacing and entry points cannot avoid a collision.

## Layout guidance

- Keep a consistent flow direction.
- Use at least 40-60 px between small shapes and 80-120 px between tiers.
- Keep labels short; move explanations to notes or legends.
- Group by domain, tier, trust zone, or deployment boundary, not by arbitrary proximity.
- Avoid edge crossings; if unavoidable, label the relationship clearly.
- Use auto-layout for graphs larger than about 15 nodes.

## Structural validation

```bash
python3 <skill-dir>/scripts/validate.py diagram.drawio
```

Treat duplicate IDs, missing parents, dangling edges and overlaps as failures to fix. A lint pass does not prove semantic correctness or visual readability.

## Detecting the CLI

Try in order and retain the first working command:

```bash
drawio --version
draw.io --version
/Applications/draw.io.app/Contents/MacOS/draw.io --version
"C:\Program Files\draw.io\draw.io.exe" --version
```

Do not repeatedly retry a binary that crashes because of sandbox or display restrictions.

## Preview export

Export the review PNG without embedded XML:

```bash
drawio --export --format png --width 2000 --output diagram.png diagram.drawio
```

The preview should remain below strict image-decoder dimension limits. Do not use `-e` for the preview.

## Final export

Examples:

```bash
drawio --export --format png --embed-diagram --output diagram.drawio.png diagram.drawio
drawio --export --format svg --embed-diagram --output diagram.drawio.svg diagram.drawio
drawio --export --format pdf --embed-diagram --output diagram.drawio.pdf diagram.drawio
drawio --export --format jpg --output diagram.jpg diagram.drawio
```

After an embedded PNG export:

```bash
python3 <skill-dir>/scripts/repair_png.py diagram.drawio.png
```

Re-open or inspect every final export. Verify dimensions, labels, colors, connectors and page bounds.

## Browser fallback

When the CLI is unavailable, create an editable diagrams.net URL:

```bash
python3 <skill-dir>/scripts/encode_drawio_url.py diagram.drawio --edit
```

The browser fallback does not prove PNG/SVG/PDF generation. Report requested formats as unavailable until they are actually exported and inspected.

## Common mistakes

- Embedding XML in the preview PNG and then failing image inspection.
- Guessing a vendor shape style.
- Reusing IDs or referencing a deleted node.
- Putting children before their container or using the wrong parent.
- Using transparent fills that expose connectors through nodes.
- Hand-placing a large dependency graph.
- Claiming success from XML validity without render inspection.
- Delivering only an image when an editable source was requested.
