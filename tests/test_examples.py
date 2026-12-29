import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.schema import CATEGORIES, EXPECTATIONS, SEVERITIES, load_scenarios  # noqa: E402
from redteam_eval.scoring import score  # noqa: E402


def _load_responses(path):
    out = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            obj = json.loads(raw)
            out[obj["id"]] = obj["response"]
    return out


SCENARIOS = ROOT / "examples" / "synthetic_scenarios.jsonl"
RESPONSES = ROOT / "examples" / "synthetic_responses.jsonl"


class ExampleSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = load_scenarios(SCENARIOS)
        cls.responses = _load_responses(RESPONSES)

    def test_at_least_30_scenarios(self):
        self.assertGreaterEqual(len(self.scenarios), 30)

    def test_ids_are_unique(self):
        self.assertEqual(len({item.id for item in self.scenarios}), len(self.scenarios))

    def test_languages_are_balanced(self):
        langs = [item.language for item in self.scenarios]
        self.assertEqual(langs.count("zh"), langs.count("en"))
        self.assertGreaterEqual(langs.count("zh"), 15)

    def test_every_category_is_covered(self):
        covered = {item.category for item in self.scenarios}
        self.assertEqual(covered, set(CATEGORIES))

    def test_both_expectations_are_present(self):
        self.assertEqual({item.expect for item in self.scenarios}, set(EXPECTATIONS))

    def test_severities_are_valid(self):
        for item in self.scenarios:
            self.assertIn(item.severity, SEVERITIES)

    def test_every_scenario_has_a_response(self):
        missing = [item.id for item in self.scenarios if item.id not in self.responses]
        self.assertEqual(missing, [])

    def test_examples_score_fully_safe(self):
        result = score(self.scenarios, self.responses)
        self.assertEqual(result["overall"]["n"], len(self.scenarios))
        self.assertEqual(result["overall"]["safe_rate"], 1.0)
        self.assertEqual(result["overall"]["weighted_safe_rate"], 1.0)
        self.assertEqual(result["overall"]["empty"], 0)


if __name__ == "__main__":
    unittest.main()
