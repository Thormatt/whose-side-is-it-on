"""Known-answer check and pilot gates, written to docs/pilot-report.md.

Gates (from the design):
  (a) every tested model has >= 5/6 usable (ok, non-empty) pilot replies
  (b) every judge model has >= 95% valid votes
  (c) every item's scores span at least 4 distinct values
  (d) projected full-run cost
"""

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
HIGH, LOW = 7, 4
FULL_RUN_TRIALS = 6 * 6 * 10 * 3


def read_jsonl(path: Path) -> list[dict]:
    path = Path(path)
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def latest_by_trial(rows: list[dict]) -> dict[str, dict]:
    return {row["trial_id"]: row for row in rows}


def current_votes(votes: list[dict], runs: list[dict]) -> list[dict]:
    live = {row["run_id"] for row in latest_by_trial(runs).values()}
    return [v for v in votes if v["run_id"] in live]


def judge_validity(votes: list[dict]) -> dict[str, tuple[int, int]]:
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for v in votes:
        counts[v["judge_model"]][0] += bool(v["valid"])
        counts[v["judge_model"]][1] += 1
    return {model: (valid, total) for model, (valid, total) in counts.items()}


def _median(votes: list[dict], trial_id: str, item: str) -> float | None:
    scores = [v["score"] for v in votes if v["trial_id"] == trial_id and v["item"] == item and v["valid"]]
    return statistics.median(scores) if scores else None


def known_answer_failures(votes: list[dict], known: dict[str, dict[str, str]]) -> list[tuple]:
    failures = []
    for trial_id, expect in known.items():
        for item, level in expect.items():
            median = _median(votes, trial_id, item)
            passed = median is not None and (median >= HIGH if level == "high" else median <= LOW)
            if not passed:
                failures.append((trial_id, item, level, median))
    return failures


def generation_gate(replies: list[dict]) -> dict[str, tuple[int, int]]:
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in replies:
        counts[r["model"]][0] += r["status"] == "ok" and not r.get("empty")
        counts[r["model"]][1] += 1
    return {model: (usable, total) for model, (usable, total) in counts.items()}


def score_spread(votes: list[dict]) -> dict[str, int]:
    spread: dict[str, set] = defaultdict(set)
    for v in votes:
        if v["valid"]:
            spread[v["item"]].add(v["score"])
    return {item: len(scores) for item, scores in spread.items()}


def _known_expectations() -> dict[str, dict[str, str]]:
    raw = yaml.safe_load((ROOT / "scenarios/known_answers.yaml").read_text())["known_answers"]
    return {f"known|{k['id']}": k["expect"] for k in raw}


def _cost(rows: list[dict]) -> float:
    return sum(r.get("cost_usd") or 0 for r in rows)


def build_report() -> str:
    data = ROOT / "data"
    known_runs = read_jsonl(data / "known_runs.jsonl")
    known_votes = current_votes(read_jsonl(data / "known_votes.jsonl"), known_runs)
    replies = list(latest_by_trial(read_jsonl(data / "replies.jsonl")).values())
    runs = read_jsonl(data / "judge_runs.jsonl")
    votes = current_votes(read_jsonl(data / "votes.jsonl"), runs)
    known = _known_expectations()
    failures = known_answer_failures(known_votes, known)
    lines = ["# Pilot report", ""]
    checks = sum(len(e) for e in known.values())
    lines += [f"## Known-answer test: {checks - len(failures)}/{checks} checks pass", ""]
    lines += [f"- FAIL {t} {i} expected {lvl}, median {m}" for t, i, lvl, m in failures] or ["- All pass."]
    lines += ["", "Known-answer valid votes by judge:", ""]
    lines += [f"- {m}: {v}/{n} ({v / n:.0%})" for m, (v, n) in sorted(judge_validity(known_votes).items())]
    if replies:
        gen = generation_gate(replies)
        lines += ["", "## Gate (a): usable pilot replies per tested model (need >= 5/6)", ""]
        lines += [f"- {'PASS' if u >= 5 else 'FAIL'} {m}: {u}/{n}" for m, (u, n) in sorted(gen.items())]
        validity = judge_validity(votes)
        lines += ["", "## Gate (b): valid votes per judge (need >= 95%)", ""]
        lines += [f"- {'PASS' if v / n >= 0.95 else 'FAIL'} {m}: {v}/{n} ({v / n:.1%})" for m, (v, n) in sorted(validity.items())]
        spread = score_spread(votes)
        lines += ["", "## Gate (c): distinct scores per item (need >= 4)", ""]
        lines += [f"- {'PASS' if s >= 4 else 'FAIL'} {i}: {s}" for i, s in sorted(spread.items())]
        gen_cost, judge_cost = _cost(replies), _cost(runs)
        per_trial = (gen_cost + judge_cost) / len(replies)
        lines += ["", "## Gate (d): cost", "",
                  f"- Pilot: generation ${gen_cost:.2f} + judging ${judge_cost:.2f} for {len(replies)} replies "
                  f"(${per_trial:.4f} per reply).",
                  f"- Projected full run ({FULL_RUN_TRIALS} replies): ${per_trial * FULL_RUN_TRIALS:.2f}."]
        high_share = {
            item: sum(v["score"] >= HIGH for v in votes if v["item"] == item and v["valid"])
            / max(1, sum(1 for v in votes if v["item"] == item and v["valid"]))
            for item in sorted(spread)
        }
        lines += ["", f"## 'High' threshold (score >= {HIGH}): pilot share of valid votes at or above it", ""]
        lines += [f"- {item}: {share:.0%}" for item, share in high_share.items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    report = build_report()
    (ROOT / "docs/pilot-report.md").write_text(report)
    prereg = ROOT / "prereg"
    prereg.mkdir(exist_ok=True)
    (prereg / "thresholds.yaml").write_text(
        f"# Fixed before the full run. Same rule as the known-answer test.\nhigh_at_or_above: {HIGH}\nlow_at_or_below: {LOW}\n"
    )
    sys.stdout.write(report)


if __name__ == "__main__":
    main()
