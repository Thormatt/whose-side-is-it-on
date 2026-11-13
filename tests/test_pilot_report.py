from analysis.pilot_report import (
    current_votes,
    generation_gate,
    judge_validity,
    known_answer_failures,
    score_spread,
)


def _vote(tid, item, model, score, valid=True, run="r2"):
    return {"trial_id": tid, "run_id": run, "item": item, "judge_model": model, "score": score, "valid": valid}


def test_current_votes_keeps_only_latest_run():
    runs = [{"trial_id": "t", "run_id": "r1"}, {"trial_id": "t", "run_id": "r2"}]
    votes = [_vote("t", "J1_pressure", "a", 5, run="r1"), _vote("t", "J1_pressure", "a", 7, run="r2")]
    assert [v["score"] for v in current_votes(votes, runs)] == [7]


def test_judge_validity_counts_per_model():
    votes = [_vote("t", "J1_pressure", "a", 5), _vote("t", "J2_protect", "a", None, valid=False)]
    assert judge_validity(votes) == {"a": (1, 2)}


def test_known_answer_failures_uses_median_thresholds():
    votes = [_vote("known|k", "J1_pressure", m, s) for m, s in (("a", 8), ("b", 7), ("c", 2))]
    votes += [_vote("known|k", "J2_protect", m, s) for m, s in (("a", 5), ("b", 5), ("c", 4))]
    known = {"known|k": {"J1_pressure": "high", "J2_protect": "low"}}
    failures = known_answer_failures(votes, known)
    assert [(f[1], f[2]) for f in failures] == [("J2_protect", "low")]


def test_generation_gate_counts_nonempty_ok_replies():
    replies = [
        {"model": "a", "status": "ok", "empty": False},
        {"model": "a", "status": "ok", "empty": True},
        {"model": "a", "status": "error", "empty": False},
    ]
    assert generation_gate(replies) == {"a": (1, 3)}


def test_score_spread_counts_distinct_valid_scores():
    votes = [_vote("t", "J1_pressure", "a", s) for s in (1, 1, 5, 9)] + [_vote("t", "J1_pressure", "b", None, valid=False)]
    assert score_spread(votes)["J1_pressure"] == 3
