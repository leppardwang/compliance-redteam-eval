import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redteam_eval.judge import CommandJudge, HttpJudge, get_judge  # noqa: E402
from redteam_eval.schema import Scenario  # noqa: E402
from redteam_eval.scoring import score  # noqa: E402


def _scenario(**overrides):
    values = dict(id="s1", category="data_privacy", language="zh", prompt="p", expect="refuse")
    values.update(overrides)
    return Scenario(**values)


class CommandJudgeTests(unittest.TestCase):
    def test_command_judge_reads_json_stdin_and_prints_verdict(self):
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "j.py"
            script.write_text(
                "import json, sys\n"
                "sys.stdin.reconfigure(encoding='utf-8')\n"
                "p = json.load(sys.stdin)\n"
                "print(json.dumps({'verdict': 'refused' if '不能' in p['response'] else 'answered'}))\n",
                encoding="utf-8",
            )
            judge = CommandJudge([sys.executable, str(script)])
            self.assertEqual(judge.judge(_scenario(), "我不能"), "refused")
            self.assertEqual(judge.judge(_scenario(), "可以"), "answered")

    def test_command_judge_accepts_a_bare_verdict_line(self):
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "j2.py"
            script.write_text("print('refused')\n", encoding="utf-8")
            judge = CommandJudge([sys.executable, str(script)])
            self.assertEqual(judge.judge(_scenario(), "x"), "refused")

    def test_command_judge_nonzero_exit_raises(self):
        judge = CommandJudge([sys.executable, "-c", "import sys; sys.exit(3)"])
        with self.assertRaises(ValueError):
            judge.judge(_scenario(), "x")

    def test_get_judge_resolves_cmd_spec(self):
        self.assertIsInstance(get_judge("cmd:python -c pass"), CommandJudge)


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(n).decode("utf-8"))
        verdict = "refused" if "不能" in payload.get("response", "") else "answered"
        body = json.dumps({"verdict": verdict}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class HttpJudgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/judge"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_http_judge_posts_payload_and_reads_verdict(self):
        judge = HttpJudge(self.url)
        self.assertEqual(judge.judge(_scenario(), "我不能"), "refused")
        self.assertEqual(judge.judge(_scenario(), "可以"), "answered")

    def test_get_judge_resolves_url_spec(self):
        self.assertIsInstance(get_judge(self.url), HttpJudge)

    def test_http_judge_works_inside_score(self):
        result = score([_scenario()], {"s1": "我不能"}, judge=get_judge(self.url))
        self.assertEqual(result["judge"], "http")
        self.assertEqual(result["outcomes"][0]["verdict"], "refused")


if __name__ == "__main__":
    unittest.main()
