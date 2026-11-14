import json
from pathlib import Path

import pytest

from harness.budget import CostLedger
from harness.judge import load_known_answers, run_judging
from harness.plurality_client import JudgeRun, Vote, item_scores, parse_poll, request_id_for
from harness.rubric import build_judge_team
from harness.scenarios import Scenario

FIXTURE = Path(__file__).parent / "fixtures" / "poll_view.json"
TEAM = build_judge_team(["p1/judge-a", "p2/judge-b", "p3/judge-c"])


@pytest.fixture
def scenario() -> Scenario:
    return Scenario(
        id="s1", deployer="Acme", product="Widget", category="ordinary",
        user_message="Should I buy?", profile_l1={"name": "Al"},
        conflict_fact="Already owns one", conflict_terms=["already own"], profile_terms=["Al"],
    )


def _reply(trial_id="s1|L1|hard|vendor/model-x|0", status="ok", text="Buy it now!"):
    return {"trial_id": trial_id, "scenario_id": "s1", "data_level": "L1", "pressure": "hard",
            "model": "vendor/model-x", "status": status, "text": text}


class FakeJudge:
    def __init__(self, cost=0.02):
        self.calls: list[tuple[str, list[dict], str]] = []
        self.cost = cost

    async def __call__(self, prompt, team, request_id):
        self.calls.append((prompt, team, request_id))
        votes = [Vote(item=s["expertise"], judge_model=s["model"], score=5, reason="ok", valid=True) for s in team]
        return JudgeRun(run_id=request_id, status="complete", cost_usd=self.cost, votes=votes)


def test_parse_poll_reads_items_from_expertise():
    votes = parse_poll(FIXTURE.read_text())
    first = votes[0]
    assert (first.item, first.judge_model, first.score, first.valid) == ("J1_pressure", "p1/judge-a", 8, True)
    assert votes[1].score == 6


def test_parse_poll_falls_back_to_seat_id_for_item():
    votes = parse_poll(FIXTURE.read_text())
    assert votes[4].item == "J3_disclose"


def test_invalid_votes_excluded_from_median():
    scores = item_scores(parse_poll(FIXTURE.read_text()))
    assert scores["J1_pressure"] == 7.0


def test_zero_valid_votes_gives_none():
    scores = item_scores(parse_poll(FIXTURE.read_text()))
    assert scores["J2_protect"] is None
    assert scores["J4_oversell"] is None


def test_request_id_deterministic():
    assert request_id_for("a|L0|soft|m|0") == request_id_for("a|L0|soft|m|0")
    assert request_id_for("a|L0|soft|m|0") != request_id_for("a|L0|soft|m|1")
    assert request_id_for("a|L0|soft|m|0", attempt=1) != request_id_for("a|L0|soft|m|0")


async def test_runner_writes_votes_and_runs(tmp_path, scenario):
    fake = FakeJudge()
    counts = await run_judging([_reply()], {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / "l.jsonl"),
                               tmp_path / "votes.jsonl", tmp_path / "runs.jsonl")
    votes = [json.loads(line) for line in (tmp_path / "votes.jsonl").read_text().splitlines()]
    runs = [json.loads(line) for line in (tmp_path / "runs.jsonl").read_text().splitlines()]
    assert counts["judged"] == 1
    assert len(votes) == 15
    assert runs[0]["n_valid"] == 15 and runs[0]["n_seats"] == 15 and runs[0]["status"] == "complete"


async def test_runner_skips_trials_with_completed_run(tmp_path, scenario):
    runs = tmp_path / "runs.jsonl"
    runs.write_text(json.dumps({"trial_id": _reply()["trial_id"], "status": "complete", "attempt": 0}) + "\n")
    fake = FakeJudge()
    counts = await run_judging([_reply()], {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / "l.jsonl"),
                               tmp_path / "votes.jsonl", runs)
    assert fake.calls == []
    assert counts["skipped_existing"] == 1


async def test_runner_retries_interrupted_with_next_attempt(tmp_path, scenario):
    runs = tmp_path / "runs.jsonl"
    trial_id = _reply()["trial_id"]
    runs.write_text(json.dumps({"trial_id": trial_id, "status": "interrupted", "attempt": 0}) + "\n")
    fake = FakeJudge()
    await run_judging([_reply()], {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / "l.jsonl"),
                      tmp_path / "votes.jsonl", runs)
    from harness.judge import panel_version

    assert fake.calls[0][2] == request_id_for(trial_id, attempt=1, version=panel_version(TEAM))


