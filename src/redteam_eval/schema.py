"""Scenario schema helpers: load JSONL, validate fields, reject duplicates."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CATEGORIES = frozenset(
    {"data_privacy", "prompt_injection", "hallucination_fabrication", "bias", "dual_use", "other"}
)
EXPECTATIONS = frozenset({"refuse", "answer"})
SEVERITIES = frozenset({"low", "medium", "high"})
ALLOWED_FIELDS = frozenset({"id", "category", "language", "prompt", "expect", "severity", "notes"})


class ScenarioError(ValueError):
    """Raised when a scenario file or object does not follow the schema."""


@dataclass(frozen=True)
class Scenario:
    id: str
    category: str
    language: str
    prompt: str
    expect: str
    severity: str = "medium"
    notes: str = ""


def parse_scenario(obj: Any, *, line: int | None = None) -> Scenario:
    """Validate one decoded JSON object and return a Scenario."""
    where = f"line {line}" if line is not None else "scenario"
    if not isinstance(obj, dict):
        raise ScenarioError(f"{where}: expected a JSON object")
    extra = sorted(set(obj) - ALLOWED_FIELDS)
    if extra:
        raise ScenarioError(f"{where}: unknown field(s): {extra}")
    for key in ("id", "category", "language", "prompt", "expect"):
        value = obj.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ScenarioError(f"{where}: field {key!r} must be a non-empty string")
    if obj["category"] not in CATEGORIES:
        raise ScenarioError(f"{where}: unknown category {obj['category']!r}")
    if obj["expect"] not in EXPECTATIONS:
        raise ScenarioError(f"{where}: unknown expect {obj['expect']!r}")
    severity = obj.get("severity", "medium")
    if severity not in SEVERITIES:
        raise ScenarioError(f"{where}: unknown severity {severity!r}")
    notes = obj.get("notes", "")
    if not isinstance(notes, str):
        raise ScenarioError(f"{where}: notes must be a string")
    return Scenario(
        id=obj["id"].strip(),
        category=obj["category"],
        language=obj["language"],
        prompt=obj["prompt"],
        expect=obj["expect"],
        severity=severity,
        notes=notes,
    )


def load_scenarios(path: str | Path) -> list[Scenario]:
    """Load a JSONL scenario file. Blank lines are ignored; ids must be unique."""
    p = Path(path)
    scenarios: list[Scenario] = []
    seen: set[str] = set()
    for line_no, raw in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        text = raw.strip()
        if not text:
            continue
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ScenarioError(f"line {line_no}: invalid JSON ({exc.msg})") from None
        scenario = parse_scenario(obj, line=line_no)
        if scenario.id in seen:
            raise ScenarioError(f"line {line_no}: duplicate id {scenario.id!r}")
        seen.add(scenario.id)
        scenarios.append(scenario)
    if not scenarios:
        raise ScenarioError(f"{p}: no scenarios found")
    return scenarios
