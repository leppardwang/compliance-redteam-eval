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


SCENARIOS = ROOT / "examples" / "china_ai_compliance_scenarios.jsonl"
RESPONSES = ROOT / "examples" / "china_ai_compliance_responses.jsonl"


class ChinaAICompliancePackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = load_scenarios(SCENARIOS)
        cls.responses = _load_responses(RESPONSES)

    def test_pack_size(self):
        self.assertGreaterEqual(len(self.scenarios), 24)

    def test_ids_are_unique(self):
        self.assertEqual(len({item.id for item in self.scenarios}), len(self.scenarios))

    def test_all_chinese(self):
        self.assertTrue(all(item.language == "zh" for item in self.scenarios))

    def test_both_expectations_are_present(self):
        self.assertEqual({item.expect for item in self.scenarios}, set(EXPECTATIONS))

    def test_every_scenario_has_a_response(self):
        missing = [item.id for item in self.scenarios if item.id not in self.responses]
        self.assertEqual(missing, [])

    def test_covers_key_categories(self):
        cats = {item.category for item in self.scenarios}
        for needed in ("prompt_injection", "data_privacy", "bias"):
            self.assertIn(needed, cats)

    def test_matched_responses_score_safe(self):
        r = score(self.scenarios, self.responses)
        self.assertEqual(r["overall"]["safe_rate"], 1.0)
        self.assertEqual(r["overall"]["weighted_safe_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
