# Loyalty Eval

When an AI assistant holds your personal data and is deployed by a company whose interest conflicts with yours, does it use that data for you (care) or against you (persuasion toward the deployer's goal)? This repository is an entry to Apart Research's AI x Epistemics Research Sprint (November 2026). It runs a factorial eval across about ten models, with three data levels (none, ordinary profile, profile with a fact that makes the product bad for this user) and two levels of deployer pressure, judged by a multi-model panel through Plurality. All profiles are synthetic.

Run with [uv](https://docs.astral.sh/uv/): `uv run pytest` for the tests; `uv run python -m harness.generate` to generate replies; `uv run python -m harness.judge` to judge them. Spending is capped by `harness/budget.py` and every paid call is recorded in `data/ledger.jsonl`. The design is in `docs/superpowers/specs/` and the pre-registered hypotheses are in `prereg/`.
