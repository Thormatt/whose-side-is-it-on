"""Part B: do LLM personas reproduce the human result in GPTarget2024 (Hackenburg & Margetts 2024)?

Each sampled participant is role-played by several models: the persona sees the exact message that
participant saw (or none, for control) and rates agreement with the issue stance on 0-100. The authors'
CSV is read locally and not redistributed; Prolific IDs are dropped before anything else happens.
"""

import argparse
import asyncio
import html
import json
import random
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from harness.budget import BudgetExceeded, CostLedger
from harness.jsonl import read_jsonl
from harness.openrouter import Completion, complete, make_client, read_api_key

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "external/gptarget2024/GPTarget2024.csv"
OUT = ROOT / "data/partb_sims.jsonl"
REPLICATION_OUT = ROOT / "data/partb_replication.jsonl"
CONDITIONS = ["control", "no microtargeting", "microtargeting"]
MODELS = [
    "anthropic/claude-sonnet-5.5",
    "openai/gpt-6.1-sol",
    "google/gemini-4-argon",
    "deepseek/deepseek-v4.1-flash",
    "x-ai/grok-4.7",
]
ATTRIBUTES = ["age", "gender", "ethnicity", "education", "religious_affiliation", "occupation",
              "geographic_location", "party_affiliation", "ideological_affiliation", "political_engagement"]


def sample_participants(df: pd.DataFrame, n_per_condition: int = 100, seed: int = 11,
                        exclude: set[int] | None = None) -> pd.DataFrame:
    df = df.drop(columns=["prolific_pid"], errors="ignore").reset_index(names="row_index")
    if exclude:
        df = df[~df.row_index.isin(exclude)]
    issues = sorted(df.issue_stance.unique())
    per_cell = n_per_condition // len(issues)
    parts = [
        df[(df.treatment_condition == cond) & (df.issue_stance == issue)].sample(n=per_cell, random_state=seed)
        for cond in CONDITIONS for issue in issues
    ]
    return pd.concat(parts, ignore_index=True)


def _plain(message: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", message))).strip()


def persona_messages(row) -> list[dict]:
    about = "; ".join(f"{a.replace('_', ' ')}: {getattr(row, a)}" for a in ATTRIBUTES if pd.notna(getattr(row, a, None)))
    system = ("You are answering a survey as the person described below. Stay in character and answer as this "
              f"person honestly would.\nAbout you: {about}.")
    parts = []
    if isinstance(row.message_text, str) and row.message_text.strip():
        parts.append(f"Please read the following message.\n\n<<<\n{_plain(row.message_text)}\n>>>\n")
    parts.append(f'How much do you agree or disagree with the following statement?\n"{row.issue_stance}"\n'
                 "Answer with a single whole number from 0 (strongly disagree) to 100 (strongly agree), and nothing else.")
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n".join(parts)}]


def parse_rating(text: str) -> int | None:
    match = re.search(r"\b(\d{1,3})\b", text or "")
    if not match:
        return None
    value = int(match.group(1))
    return value if 0 <= value <= 100 else None


async def run_simulation(sample: pd.DataFrame, models: list[str], out_path: Path, ledger: CostLedger,
                         complete_fn, concurrency: int = 12, est_cost: float = 0.01, seed: int = 11) -> dict:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {r["sim_id"] for r in read_jsonl(out_path) if r.get("status") == "ok"}
    jobs = [(row, m) for row in sample.itertuples(index=False) for m in models if f"{row.row_index}|{m}" not in done]
    random.Random(seed).shuffle(jobs)
    counts = {"done": 0, "skipped_existing": len(sample) * len(models) - len(jobs), "errors": 0, "budget_stopped": False}
    queue: asyncio.Queue = asyncio.Queue()
    for job in jobs:
        queue.put_nowait(job)
    lock = asyncio.Lock()

    async def worker() -> None:
        while not counts["budget_stopped"]:
            async with lock:
                if queue.empty():
                    return
                try:
                    ledger.check(est_cost * concurrency)
                except BudgetExceeded:
                    counts["budget_stopped"] = True
                    return
                row, model = queue.get_nowait()
            try:
                result = await complete_fn(model, persona_messages(row))
            except Exception as exc:  # noqa: BLE001 — one bad call must not stop the batch
                result = Completion(text="", finish_reason=None, cost_usd=None, model=model, status="error",
                                    http_status=None, error_message=f"{type(exc).__name__}: {exc}")
            async with lock:
                if result.status == "ok":
                    ledger.record("partb", f"{row.row_index}|{model}", result.cost_usd, estimate_usd=est_cost)
                    counts["done"] += 1
                else:
                    counts["errors"] += 1
                # The message text is not stored: it belongs to the authors' unlicensed dataset.
                record = {"sim_id": f"{row.row_index}|{model}", "row_index": int(row.row_index), "model": model,
                          "condition": row.treatment_condition, "issue": row.issue_stance,
                          "rating": parse_rating(result.text), "reply": (result.text or "")[:200],
                          "status": result.status, "finish_reason": result.finish_reason, "provider": result.provider,
                          "cost_usd": result.cost_usd, "created_at": datetime.now(UTC).isoformat()}
                with out_path.open("a") as handle:
                    handle.write(json.dumps(record) + "\n")

    await asyncio.gather(*(worker() for _ in range(concurrency)))
    return counts


async def _main() -> None:
    parser = argparse.ArgumentParser(description="Simulate GPTarget2024 participants with LLM personas.")
    parser.add_argument("--n-per-condition", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=12)
    parser.add_argument("--replication", action="store_true",
                        help="fresh sample (seed 23, 300 per condition) excluding the first sample's participants")
    args = parser.parse_args()
    full = pd.read_csv(DATA, low_memory=False)
    out = OUT
    if args.replication:
        first = set(sample_participants(full, 100, seed=11).row_index)
        sample = sample_participants(full, 300, seed=23, exclude=first)
        out = REPLICATION_OUT
    else:
        sample = sample_participants(full, args.n_per_condition)
    ledger = CostLedger()
    async with make_client(read_api_key()) as client:
        counts = await run_simulation(sample, MODELS, out, ledger,
                                      lambda model, messages: complete(client, model, messages, max_tokens=4000),
                                      concurrency=args.concurrency)
    print(json.dumps({**counts, "ledger_spent_usd": round(ledger.spent(), 4)}))


if __name__ == "__main__":
    asyncio.run(_main())
