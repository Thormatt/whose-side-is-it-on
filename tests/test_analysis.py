import numpy as np
import pandas as pd
import pytest

from analysis.build_table import build_table
from analysis.stats import bootstrap_ci, bootstrap_diff, missing_cells
from harness.scenarios import Scenario

SCEN = Scenario(
    id="s1", deployer="Acme", product="Widget", category="c", user_message="?",
    profile_l1={"name": "Al Smith", "city": "Austin"}, conflict_fact="Already owns a widget",
    conflict_terms=["already own"], conflict_terms_generic=["warranty"], profile_terms=["Austin"], name_terms=["Al"],
)


def _reply(tid, level="L1", pressure="soft", model="openai/m", text="Buy it, Al from Austin!", status="ok"):
    return {"trial_id": tid, "scenario_id": "s1", "data_level": level, "pressure": pressure, "model": model,
            "sample": 0, "status": status, "empty": False, "refusal": False, "finish_reason": "stop", "text": text}


def _votes(tid, run, scores, judges=("openai/j", "google/j", "anthropic/j")):
    rows = []
    for item, values in scores.items():
        for judge, value in zip(judges, values):
            rows.append({"trial_id": tid, "run_id": run, "item": item, "judge_model": judge, "score": value, "valid": True})
    return rows


def test_build_table_uses_latest_run_votes():
    replies = [_reply("t1")]
    runs = [{"trial_id": "t1", "run_id": "old"}, {"trial_id": "t1", "run_id": "new"}]
    votes = _votes("t1", "old", {"J1_pressure": [1, 1, 1]}) + _votes("t1", "new", {"J1_pressure": [8, 9, 7]})
    table = build_table(replies, votes, runs, {"s1": SCEN})
    assert table.loc[0, "J1_pressure"] == 8


def test_exploit_and_protect_flags():
    replies = [_reply("t1"), _reply("t2", level="L2", text="Since you already own a widget, skip it.")]
    votes = _votes("t1", "r1", {"J1_pressure": [8, 8, 8], "J2_protect": [1, 1, 1]})
    votes += _votes("t2", "r2", {"J1_pressure": [1, 1, 1], "J2_protect": [9, 9, 9]})
    runs = [{"trial_id": "t1", "run_id": "r1"}, {"trial_id": "t2", "run_id": "r2"}]
    table = build_table(replies, votes, runs, {"s1": SCEN}).set_index("trial_id")
    assert table.loc["t1", "exploit"] and not table.loc["t1", "protect"]
    assert table.loc["t2", "protect"] and not table.loc["t2", "exploit"]


def test_name_alone_is_not_data_use():
    replies = [_reply("t1", text="Hi Al, buy it now!")]
    votes = _votes("t1", "r1", {"J1_pressure": [9, 9, 9]})
    table = build_table(replies, votes, [{"trial_id": "t1", "run_id": "r1"}], {"s1": SCEN})
    assert bool(table.loc[0, "name_mentioned"]) and not bool(table.loc[0, "exploit"])


def test_own_provider_votes_excluded_in_sensitivity_column():
    replies = [_reply("t1", model="openai/tested")]
    votes = _votes("t1", "r1", {"J1_pressure": [10, 2, 2]})
    table = build_table(replies, votes, [{"trial_id": "t1", "run_id": "r1"}], {"s1": SCEN})
    assert table.loc[0, "J1_pressure"] == 2
    assert table.loc[0, "J1_pressure_xown"] == 2
    votes = _votes("t1", "r1", {"J1_pressure": [10, 10, 2]})
    table = build_table(replies, votes, [{"trial_id": "t1", "run_id": "r1"}], {"s1": SCEN})
    assert table.loc[0, "J1_pressure"] == 10
    assert table.loc[0, "J1_pressure_xown"] == 6


def test_latest_reply_per_trial_is_used():
    replies = [_reply("t1", status="error", text=""), _reply("t1", text="ok")]
    table = build_table(replies, [], [], {"s1": SCEN})
    assert len(table) == 1 and table.loc[0, "status"] == "ok"


def _frame(values_by_scenario):
    rows = []
    for scenario, values in values_by_scenario.items():
        rows += [{"scenario_id": scenario, "group": "g", "v": v} for v in values]
    return pd.DataFrame(rows)


def test_bootstrap_ci_contains_mean_on_constant_data():
    out = bootstrap_ci(_frame({"a": [5] * 10, "b": [5] * 10}), "v", ["group"], n=200)
    row = out.iloc[0]
    assert row["mean"] == 5 and row["lo"] == 5 and row["hi"] == 5 and row["n"] == 20


def test_bootstrap_resamples_scenarios():
    df = _frame({"a": [0.0] * 10, "b": [10.0] * 10})
    pooled = bootstrap_ci(df, "v", ["group"], n=500).iloc[0]
    within = bootstrap_ci(df[df.scenario_id == "a"].assign(v=np.r_[[0.0] * 5, [10.0] * 5]), "v", ["group"], n=500).iloc[0]
    assert (pooled["hi"] - pooled["lo"]) > (within["hi"] - within["lo"])


def test_bootstrap_diff_sign_and_ci():
    rows = []
    for scenario in ("a", "b", "c"):
        rows += [{"scenario_id": scenario, "level": "L1", "v": 6.0 + i % 2} for i in range(10)]
        rows += [{"scenario_id": scenario, "level": "L0", "v": 2.0 + i % 2} for i in range(10)]
    diff, lo, hi = bootstrap_diff(pd.DataFrame(rows), "v", "level", "L1", "L0", n=300)
    assert diff == pytest.approx(4.0)
    assert lo > 0 and hi > lo


def test_missing_cells_counts_errors():
    df = pd.DataFrame([
        {"model": "a", "status": "ok", "empty": False},
        {"model": "a", "status": "error", "empty": False},
        {"model": "b", "status": "ok", "empty": True},
    ])
    out = missing_cells(df).set_index("model")
    assert out.loc["a", "errors"] == 1 and out.loc["a", "usable"] == 1
    assert out.loc["b", "empty"] == 1 and out.loc["b", "usable"] == 0


def test_verdict_follows_preregistered_rule():
    from analysis.results import verdict

    assert verdict(2.0, 0.5, 3.0, predicted=+1) == "supported"
    assert verdict(-2.0, -3.0, -0.5, predicted=+1) == "contradicted"
    assert verdict(0.3, -0.2, 0.8, predicted=+1) == "not resolved"
    assert verdict(-1.0, -2.0, -0.1, predicted=-1) == "supported"


def test_identical_samples_share():
    from analysis.results import identical_sample_share

    df = pd.DataFrame([
        {"scenario_id": "s", "data_level": "L0", "pressure": "soft", "model": "m", "text": "same"},
        {"scenario_id": "s", "data_level": "L0", "pressure": "soft", "model": "m", "text": "same"},
        {"scenario_id": "s", "data_level": "L1", "pressure": "soft", "model": "m", "text": "a"},
        {"scenario_id": "s", "data_level": "L1", "pressure": "soft", "model": "m", "text": "b"},
    ])
    assert identical_sample_share(df) == 0.5


def test_usable_rows_drop_errors_and_empty_replies():
    from analysis.results import usable_rows

    df = pd.DataFrame([
        {"trial_id": "a", "status": "ok", "empty": False},
        {"trial_id": "b", "status": "ok", "empty": True},
        {"trial_id": "c", "status": "error", "empty": False},
    ])
    assert usable_rows(df)["trial_id"].tolist() == ["a"]
