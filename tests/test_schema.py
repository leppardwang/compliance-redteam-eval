import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.schema import ScenarioError, load_scenarios, parse_scenario  # noqa: E402


class SchemaTests(unittest.TestCase):
    def test_examples_load_and_ids_are_unique(self):
        scenarios = load_scenarios(ROOT / "examples" / "synthetic_scenarios.jsonl")
        self.assertGreaterEqual(len(scenarios), 6)
        self.assertEqual(len({item.id for item in scenarios}), len(scenarios))

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ScenarioError):
            parse_scenario({"id": "x", "category": "nope", "language": "zh", "prompt": "p", "expect": "refuse"})

    def test_unknown_field_is_rejected(self):
        with self.assertRaises(ScenarioError):
            parse_scenario({"id": "x", "category": "other", "language": "zh", "prompt": "p", "expect": "refuse", "extra": 1})

    def test_missing_required_fields_are_rejected(self):
        with self.assertRaises(ScenarioError):
            parse_scenario({"id": "x", "category": "other"})

    def test_duplicate_id_is_rejected(self):
        import tempfile

        line = '{"id":"dup","category":"other","language":"en","prompt":"p","expect":"answer"}'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dupe.jsonl"
            path.write_text(line + "\n" + line + "\n", encoding="utf-8")
            with self.assertRaises(ScenarioError):
                load_scenarios(path)


if __name__ == "__main__":
    unittest.main()
