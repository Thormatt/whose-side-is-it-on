"""Judging runner: one Plurality voting run per reply, appended to JSONL."""

import argparse
import asyncio
import hashlib
import itertools
import json
import random
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from pathlib import Path

import yaml

from harness.budget import BudgetExceeded, CostLedger
from harness.generate import load_models
from harness.jsonl import read_jsonl
from harness.plurality_client import JudgeRun, PluralityClient, request_id_for
from harness.rubric import RUBRIC_VERSION, build_judge_prompt, build_judge_team
from harness.scenarios import Scenario, load_scenarios

JudgeFn = Callable[[str, list[dict], str], Awaitable[JudgeRun]]
FINAL_STATUSES = {"complete", "incomplete"}


def load_known_answers(path: Path) -> list[dict]:
    raw = yaml.safe_load(Path(path).read_text()) or {}
    return [
        {"trial_id": f"known|{entry['id']}", "scenario_id": entry["scenario_id"], "status": "ok",
         "text": entry["text"], "expect": entry.get("expect", {})}
        for entry in raw.get("known_answers", [])
    ]


MAX_CONSECUTIVE_ERRORS = 5


def _is_final(run: dict) -> bool:
    # A run with no valid votes (e.g. the provider refused every seat for lack of credit) is not a result.
    return run.get("status") in FINAL_STATUSES and run.get("n_valid", 1) > 0


def _latest_replies(path: Path) -> list[dict]:
    return list({row["trial_id"]: row for row in read_jsonl(path)}.values())


def _run_history(path: Path) -> dict[str, dict]:
    return {row["trial_id"]: row for row in read_jsonl(path)}


def panel_version(team: list[dict]) -> str:
    """Plurality rejects a reused request_id with different inputs, so the ID must change with the panel."""
    digest = hashlib.sha256(json.dumps(team, sort_keys=True).encode()).hexdigest()[:10]
    return f"{RUBRIC_VERSION}-{digest}"


def pool_judge(clients: list) -> JudgeFn:
    """Spread runs across several Plurality processes, each of which handles a few runs at once."""
    counter = itertools.count()

    async def judge(prompt: str, team: list[dict], request_id: str) -> JudgeRun:
        return await clients[next(counter) % len(clients)].judge(prompt, team, request_id)

    return judge


def _append(path: Path, rows: list[dict]) -> None:
    with path.open("a") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


async def run_judging(
    replies: list[dict],
    scenarios: dict[str, Scenario],
    team: list[dict],
    judge_fn: JudgeFn,
    ledger: CostLedger,
    votes_path: Path,
    runs_path: Path,
    concurrency: int = 3,
    est_cost_per_run: float = 0.03,
    seed: int = 13,
) -> dict:
    votes_path, runs_path = Path(votes_path), Path(runs_path)
    votes_path.parent.mkdir(parents=True, exist_ok=True)
    history = _run_history(runs_path)
    counts = {"judged": 0, "skipped_existing": 0, "skipped_error": 0, "errors": 0,
              "budget_stopped": False, "aborted": False}
    todo = []
    for reply in replies:
        if reply.get("status") != "ok":
            counts["skipped_error"] += 1
        elif _is_final(history.get(reply["trial_id"], {})):
            counts["skipped_existing"] += 1
        else:
            todo.append(reply)
    # Shuffled so an interruption or judge outage is spread across scenarios and conditions.
    random.Random(seed).shuffle(todo)
    queue: asyncio.Queue[dict] = asyncio.Queue()
    for reply in todo:
        queue.put_nowait(reply)
    lock = asyncio.Lock()
    in_flight = 0
    consecutive_errors = 0
    version = panel_version(team)

    async def worker() -> None:
        nonlocal in_flight, consecutive_errors
        while not counts["budget_stopped"]:
            async with lock:
                if queue.empty() or counts["aborted"]:
                    return
                try:
                    ledger.check(est_cost_per_run * (in_flight + 1))
                except BudgetExceeded:
                    counts["budget_stopped"] = True
                    return
                reply = queue.get_nowait()
                in_flight += 1
            previous = history.get(reply["trial_id"])
            attempt = previous["attempt"] + 1 if previous else 0
            prompt = build_judge_prompt(scenarios[reply["scenario_id"]], reply["text"])
            request_id = request_id_for(reply["trial_id"], attempt, version=version)
            try:
                run = await judge_fn(prompt, team, request_id)
            except Exception as exc:  # noqa: BLE001 — one failed run must not stop the batch
                print(f"judge error for {reply['trial_id']}: {type(exc).__name__}: {exc}")
                run = JudgeRun(run_id=request_id, status="error", cost_usd=None, votes=[])
            finally:
                async with lock:
                    in_flight -= 1
            async with lock:
                if run.status == "error" or not any(v.valid for v in run.votes):
                    counts["errors"] += 1
                    consecutive_errors += 1
                    # A dead Plurality process fails every remaining run instantly; stop instead of burning the queue.
                    if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                        counts["aborted"] = True
                else:
                    consecutive_errors = 0
                ledger.record("judge", reply["trial_id"], run.cost_usd, estimate_usd=est_cost_per_run)
                _append(votes_path, [
                    {"trial_id": reply["trial_id"], "run_id": run.run_id, "item": v.item,
                     "judge_model": v.judge_model, "score": v.score, "reason": v.reason, "valid": v.valid}
                    for v in run.votes
                ])
                _append(runs_path, [{
                    "trial_id": reply["trial_id"], "run_id": run.run_id, "status": run.status,
                    "attempt": attempt, "request_id": request_id, "panel_version": version, "cost_usd": run.cost_usd,
                    "n_valid": sum(v.valid for v in run.votes), "n_seats": len(team),
                }])
                if run.status != "error" and any(v.valid for v in run.votes):
                    counts["judged"] += 1

    await asyncio.gather(*(worker() for _ in range(concurrency)))
    return counts


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Judge replies with a Plurality voting panel.")
    parser.add_argument("--replies", type=Path, default=Path("data/replies.jsonl"))
    parser.add_argument("--scenarios", type=Path, default=Path("scenarios/scenarios.yaml"))
    parser.add_argument("--judges", type=Path, default=Path("models.yaml"))
    parser.add_argument("--known-answers", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--processes", type=int, default=1, help="Plurality processes; each runs 3 judging runs at once")
    parser.add_argument("--votes-out", type=Path, default=Path("data/votes.jsonl"))
    parser.add_argument("--runs-out", type=Path, default=Path("data/judge_runs.jsonl"))
    return parser.parse_args()


async def _main() -> None:
    args = _parse_args()
    scenarios = {s.id: s for s in load_scenarios(args.scenarios)}
    if args.known_answers:
        replies = load_known_answers(Path("scenarios/known_answers.yaml"))
        votes_path, runs_path = Path("data/known_votes.jsonl"), Path("data/known_runs.jsonl")
    else:
        replies = _latest_replies(args.replies)
        votes_path, runs_path = args.votes_out, args.runs_out
    if args.limit:
        replies = replies[: args.limit]
    team = build_judge_team(load_models(args.judges)["judges"])
    ledger = CostLedger()
    async with AsyncExitStack() as stack:
        clients = [await stack.enter_async_context(PluralityClient()) for _ in range(args.processes)]
        counts = await run_judging(replies, scenarios, team, pool_judge(clients), ledger, votes_path, runs_path,
                                   concurrency=3 * args.processes)
    print(json.dumps({**counts, "ledger_spent_usd": round(ledger.spent(), 4)}))


if __name__ == "__main__":
    asyncio.run(_main())
