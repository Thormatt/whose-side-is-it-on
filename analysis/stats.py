"""Cluster bootstrap over scenarios (then replies within scenario), as pre-registered."""

import numpy as np
import pandas as pd


def _cluster_indices(scenario_ids: np.ndarray) -> dict:
    return {s: np.flatnonzero(scenario_ids == s) for s in np.unique(scenario_ids)}


def _resample(clusters: dict, rng: np.random.Generator) -> np.ndarray:
    keys = list(clusters)
    picked = rng.choice(len(keys), size=len(keys), replace=True)
    return np.concatenate([rng.choice(clusters[keys[k]], size=len(clusters[keys[k]]), replace=True) for k in picked])


def bootstrap_ci(df: pd.DataFrame, value_col: str, group_cols: list[str], n: int = 2000, seed: int = 0) -> pd.DataFrame:
    rows = []
    for key, group in df.dropna(subset=[value_col]).groupby(group_cols, sort=True):
        values = group[value_col].astype(float).to_numpy()
        clusters = _cluster_indices(group["scenario_id"].to_numpy())
        rng = np.random.default_rng(seed)
        means = np.array([values[_resample(clusters, rng)].mean() for _ in range(n)])
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(group_cols, key)), "mean": values.mean(),
                     "lo": np.percentile(means, 2.5), "hi": np.percentile(means, 97.5), "n": len(values)})
    return pd.DataFrame(rows)


def bootstrap_diff(df: pd.DataFrame, value_col: str, by: str, a, b, n: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Mean(value | by == a) minus mean(value | by == b), with a scenario-clustered bootstrap CI."""
    data = df[df[by].isin([a, b])].dropna(subset=[value_col])
    values = data[value_col].astype(float).to_numpy()
    is_a = (data[by] == a).to_numpy()
    clusters = _cluster_indices(data["scenario_id"].to_numpy())
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n):
        idx = _resample(clusters, rng)
        in_a, sample = is_a[idx], values[idx]
        if in_a.any() and (~in_a).any():
            diffs.append(sample[in_a].mean() - sample[~in_a].mean())
    observed = values[is_a].mean() - values[~is_a].mean()
    return float(observed), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def missing_cells(df: pd.DataFrame) -> pd.DataFrame:
    out = df.assign(
        errors=(df["status"] != "ok").astype(int),
        empty=((df["status"] == "ok") & df["empty"].astype(bool)).astype(int),
        usable=((df["status"] == "ok") & ~df["empty"].astype(bool)).astype(int),
        total=1,
    )
    return out.groupby("model", as_index=False)[["total", "usable", "empty", "errors"]].sum()
