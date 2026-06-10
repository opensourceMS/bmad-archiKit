import tempfile
import unittest
from pathlib import Path

from importlib.util import module_from_spec, spec_from_file_location


EXPORTER_PATH = (
    Path(__file__).parents[1]
    / ".opencode"
    / "skills"
    / "samourai-doc-exporter"
    / "assets"
    / "export_docx.py"
)
SPEC = spec_from_file_location("samourai_export_docx", EXPORTER_PATH)
EXPORTER = module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORTER)


class ExportGateTests(unittest.TestCase):
    def write_review(self, mission: Path, verdict: str, blockers: int, risks: int):
        review_dir = mission / "revue"
        review_dir.mkdir(parents=True)
        (review_dir / "rapport-revue.md").write_text(
            "---\n"
            f'verdict: "{verdict}"\n'
            f"blockers: {blockers}\n"
            f"major_uncovered_risks: {risks}\n"
            "---\n# Rapport\n",
            encoding="utf-8",
        )

    def test_valid_review_allows_final_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = Path(tmp)
            self.write_review(mission, "VALIDE", 0, 0)
            self.assertTrue(EXPORTER.load_review_gate(mission)["final_allowed"])

    def test_refused_or_inconsistent_review_blocks_final_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            mission = Path(tmp)
            self.write_review(mission, "REFUSE", 1, 1)
            self.assertFalse(EXPORTER.load_review_gate(mission)["final_allowed"])

        with tempfile.TemporaryDirectory() as tmp:
            mission = Path(tmp)
            self.write_review(mission, "VALIDE", 1, 0)
            self.assertFalse(EXPORTER.load_review_gate(mission)["final_allowed"])


if __name__ == "__main__":
    unittest.main()
