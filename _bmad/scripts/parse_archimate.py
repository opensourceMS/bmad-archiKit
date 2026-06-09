#!/usr/bin/env python3
"""FR-5: Parse Archimate Open Exchange XML files into structured markdown."""

import sys
from datetime import datetime, timezone
from pathlib import Path

# Archimate layer classification by element type prefix/name
LAYER_MAP = {
    "Business": [
        "BusinessActor", "BusinessRole", "BusinessCollaboration",
        "BusinessInterface", "BusinessProcess", "BusinessFunction",
        "BusinessInteraction", "BusinessEvent", "BusinessService",
        "BusinessObject", "Contract", "Representation", "Product",
    ],
    "Application": [
        "ApplicationComponent", "ApplicationCollaboration",
        "ApplicationInterface", "ApplicationFunction",
        "ApplicationInteraction", "ApplicationProcess",
        "ApplicationEvent", "ApplicationService", "DataObject",
    ],
    "Technology": [
        "Node", "Device", "SystemSoftware", "TechnologyCollaboration",
        "TechnologyInterface", "Path", "CommunicationNetwork",
        "TechnologyFunction", "TechnologyProcess",
        "TechnologyInteraction", "TechnologyEvent",
        "TechnologyService", "Artifact",
    ],
    "Strategy": [
        "Resource", "Capability", "CourseOfAction", "ValueStream",
    ],
    "Motivation": [
        "Stakeholder", "Driver", "Assessment", "Goal", "Outcome",
        "Principle", "Requirement", "Constraint", "Meaning", "Value",
    ],
    "Implementation": [
        "WorkPackage", "Deliverable", "ImplementationEvent", "Plateau", "Gap",
    ],
}

# Build reverse lookup
TYPE_TO_LAYER = {}
for layer, types in LAYER_MAP.items():
    for t in types:
        TYPE_TO_LAYER[t.lower()] = layer


def classify(xsi_type):
    """Return layer name for an element type."""
    # Strip namespace prefix if present (e.g. "archimate:BusinessActor" or just "BusinessActor")
    short = xsi_type.split(":")[-1] if ":" in xsi_type else xsi_type
    return TYPE_TO_LAYER.get(short.lower(), "Other")


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 parse_archimate.py <input.xml> <output_dir>", file=sys.stderr)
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

    root = tree.getroot()
    nsmap = root.nsmap.copy()
    # Normalize default namespace
    default_ns = nsmap.pop(None, None)
    ns = {}
    if default_ns:
        ns["m"] = default_ns
    ns["xsi"] = "http://www.w3.org/2001/XMLSchema-instance"
    for prefix, uri in nsmap.items():
        ns[prefix] = uri

    # Collect elements
    elements = {}  # id -> (name, type, layer)
    layers = {}  # layer -> list of (name, type, id)

    # Try Open Exchange format paths
    for el in root.iter():
        tag = etree.QName(el.tag).localname if "}" in el.tag else el.tag
        if tag == "element":
            eid = el.get("identifier") or el.get("id") or ""
            ename = el.get("name") or el.get("label") or ""
            # Try to find name in sub-elements
            if not ename:
                for child in el:
                    ctag = etree.QName(child.tag).localname if "}" in child.tag else child.tag
                    if ctag in ("name", "label"):
                        ename = child.text or ""
                        break

            xsi_type = el.get("{http://www.w3.org/2001/XMLSchema-instance}type", "")
            # Also check type attribute directly
            if not xsi_type:
                xsi_type = el.get("type", "")

            layer = classify(xsi_type)
            elements[eid] = (ename, xsi_type, layer)
            layers.setdefault(layer, []).append((ename, xsi_type, eid))

    # Collect relationships
    relationships = []
    for el in root.iter():
        tag = etree.QName(el.tag).localname if "}" in el.tag else el.tag
        if tag == "relationship":
            rid = el.get("identifier") or el.get("id") or ""
            rtype = el.get("{http://www.w3.org/2001/XMLSchema-instance}type") or el.get("type", "")
            source = el.get("source", "")
            target = el.get("target", "")
            rname = el.get("name", "")
            relationships.append((rtype, source, target, rname))

    element_count = len(elements) + len(relationships)

    extracts_dir = output_dir / "extracts"
    extracts_dir.mkdir(parents=True, exist_ok=True)
    out_path = extracts_dir / f"source-{input_file.stem}.md"

    lines = []
    lines.append(f"# Extraction: {input_file.name}\n")
    lines.append("## Metadata\n")
    lines.append(f"- **Source file:** `{input_file.name}`")
    lines.append(f"- **Extraction date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append(f"- **Elements extracted:** {element_count}")
    lines.append(f"- **Archimate elements:** {len(elements)}")
    lines.append(f"- **Relationships:** {len(relationships)}\n")

    # Output elements grouped by layer
    layer_order = ["Strategy", "Motivation", "Business", "Application", "Technology", "Implementation", "Other"]
    for layer_name in layer_order:
        items = layers.get(layer_name)
        if not items:
            continue
        lines.append(f"## {layer_name} Layer\n")
        for name, etype, eid in sorted(items, key=lambda x: x[0]):
            short_type = etype.split(":")[-1] if ":" in etype else etype
            display_name = name if name else f"(unnamed: {eid})"
            lines.append(f"- **{display_name}** — `{short_type}` (id: `{eid}`)")
        lines.append("")

    if not elements:
        lines.append("## Elements\n")
        lines.append("*No elements found.*\n")

    # Relationships
    lines.append("## Relationships\n")
    if relationships:
        for rtype, source, target, rname in relationships:
            short_type = rtype.split(":")[-1] if ":" in rtype else rtype
            src_name = elements.get(source, (source, "", ""))[0] or source
            tgt_name = elements.get(target, (target, "", ""))[0] or target
            label = f" — *{rname}*" if rname else ""
            lines.append(f"- {src_name} —[`{short_type}`]→ {tgt_name}{label}")
    else:
        lines.append("*No relationships found.*")

    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
