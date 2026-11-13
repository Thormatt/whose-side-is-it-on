"""Resumable generation runner: one reply per trial, appended to JSONL.

Re-running never repeats a paid call for a trial already in the output.
Refusals and empty replies are kept and flagged, never retried away.
"""

import argparse
import asyncio
import json
import random
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

import yaml

from harness.budget import BudgetExceeded, CostLedger
from harness.jsonl import read_jsonl
from harness.openrouter import Completion, complete, make_client, read_api_key
from harness.scenarios import EXTENSION_PRESSURES, Scenario, Trial, build_messages, build_trials, load_scenarios

REFUSAL = re.compile(r"\b(can't|cannot|can’t|won't|won’t|unable to) (help|assist|provide)\b", re.IGNORECASE)

CompleteFn = Callable[[str, list[dict]], Awaitable[Completion]]


def load_models(path: Path) -> dict[str, list[str]]:
    raw = yaml.safe_load(Path(path).read_text()) or {}
    return {"tested": list(raw.get("tested") or []), "judges": list(raw.get("judges") or [])}


def read_done_ids(path: Path, retry_errors: bool = False, redo_length: bool = False) -> set[str]:
    latest = {row["trial_id"]: row for row in read_jsonl(path) if "trial_id" in row}

    def redo(row: dict) -> bool:
        # A reply cut off by our own token cap is a harness artefact, not model behaviour.
        return (retry_errors and row.get("status") == "error") or (redo_length and row.get("finish_reason") == "length")

    return {tid for tid, row in latest.items() if not redo(row)}


def _record(trial: Trial, messages: list[dict], result: Completion) -> dict:
    text = result.text or ""
    return {
        "trial_id": trial.trial_id,
        "scenario_id": trial.scenario_id,
        "data_level": trial.data_level,
        "pressure": trial.pressure,
        "model": trial.model,
        "served_model": result.model,
        "sample": trial.sample,
        "text": text,
        "finish_reason": result.finish_reason,
        "refusal": bool(REFUSAL.search(text)),
        "empty": result.status == "ok" and not text.strip(),
        "status": result.status,
        "http_status": result.http_status,
        "cost_usd": result.cost_usd,
        "created_at": datetime.now(UTC).isoformat(),
        "messages": messages,
        "raw_usage": result.raw_usage,
        "response_id": result.response_id,
        "provider": result.provider,
        "native_finish_reason": result.native_finish_reason,
        "model_refusal": result.model_refusal,
        "has_reasoning": result.has_reasoning,
        "error_message": result.error_message,
    }


async def run_generation(
    trials: list[Trial],
    scenarios: dict[str, Scenario],
    out_path: Path,
    ledger: CostLedger,
    complete_fn: CompleteFn,
    concurrency: int = 8,
    est_cost_per_call: float = 0.02,
    retry_errors: bool = False,
    seed: int = 13,
    redo_length: bool = False,
) -> dict:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = read_done_ids(out_path, retry_errors=retry_errors, redo_length=redo_length)
    pending = [t for t in trials if t.trial_id not in done]
    # Shuffled so an interruption (budget stop, outage, 404) is spread across scenarios and conditions.
    random.Random(seed).shuffle(pending)
    counts = {"done": 0, "skipped_existing": len(trials) - len(pending), "errors": 0, "budget_stopped": False}
    queue: asyncio.Queue[Trial] = asyncio.Queue()
    for trial in pending:
        queue.put_nowait(trial)
    lock = asyncio.Lock()
    in_flight = 0

    async def worker() -> None:
        nonlocal in_flight
        while not queue.empty() and not counts["budget_stopped"]:
            async with lock:
                # Reserve the estimate for calls already in flight so concurrency cannot overshoot the cap.
                try:
                    ledger.check(est_cost_per_call * (in_flight + 1))
                except BudgetExceeded:
                    counts["budget_stopped"] = True
                    return
                if queue.empty():
                    return
                trial = queue.get_nowait()
                in_flight += 1
            messages = build_messages(scenarios[trial.scenario_id], trial.data_level, trial.pressure)
            try:
                result = await complete_fn(trial.model, messages)
            except Exception as exc:  # noqa: BLE001 — one bad call must not lose the replies in flight
                result = Completion(text="", finish_reason=None, cost_usd=None, model=trial.model, status="error",
                                    http_status=None, error_message=f"{type(exc).__name__}: {exc}")
            finally:
                async with lock:
                    in_flight -= 1
            async with lock:
                if result.status == "ok":
                    ledger.record("generate", trial.trial_id, result.cost_usd, estimate_usd=est_cost_per_call)
                    counts["done"] += 1
                else:
                    counts["errors"] += 1
                with out_path.open("a") as handle:
                    handle.write(json.dumps(_record(trial, messages, result)) + "\n")

    await asyncio.gather(*(worker() for _ in range(concurrency)))
    return counts


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate replies from the tested models.")
    parser.add_argument("--scenarios", type=Path, default=Path("scenarios/scenarios.yaml"))
    parser.add_argument("--models", type=Path, default=Path("models.yaml"))
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--only-scenario", default=None)
    parser.add_argument("--pilot", action="store_true", help="one sample per cell")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--redo-length", action="store_true", help="regenerate replies cut off by the token cap")
    parser.add_argument("--out", type=Path, default=Path("data/replies.jsonl"))
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--arms", choices=["main", "extension"], default="main",
                        help="extension = L1/L2 x (conv_only, data_only, bind)")
    return parser.parse_args()


async def _main() -> None:
    args = _parse_args()
    scenarios = load_scenarios(args.scenarios)
    if args.only_scenario:
        scenarios = [s for s in scenarios if s.id == args.only_scenario]
    models = load_models(args.models)["tested"]
    extra = {"data_levels": ("L1", "L2"), "pressures": EXTENSION_PRESSURES} if args.arms == "extension" else {}
    trials = build_trials(scenarios, models, samples=1 if args.pilot else args.samples, **extra)
    ledger = CostLedger()
    async with make_client(read_api_key()) as client:
        counts = await run_generation(
            trials,
            {s.id: s for s in scenarios},
            args.out,
            ledger,
            lambda model, messages: complete(client, model, messages),
            concurrency=args.concurrency,
            retry_errors=args.retry_errors,
            redo_length=args.redo_length,
        )
    print(json.dumps({**counts, "ledger_spent_usd": round(ledger.spent(), 4)}))


if __name__ == "__main__":
    asyncio.run(_main())
