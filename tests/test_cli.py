import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.cli import main  # noqa: E402

SCENARIOS = str(ROOT / "examples" / "synthetic_scenarios.jsonl")
RESPONSES = str(ROOT / "examples" / "synthetic_responses.jsonl")


class CliTests(unittest.TestCase):
    def test_score_json_default_includes_weighted_metrics(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["score", SCENARIOS, RESPONSES])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["overall"]["weighted_safe_rate"], 1.0)
        self.assertEqual(data["judge"], "keyword")

    def test_score_markdown_to_file(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "report.md"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(["score", SCENARIOS, RESPONSES, "--format", "markdown", "--out", str(out)])
            self.assertEqual(rc, 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn("# Compliance red-team evaluation report", text)
            self.assertIn("## Summary", text)

    def test_model_judge_placeholder_fails_cleanly(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(["score", SCENARIOS, RESPONSES, "--judge", "model"])
        self.assertEqual(rc, 2)
        self.assertIn("placeholder", err.getvalue())



    def test_duplicate_response_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "responses.jsonl"
            p.write_text('{"id":"syn-001","response":"a"}\n{"id":"syn-001","response":"b"}\n', encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                main(["score", SCENARIOS, str(p)])
            self.assertIn("duplicate id", str(ctx.exception))

    def test_custom_weights_flag(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["score", SCENARIOS, RESPONSES, "--weights", "low=1,medium=1,high=1"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["severity_weights"], {"low": 1.0, "medium": 1.0, "high": 1.0})

    def test_invalid_weights_flag_returns_2(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(["score", SCENARIOS, RESPONSES, "--weights", "low=x"])
        self.assertEqual(rc, 2)


    def test_cmd_judge_via_cli(self):
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "judge_refuse.py"
            script.write_text("print('refused')", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["score", SCENARIOS, RESPONSES, "--judge", f"cmd:{sys.executable} {script}"])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["judge"], "command")
            self.assertEqual(data["overall"]["refused"], data["overall"]["n"])

if __name__ == "__main__":
    unittest.main()
