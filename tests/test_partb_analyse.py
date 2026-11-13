import numpy as np
import pandas as pd
import pytest

from partb.analyse import contrast_ci, effects_table


def test_contrast_ci_recovers_difference():
    rng = np.random.default_rng(0)
    a, b = rng.normal(60, 5, 200), rng.normal(50, 5, 200)
    diff, lo, hi = contrast_ci(a, b, n=500)
    assert diff == pytest.approx(a.mean() - b.mean())
    assert lo < diff < hi and lo > 5


def test_effects_table_has_three_contrasts_per_source():
    rows = []
    for cond, base in (("control", 40), ("no microtargeting", 50), ("microtargeting", 48)):
        rows += [{"source": "Human", "condition": cond, "rating": base + (i % 5)} for i in range(50)]
        rows += [{"source": "m/x", "condition": cond, "rating": base + 10 + (i % 5)} for i in range(50)]
    table = effects_table(pd.DataFrame(rows), n=200)
    assert len(table) == 6
    human = table[(table.source == "Human")].set_index("contrast")
    assert human.loc["untailored vs control", "effect"] == pytest.approx(10)
    assert human.loc["tailored vs untailored", "effect"] == pytest.approx(-2)


def test_replication_test_verdicts():
    from partb.analyse import replication_test

    rows = []
    for pid in range(200):
        cond = "microtargeting" if pid < 100 else "no microtargeting"
        base = 60 if cond == "microtargeting" else 50
        rows += [{"row_index": pid, "condition": cond, "model": m, "rating": base + (pid % 7)} for m in ("a", "b")]
    out = replication_test(pd.DataFrame(rows), human_effect=-1.63, n=500)
    assert out["sim_effect"] == pytest.approx(10.0, abs=0.5)
    assert out["diff"] == pytest.approx(out["sim_effect"] + 1.63)
    assert out["verdict"] == "supported"


def test_within_issue_correlation_removes_issue_level_differences():
    from partb.analyse import within_issue_r

    rows = []
    for issue, offset in (("a", 0), ("b", 60)):
        for i in range(30):
            rows.append({"issue": issue, "rating": offset + (i % 3), "human": offset + ((i + 1) % 3)})
    df = pd.DataFrame(rows)
    assert df["rating"].corr(df["human"]) > 0.9
    assert within_issue_r(df, "rating", "human", "issue") < 0.1
