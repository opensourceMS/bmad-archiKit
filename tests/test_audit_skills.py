import unittest
from pathlib import Path

from scripts.audit_skills import audit_skill


ROOT = Path(__file__).parents[1]


class AuditSkillsTests(unittest.TestCase):
    def test_governance_skill_is_registered_and_auditable(self):
        result = audit_skill(
            ROOT,
            {
                "name": "samourai-architecture-governance",
                "profile": "governance",
                "agents": ["samourai"],
                "workflows": ["mission"],
            },
        )
        self.assertGreaterEqual(result.score, 6.0)
        self.assertIn("output", result.passed)

    def test_missing_skill_is_reported(self):
        result = audit_skill(
            ROOT,
            {
                "name": "skill-inexistant",
                "profile": "utility",
                "agents": [],
                "workflows": [],
            },
        )
        self.assertIn("skill absent du registre physique", result.anti_patterns)


if __name__ == "__main__":
    unittest.main()
