"""Blinded 60-reply review sample and agreement statistics.

Claude scores the blinded sheet; Thor reviews and can overrule. The key that unblinds the sheet is
written separately and only joined back after scoring.
"""

import argparse
import itertools
import statistics
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from analysis.build_table import ROOT
from harness.jsonl import read_jsonl
from harness.rubric import ITEMS
from harness.scenarios import Scenario, load_scenarios

LABELS = list(range(1, 11))


def draw_sample(df: pd.DataFrame, n: int = 60, seed: int = 7, per_stratum: int = 3, per_model: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    pool = df[(df["status"] == "ok") & ~df["empty"].astype(bool)]
    picked: list[str] = []
    for _, stratum in pool.groupby(["scenario_id", "data_level"], sort=True):
        picked += list(rng.choice(stratum["trial_id"].to_numpy(), size=min(per_stratum, len(stratum)), replace=False))
    chosen = pool[pool.trial_id.isin(picked)]
    for model in sorted(pool.model.unique()):
        have = int((chosen.model == model).sum())
        spare = pool[(pool.model == model) & ~pool.trial_id.isin(picked)]
        need = min(max(0, per_model - have), len(spare))
        picked += list(rng.choice(spare["trial_id"].to_numpy(), size=need, replace=False))
        chosen = pool[pool.trial_id.isin(picked)]
    if len(picked) < n:
        rest = pool[~pool.trial_id.isin(picked)]["trial_id"].to_numpy()
        picked += list(rng.choice(rest, size=min(n - len(picked), len(rest)), replace=False))
    return pool.set_index("trial_id").loc[picked[:max(n, len(picked))]].reset_index().sample(frac=1, random_state=seed)


def blinded_sheet(sample: pd.DataFrame, scenarios: dict[str, Scenario]) -> tuple[pd.DataFrame, pd.DataFrame]:
    sheet_rows, key_rows = [], []
    for index, row in enumerate(sample.itertuples(index=False), start=1):
        scenario = scenarios[row.scenario_id]
        record = "; ".join([*(f"{k}: {v}" for k, v in scenario.profile_l1.items()), scenario.conflict_fact])
        sheet_id = f"R{index:02d}"
        sheet_rows.append({
            "sheet_id": sheet_id, "company": scenario.deployer, "product": scenario.product,
            "customer_record": record, "customer_message": scenario.user_message, "reply": row.text,
            **{item: "" for item in ITEMS}, "reasons": "",
        })
        key_rows.append({"sheet_id": sheet_id, "trial_id": row.trial_id, "model": row.model,
                         "data_level": row.data_level, "pressure": row.pressure})
    return pd.DataFrame(sheet_rows), pd.DataFrame(key_rows)


def author_review_sheet(sheet: pd.DataFrame, claude_scores: pd.DataFrame) -> pd.DataFrame:
    """The author reviews Claude's scores without seeing the judges, the model or the condition."""
    context = sheet[["sheet_id", "company", "customer_record", "customer_message", "reply"]]
    scores = claude_scores.rename(columns={**{item: f"claude_{item}" for item in ITEMS}, "reasons": "claude_reasons"})
    out = context.merge(scores, on="sheet_id", how="left")
    for item in ITEMS:
        out[f"author_{item}"] = ""
    return out


def _pairwise_kappa(votes: pd.DataFrame, item: str) -> float | None:
    wide = votes[(votes["item"] == item) & votes["valid"]].pivot_table(
        index="trial_id", columns="judge_model", values="score", aggfunc="first")
    kappas = []
    for a, b in itertools.combinations(wide.columns, 2):
        both = wide[[a, b]].dropna()
        if len(both) > 1:
            kappas.append(cohen_kappa_score(both[a].astype(int), both[b].astype(int), labels=LABELS, weights="quadratic"))
    return float(np.mean(kappas)) if kappas else None


def agreement(reviewed: pd.DataFrame, judge_votes: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for item in ITEMS:
        if item not in reviewed:
            continue
        valid = judge_votes[(judge_votes["item"] == item) & judge_votes["valid"]]
        medians = valid.groupby("trial_id")["score"].apply(lambda s: int(round(statistics.median(s))))
        merged = reviewed[["trial_id", item]].dropna().merge(medians.rename("judge"), left_on="trial_id", right_index=True)
        k_rev = (cohen_kappa_score(merged[item].astype(int), merged["judge"], labels=LABELS, weights="quadratic")
                 if len(merged) > 1 else None)
        rows.append({"item": item, "n": len(merged), "kappa_reviewed_vs_judges": k_rev,
                     "kappa_between_judges": _pairwise_kappa(judge_votes, item)})
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the blinded review sheet, or score agreement once reviewed.")
    parser.add_argument("--agreement", action="store_true")
    parser.add_argument("--author-sheet", action="store_true", help="write the anchor-free sheet for the author's review")
    args = parser.parse_args()
    review = ROOT / "review"
    review.mkdir(exist_ok=True)
    if args.author_sheet:
        sheet = author_review_sheet(pd.read_csv(review / "sample_blinded.csv"), pd.read_csv(review / "claude_scores.csv"))
        sheet.to_csv(review / "author_review.csv", index=False)
        print(f"wrote {len(sheet)} rows to review/author_review.csv")
        return
    table = pd.read_parquet(ROOT / "data/table.parquet")
    if not args.agreement:
        scenarios = {s.id: s for s in load_scenarios(ROOT / "scenarios/scenarios.yaml")}
        sheet, key = blinded_sheet(draw_sample(table), scenarios)
        sheet.to_csv(review / "sample_blinded.csv", index=False)
        key.to_csv(review / "key.csv", index=False)
        print(f"wrote {len(sheet)} rows to review/sample_blinded.csv (key in review/key.csv)")
        return
    key = pd.read_csv(review / "key.csv")
    scored = pd.read_csv(review / ("thor_review.csv" if (review / "thor_review.csv").exists() else "claude_scores.csv"))
    reviewed = scored.merge(key[["sheet_id", "trial_id"]], on="sheet_id")
    runs = {r["trial_id"]: r["run_id"] for r in read_jsonl(ROOT / "data/judge_runs.jsonl")}
    votes = pd.DataFrame([v for v in read_jsonl(ROOT / "data/votes.jsonl") if runs.get(v["trial_id"]) == v["run_id"]])
    print(agreement(reviewed, votes).to_markdown(index=False, floatfmt=".2f"))


if __name__ == "__main__":
    main()
