#!/usr/bin/env python3
"""Audit statique reproductible des contrats de skills Samourai ArchiKit."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


COMMON_CHECKS = {
    "trigger": ("declencheur", "trigger", "use this skill when", "quand l'utiliser"),
    "objective": ("objectif principal", "primary objective", "overview", "role"),
    "scope": ("perimetre", "scope", "coverage", "couvre"),
    "exclusions": ("hors perimetre", "out of scope", "limitations", "ne couvre pas"),
    "inputs": ("entrees requises", "required inputs", "inputs", "collecte des inputs"),
    "stop": ("conditions d'arret", "stop and escalate", "escalade", "refuser", "echec si"),
    "output": ("format de sortie", "stable output", "retour", "deliverable", "fichiers produits"),
    "acceptance": ("criteres d'acceptation", "acceptance criteria", "checklist", "success criteria"),
    "guardrails": ("garde-fous", "guardrails", "regles", "non-negotiable"),
    "example": ("exemple", "example", "quick start"),
    "missing": ("informations manquantes", "missing information", "missing_information", "inconnu", "inconnues", "unresolved"),
    "evidence": ("preuve", "evidence", "source"),
    "confidence": ("niveau de confiance", "confiance", "confidence"),
}

ARCHITECTURE_CHECKS = {
    "facts": ("faits", "factuel"),
    "assumptions": ("hypotheses", "assumptions"),
    "constraints": ("contraintes", "constraints"),
    "risks": ("risques", "risks"),
    "alternatives": ("options", "alternatives"),
    "security": ("securite", "security"),
    "operations": ("exploitation", "operations", "operational"),
    "performance": ("performance",),
    "cost": ("cout", "cost"),
    "scalability": ("scalabilite", "scalability", "scaling"),
    "resilience": ("resilience", "rto", "rpo"),
    "maintainability": ("maintenabilite", "maintainability"),
    "dependencies": ("dependances si", "dependances", "dependencies"),
    "adr": ("adr", "architecture decision"),
}


@dataclass
class AuditResult:
    skill: str
    profile: str
    score: float
    passed: list[str]
    missing: list[str]
    anti_patterns: list[str]
    lines: int
    resources: list[str]
    agents: list[str]
    workflows: list[str]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(normalize(term) in text for term in terms)


def audit_skill(root: Path, entry: dict) -> AuditResult:
    name = entry["name"]
    profile = entry["profile"]
    skill_dir = root / ".opencode" / "skills" / name
    skill_path = skill_dir / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8") if skill_path.is_file() else ""
    normalized = normalize(text)
    checks = dict(COMMON_CHECKS)
    if profile in {"architecture", "governance", "orchestrator"}:
        checks.update(ARCHITECTURE_CHECKS)

    passed = [key for key, terms in checks.items() if contains_any(normalized, terms)]
    missing = [key for key in checks if key not in passed]
    score = round(10 * len(passed) / len(checks), 1) if checks else 0.0
    lines = len(text.splitlines())
    anti_patterns = []
    if not skill_path.is_file():
        anti_patterns.append("skill absent du registre physique")
    if "trigger" in missing:
        anti_patterns.append("déclencheur non explicite")
    if "scope" in missing or "exclusions" in missing:
        anti_patterns.append("périmètre insuffisamment borné")
    if "output" in missing:
        anti_patterns.append("format de sortie instable")
    if "acceptance" in missing:
        anti_patterns.append("critères d'acceptation absents")
    if "missing" in missing and profile != "utility":
        anti_patterns.append("informations manquantes non structurées")
    if "evidence" in missing:
        anti_patterns.append("preuves attendues non explicites")
    if "confidence" in missing:
        anti_patterns.append("niveau de confiance absent")
    if lines > 450:
        anti_patterns.append("skill trop verbeux")
    if lines < 35:
        anti_patterns.append("skill trop court")

    resources = sorted(
        str(path.relative_to(skill_dir))
        for path in skill_dir.rglob("*")
        if path.is_file() and path.name != "SKILL.md"
    ) if skill_dir.is_dir() else []
    return AuditResult(
        skill=name,
        profile=profile,
        score=score,
        passed=passed,
        missing=missing,
        anti_patterns=anti_patterns,
        lines=lines,
        resources=resources,
        agents=entry.get("agents", []),
        workflows=entry.get("workflows", []),
    )


def markdown(results: list[AuditResult]) -> str:
    lines = [
        "# Audit statique des skills",
        "",
        "| Skill | Profil | Note /10 | Anti-patterns | Agents | Workflows |",
        "|-------|--------|----------|---------------|--------|-----------|",
    ]
    for item in results:
        anti = "; ".join(item.anti_patterns) or "Aucun détecté statiquement"
        lines.append(
            f"| {item.skill} | {item.profile} | {item.score:.1f} | {anti} | "
            f"{', '.join(item.agents) or 'Aucun'} | {', '.join(item.workflows)} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).parents[1])
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--min-score", type=float, default=0.0)
    args = parser.parse_args()

    root = args.root.resolve()
    registry_path = root / ".opencode" / "skills" / "skill-registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    results = [audit_skill(root, entry) for entry in registry["skills"]]
    if args.format == "json":
        print(json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2))
    else:
        print(markdown(results))
    return 1 if any(result.score < args.min_score for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
