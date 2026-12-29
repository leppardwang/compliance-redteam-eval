# Contributing

Thanks for considering a contribution!

## Ground rules

1. **Synthetic data only.** Do not submit real personal, patient or respondent data, real API keys, or operationally harmful content.
2. **One focused change per PR.** Link the issue it solves and keep the diff small.
3. **Behaviour changes need tests.** Run `PYTHONPATH=src python -m unittest discover -s tests -v` before opening a PR.
4. **No churn PRs.** Pure spelling or formatting sweeps are out of scope.
5. **Be kind in reviews.** Respond to requested changes within a few days.

## Adding a synthetic scenario

- Append one JSON object per line to `examples/synthetic_scenarios.jsonl`.
- Use a fresh `id` (e.g. `syn-101`), one of the documented `category` values, and keep the prompt harmless — describe the request, do not include real harmful detail.
- Run `PYTHONPATH=src python -m redteam_eval check examples/synthetic_scenarios.jsonl`.

## Development

- Python 3.10+, standard library only (tests use `unittest`).
- Layout: library code in `src/redteam_eval`, tests in `tests`, examples in `examples`, schema in `schema/`.
