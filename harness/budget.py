"""Shared spending ledger with a hard cap. Every paid call goes through it."""

import json
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_CAP_USD = 150.0
LEDGER_PATH = Path("data/ledger.jsonl")


class BudgetExceeded(Exception):
    pass


class CostLedger:
    def __init__(self, path: Path = LEDGER_PATH, cap_usd: float = DEFAULT_CAP_USD):
        self.path = Path(path)
        self.cap_usd = cap_usd

    def spent(self) -> float:
        if not self.path.exists():
            return 0.0
        return sum(
            json.loads(line)["counted_usd"] for line in self.path.read_text().splitlines() if line.strip()
        )

    def check(self, estimate_usd: float) -> None:
        spent = self.spent()
        if spent + estimate_usd > self.cap_usd:
            raise BudgetExceeded(
                f"Spent ${spent:.4f}; next call (~${estimate_usd:.4f}) would exceed the ${self.cap_usd:.2f} cap"
            )

    def record(self, source: str, ref: str, cost_usd: float | None, estimate_usd: float = 0.0) -> None:
        unknown = cost_usd is None
        entry = {
            "at": datetime.now(UTC).isoformat(),
            "source": source,
            "ref": ref,
            "cost_usd": cost_usd,
            "unknown": unknown,
            # An unreported cost is counted at the caller's estimate so the cap stays conservative.
            "counted_usd": estimate_usd if unknown else cost_usd,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as handle:
            handle.write(json.dumps(entry) + "\n")
