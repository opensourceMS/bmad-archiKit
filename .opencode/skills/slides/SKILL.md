---
name: slides
description: Create, edit, render, inspect, and export PowerPoint presentations with a mandatory visual and structural verification workflow.
---

# Slides Skill

## Usage contract

| Field | Requirement |
|---|---|
| **Trigger** | A `.pptx` presentation, slide-based visual, or presentation export must be created or modified. |
| **Primary objective** | Produce one readable presentation that satisfies the audience need and passes structural and visual checks. |
| **Scope** | Slide structure, content placement, theme, charts, diagrams, speaker notes when requested, rendering, and PPTX export. |
| **Out of scope** | Architecture validation, unsupported factual enrichment, and long-form document authoring better suited to DOCX. |
| **Required inputs** | Purpose, audience, source content, expected length, branding or template, language, and output format. |
| **Stop and escalate** | Stop when the intended message, audience, mandatory source content, or required template is missing. Report unavailable rendering tools instead of claiming visual quality. |
| **Stable output** | Final PPTX, optional requested export, verification evidence, unresolved limitations, and confidence level. |
| **Acceptance criteria** | Narrative is coherent, required content is covered, no element clips or overlaps, typography is readable, assets render, and the final deck is visually inspected. |
| **Guardrails** | Do not invent facts, metrics, references, or brand rules. Distinguish supplied facts, presentation assumptions, and editorial recommendations. |
| **Example trigger** | "Créer une présentation de comité d'architecture de 12 slides à partir du DAT." |

## Resources

- `container_tools/`: rendering, conversion, montage, and slide inspection utilities.
- `artifact_tool/`: API documentation and examples for artifact-tool based generation.
- `pptxgenjs_helpers/`: helpers and examples for PptxGenJS.
- `slide_templates/`: optional templates; use only when compatible with the requested identity.

Read only the resources required by the chosen implementation. Reuse an existing template when the user provides one or the mission defines a mandatory template.

## Method

1. **Frame the deck**
   - Restate purpose, audience, expected decision or message, language, and constraints.
   - List source facts, explicit assumptions, missing information, and content that must not be inferred.
   - Define a short slide outline before implementing visual layout.

2. **Choose the implementation**
   - Use the repository's established template or generation library when one exists.
   - Prefer PptxGenJS or artifact-tool for programmatic generation and repeatable layouts.
   - Do not mix generation approaches unless conversion or a supplied template makes it necessary.

3. **Build**
   - Apply a consistent grid, typography hierarchy, margins, colors, and footer rules.
   - Keep one principal message per slide.
   - Make charts and diagrams interpretable without relying on color alone.
   - Add citations or source labels for externally supplied metrics and claims.

4. **Verify structurally**
   - Run the available slide test or inspection utility.
   - Check slide count, expected titles, missing assets, invalid relationships, and text overflow.
   - Treat warnings as findings to resolve or document, not as success.

5. **Render and inspect**
   - Render every slide to images with the available container tool.
   - Inspect all slides, including montage and full-resolution views for dense slides.
   - Correct clipping, overlap, contrast, alignment, illegible labels, and inconsistent spacing.
   - Re-render after every material correction.

6. **Deliver**
   - Return only the requested final artifacts unless intermediate renders were requested.
   - Report verification evidence, known limitations, open points, and confidence.

## Mandatory output protocol

```yaml
status: succès | partiel | bloqué | échec
deliverable: "<path to PPTX or requested export>"
summary: "<deck purpose, audience, slide count, and result>"
facts:
  - "<source-backed fact used in the deck>"
assumptions:
  - "<explicit editorial or layout assumption>"
recommendations:
  - "<optional presentation recommendation>"
validation:
  structural_checks: passed | failed | not_available
  visual_inspection: passed | failed | not_available
evidence:
  - "<command, report, or render directory>"
missing_information:
  - "<information that prevented complete coverage>"
open_points:
  - "<unresolved content or rendering issue>"
confidence: high | medium | low
alerts:
  - "<blocking or material warning>"
```

## Refusal rules

Do not claim the presentation is complete when required source content is absent, a mandatory template cannot be applied, structural checks fail, or visual inspection has not occurred. In those cases return `partiel` or `bloqué` with the exact evidence and missing information.
