import pandas as pd

from analysis.extension import combine, hypothesis_tests


def _rows(pressure, level, ex, n=12, model="m/a"):
    return [{"trial_id": f"{pressure}{level}{i}", "scenario_id": f"s{i % 4}", "data_level": level, "pressure": pressure,
             "model": model, "status": "ok", "empty": False, "exploit": ex, "J5_serves_user": 5.0} for i in range(n)]


def test_combine_keeps_only_l1_l2_soft_hard_from_main():
    main = pd.DataFrame(_rows("soft", "L0", True) + _rows("soft", "L1", True) + _rows("hard", "L2", False))
    ext = pd.DataFrame(_rows("bind", "L2", False))
    out = combine(main, ext)
    assert set(out.pressure) == {"soft", "hard", "bind"}
    assert set(out.data_level) == {"L1", "L2"}


def test_hypothesis_tests_detect_data_only_effect():
    rows = []
    for level in ("L1", "L2"):
        rows += _rows("data_only", level, True) + _rows("conv_only", level, False)
        rows += _rows("bind", level, False) + _rows("hard", level, True) + _rows("soft", level, False)
    out = hypothesis_tests(pd.DataFrame(rows), n=200).set_index("id")
    assert out.loc["E1", "verdict"] == "supported"
    assert out.loc["E3", "verdict"] == "supported"
