#!/usr/bin/env python3
"""Quality gate des contrats de skills et d'agents Samourai ArchiKit."""

from __future__ import annotations

import json
import re
from pathlib import Path

if __package__:
    from .audit_agents import audit_agent
    from .audit_skills import audit_skill, normalize
else:
    from audit_agents import audit_agent
    from audit_skills import audit_skill, normalize


ROOT = Path(__file__).parents[1]
MIN_SKILL_SCORE = 8.0
MIN_AGENT_SCORE = 9.0
BLOCKING_SKILL_PATTERNS = {
    "skill absent du registre physique",
    "déclencheur non explicite",
    "périmètre insuffisamment borné",
    "format de sortie instable",
    "critères d'acceptation absents",
    "informations manquantes non structurées",
    "preuves attendues non explicites",
    "niveau de confiance absent",
    "skill trop verbeux",
    "skill trop court",
}
REQUIRED_CONTENT = {
    ".github/workflows/quality.yml": (
        "validate_quality.py", "unittest discover", "compileall",
    ),
    ".opencode/skills/samourai-orchestrator/references/session-initialization.md": (
        "checkpoint.yaml", "mission.md", "informations manquantes", "ingestion documentaire",
        "mode guidé", "mode autonome",
    ),
    ".opencode/skills/samourai-orchestrator/references/execution-review.md": (
        "protocole normalisé", "ordre d'exécution", "revues indépendantes",
        "boucle corrective", "cycle de vie",
    ),
    ".opencode/skills/samourai-orchestrator/references/update-workflow.md": (
        "analyse d'impact", "revalidation", "status: draft",
    ),
    ".opencode/skills/samourai-orchestrator/references/export-workflow.md": (
        "porte d'export", "valide sous conditions", "brouillon", "rendre le docx",
    ),
    ".opencode/skills/drawio/references/xml-export.md": (
        "minimal document", "vertex", "edge", "structural validation",
        "preview export", "final export", "browser fallback",
    ),
    ".opencode/skills/samourai-solution-architect/assets/architecture-analysis-template.md": (
        "faits", "hypothèses", "informations manquantes", "option a", "option b",
        "sécurité", "exploitation", "performance", "coût", "scalabilité",
        "résilience", "maintenabilité", "adr", "risques", "preuve",
    ),
    ".opencode/skills/samourai-decision-writer/assets/adr-template.md": (
        "options considérées", "matrice de décision", "conditions de validation",
        "réversibilité", "risques associés", "preuve",
    ),
    ".opencode/skills/samourai-decision-writer/assets/matrice-template.md": (
        "faits", "hypothèses", "informations manquantes", "option a", "option b",
        "sécurité", "exploitation", "performance", "coût", "scalabilité",
        "résilience", "maintenabilité", "niveau de confiance",
    ),
    ".opencode/skills/samourai-hld-writer/assets/hld-template.md": (
        "frontière hld / lld", "informations manquantes", "sécurité", "exploitation",
        "performance", "coût", "scalabilité", "résilience", "maintenabilité", "adr",
    ),
    ".opencode/skills/samourai-lld-writer/assets/lld-template.md": (
        "références hld et adr", "informations manquantes", "sécurité", "exploitation",
        "performance", "coût", "scalabilité", "résilience", "maintenabilité",
    ),
    ".opencode/skills/samourai-dat-writer/assets/dat-template.md": (
        "hypothèses", "informations manquantes", "sécurité", "exploitation", "performance",
        "coût", "scalabilité", "résilience", "maintenabilité", "risques", "adr", "preuve",
    ),
    ".opencode/skills/samourai-risk-analyst/assets/risques-template.md": (
        "criticité", "statut de couverture", "responsable", "échéance", "preuve",
        "informations manquantes",
    ),
    ".opencode/skills/samourai-backlog-writer/assets/backlog-template.md": (
        "hld/lld", "adr / risque", "critères d'acceptation", "preuve attendue",
        "sécurité", "exploitation", "performance", "coût", "scalabilité",
        "résilience", "maintenabilité", "niveau de confiance",
    ),
    ".opencode/skills/samourai-transformation-writer/assets/plan-transformation-template.md": (
        "faits", "hypothèses", "informations manquantes", "critères d'entrée",
        "critères de sortie", "preuves attendues", "rollback", "sécurité",
        "exploitation", "performance", "coût", "scalabilité", "résilience",
        "maintenabilité", "niveau de confiance",
    ),
    ".opencode/skills/samourai-architecture-governance/assets/domain-review-template.md": (
        "faits", "hypothèses", "informations manquantes", "findings",
        "couverture des risques", "critères d'acceptation", "niveau de confiance",
    ),
    ".opencode/commands/valider.md": (
        "validate_architecture.py", "samourai-architecture-reviewer",
        "samourai-security-reviewer", "samourai-operations-reviewer", "samourai-reviewer",
    ),
    ".opencode/commands/reviewer.md": (
        "samourai-architecture-reviewer", "samourai-security-reviewer",
        "samourai-operations-reviewer", "samourai-reviewer",
    ),
    ".opencode/skills/samourai-presentation-writer/SKILL.md": (
        "slides", "sources", "rendu", "inspection visuelle", "status:",
    ),
    ".opencode/skills/samourai-spreadsheet-writer/SKILL.md": (
        "spreadsheets", "formules", "plages", "inspection", "status:",
    ),
    ".opencode/commands/presentation.md": (
        "samourai-presentation-writer", "slides", "rends", "inspecte",
    ),
    ".opencode/commands/tableur.md": (
        "samourai-spreadsheet-writer", "spreadsheets", "formules", "rendus",
    ),
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    skill_registry = load(ROOT / ".opencode" / "skills" / "skill-registry.json")
    agent_registry = load(ROOT / ".opencode" / "agents" / "agent-registry.json")
    skill_results = [audit_skill(ROOT, entry) for entry in skill_registry["skills"]]
    agent_results = [audit_agent(ROOT, entry) for entry in agent_registry["agents"]]

    failures: list[str] = []
    registered_skills = {entry["name"] for entry in skill_registry["skills"]}
    physical_skills = {
        path.parent.name for path in (ROOT / ".opencode" / "skills").glob("*/SKILL.md")
    }
    registered_agents = {entry["name"] for entry in agent_registry["agents"]}
    physical_agents = {
        path.stem for path in (ROOT / ".opencode" / "agents").glob("*.md")
    }

    for name in sorted(physical_skills - registered_skills):
        failures.append(f"Skill non enregistré : {name}")
    for name in sorted(registered_skills - physical_skills):
        failures.append(f"Skill enregistré mais absent : {name}")
    for name in sorted(physical_agents - registered_agents):
        failures.append(f"Agent non enregistré : {name}")
    for name in sorted(registered_agents - physical_agents):
        failures.append(f"Agent enregistré mais absent : {name}")

    for entry in skill_registry["skills"]:
        if entry.get("profile") == "utility" and not entry.get("agents"):
            failures.append(f"Skill utilitaire sans agent propriétaire : {entry['name']}")
        for agent_name in entry.get("agents", []):
            if agent_name.startswith("tous les "):
                continue
            if agent_name not in registered_agents:
                failures.append(f"Skill {entry['name']} référence un agent inconnu : {agent_name}")
                continue
            agent_entry = next(item for item in agent_registry["agents"] if item["name"] == agent_name)
            declared = set(agent_entry.get("skills", [])) | {
                item["name"] for item in agent_entry.get("conditional_skills", [])
            }
            if entry["name"] not in declared:
                failures.append(
                    f"Skill {entry['name']} associe {agent_name}, mais l'agent ne le charge pas"
                )

    for entry in agent_registry["agents"]:
        agent_path = ROOT / ".opencode" / "agents" / f"{entry['name']}.md"
        agent_text = agent_path.read_text(encoding="utf-8") if agent_path.is_file() else ""
        normalized_agent = normalize(agent_text)
        if any(token in normalized_agent for token in ("`needs_input`", "`blocked`")):
            failures.append(f"Agent {entry['name']} utilise un statut non normalisé")
        required_skills = entry.get("skills", [])
        conditional_skills = entry.get("conditional_skills", [])
        for conditional in conditional_skills:
            if not conditional.get("when", "").strip():
                failures.append(
                    f"Skill conditionnel sans déclencheur dans {entry['name']} : {conditional.get('name')}"
                )
        for skill_name in required_skills + [item["name"] for item in conditional_skills]:
            if skill_name not in registered_skills:
                failures.append(f"Agent {entry['name']} référence un skill inconnu : {skill_name}")
            if normalize(skill_name) not in normalized_agent:
                failures.append(f"Agent {entry['name']} ne charge pas explicitement : {skill_name}")
        if entry["profile"] in {"reviewer", "consolidator"}:
            if not re.search(r"(?ms)^permission:\s*.*?^\s+edit:\s*deny\s*$", agent_text):
                failures.append(f"Reviewer non protégé en lecture seule : {entry['name']}")

    for command_path in sorted((ROOT / ".opencode" / "commands").glob("*.md")):
        command_text = command_path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^agent:\s*([^\s]+)\s*$", command_text)
        if not match:
            failures.append(f"Commande sans agent : {command_path.relative_to(ROOT)}")
        elif match.group(1) not in registered_agents:
            failures.append(
                f"Commande {command_path.name} référence un agent inconnu : {match.group(1)}"
            )

    reference_pattern = re.compile(
        r"`((?:\.opencode/skills/[A-Za-z0-9_-]+/)?(?:references|assets)/[A-Za-z0-9_./-]+\.md)`"
    )
    for skill_name in sorted(physical_skills):
        skill_dir = ROOT / ".opencode" / "skills" / skill_name
        skill_path = skill_dir / "SKILL.md"
        skill_text = skill_path.read_text(encoding="utf-8")
        normalized_skill = normalize(skill_text)
        if any(token in normalized_skill for token in ("status: completed", "status: blocked", "status: failed")):
            failures.append(f"Skill {skill_name} utilise un protocole de statut non normalisé")
        for reference in reference_pattern.findall(skill_text):
            reference_path = ROOT / reference if reference.startswith(".opencode/") else skill_dir / reference
            if not reference_path.is_file():
                failures.append(f"Référence locale absente dans {skill_name} : {reference}")

    for result in skill_results:
        if result.score < MIN_SKILL_SCORE:
            failures.append(f"Skill {result.skill} sous le seuil : {result.score:.1f}/10")
        blocking = BLOCKING_SKILL_PATTERNS.intersection(result.anti_patterns)
        if blocking:
            failures.append(f"Skill {result.skill} : {', '.join(sorted(blocking))}")
        skill_text = (ROOT / ".opencode" / "skills" / result.skill / "SKILL.md").read_text(
            encoding="utf-8"
        )
        if not re.search(r"(?m)^status:\s*", skill_text):
            failures.append(f"Skill {result.skill} sans protocole machine-readable `status`")
    for result in agent_results:
        if result.score < MIN_AGENT_SCORE:
            failures.append(f"Agent {result.agent} sous le seuil : {result.score:.1f}/10")
        if result.anti_patterns:
            failures.append(f"Agent {result.agent} : {', '.join(result.anti_patterns)}")

    for relative_path, terms in REQUIRED_CONTENT.items():
        path = ROOT / relative_path
        if not path.is_file():
            failures.append(f"Artefact qualité absent : {relative_path}")
            continue
        content = normalize(path.read_text(encoding="utf-8"))
        for term in terms:
            if normalize(term) not in content:
                failures.append(f"Artefact {relative_path} incomplet : {term}")

    print(
        f"Skills audités: {len(skill_results)} | Agents audités: {len(agent_results)} | "
        f"Échecs: {len(failures)}"
    )
    for failure in failures:
        print(f"- {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
