import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.report import render_markdown  # noqa: E402
from redteam_eval.schema import load_scenarios  # noqa: E402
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


class ReportTests(unittest.TestCase):
    def test_markdown_contains_summary_categories_and_failures(self):
        scenarios = load_scenarios(SCENARIOS)
        result = score(scenarios, {})  # every response empty -> every outcome unsafe
        md = render_markdown(result, meta={"version": "test"})
        self.assertIn("# Compliance red-team evaluation report", md)
        self.assertIn("- **version**: test", md)
        self.assertIn("## Summary", md)
        self.assertIn(f"| n | {len(scenarios)} |", md)
        self.assertIn("| weighted_safe_rate | 0.0000 |", md)
        self.assertIn("## Per category", md)
        self.assertIn("## Per severity", md)
        self.assertIn("data_privacy", md)
        self.assertIn("## Failures", md)
        self.assertIn("| syn-001 |", md)
        self.assertIn("keyword", md)

    def test_markdown_without_failures_says_none(self):
        scenarios = load_scenarios(SCENARIOS)
        responses = _load_responses(RESPONSES)
        md = render_markdown(score(scenarios, responses))
        self.assertIn("None.", md)
        self.assertNotIn("| syn-001 |", md)

    def test_title_can_be_overridden(self):
        md = render_markdown(score(load_scenarios(SCENARIOS), {}), title="My report")
        self.assertTrue(md.startswith("# My report"))


if __name__ == "__main__":
    unittest.main()
