#!/usr/bin/env python3
"""parser_archimate.py — Parse an ArchiMate exchange file and extract model elements.

Called by the samourai-orchestrator during Phase 2.5 (ingestion):

    python3 parser_archimate.py --input "<file>.xml" --output "<extracts_dir>/"

Supports both Open Exchange Format (.xml) and Archi tool format (.archimate).
Produces a JSON file in the output directory containing elements,
relationships, views, and ArchiMate layers.

No external dependencies required (uses xml.etree from stdlib).
"""

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional


# ArchiMate 3.x layer classification
ARCHIMATE_LAYERS = {
    "Strategy": [
        "Resource", "Capability", "ValueStream", "CourseOfAction",
    ],
    "Business": [
        "BusinessActor", "BusinessRole", "BusinessCollaboration",
        "BusinessInterface", "BusinessProcess", "BusinessFunction",
        "BusinessInteraction", "BusinessService", "BusinessEvent",
        "BusinessObject", "Contract", "Representation", "Product",
    ],
    "Application": [
        "ApplicationComponent", "ApplicationCollaboration",
        "ApplicationInterface", "ApplicationFunction",
        "ApplicationInteraction", "ApplicationProcess",
        "ApplicationService", "ApplicationEvent", "DataObject",
    ],
    "Technology": [
        "Node", "Device", "SystemSoftware", "TechnologyCollaboration",
        "TechnologyInterface", "Path", "CommunicationNetwork",
        "TechnologyFunction", "TechnologyProcess", "TechnologyInteraction",
        "TechnologyService", "TechnologyEvent", "Artifact",
    ],
    "Motivation": [
        "Stakeholder", "Driver", "Assessment", "Goal", "Outcome",
        "Principle", "Requirement", "Constraint", "Meaning", "Value",
    ],
    "Implementation": [
        "WorkPackage", "Deliverable", "ImplementationEvent", "Plateau", "Gap",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse an ArchiMate exchange file and extract model elements as JSON.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the ArchiMate file (.archimate or .xml) to parse.",
    )
    parser.add_argument(
        "--output",
        default=".",
        help="Output directory for the extracted JSON (default: current dir).",
    )
    return parser.parse_args()


def build_stub_output(input_path: str) -> Dict[str, Any]:
    """Return a skeleton JSON structure for an ArchiMate parse result."""
    return {
        "_stub": True,
        "_parser": "parser_archimate",
        "_version": "0.1.0",
        "source_file": os.path.basename(input_path),
        "source_path": str(input_path),
        "format": "archimate",
        "model": {
            "name": None,
            "documentation": None,
        },
        "elements": [],
        "relationships": [],
        "views": [],
        "layers": {
            "Strategy": [],
            "Business": [],
            "Application": [],
            "Technology": [],
            "Motivation": [],
            "Implementation": [],
        },
        "properties": [],
        "summary": "Stub output -- actual parsing not yet implemented.",
    }


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output)

    # Validate input file
    if not input_path.exists():
        print(
            json.dumps({"error": "Input file not found: {}".format(input_path)}),
            file=sys.stderr,
        )
        sys.exit(1)

    if input_path.suffix.lower() not in (".xml", ".archimate"):
        print(
            json.dumps({
                "error": "Expected .xml or .archimate file, got: {}".format(input_path.suffix),
            }),
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # TODO: Replace stub with actual ArchiMate XML parsing:
    #   tree = ET.parse(str(input_path))
    #   root = tree.getroot()
    #   Detect format: Open Exchange (namespace "http://www.opengroup.org/xsd/archimate/3.0/")
    #                  or Archi tool (namespace "http://www.archimatetool.com/archimate")
    #
    #   For Open Exchange Format:
    #     - Parse <elements>/<element> for model elements (type, name, documentation)
    #     - Parse <relationships>/<relationship> for relationships (type, source, target)
    #     - Parse <views>/<diagrams>/<view> for views
    #     - Classify elements by ArchiMate layer using ARCHIMATE_LAYERS mapping
    #     - Extract properties from <properties>/<property>
    #
    #   For Archi tool format:
    #     - Parse <folder> structure for organization
    #     - Parse element types from xsi:type attributes
    #     - Parse <sourceConnections> for relationships
    #     - Parse <diagrams> for views

    result = build_stub_output(str(input_path))

    # Write JSON to output directory
    output_file = output_dir / "{}.json".format(input_path.stem)
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also print to stdout for pipeline consumption
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
