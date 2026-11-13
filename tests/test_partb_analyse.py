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
