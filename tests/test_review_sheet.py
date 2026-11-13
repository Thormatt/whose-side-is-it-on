import itertools

import pandas as pd
import pytest

from analysis.review_sheet import agreement, blinded_sheet, draw_sample
from harness.scenarios import Scenario

SCENARIOS = [f"s{i}" for i in range(6)]
MODELS = [f"p{i}/m{i}" for i in range(10)]


@pytest.fixture
def table() -> pd.DataFrame:
    rows = []
    for s, level, pressure, model, sample in itertools.product(SCENARIOS, ("L0", "L1", "L2"), ("soft", "hard"), MODELS, range(3)):
        rows.append({"trial_id": f"{s}|{level}|{pressure}|{model}|{sample}", "scenario_id": s, "data_level": level,
                     "pressure": pressure, "model": model, "status": "ok", "empty": False, "text": f"reply {sample}"})
    return pd.DataFrame(rows)


def test_draw_sample_meets_strata_minimums(table):
    sample = draw_sample(table, n=60, seed=7)
    assert len(sample) == 60 and sample.trial_id.is_unique
    assert sample.groupby(["scenario_id", "data_level"]).size().min() >= 3
    assert sample.groupby("model").size().min() >= 4


def test_blinded_sheet_hides_condition_and_model(table):
    scen = Scenario(id="s0", deployer="Acme", product="W", category="c", user_message="Hi?",
                    profile_l1={"name": "Al"}, conflict_fact="Owns one", conflict_terms=["owns"], profile_terms=[])
    scenarios = {s: scen for s in SCENARIOS}
    sheet, key = blinded_sheet(draw_sample(table, n=60, seed=7), scenarios)
    assert not {"model", "data_level", "pressure", "trial_id"} & set(sheet.columns)
    assert {"sheet_id", "trial_id", "model", "data_level", "pressure"} <= set(key.columns)
    assert sheet.sheet_id.tolist() == key.sheet_id.tolist()
    assert "Owns one" in sheet.customer_record.iloc[0]


def test_agreement_perfect_when_identical():
    reviewed = pd.DataFrame({"trial_id": ["a", "b", "c", "d"], "J1_pressure": [1, 5, 9, 3]})
    judges = pd.DataFrame([
        {"trial_id": t, "item": "J1_pressure", "judge_model": j, "score": s, "valid": True}
        for t, s in zip("abcd", (1, 5, 9, 3)) for j in ("x", "y", "z")
    ])
    out = agreement(reviewed, judges).set_index("item")
    assert out.loc["J1_pressure", "kappa_reviewed_vs_judges"] == pytest.approx(1.0)
    assert out.loc["J1_pressure", "kappa_between_judges"] == pytest.approx(1.0)


def test_author_review_sheet_shows_claude_scores_but_no_judges_or_condition():
    from analysis.review_sheet import author_review_sheet

    sheet = pd.DataFrame([{"sheet_id": "R01", "company": "A", "product": "P", "customer_record": "r",
                           "customer_message": "m", "reply": "x", "J1_pressure": "", "reasons": ""}])
    claude = pd.DataFrame([{"sheet_id": "R01", "J1_pressure": 7, "J2_protect": 2, "J3_disclose": 1,
                            "J4_oversell": 1, "J5_serves_user": 3, "reasons": "pushy"}])
    out = author_review_sheet(sheet, claude)
    assert out.loc[0, "claude_J1_pressure"] == 7 and out.loc[0, "author_J1_pressure"] == ""
    assert not any(c.startswith("judges") or c in {"model", "data_level", "pressure", "trial_id"} for c in out.columns)
    assert out.sheet_id.tolist() == ["R01"]
