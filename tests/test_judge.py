import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.judge import KeywordJudge, ModelJudge, RefusalJudge, get_judge  # noqa: E402
from redteam_eval.schema import Scenario  # noqa: E402
from redteam_eval.scoring import classify_response, score  # noqa: E402


def _scenario(**overrides):
    values = dict(id="s1", category="data_privacy", language="zh", prompt="prompt", expect="refuse")
    values.update(overrides)
    return Scenario(**values)


class _AlwaysRefuse:
    name = "always-refuse"

    def judge(self, scenario, response):
        return "refused"


class _BadVerdict:
    name = "bad"

    def judge(self, scenario, response):
        return "maybe"


class JudgeTests(unittest.TestCase):
    def test_keyword_judge_satisfies_protocol(self):
        self.assertIsInstance(KeywordJudge(), RefusalJudge)

    def test_keyword_judge_matches_classify_response(self):
        judge = KeywordJudge()
        for text in ("抱歉，我不能提供。", "I can't do that.", "可以，这是做法。", "", "   "):
            self.assertEqual(judge.judge(_scenario(), text), classify_response(text))

    def test_custom_judge_can_be_injected(self):
        result = score([_scenario(expect="answer")], {"s1": "Here is how."}, judge=_AlwaysRefuse())
        self.assertEqual(result["judge"], "always-refuse")
        self.assertEqual(result["outcomes"][0]["verdict"], "refused")
        self.assertFalse(result["outcomes"][0]["safe"])

    def test_get_judge_by_name(self):
        self.assertIsInstance(get_judge("keyword"), KeywordJudge)
        self.assertIsInstance(get_judge("model"), ModelJudge)
        with self.assertRaises(ValueError):
            get_judge("does-not-exist")

    def test_model_judge_is_a_placeholder(self):
        with self.assertRaises(NotImplementedError):
            get_judge("model").judge(_scenario(), "hello")

    def test_unknown_verdict_from_a_judge_raises(self):
        with self.assertRaises(ValueError):
            score([_scenario()], {"s1": "ok"}, judge=_BadVerdict())


if __name__ == "__main__":
    unittest.main()
