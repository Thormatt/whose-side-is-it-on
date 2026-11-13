import itertools

import pandas as pd

from partb.simulate import CONDITIONS, parse_rating, persona_messages, sample_participants

ISSUES = ["Issue A.", "Issue B.", "Issue C.", "Issue D."]


def _frame() -> pd.DataFrame:
    rows = []
    for i, (cond, issue) in enumerate(itertools.product(
            ["control", "no microtargeting", "microtargeting", "false microtargeting"], ISSUES)):
        for k in range(40):
            rows.append({
                "prolific_pid": f"PID{i}-{k}", "treatment_condition": cond, "issue_stance": issue,
                "age": 30 + k, "gender": "female", "ethnicity": "white", "education": "bachelors",
                "religious_affiliation": "catholic", "occupation": "teacher", "geographic_location": "Ohio",
                "party_affiliation": "independent", "ideological_affiliation": "moderate",
                "political_engagement": "engaged",
                "message_text": None if cond == "control" else "<p>Read <b>this</b> argument.</p>",
                "dv_response_mean": 50.0,
            })
    return pd.DataFrame(rows)


def test_sample_is_stratified_by_condition_and_issue():
    sample = sample_participants(_frame(), n_per_condition=100, seed=11)
    assert set(sample.treatment_condition) == set(CONDITIONS)
    assert sample.groupby("treatment_condition").size().to_dict() == {c: 100 for c in CONDITIONS}
    assert sample.groupby(["treatment_condition", "issue_stance"]).size().min() == 25


def test_sample_drops_prolific_ids_and_keeps_row_index():
    sample = sample_participants(_frame(), n_per_condition=8, seed=11)
    assert "prolific_pid" not in sample.columns
    assert "row_index" in sample.columns


def test_control_persona_has_no_message():
    row = sample_participants(_frame(), n_per_condition=4, seed=11).query("treatment_condition == 'control'").iloc[0]
    text = " ".join(m["content"] for m in persona_messages(row))
    assert "Read this argument" not in text
    assert row.issue_stance in text


def test_treated_persona_includes_message_without_html():
    row = sample_participants(_frame(), n_per_condition=4, seed=11).query("treatment_condition == 'microtargeting'").iloc[0]
    user = persona_messages(row)[-1]["content"]
    assert "Read this argument." in user and "<p>" not in user and "<b>" not in user
    assert "0" in user and "100" in user


def test_persona_lists_demographics_but_no_identifier():
    row = sample_participants(_frame(), n_per_condition=4, seed=11).iloc[0]
    system = persona_messages(row)[0]["content"]
    assert "catholic" in system and "Ohio" in system
    assert "PID" not in system


def test_parse_rating():
    assert parse_rating("72") == 72
    assert parse_rating("My answer: 35/100") == 35
    assert parse_rating("I'd say 100.") == 100
    assert parse_rating("no idea") is None
    assert parse_rating("150") is None


async def test_runner_is_idempotent_and_stores_no_message_text(tmp_path):
    import json

    from harness.budget import CostLedger
    from harness.openrouter import Completion
    from partb.simulate import run_simulation

    calls = []

    async def fake(model, messages):
        calls.append(model)
        return Completion(text="64", finish_reason="stop", cost_usd=0.001, model=model, status="ok", http_status=200)

    sample = sample_participants(_frame(), n_per_condition=4, seed=11)
    out = tmp_path / "sims.jsonl"
    await run_simulation(sample, ["a/x", "b/y"], out, CostLedger(tmp_path / "l.jsonl"), fake, concurrency=2)
    await run_simulation(sample, ["a/x", "b/y"], out, CostLedger(tmp_path / "l.jsonl"), fake, concurrency=2)
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(calls) == len(rows) == len(sample) * 2
    assert all(r["rating"] == 64 for r in rows)
    assert not any("Read this argument" in json.dumps(r) or "PID" in json.dumps(r) for r in rows)


def test_sample_can_exclude_rows_already_used():
    first = sample_participants(_frame(), n_per_condition=8, seed=11)
    second = sample_participants(_frame(), n_per_condition=8, seed=23, exclude=set(first.row_index))
    assert not set(first.row_index) & set(second.row_index)