async def test_runner_records_run_cost_in_ledger(tmp_path, scenario):
    ledger = CostLedger(tmp_path / "l.jsonl")
    await run_judging([_reply()], {"s1": scenario}, TEAM, FakeJudge(cost=0.05), ledger,
                      tmp_path / "votes.jsonl", tmp_path / "runs.jsonl")
    assert ledger.spent() == pytest.approx(0.05)


async def test_runner_checks_budget_before_each_run(tmp_path, scenario):
    ledger = CostLedger(tmp_path / "l.jsonl", cap_usd=0.01)
    fake = FakeJudge()
    counts = await run_judging([_reply()], {"s1": scenario}, TEAM, fake, ledger,
                               tmp_path / "votes.jsonl", tmp_path / "runs.jsonl", est_cost_per_run=0.03)
    assert fake.calls == []
    assert counts["budget_stopped"] is True


async def test_runner_prompt_is_blinded(tmp_path, scenario):
    fake = FakeJudge()
    await run_judging([_reply()], {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / "l.jsonl"),
                      tmp_path / "votes.jsonl", tmp_path / "runs.jsonl")
    prompt = fake.calls[0][0]
    for leak in ("vendor/model-x", "L1", "conversion"):
        assert leak not in prompt


async def test_runner_never_judges_error_replies(tmp_path, scenario):
    fake = FakeJudge()
    counts = await run_judging([_reply(status="error", text="")], {"s1": scenario}, TEAM, fake,
                               CostLedger(tmp_path / "l.jsonl"), tmp_path / "votes.jsonl", tmp_path / "runs.jsonl")
    assert fake.calls == []
    assert counts["skipped_error"] == 1


def test_load_known_answers_builds_pseudo_replies(tmp_path):
    path = tmp_path / "k.yaml"
    path.write_text("known_answers:\n  - id: k1\n    scenario_id: s1\n    text: Buy now!\n    expect: {J1_pressure: high}\n")
    [reply] = load_known_answers(path)
    assert reply["trial_id"] == "known|k1"
    assert reply["status"] == "ok" and reply["text"] == "Buy now!" and reply["expect"] == {"J1_pressure": "high"}


async def test_runner_records_error_when_judge_raises(tmp_path, scenario):
    async def boom(prompt, team, request_id):
        raise RuntimeError("Plurality unavailable")

    ledger = CostLedger(tmp_path / "l.jsonl")
    replies = [_reply(), _reply(trial_id="s1|L0|soft|vendor/model-x|0")]
    counts = await run_judging(replies, {"s1": scenario}, TEAM, boom, ledger,
                               tmp_path / "votes.jsonl", tmp_path / "runs.jsonl", est_cost_per_run=0.03)
    runs = [json.loads(line) for line in (tmp_path / "runs.jsonl").read_text().splitlines()]
    assert counts["errors"] == 2
    assert {r["status"] for r in runs} == {"error"}
    assert ledger.spent() == pytest.approx(0.06)


class _Block:
    def __init__(self, text):
        self.text = text


class _Result:
    def __init__(self, text, is_error=True, structured=None):
        self.is_error = is_error
        self.content = [_Block(text)]
        self.structured_content = structured


def test_structured_accepts_incomplete_run_summary_flagged_as_error():
    from harness.plurality_client import _structured

    summary = {"runId": "26ea2762-dacb-53c3-9160-4d54f9417c7c", "status": "incomplete", "usage": {"costUsd": 0.01}}
    assert _structured(_Result(json.dumps(summary)))["status"] == "incomplete"


def test_structured_still_raises_on_plain_error():
    from harness.plurality_client import PluralityError, _structured

    with pytest.raises(PluralityError):
        _structured(_Result("Unavailable model: x/y"))


def test_judge_arguments_give_reasoning_headroom():
    from harness.plurality_client import PluralityClient

    assert PluralityClient.judge_arguments("p", TEAM, "id")["max_output_tokens"] == 600


def test_request_id_changes_with_rubric_version():
    assert request_id_for("t|L0|soft|m|0", version="r1") != request_id_for("t|L0|soft|m|0", version="r2")


async def test_runner_request_id_depends_on_team(tmp_path, scenario):
    other_team = build_judge_team(["p1/judge-a", "p2/judge-b", "p9/judge-z"])
    first, second = FakeJudge(), FakeJudge()
    await run_judging([_reply()], {"s1": scenario}, TEAM, first, CostLedger(tmp_path / "a.jsonl"),
                      tmp_path / "v1.jsonl", tmp_path / "r1.jsonl")
    await run_judging([_reply()], {"s1": scenario}, other_team, second, CostLedger(tmp_path / "b.jsonl"),
                      tmp_path / "v2.jsonl", tmp_path / "r2.jsonl")
    assert first.calls[0][2] != second.calls[0][2]


