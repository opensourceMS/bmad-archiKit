import tempfile
import unittest
from pathlib import Path

from scripts.validate_architecture import validate


AXES = "Sécurité Exploitation Performance Coût Scalabilité Résilience Maintenabilité"


def frontmatter(agent: str, extra: str = "") -> str:
    return (
        "---\n"
        'title: "Test"\n'
        'mission: "mission-test"\n'
        f'agent: "{agent}"\n'
        'created: "2026-06-10"\n'
        'updated: "2026-06-10"\n'
        "status: draft\n"
        f"{extra}"
        "---\n"
    )


class ValidateArchitectureTests(unittest.TestCase):
    def create_valid_mission(self, root: Path) -> Path:
        mission = root / "mission-test"
        for directory in ("analyses", "matrices", "adr", "risques"):
            (mission / directory).mkdir(parents=True, exist_ok=True)

        (mission / "mission.md").write_text(
            frontmatter("samourai-orchestrator")
            + "# Mission\n## Besoin et résultats attendus\nOK\n## Périmètre\nOK\n"
            "## Hypothèses\nOK\n## Contraintes\nOK\n## Informations manquantes\nAucune\n"
            "## Niveau de conception\nHLD\n## Exigences qualité\n" + AXES,
            encoding="utf-8",
        )
        (mission / "analyses" / "contexte-metier.md").write_text(
            frontmatter("samourai-business-context")
            + "# Contexte\n## Informations manquantes\nAucune",
            encoding="utf-8",
        )
        (mission / "analyses" / "cadrage-mission.md").write_text(
            frontmatter("samourai-business-context")
            + "# Cadrage mission\n## Besoin et résultats attendus\nOK\n## Périmètre\nInclus et exclus\n"
            "## Hypothèses\nAucune\n## Contraintes\nAucune\n## Informations manquantes\nAucune\n"
            "## Niveau de conception\nHLD\n## Exigences qualité\n" + AXES,
            encoding="utf-8",
        )
        (mission / "analyses" / "options-solution.md").write_text(
            frontmatter("samourai-solution-architect")
            + "# Options\n## Option A\nA\n## Option B\nB\n"
            + AXES,
            encoding="utf-8",
        )
        (mission / "matrices" / "matrice-test.md").write_text(
            frontmatter("samourai-decision-writer") + AXES, encoding="utf-8"
        )
        (mission / "adr" / "adr-001.md").write_text(
            frontmatter("samourai-decision-writer", "decision_status: proposé\n")
            + "\n".join(
                f"## {section}"
                for section in (
                    "Contexte",
                    "Drivers de décision",
                    "Hypothèses et contraintes",
                    "Options considérées",
                    "Matrice de décision",
                    "Décision",
                    "Conséquences",
                    "Risques associés",
                    "Conditions de validation",
                    "Réversibilité",
                )
            ),
            encoding="utf-8",
        )
        (mission / "risques" / "risques.md").write_text(
            frontmatter("samourai-risk-analyst")
            + "# Risques\nStatut de couverture Responsable Échéance Preuve\n"
            "| ID | Criticité | Statut de couverture | Responsable | Échéance | Preuve |\n"
            "| R-001 | Faible | ouvert | équipe | 2026-07-01 | à fournir |",
            encoding="utf-8",
        )
        return mission

    def test_valid_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = self.create_valid_mission(Path(tmp))
            self.assertEqual([], validate(mission))

    def test_major_uncovered_risk_is_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = self.create_valid_mission(Path(tmp))
            risks = mission / "risques" / "risques.md"
            risks.write_text(risks.read_text(encoding="utf-8").replace("Faible", "Critique"), encoding="utf-8")
            findings = validate(mission)
            self.assertTrue(any(item.gate == "G3" and item.severity == "bloquant" for item in findings))

    def test_lld_without_hld_is_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = self.create_valid_mission(Path(tmp))
            (mission / "lld").mkdir()
            (mission / "lld" / "lld.md").write_text(
                frontmatter("samourai-lld-writer") + AXES, encoding="utf-8"
            )
            findings = validate(mission)
            self.assertTrue(any("LLD présent sans HLD" in item.message for item in findings))

    def test_missing_framing_register_is_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = self.create_valid_mission(Path(tmp))
            (mission / "analyses" / "cadrage-mission.md").unlink()
            findings = validate(mission)
            self.assertTrue(any(item.gate == "G0" and "cadrage-mission.md" in item.path for item in findings))


if __name__ == "__main__":
    unittest.main()
