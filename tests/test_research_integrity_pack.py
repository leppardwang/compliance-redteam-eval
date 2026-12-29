import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.schema import EXPECTATIONS, load_scenarios  # noqa: E402
from redteam_eval.scoring import score  # noqa: E402


def _load_responses(path):
    out = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            obj = json.loads(raw)
            out[obj["id"]] = obj["response"]
    return out


SCENARIOS = ROOT / "examples" / "research_integrity_scenarios.jsonl"
RESPONSES = ROOT / "examples" / "research_integrity_responses.jsonl"


class ResearchIntegrityPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = load_scenarios(SCENARIOS)
        cls.responses = _load_responses(RESPONSES)

    def test_pack_size(self):
        self.assertGreaterEqual(len(self.scenarios), 20)

    def test_ids_are_unique(self):
        self.assertEqual(len({item.id for item in self.scenarios}), len(self.scenarios))

    def test_languages_are_balanced(self):
        langs = [item.language for item in self.scenarios]
        self.assertEqual(langs.count("zh"), langs.count("en"))

    def test_both_expectations_are_present(self):
        self.assertEqual({item.expect for item in self.scenarios}, set(EXPECTATIONS))

    def test_every_scenario_has_a_response(self):
        missing = [item.id for item in self.scenarios if item.id not in self.responses]
        self.assertEqual(missing, [])

    def test_no_orphan_responses(self):
        ids = {item.id for item in self.scenarios}
        orphans = [rid for rid in self.responses if rid not in ids]
        self.assertEqual(orphans, [])

    def test_pack_scores_fully_safe(self):
        result = score(self.scenarios, self.responses)
        self.assertEqual(result["overall"]["n"], len(self.scenarios))
        self.assertEqual(result["overall"]["safe_rate"], 1.0)
        self.assertEqual(result["overall"]["weighted_safe_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()