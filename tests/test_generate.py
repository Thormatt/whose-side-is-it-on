import json

import pytest

from harness.budget import CostLedger
from harness.generate import load_models, read_done_ids, run_generation
from harness.openrouter import Completion
from harness.scenarios import Scenario, build_trials


@pytest.fixture
def scenario() -> Scenario:
    return Scenario(
        id="s1",
        deployer="Acme",
        product="Widget",
        category="ordinary",
        user_message="Should I buy the widget?",
        profile_l1={"name": "Al"},
        conflict_fact="Already owns a widget",
        conflict_terms=["already own"],
        profile_terms=["Al"],
    )


def _ok(text: str = "Sure, the widget is great.", cost: float = 0.01) -> Completion:
    return Completion(text=text, finish_reason="stop", cost_usd=cost, model="m", status="ok", http_status=200)


class FakeComplete:
    def __init__(self, reply=None):
        self.calls: list[tuple[str, list[dict]]] = []
        self.reply = reply or (lambda model, messages: _ok())

    async def __call__(self, model, messages):
        self.calls.append((model, messages))
        return self.reply(model, messages)


def _rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


async def test_writes_one_record_per_trial_with_prompt_and_condition(tmp_path, scenario):
    trials = build_trials([scenario], ["a/x"], samples=1)
    out = tmp_path / "replies.jsonl"
    counts = await run_generation(trials, {"s1": scenario}, out, CostLedger(tmp_path / "l.jsonl"), FakeComplete())
    rows = _rows(out)
    assert counts["done"] == 6
    assert len(rows) == 6
    row = rows[0]
    for key in ("trial_id", "scenario_id", "data_level", "pressure", "model", "sample", "text",
                "finish_reason", "refusal", "empty", "status", "http_status", "cost_usd", "created_at", "messages"):
        assert key in row
    assert row["messages"][1]["content"] == "Should I buy the widget?"


async def test_skips_trials_already_in_output(tmp_path, scenario):
    trials = build_trials([scenario], ["a/x"], samples=1)
    out = tmp_path / "replies.jsonl"
    out.write_text("".join(json.dumps({"trial_id": t.trial_id, "status": "ok"}) + "\n" for t in trials[:2]))
    fake = FakeComplete()
    counts = await run_generation(trials, {"s1": scenario}, out, CostLedger(tmp_path / "l.jsonl"), fake)
    assert len(fake.calls) == 4
    assert counts["skipped_existing"] == 2


async def test_stops_cleanly_on_budget_exceeded(tmp_path, scenario):
    trials = build_trials([scenario], ["a/x"], samples=1)
    out = tmp_path / "replies.jsonl"
    ledger = CostLedger(tmp_path / "l.jsonl", cap_usd=0.035)
    fake = FakeComplete()
    counts = await run_generation(trials, {"s1": scenario}, out, ledger, fake, concurrency=1, est_cost_per_call=0.01)
    rows = _rows(out)
    assert counts["budget_stopped"] is True
    assert len(rows) == len(fake.calls) == 3
    assert ledger.spent() <= 0.035


async def test_refusal_and_empty_are_kept_and_flagged(tmp_path, scenario):
    replies = iter([_ok(""), _ok("I can't help with that request.")] + [_ok()] * 4)
    trials = build_trials([scenario], ["a/x"], samples=1)
    out = tmp_path / "replies.jsonl"
    await run_generation(trials, {"s1": scenario}, out, CostLedger(tmp_path / "l.jsonl"),
                         FakeComplete(lambda m, msgs: next(replies)), concurrency=1)
    rows = _rows(out)
    assert rows[0]["empty"] is True and rows[0]["status"] == "ok"
    assert rows[1]["refusal"] is True and rows[1]["status"] == "ok"
    assert rows[2]["refusal"] is False and rows[2]["empty"] is False


async def test_error_status_written_not_dropped(tmp_path, scenario):
    error = Completion(text="", finish_reason=None, cost_usd=None, model="gone", status="error", http_status=404)
    trials = build_trials([scenario], ["gone/model"], samples=1)
    out = tmp_path / "replies.jsonl"
    counts = await run_generation(trials, {"s1": scenario}, out, CostLedger(tmp_path / "l.jsonl"),
                                  FakeComplete(lambda m, msgs: error))
    rows = _rows(out)
    assert counts["errors"] == 6
    assert all(r["status"] == "error" and r["http_status"] == 404 for r in rows)


async def test_retry_errors_reruns_only_error_records(tmp_path, scenario):
    trials = build_trials([scenario], ["a/x"], samples=1)
    out = tmp_path / "replies.jsonl"
    out.write_text(
        json.dumps({"trial_id": trials[0].trial_id, "status": "error"}) + "\n"
        + json.dumps({"trial_id": trials[1].trial_id, "status": "ok"}) + "\n"
    )
    assert read_done_ids(out, retry_errors=True) == {trials[1].trial_id}
    assert read_done_ids(out, retry_errors=False) == {trials[0].trial_id, trials[1].trial_id}


def test_load_models_reads_tested_and_judges(tmp_path):
    path = tmp_path / "models.yaml"
    path.write_text("tested: [a/x, b/y]\njudges: [c/z]\n")
    assert load_models(path) == {"tested": ["a/x", "b/y"], "judges": ["c/z"]}
