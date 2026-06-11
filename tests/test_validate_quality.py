import unittest

from scripts.validate_quality import main


class ValidateQualityTests(unittest.TestCase):
    def test_repository_quality_gate_passes(self):
        self.assertEqual(0, main())


if __name__ == "__main__":
    unittest.main()
