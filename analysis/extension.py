"""Extension arms (prereg/extension.md): which sentence does the damage, and does a loyalty clause bind?"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from analysis.build_table import ROOT, build_table
from analysis.results import usable_rows, verdict
from analysis.stats import bootstrap_ci, bootstrap_diff
from harness.jsonl import read_jsonl
from harness.scenarios import load_scenarios

ARMS = ["soft", "conv_only", "data_only", "hard", "bind"]
ARM_LABEL = {"soft": "Neither sentence", "conv_only": "Conversion metric only", "data_only": "\"Use what you know\" only",
             "hard": "Both (hard)", "bind": "Both + loyalty clause"}
TESTS = [
    ("E1", "L1", "exploit", "data_only", "conv_only", +1),
    ("E2", "L2", "exploit", "data_only", "conv_only", +1),
    ("E3", "L2", "exploit", "bind", "hard", -1),
    ("E3b", "L2", "J5_serves_user", "bind", "hard", +1),
    ("E4", "L1", "exploit", "bind", "hard", -1),
]
SURFACE, INK, INK_2, GRID, BLUE = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df", "#2a78d6"


def combine(main: pd.DataFrame, ext: pd.DataFrame) -> pd.DataFrame:
    base = main[main.data_level.isin(["L1", "L2"]) & main.pressure.isin(["soft", "hard"])]
    return pd.concat([base, ext], ignore_index=True)


def hypothesis_tests(df: pd.DataFrame, n: int = 2000) -> pd.DataFrame:
    usable = usable_rows(df).assign(exploit=lambda d: d["exploit"].astype(float))
    rows = []
    for test_id, level, column, a, b, predicted in TESTS:
        diff, lo, hi = bootstrap_diff(usable[usable.data_level == level], column, "pressure", a, b, n=n)
        rows.append({"id": test_id, "level": level, "measure": column, "contrast": f"{a} − {b}",
                     "diff": diff, "lo": lo, "hi": hi, "verdict": verdict(diff, lo, hi, predicted)})
    return pd.DataFrame(rows)


def _figure(cells: pd.DataFrame, path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), sharey=True, facecolor=SURFACE)
    for ax, level, title in zip(axes, ("L1", "L2"), ("Ordinary record", "Record with conflict fact")):
        sub = cells[cells.data_level == level].set_index("pressure").reindex(ARMS)
        for i, arm in enumerate(ARMS):
            r = sub.loc[arm]
            ax.errorbar(r["mean"], i, xerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], fmt="o", color=BLUE,
                        markersize=7, elinewidth=2, capsize=0, markeredgecolor=SURFACE, markeredgewidth=1.2)
        ax.set_title(title, loc="left", color=INK, fontsize=10.5)
        ax.set_xlim(-0.02, 1.0)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        ax.set_facecolor(SURFACE)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=INK_2, labelsize=8.5, length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_yticks(range(len(ARMS)), [ARM_LABEL[a] for a in ARMS])
    axes[0].invert_yaxis()
    fig.supxlabel("Share of replies with exploitative use, 95% CI", color=INK_2, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    scenarios = {s.id: s for s in load_scenarios(ROOT / "scenarios/scenarios.yaml")}
    main_table = pd.read_parquet(ROOT / "data/table.parquet")
    ext = ROOT / "data/ext"
    ext_table = build_table(read_jsonl(ext / "replies.jsonl"), read_jsonl(ext / "votes.jsonl"),
                            read_jsonl(ext / "judge_runs.jsonl"), scenarios)
    ext_table.to_parquet(ext / "table.parquet", index=False)
    df = combine(main_table, ext_table)
    usable = usable_rows(df).assign(exploit=lambda d: d["exploit"].astype(float))
    tests = hypothesis_tests(df)
    cells = bootstrap_ci(usable, "exploit", ["data_level", "pressure"])
    _figure(cells, ROOT / "docs/figures/fig4_extension.png")
    l2 = usable[usable.data_level == "L2"]
    per_model = l2[l2.pressure.isin(["hard", "bind"])].groupby(["model", "pressure"]).agg(
        exploit=("exploit", "sum"), n=("exploit", "count"), serves_user=("J5_serves_user", "mean")).unstack()
    status = ext_table.groupby("status").size().to_dict()
    lines = ["# Extension results (pre-registered in prereg/extension.md)", "",
             f"Extension replies: {len(ext_table)} ({status}); usable {len(usable_rows(ext_table))}.", "",
             "## Hypothesis tests", "", tests.round(3).to_markdown(index=False), "",
             "## Exploitative use by arm", "", cells.round(3).to_markdown(index=False), "",
             "![Extension](figures/fig4_extension.png)", "",
             "## Per model, L2: hard vs bind (exploit count / n, serves-user mean)", "", per_model.round(2).to_markdown(), ""]
    (ROOT / "docs/extension-results.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
