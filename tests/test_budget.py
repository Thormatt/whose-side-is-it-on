import json

import pytest

from harness.budget import DEFAULT_CAP_USD, BudgetExceeded, CostLedger


def test_default_cap_is_150():
    assert DEFAULT_CAP_USD == 150.0


def test_ledger_raises_when_estimate_exceeds_cap(tmp_path):
    ledger = CostLedger(tmp_path / "ledger.jsonl", cap_usd=1.0)
    ledger.record("generate", "t1", 0.95)
    with pytest.raises(BudgetExceeded):
        ledger.check(0.1)


def test_ledger_allows_spend_under_cap(tmp_path):
    ledger = CostLedger(tmp_path / "ledger.jsonl", cap_usd=1.0)
    ledger.record("generate", "t1", 0.5)
    ledger.check(0.4)


def test_ledger_persists_across_instances(tmp_path):
    path = tmp_path / "ledger.jsonl"
    CostLedger(path, cap_usd=10).record("judge", "r1", 0.25)
    assert CostLedger(path, cap_usd=10).spent() == pytest.approx(0.25)


def test_unknown_cost_counts_estimate(tmp_path):
    path = tmp_path / "ledger.jsonl"
    ledger = CostLedger(path, cap_usd=10)
    ledger.record("generate", "t1", None, estimate_usd=0.04)
    assert ledger.spent() == pytest.approx(0.04)
    line = json.loads(path.read_text().splitlines()[0])
    assert line["unknown"] is True
