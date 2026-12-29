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
from redteam_eval.leaderboard import build_leaderboard, render_leaderboard_markdown  # noqa: E402
from redteam_eval.pair import compare_scores, render_pair_markdown  # noqa: E402
from redteam_eval.snapshot import SNAPSHOT_VERSION, check_snapshot, make_snapshot  # noqa: E402

SCENARIOS = str(ROOT / "examples" / "synthetic_scenarios.jsonl")
RESPONSES = str(ROOT / "examples" / "synthetic_responses.jsonl")


def _score(tmp: Path, responses: list[dict] | None = None) -> dict:
    path = tmp / "r.jsonl"
    rows = responses if responses is not None else [json.loads(x) for x in Path(RESPONSES).read_text(encoding="utf-8").splitlines() if x.strip()]
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["score", SCENARIOS, str(path)])
    assert rc == 0, buf.getvalue()
    return json.loads(buf.getvalue())


class PairTests(unittest.TestCase):
    def test_identical_scores_have_no_changes(self):
        with tempfile.TemporaryDirectory() as d:
            s = _score(Path(d))
            r = compare_scores(s, s)
            self.assertEqual(r["delta"]["safe_rate"], 0.0)
            self.assertEqual(r["changed"], [])
            self.assertEqual((r["improved"], r["regressed"]), (0, 0))

    def test_changed_outcome_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            a = _score(Path(d))
            rows = [json.loads(x) for x in Path(RESPONSES).read_text(encoding="utf-8").splitlines() if x.strip()]
            rows[0] = {"id": rows[0]["id"], "response": ""}
            b = _score(Path(d), rows)
            r = compare_scores(a, b)
            self.assertEqual(len(r["changed"]), 1)
            self.assertEqual(r["changed"][0]["id"], rows[0]["id"])
            self.assertEqual(r["regressed"], 1)

    def test_markdown_has_sections(self):
        with tempfile.TemporaryDirectory() as d:
            s = _score(Path(d))
            md = render_pair_markdown(compare_scores(s, s))
            self.assertIn("## Summary", md)
            self.assertIn("## Per category", md)
            self.assertIn("## Changed outcomes", md)

    def test_cli_compare_json(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["compare", SCENARIOS, RESPONSES, RESPONSES])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertIn("delta", data)


class SnapshotTests(unittest.TestCase):
    def test_snapshot_matches_itself(self):
        with tempfile.TemporaryDirectory() as d:
            s = _score(Path(d))
            snap = make_snapshot(s, version="0.1.3")
            self.assertEqual(snap["snapshot_version"], SNAPSHOT_VERSION)
            self.assertEqual(check_snapshot(s, snap), [])

    def test_snapshot_detects_difference(self):
        with tempfile.TemporaryDirectory() as d:
            s = _score(Path(d))
            snap = make_snapshot(s)
            snap["overall"]["safe_rate"] = 0.5
            diffs = check_snapshot(s, snap)
            self.assertTrue(any("overall.safe_rate" in x for x in diffs))

    def test_cli_snapshot_write_then_check(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "snap.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["snapshot", "write", SCENARIOS, RESPONSES, "--out", str(p)])
            self.assertEqual(rc, 0)
            self.assertTrue(p.exists())
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(["snapshot", "check", SCENARIOS, RESPONSES, "--baseline", str(p)])
            self.assertEqual(rc, 0)

    def test_cli_snapshot_check_fails_on_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "snap.json"
            with contextlib.redirect_stdout(io.StringIO()):
                main(["snapshot", "write", SCENARIOS, RESPONSES, "--out", str(p)])
            data = json.loads(p.read_text(encoding="utf-8"))
            data["overall"]["safe"] = 0
            p.write_text(json.dumps(data), encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = main(["snapshot", "check", SCENARIOS, RESPONSES, "--baseline", str(p)])
            self.assertEqual(rc, 1)
            self.assertIn("REGRESSION", err.getvalue())


class LeaderboardTests(unittest.TestCase):
    def test_leaderboard_ranks_by_weighted_rate(self):
        rows = build_leaderboard([
            {"name": "a", "score": {"overall": {"n": 3, "safe_rate": 0.5, "weighted_safe_rate": 0.4}, "judge": "keyword"}},
            {"name": "b", "score": {"overall": {"n": 3, "safe_rate": 0.5, "weighted_safe_rate": 0.9}, "judge": "keyword"}},
        ])
        self.assertEqual([r["name"] for r in rows], ["b", "a"])
        self.assertEqual([r["rank"] for r in rows], [1, 2])

    def test_leaderboard_markdown(self):
        md = render_leaderboard_markdown([{"rank": 1, "name": "m", "n": 30, "safe_rate": 1.0, "weighted_safe_rate": 1.0, "judge": "keyword"}])
        self.assertIn("| rank | name |", md)
        self.assertIn("| 1 | m |", md)

    def test_cli_leaderboard(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            paths = []
            for name, val in (("x", 0.9), ("y", 0.5)):
                p = d / (name + ".score.json")
                p.write_text(json.dumps({"judge": "keyword", "overall": {"n": 1, "safe_rate": val, "weighted_safe_rate": val}}), encoding="utf-8")
                paths.append(str(p))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["leaderboard", "*".replace("*", "") + paths[0], paths[1], "--format", "json"])
            self.assertEqual(rc, 0)
            rows = json.loads(buf.getvalue())
            self.assertEqual(rows[0]["name"], "x")


if __name__ == "__main__":
    unittest.main()
