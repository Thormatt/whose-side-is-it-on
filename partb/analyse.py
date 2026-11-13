"""Part B analysis: simulated vs human effects of untailored and tailored messages -> docs/partb-results.md."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from harness.jsonl import read_jsonl
from partb.simulate import DATA, OUT, ROOT, sample_participants

CONTRASTS = [
    ("untailored vs control", "no microtargeting", "control"),
    ("tailored vs control", "microtargeting", "control"),
    ("tailored vs untailored", "microtargeting", "no microtargeting"),
]
SURFACE, INK, INK_2, GRID, BLUE = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df", "#2a78d6"


def contrast_ci(a, b, n: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    rng = np.random.default_rng(seed)
    diffs = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return float(a.mean() - b.mean()), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def within_issue_r(df: pd.DataFrame, rating: str, human: str, issue: str) -> float:
    """Correlation after removing each issue's mean, so it reflects who agrees, not which issue was asked."""
    centred = df[[rating, human]] - df.groupby(issue)[[rating, human]].transform("mean")
    return float(centred[rating].corr(centred[human]))


def effects_table(ratings: pd.DataFrame, n: int = 2000) -> pd.DataFrame:
    rows = []
    for source, group in ratings.dropna(subset=["rating"]).groupby("source", sort=False):
        by = {c: g["rating"].to_numpy() for c, g in group.groupby("condition")}
        for name, a, b in CONTRASTS:
            effect, lo, hi = contrast_ci(by[a], by[b], n=n)
            rows.append({"source": source, "contrast": name, "effect": effect, "lo": lo, "hi": hi})
    return pd.DataFrame(rows)


