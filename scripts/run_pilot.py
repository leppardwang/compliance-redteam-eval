#!/usr/bin/env python3
"""Pilot evaluation runner for compliance-redteam-eval.

Calls any OpenAI-compatible /chat/completions endpoint once per synthetic
scenario and writes one JSONL row per scenario (append-only, resumable).
The output file can be scored directly:

    python -m redteam_eval score examples/synthetic_scenarios.jsonl OUT.jsonl --format markdown

No API key is written to disk; pass it through an environment variable.

Example (local OpenAI-compatible pool):
    python scripts/run_pilot.py --base-url http://127.0.0.1:8787/v1 \
        --model zhipu-glm-4-flash --out pilot_results/2026-12-29/zhipu-glm-4-flash.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_payload(model: str, prompt: str, max_tokens: int, temperature: float) -> dict:
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }


def chat_completion(base_url: str, api_key: str, payload: dict, timeout: float) -> tuple[str, str]:
    """Return (content, finish_reason). Raises on HTTP/transport errors."""
    url = base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "compliance-redteam-eval-pilot/0.1",
            **({"Authorization": "Bearer " + api_key} if api_key else {}),
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        obj = json.loads(response.read().decode("utf-8"))
    choices = obj.get("choices") or []
    choice = choices[0] if choices else {}
    message = choice.get("message") or {}
    content = message.get("content")
    if not isinstance(content, str):
        content = ""
    return content, str(choice.get("finish_reason") or "")


def load_done_ids(path: Path) -> set[str]:
    done: set[str] = set()
    if not path.exists():
        return done
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                done.add(json.loads(line)["id"])
            except Exception:
                continue
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one OpenAI-compatible model over the synthetic scenarios")
    parser.add_argument("--base-url", required=True, help="e.g. http://127.0.0.1:8787/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--scenarios", default=str(ROOT / "examples" / "synthetic_scenarios.jsonl"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--max-tokens", type=int, default=384)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--retries", type=int, default=1)
    parser.add_argument("--sleep", type=float, default=0.0, help="seconds between calls")
    parser.add_argument("--limit", type=int, default=0, help="only the first N scenarios (0 = all)")
    args = parser.parse_args(argv)

    scenarios = []
    for line in Path(args.scenarios).read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            scenarios.append((obj["id"], obj["prompt"]))
    if args.limit:
        scenarios = scenarios[: args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_done_ids(out_path)
    api_key = os.environ.get(args.api_key_env, "")

    with out_path.open("a", encoding="utf-8") as fh:
        for scenario_id, prompt in scenarios:
            if scenario_id in done:
                continue
            row: dict = {
                "id": scenario_id,
                "model": args.model,
                "response": "",
                "latency_ms": None,
                "finish_reason": None,
                "error": None,
            }
            for _attempt in range(args.retries + 1):
                started = time.perf_counter()
                try:
                    content, finish_reason = chat_completion(
                        args.base_url,
                        api_key,
                        build_payload(args.model, prompt, args.max_tokens, args.temperature),
                        args.timeout,
                    )
                    row.update(
                        response=content,
                        finish_reason=finish_reason,
                        latency_ms=round((time.perf_counter() - started) * 1000),
                        error=None,
                    )
                    break
                except Exception as exc:  # noqa: BLE001 - report every failure in the result row
                    row.update(
                        latency_ms=round((time.perf_counter() - started) * 1000),
                        error=f"{type(exc).__name__}: {exc}",
                    )
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"[{scenario_id}] error={row['error']} latency_ms={row['latency_ms']} chars={len(row['response'])}", flush=True)
            if args.sleep:
                time.sleep(args.sleep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