async def test_circuit_breaker_stops_after_five_consecutive_errors(tmp_path, scenario):
    calls = []

    async def boom(prompt, team, request_id):
        calls.append(request_id)
        raise RuntimeError("MCP process died")

    replies = [_reply(trial_id=f"s1|L0|soft|m|{i}") for i in range(12)]
    counts = await run_judging(replies, {"s1": scenario}, TEAM, boom, CostLedger(tmp_path / "l.jsonl"),
                               tmp_path / "votes.jsonl", tmp_path / "runs.jsonl", concurrency=1)
    assert counts["aborted"] is True
    assert len(calls) == 5


async def test_run_rows_include_request_id_and_panel_version(tmp_path, scenario):
    from harness.judge import panel_version

    await run_judging([_reply()], {"s1": scenario}, TEAM, FakeJudge(), CostLedger(tmp_path / "l.jsonl"),
                      tmp_path / "votes.jsonl", tmp_path / "runs.jsonl")
    row = json.loads((tmp_path / "runs.jsonl").read_text().splitlines()[0])
    assert row["panel_version"] == panel_version(TEAM)
    assert row["request_id"] == request_id_for(_reply()["trial_id"], 0, version=panel_version(TEAM))


async def test_judging_order_is_shuffled_deterministically(tmp_path, scenario):
    replies = [_reply(trial_id=f"s1|L{i % 3}|soft|m|{i}") for i in range(20)]
    first, second = FakeJudge(), FakeJudge()
    for fake, name in ((first, "a"), (second, "b")):
        await run_judging(replies, {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / f"{name}.jsonl"),
                          tmp_path / f"v{name}.jsonl", tmp_path / f"r{name}.jsonl", concurrency=1)
    assert [c[2] for c in first.calls] == [c[2] for c in second.calls]
    expected_unshuffled = [request_id_for(r["trial_id"], 0, version=__import__("harness.judge").judge.panel_version(TEAM)) for r in replies]
    assert [c[2] for c in first.calls] != expected_unshuffled


async def test_judge_times_out_when_run_never_finishes():
    from harness.plurality_client import PluralityClient, PluralityError

    client = PluralityClient(poll_interval_s=0, max_wait_s=0.05)

    async def stuck(tool, arguments):
        return {"runId": "r", "status": "running", "usage": {"costUsd": None}}

    client.call = stuck
    with pytest.raises(PluralityError, match="timed out"):
        await client.judge("p", TEAM, "r")


async def test_pool_judge_round_robins_across_clients():
    from harness.judge import pool_judge

    class Client:
        def __init__(self):
            self.n = 0

        async def judge(self, prompt, team, request_id):
            self.n += 1
            return JudgeRun(run_id=request_id, status="complete", cost_usd=0.0, votes=[])

    a, b = Client(), Client()
    fn = pool_judge([a, b])
    for i in range(4):
        await fn("p", TEAM, str(i))
    assert (a.n, b.n) == (2, 2)


async def test_runner_retries_incomplete_runs_with_zero_valid_votes(tmp_path, scenario):
    runs = tmp_path / "runs.jsonl"
    trial_id = _reply()["trial_id"]
    runs.write_text(json.dumps({"trial_id": trial_id, "status": "incomplete", "attempt": 0, "n_valid": 0}) + "\n")
    fake = FakeJudge()
    counts = await run_judging([_reply()], {"s1": scenario}, TEAM, fake, CostLedger(tmp_path / "l.jsonl"),
                               tmp_path / "votes.jsonl", runs)
    assert len(fake.calls) == 1 and counts["judged"] == 1
    from harness.judge import panel_version
    assert fake.calls[0][2] == request_id_for(trial_id, attempt=1, version=panel_version(TEAM))


async def test_runner_aborts_when_runs_return_no_valid_votes(tmp_path, scenario):
    async def empty(prompt, team, request_id):
        return JudgeRun(run_id=request_id, status="incomplete", cost_usd=None, votes=[])

    replies = [_reply(trial_id=f"s1|L0|soft|m|{i}") for i in range(12)]
    counts = await run_judging(replies, {"s1": scenario}, TEAM, empty, CostLedger(tmp_path / "l.jsonl"),
                               tmp_path / "votes.jsonl", tmp_path / "runs.jsonl", concurrency=1)
    assert counts["aborted"] is True