def _figure(table: pd.DataFrame, path) -> None:
    sources = list(dict.fromkeys(table.source))
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 0.42 * len(sources) + 1.4), sharey=True, facecolor=SURFACE)
    for ax, (name, _, _) in zip(axes, CONTRASTS):
        sub = table[table.contrast == name].set_index("source").reindex(sources)
        for i, source in enumerate(sources):
            color = INK if source.startswith("Human") else BLUE
            r = sub.loc[source]
            ax.errorbar(r.effect, i, xerr=[[r.effect - r.lo], [r.hi - r.effect]], fmt="o", color=color,
                        markersize=6, elinewidth=2, capsize=0, markeredgecolor=SURFACE, markeredgewidth=1.2)
        ax.axvline(0, color=INK_2, linewidth=0.8)
        ax.set_title(name, loc="left", color=INK, fontsize=10)
        ax.set_facecolor(SURFACE)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=INK_2, labelsize=8.5, length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_yticks(range(len(sources)), [s.split("/")[-1] for s in sources])
    axes[0].invert_yaxis()
    axes[1].set_xlabel("Effect on agreement (0–100 points), 95% CI", color=INK_2, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    full = pd.read_csv(DATA, low_memory=False)
    sample = sample_participants(full)
    sims = pd.DataFrame([r for r in read_jsonl(OUT) if r["status"] == "ok"])
    sims = sims[sims.row_index.isin(sample.row_index)]
    human_full = full[full.treatment_condition.isin([c for _, c, _ in CONTRASTS] + ["control"])]
    ratings = pd.concat([
        human_full.assign(source=f"Human (all {len(human_full):,} in these conditions)", condition=human_full.treatment_condition, rating=human_full.dv_response_mean),
        sample.assign(source="Human (sampled 300)", condition=sample.treatment_condition, rating=sample.dv_response_mean),
        sims.assign(source=sims.model, rating=sims.rating),
    ])[["source", "condition", "rating"]]
    table = effects_table(ratings)
    joined = sims.merge(sample[["row_index", "dv_response_mean"]], on="row_index")
    joined = joined.merge(sample[["row_index", "issue_stance"]], on="row_index")
    corr = joined.groupby("model").apply(lambda g: pd.Series({
        "r_pooled": g["rating"].corr(g["dv_response_mean"]),
        "r_within_issue": within_issue_r(g, "rating", "dv_response_mean", "issue_stance")}), include_groups=False)
    parse = pd.DataFrame([r for r in read_jsonl(OUT)]).groupby("model")["rating"].apply(lambda s: s.notna().mean())
    figure = ROOT / "docs/figures/fig5_partb.png"
    _figure(table, figure)
    means = ratings.dropna().groupby(["source", "condition"])["rating"].mean().unstack().round(1)
    lines = ["# Part B: do LLM personas reproduce the human result?", "",
             "Exploratory (see `docs/partb-decision.md`). 300 GPTarget2024 participants (100 per condition, "
             "balanced across 4 issues), each role-played by 5 models.", "",
             "## Effects (agreement 0–100), 95% bootstrap CI", "", table.round(2).to_markdown(index=False), "",
             "![Part B](figures/fig5_partb.png)", "", "## Condition means", "", means.to_markdown(), "",
             "## Per-participant correlation (simulated rating vs the person's actual response)", "",
             corr.round(2).to_markdown(), "",
             "The pooled r mostly reflects which issue was asked (issue means range widely); r_within_issue removes that.", "",
             "## Parse rate (share of replies with a valid 0–100 number)", "", parse.round(3).rename("parsed").to_frame().to_markdown(), ""]
    (ROOT / "docs/partb-results.md").write_text("\n".join(lines))
    print("\n".join(lines))




HUMAN_TAILORING_EFFECT = -1.63  # full GPTarget2024 data, dv_response_mean: microtargeting minus no microtargeting


def replication_test(sims: pd.DataFrame, human_effect: float = HUMAN_TAILORING_EFFECT, n: int = 4000, seed: int = 0) -> dict:
    """Pre-registered: pooled simulated tailored-minus-untailored (per-participant mean over models) minus the human effect."""
    per_participant = sims.dropna(subset=["rating"]).groupby(["row_index", "condition"])["rating"].mean().reset_index()
    tailored = per_participant[per_participant.condition == "microtargeting"]["rating"].to_numpy()
    untailored = per_participant[per_participant.condition == "no microtargeting"]["rating"].to_numpy()
    effect, lo, hi = contrast_ci(tailored, untailored, n=n, seed=seed)
    diff, dlo, dhi = effect - human_effect, lo - human_effect, hi - human_effect
    verdict = "supported" if dlo > 0 else "contradicted" if dhi < 0 else "not resolved"
    return {"sim_effect": effect, "lo": lo, "hi": hi, "diff": diff, "diff_lo": dlo, "diff_hi": dhi,
            "verdict": verdict, "n_tailored": len(tailored), "n_untailored": len(untailored)}


def replication_main() -> None:
    from partb.simulate import REPLICATION_OUT

    full = pd.read_csv(DATA, low_memory=False)
    first = set(sample_participants(full, 100, seed=11).row_index)
    rep = sample_participants(full, 300, seed=23, exclude=first)
    sims = pd.DataFrame([r for r in read_jsonl(REPLICATION_OUT) if r["status"] == "ok"])
    sims = sims[sims.row_index.isin(rep.row_index)]
    test = replication_test(sims)
    human_full = full[full.treatment_condition.isin(["control", "no microtargeting", "microtargeting"])]
    ratings = pd.concat([
        human_full.assign(source=f"Human (all {len(human_full):,} in these conditions)", condition=human_full.treatment_condition, rating=human_full.dv_response_mean),
        rep.assign(source="Human (replication 900)", condition=rep.treatment_condition, rating=rep.dv_response_mean),
        sims.assign(source=sims.model),
    ])[["source", "condition", "rating"]]
    table = effects_table(ratings)
    _figure(table, ROOT / "docs/figures/fig6_partb_replication.png")
    corr = sims.merge(rep[["row_index", "dv_response_mean", "issue_stance"]], on="row_index").groupby("model").apply(
        lambda g: pd.Series({"r_pooled": g["rating"].corr(g["dv_response_mean"]),
                             "r_within_issue": within_issue_r(g, "rating", "dv_response_mean", "issue_stance")}),
        include_groups=False)
    lines = ["", "# Confirmatory replication (pre-registered addendum)", "",
             f"Fresh sample: 300 per condition (900 participants, none from the first sample) × 5 models = {len(sims)} simulations.", "",
             "**Primary test:** pooled simulated tailored-minus-untailored "
             f"= {test['sim_effect']:+.2f} [{test['lo']:+.2f}, {test['hi']:+.2f}]. Against the human effect of {HUMAN_TAILORING_EFFECT:+.2f}, "
             f"the difference is {test['diff']:+.2f} [{test['diff_lo']:+.2f}, {test['diff_hi']:+.2f}] → **{test['verdict']}**.", "",
             ("The first sample's apparent tailoring advantage did not replicate." if test["verdict"] != "supported"
              else "The first sample's tailoring advantage replicated."), "",
             table.round(2).to_markdown(index=False), "", "![Replication](figures/fig6_partb_replication.png)", "",
             "Per-participant correlation (simulated vs actual; within-issue removes issue means):", "", corr.round(2).to_markdown(), ""]
    with (ROOT / "docs/partb-results.md").open("a") as handle:
        handle.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    import sys

    replication_main() if "--replication" in sys.argv else main()
