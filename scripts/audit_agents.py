#!/usr/bin/env python3
"""Audit statique reproductible des contrats d'agents Samourai ArchiKit."""

from __future__ import annotations

import argparse
import json
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


CHECKS = {
    "role": ("## role", "## identite"),
    "skills": ("charge", "skills"),
    "limits": ("limites", "refuse", "ne valide", "lecture seule", "jamais"),
    "normalized_output": ("protocole normalise", "facts:", "missing_information"),
    "missing_information": ("informations manquantes", "missing_information", "lacunes"),
    "evidence": ("preuve", "evidence"),
    "confidence": ("confiance", "confidence"),
    "anti_hallucination": ("n'invente", "ne proposes aucune", "ne represente aucun", "informations manquantes"),
    "validation_authority": ("seul", "ne valide", "jamais le verdict final", "verdict final", "reviewer"),
}


@dataclass
class AuditResult:
    agent: str
    profile: str
    score: float
    passed: list[str]
    missing: list[str]
    anti_patterns: list[str]
    skills: list[str]
    workflows: list[str]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def audit_agent(root: Path, entry: dict) -> AuditResult:
    path = root / ".opencode" / "agents" / f"{entry['name']}.md"
    text = normalize(path.read_text(encoding="utf-8")) if path.is_file() else ""
    passed = [key for key, terms in CHECKS.items() if any(normalize(term) in text for term in terms)]
    missing = [key for key in CHECKS if key not in passed]
    anti_patterns = []
    if not path.is_file():
        anti_patterns.append("agent absent du registre physique")
    if "role" in missing:
        anti_patterns.append("rôle non explicite")
    if "limits" in missing:
        anti_patterns.append("limites d'autorité absentes")
    if "normalized_output" in missing:
        anti_patterns.append("protocole de sortie instable")
    if "anti_hallucination" in missing:
        anti_patterns.append("garde-fou anti-hallucination absent")
    if "validation_authority" in missing:
        anti_patterns.append("autorité de validation ambiguë")
    score = round(10 * len(passed) / len(CHECKS), 1)
    conditional_skills = [
        f"{item['name']} (conditionnel: {item['when']})"
        for item in entry.get("conditional_skills", [])
    ]
    return AuditResult(
        agent=entry["name"],
        profile=entry["profile"],
        score=score,
        passed=passed,
        missing=missing,
        anti_patterns=anti_patterns,
        skills=entry["skills"] + conditional_skills,
        workflows=entry["workflows"],
    )


def markdown(results: list[AuditResult]) -> str:
    lines = [
        "# Audit statique des agents",
        "",
        "| Agent | Profil | Note /10 | Anti-patterns | Skills | Workflows |",
        "|-------|--------|----------|---------------|--------|-----------|",
    ]
    for item in results:
        anti = "; ".join(item.anti_patterns) or "Aucun détecté statiquement"
        lines.append(
            f"| {item.agent} | {item.profile} | {item.score:.1f} | {anti} | "
            f"{', '.join(item.skills)} | {', '.join(item.workflows)} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).parents[1])
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--min-score", type=float, default=0.0)
    args = parser.parse_args()

    root = args.root.resolve()
    registry = json.loads((root / ".opencode" / "agents" / "agent-registry.json").read_text(encoding="utf-8"))
    results = [audit_agent(root, entry) for entry in registry["agents"]]
    if args.format == "json":
        print(json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2))
    else:
        print(markdown(results))
    return 1 if any(result.score < args.min_score for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
