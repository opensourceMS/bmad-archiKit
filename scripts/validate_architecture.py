#!/usr/bin/env python3
"""Validation structurelle des portes d'architecture Samourai ArchiKit."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


QUALITY_AXES = (
    "securite",
    "exploitation",
    "performance",
    "cout",
    "scalabilite",
    "resilience",
    "maintenabilite",
)

MISSION_SECTIONS = (
    "besoin et resultats attendus",
    "perimetre",
    "hypotheses",
    "contraintes",
    "informations manquantes",
    "niveau de conception",
    "exigences qualite",
)

ADR_SECTIONS = (
    "contexte",
    "drivers de decision",
    "hypotheses et contraintes",
    "options considerees",
    "matrice de decision",
    "decision",
    "consequences",
    "risques associes",
    "conditions de validation",
    "reversibilite",
)

FRONTMATTER_KEYS = ("title", "mission", "agent", "created", "updated", "status")


@dataclass
class Finding:
    severity: str
    gate: str
    path: str
    message: str


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    return value.casefold()


def read_text(path: Path, findings: list[Finding], gate: str) -> str:
    if not path.is_file():
        findings.append(Finding("bloquant", gate, str(path), "Fichier obligatoire absent"))
        return ""
    return path.read_text(encoding="utf-8")


def require_terms(
    text: str,
    terms: tuple[str, ...],
    path: Path,
    gate: str,
    findings: list[Finding],
) -> None:
    normalized = normalize(text)
    for term in terms:
        if normalize(term) not in normalized:
            findings.append(
                Finding("bloquant", gate, str(path), f"Section ou axe obligatoire absent : {term}")
            )


def check_placeholders(path: Path, text: str, findings: list[Finding]) -> None:
    # Remove fenced code blocks before checking for placeholders
    stripped = re.sub(r"```[^\n]*\n.*?```", "", text, flags=re.DOTALL)
    # Remove inline code spans
    stripped = re.sub(r"`[^`]+`", "", stripped)
    placeholders = sorted(set(re.findall(r"\{[^{}\n]+\}", stripped)))
    if placeholders:
        preview = ", ".join(placeholders[:5])
        findings.append(
            Finding("bloquant", "G4", str(path), f"Placeholders résiduels : {preview}")
        )


def check_frontmatter(
    path: Path,
    text: str,
    findings: list[Finding],
    extra_keys: tuple[str, ...] = (),
) -> None:
    if not text.startswith("---"):
        findings.append(Finding("bloquant", "G4", str(path), "Frontmatter YAML absent"))
        return
    end = text.find("---", 3)
    if end == -1:
        findings.append(Finding("bloquant", "G4", str(path), "Frontmatter YAML non fermé"))
        return
    frontmatter = normalize(text[3:end])
    for key in FRONTMATTER_KEYS + extra_keys:
        if not re.search(rf"(?m)^\s*{re.escape(normalize(key))}\s*:", frontmatter):
            findings.append(
                Finding("bloquant", "G4", str(path), f"Clé de frontmatter absente : {key}")
            )


def check_risk_coverage(path: Path, text: str, findings: list[Finding]) -> None:
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            continue
        normalized = normalize(line)
        major = "| elevee" in normalized or "| critique" in normalized
        uncovered = any(token in normalized for token in ("| ouvert", "| en cours", "non couvert"))
        if major and uncovered:
            findings.append(
                Finding(
                    "bloquant",
                    "G3",
                    f"{path}:{line_number}",
                    "Risque Élevé/Critique non couvert",
                )
            )


def validate(mission_dir: Path) -> list[Finding]:
    findings: list[Finding] = []

    mission_path = mission_dir / "mission.md"
    mission_text = read_text(mission_path, findings, "G0")
    if mission_text:
        check_frontmatter(mission_path, mission_text, findings)
        require_terms(mission_text, MISSION_SECTIONS, mission_path, "G0", findings)
        require_terms(mission_text, QUALITY_AXES, mission_path, "G0", findings)
        check_placeholders(mission_path, mission_text, findings)

    context_path = mission_dir / "analyses" / "contexte-metier.md"
    context_text = read_text(context_path, findings, "G0")
    if context_text:
        check_frontmatter(context_path, context_text, findings)
        require_terms(context_text, ("informations manquantes",), context_path, "G0", findings)
        check_placeholders(context_path, context_text, findings)

    framing_path = mission_dir / "analyses" / "cadrage-mission.md"
    framing_text = read_text(framing_path, findings, "G0")
    if framing_text:
        check_frontmatter(framing_path, framing_text, findings)
        require_terms(framing_text, MISSION_SECTIONS, framing_path, "G0", findings)
        require_terms(framing_text, QUALITY_AXES, framing_path, "G0", findings)
        check_placeholders(framing_path, framing_text, findings)

    option_paths = sorted((mission_dir / "analyses").glob("options-*.md"))
    if not option_paths:
        findings.append(
            Finding("bloquant", "G1", str(mission_dir / "analyses"), "Aucune analyse d'options")
        )
    else:
        combined_options = "\n".join(path.read_text(encoding="utf-8") for path in option_paths)
        normalized_options = normalize(combined_options)
        if "option a" not in normalized_options or "option b" not in normalized_options:
            findings.append(Finding("bloquant", "G1", str(mission_dir / "analyses"), "Moins de deux options explicites"))
        require_terms(combined_options, QUALITY_AXES, option_paths[0], "G1", findings)
        for path in option_paths:
            text = path.read_text(encoding="utf-8")
            check_frontmatter(path, text, findings)
            check_placeholders(path, text, findings)

    matrix_paths = sorted((mission_dir / "matrices").glob("*.md"))
    if not matrix_paths:
        findings.append(Finding("bloquant", "G2", str(mission_dir / "matrices"), "Aucune matrice de décision"))
    else:
        combined_matrices = "\n".join(path.read_text(encoding="utf-8") for path in matrix_paths)
        require_terms(combined_matrices, QUALITY_AXES, matrix_paths[0], "G2", findings)
        for path in matrix_paths:
            text = path.read_text(encoding="utf-8")
            check_frontmatter(path, text, findings)
            check_placeholders(path, text, findings)

    adr_paths = sorted((mission_dir / "adr").glob("*.md"))
    if not adr_paths:
        findings.append(Finding("bloquant", "G2", str(mission_dir / "adr"), "Aucune ADR"))
    for path in adr_paths:
        text = path.read_text(encoding="utf-8")
        check_frontmatter(path, text, findings, extra_keys=("decision_status",))
        require_terms(text, ADR_SECTIONS, path, "G2", findings)
        check_placeholders(path, text, findings)

    risks_path = mission_dir / "risques" / "risques.md"
    risks_text = read_text(risks_path, findings, "G3")
    if risks_text:
        check_frontmatter(risks_path, risks_text, findings)
        require_terms(
            risks_text,
            ("statut de couverture", "responsable", "echeance", "preuve"),
            risks_path,
            "G3",
            findings,
        )
        check_risk_coverage(risks_path, risks_text, findings)
        check_placeholders(risks_path, risks_text, findings)

    for relative in (Path("hld/hld.md"), Path("lld/lld.md"), Path("dat/dat.md")):
        path = mission_dir / relative
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            check_frontmatter(path, text, findings)
            require_terms(text, QUALITY_AXES, path, "G4", findings)
            check_placeholders(path, text, findings)

    lld_path = mission_dir / "lld" / "lld.md"
    hld_path = mission_dir / "hld" / "hld.md"
    if lld_path.is_file() and not hld_path.is_file():
        findings.append(
            Finding("bloquant", "G4", str(lld_path), "LLD présent sans HLD de référence")
        )

    return findings


def render_markdown(mission_dir: Path, findings: list[Finding]) -> str:
    verdict = "STRUCTURE_OK" if not findings else "STRUCTURE_KO"
    lines = [f"# Validation structurelle — {mission_dir.name}", "", f"**Verdict : {verdict}**", ""]
    if not findings:
        lines.append("Toutes les portes structurelles contrôlables automatiquement sont satisfaites.")
        return "\n".join(lines)
    lines.extend(("| Sévérité | Porte | Fichier | Finding |", "|----------|-------|---------|---------|"))
    for finding in findings:
        lines.append(
            f"| {finding.severity} | {finding.gate} | `{finding.path}` | {finding.message} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mission", required=True, type=Path, help="Répertoire de mission")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()

    mission_dir = args.mission.resolve()
    findings = validate(mission_dir)
    if args.format == "json":
        print(json.dumps({"ok": not findings, "findings": [asdict(item) for item in findings]}, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(mission_dir, findings))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
