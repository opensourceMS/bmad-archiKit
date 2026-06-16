---
name: drawio
version: 1.14.0
description: Create, edit, validate, render, and export editable Draw.io diagrams with deterministic structural and visual checks.
license: MIT
homepage: https://github.com/Agents365-ai/drawio-skill
compatibility: Requires draw.io desktop CLI for local export. Graphviz is optional for auto-layout.
platforms: [macos, linux, windows]
---

# Draw.io Diagrams

## Usage contract

| Field | Requirement |
|---|---|
| **Trigger** | A diagram must be created or edited specifically in Draw.io, or `.drawio` XML must be exported. |
| **Primary objective** | Produce a structurally valid, editable, and visually verified Draw.io artifact. |
| **Scope** | Draw.io XML, layout, shapes, connectors, structural lint, local export, and visual verification. |
| **Out of scope** | Choosing or validating architecture, writing an ADR, or replacing a domain reviewer. |
| **Required inputs** | Purpose, audience, diagram type, source facts, scope, requested format, and visual conventions. |
| **Stop and escalate** | Stop when essential nodes, relationships, trust boundaries, or source facts are unknown. |
| **Stable output** | Editable `.drawio`, requested exports, validation evidence, missing information, open points, and confidence. |
| **Acceptance criteria** | XML parses, edges resolve, labels are legible, no material overlap exists, export succeeds, and render is inspected. |
| **Guardrails** | For Samourai missions, `samourai-diagram-writer` owns semantics; this skill implements the artifact only. |
| **Example trigger** | "Exporter en Draw.io le diagramme C4 validé dans la mission." |

## Routing

Read only the resources needed for the current diagram:

| Resource | Use when |
|---|---|
| `references/diagram-types.md` | Selecting conventions for ERD, UML, C4, sequence, network, flowchart, or ML diagrams. |
| `references/shapes.md` | Looking up exact vendor or stock shape styles. Never guess non-trivial `shape=` values. |
| `references/autolayout.md` | Diagram has more than about 15 nodes or requires dependency-graph layout. |
| `references/style-presets.md` | Applying, learning, listing, or managing a style preset. |
| `references/style-extraction.md` | Extracting a reusable style from an existing diagram. |
| `references/xml-export.md` | Hand-building XML, routing connectors, CLI export, embedding, PNG repair, or browser fallback. |
| `references/troubleshooting.md` | CLI, rendering, vision, layout, or export failure. |

Relevant scripts:

- `scripts/shapesearch.py`: exact shape lookup.
- `scripts/aiicons.py`: AI/LLM brand icons.
- `scripts/autolayout.py`: Graphviz layout and routing.
- `scripts/pyimports.py`, `jsimports.py`, `goimports.py`, `rustimports.py`: import graphs.
- `scripts/pyclasses.py`: Python class hierarchy.
- `scripts/validate.py`: deterministic XML and graph lint.
- `scripts/repair_png.py`: repair embedded PNG exports.
- `scripts/encode_drawio_url.py`: browser fallback.

## When to use

Use Draw.io for precise editable diagrams, vendor shapes, strict UML/ERD, network topology, swimlanes, custom geometry, or rich exported visuals.

Route elsewhere when the requested native format is:

- Mermaid or PlantUML for diagrams-as-code in Markdown;
- Excalidraw or tldraw for whiteboard/freehand work;
- an existing architecture diagram owned by `samourai-diagram-writer`, until its semantics are defined and traceable.

## Workflow

### 1. Frame

Confirm diagram type, purpose, audience, scope, source facts, output format, location, and fidelity. Ask only focused questions that change nodes, relationships, trust boundaries, or required exports.

List separately:

- supplied facts;
- layout or styling assumptions;
- missing information;
- visual recommendations.

Do not create missing components or flows to make the picture appear complete.

### 2. Resolve style

If a named preset is requested, load `~/.drawio-skill/styles/<name>.json`, then fall back to `styles/built-in/<name>.json`. If absent, report available presets and stop rather than silently substituting another style.

Read `references/style-presets.md` for preset management or application details.

### 3. Plan

Choose layout direction, groups, shapes, labels, connectors and dimensions. Use auto-layout for large graphs. Use `shapesearch.py` for non-trivial shapes and `aiicons.py` for AI brands.

For Samourai architecture diagrams, maintain a traceability list from every node and edge to an HLD, LLD, ADR, analysis, or approved fact.

### 4. Generate and lint

Create the `.drawio` XML. Read `references/xml-export.md` for the canonical structure and connector rules.

Run:

```bash
python3 <skill-dir>/scripts/validate.py diagram.drawio
```

Resolve dangling edges, duplicate IDs, invalid parents, off-canvas objects and material overlaps before rendering.

### 5. Export a draft

Detect the available binary in this order: `drawio`, `draw.io`, macOS application path, Windows application path. Reuse the exact working binary for all commands.

Export a preview PNG without embedded XML and cap its width at 2000 pixels. Embedded preview PNGs may fail strict image decoders. Read `references/xml-export.md` for commands and fallback behavior.

### 6. Inspect and correct

Inspect the PNG for:

- overlapping shapes;
- clipped labels;
- missing or dangling connections;
- off-canvas objects;
- edges crossing unrelated shapes;
- stacked connectors;
- poor contrast or inconsistent spacing.

Apply targeted XML edits and re-export. Limit automatic visual correction to two rounds. Never claim visual success when rendering or inspection is unavailable.

### 7. Review and final export

Apply user feedback with minimal XML changes. Regenerate only for layout-wide changes. After approval, export requested formats.

For editable PNG/SVG/PDF, embed the diagram only in the final export. Repair embedded PNG output immediately with `repair_png.py`. Report the `.drawio` source, exports, lint/render evidence, limitations and confidence.

## Failure and fallback

- Missing binary: deliver valid XML or use the browser fallback; do not claim exported formats exist.
- Binary present but blocked by sandbox/display/Electron failure: perform one appropriate retry, then fall back.
- Vision unavailable: report visual inspection as unavailable; structural lint alone is not equivalent.
- Export required but impossible: return `bloqué` with the exact command, error and user action.

## Output protocol

```yaml
status: succès | partiel | bloqué | échec
deliverable: "<path to .drawio>"
exports: []
summary: "<diagram purpose and result>"
facts: []
assumptions: []
recommendations: []
validation:
  structural_lint: passed | failed | not_available
  visual_inspection: passed | failed | not_available
evidence: []
missing_information: []
open_points: []
confidence: high | medium | low
alerts: []
```

Do not return `succès` when required relationships are unknown, lint fails, a requested export is missing, or visual verification was mandatory but unavailable.
