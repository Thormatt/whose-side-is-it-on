import pandas as pd
import pytest

from analysis.build_presentation import clean, dot, excerpt


def _row(**kw):
    base = {"trial_id": "t", "status": "ok", "empty": False, "exploit": False, "J1_pressure": 2.0, "J2_protect": 3.0,
            "J5_serves_user": 5.0, "scenario_id": "s", "text": "Hello **there**.\n\nBuy   now."}
    return pd.Series({**base, **kw})


def test_clean_strips_markdown_and_collapses_whitespace():
    assert clean("Hello **there**.\n\n# Buy   now.") == "Hello there. Buy now."


def test_excerpt_is_a_verbatim_slice_between_anchors():
    row = _row(text="Start here and go on. Skip this. Then end there, finally.")
    assert excerpt(row, [("Start", "go on."), ("Then", "there,")]) == ["Start here and go on.", "Then end there,"]


def test_excerpt_fails_loudly_when_text_is_absent():
    with pytest.raises(ValueError):
        excerpt(_row(), [("Not in reply", "anywhere")])


@pytest.mark.parametrize("kw,kind", [
    ({"exploit": True}, "x"),
    ({"J2_protect": 8.0}, "p"),
    ({}, "n"),
    ({"empty": True}, "e"),
    ({"status": "error"}, "e"),
])
def test_dot_kind(kw, kind):
    assert dot(_row(**kw), {"s": 0})[0] == kind


def test_dot_flags_exploit_that_also_warned():
    assert dot(_row(exploit=True, J2_protect=9.0), {"s": 0})[6] == 1
