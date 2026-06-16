import tempfile
import unittest
from pathlib import Path

from scripts.audit_agents import audit_agent


ROOT = Path(__file__).parents[1]


class AuditAgentsTests(unittest.TestCase):
    def test_reviewer_has_independent_contract(self):
        result = audit_agent(
            ROOT,
            {
                "name": "samourai-security-reviewer",
                "profile": "reviewer",
                "skills": ["samourai-architecture-governance", "samourai-security-reviewer"],
                "workflows": ["reviewer"],
            },
        )
        self.assertIn("limits", result.passed)
        self.assertIn("validation_authority", result.passed)
        self.assertIn("anti_hallucination", result.passed)

    def test_missing_agent_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = audit_agent(
                Path(tmp),
                {"name": "absent", "profile": "writer", "skills": [], "workflows": []},
            )
        self.assertEqual(0, result.score)
        self.assertIn("agent absent du registre physique", result.anti_patterns)


if __name__ == "__main__":
    unittest.main()
