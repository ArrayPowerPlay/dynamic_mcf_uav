"""GA parameter tuning on the tuning split (HYPERPARAMETERS.md section 5.2, I12, D11).

A small grid of GA parameters (configs/tuning.yaml) is run with the normal runner on the tuning networks
(rho = 0.4, one severity, a few seeds, lambda = lam_mult * cbar). Each grid point is a variant of one tuning run:
results/tuning/<run>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv (DATA_LAYOUT.md B.5).

Scoring by mean rank: for each scenario (dataset, instance, severity, seed) take each variant's mean gap over the
events, rank the variants (1 = best, ties get the average rank), then average the ranks over all scenarios that
every variant finished. Ranks, not raw cost, so large networks (much larger costs) do not outweigh small ones.
Ties in mean rank go to the variant closest to the current configs/ga.yaml values.

CLI: scripts/tune_ga.py.
"""
from __future__ import annotations

import csv
import itertools
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

SHORT = {"pop_size": "pop", "mutation_genes": "mut", "cheap_bias": "bias", "tournament": "tour",
         "crossover_prob": "cx", "n_elite": "elite", "mutation_drop_prob": "drop", "stall_generations": "stall"}


def _fmt(v: Any) -> str:
    """2.0 -> '2', 0.5 -> '0.5', 20 -> '20'."""
    return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def variant_name(params: dict[str, Any]) -> str:
    """Folder name listing every swept value in the given key order, e.g. {'pop_size': 50, 'mutation_genes': 2.0} -> 'pop50_mut2'."""
    return "_".join(f"{SHORT.get(k, k)}{_fmt(v)}" for k, v in params.items())


def grid_variants(grid: dict[str, list]) -> list[tuple[str, dict[str, Any]]]:
    """All grid points as (variant name, params), keys in the order of `grid`, values in listed order."""
    keys = list(grid)
    out = [(variant_name(dict(zip(keys, vals))), dict(zip(keys, vals))) for vals in itertools.product(*grid.values())]
    names = [n for n, _ in out]
    if len(set(names)) != len(names):
        raise ValueError("two grid points share a variant name")
    return out


def _average_ranks(values: list[float]) -> list[float]:
    """Rank 1 = smallest value; tied values share the average of their ranks."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for m in range(i, j + 1):
            ranks[order[m]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def scenario_gaps(run_dir: Path, variants: list[str], algorithm: str) -> dict[tuple, dict[str, float]]:
    """{scenario: {variant: mean gap (%) over its events}} read from the CSVs of `algorithm` in each variant folder.

    A scenario = (dataset, instance, severity, seed). Events whose LP bound is not positive (ratio NaN) are skipped;
    a scenario with no usable event is left out for that variant.
    """
    out: dict[tuple, dict[str, float]] = defaultdict(dict)
    for v in variants:
        for f in sorted((run_dir / v).glob("*/*/*_seed*.csv")):
            if f.name.endswith("_trace.csv"):
                continue
            with f.open(newline="") as fh:
                rows = [r for r in csv.DictReader(fh) if r["algorithm"] == algorithm]
            gaps = [100 * (float(r["ratio"]) - 1) for r in rows if not math.isnan(float(r["ratio"]))]
            if gaps:
                r = rows[0]
                out[(r["dataset"], r["instance"], r["severity"], int(r["seed"]))][v] = float(np.mean(gaps))
    return dict(out)


def mean_ranks(gaps: dict[tuple, dict[str, float]], variants: list[str]) -> tuple[dict[str, float], int, int]:
    """(mean rank per variant, scenarios used, scenarios skipped because some variant is missing)."""
    complete = [s for s in gaps if all(v in gaps[s] for v in variants)]
    total = {v: 0.0 for v in variants}
    for s in complete:
        for v, r in zip(variants, _average_ranks([gaps[s][v] for v in variants])):
            total[v] += r
    n = len(complete)
    return {v: (total[v] / n if n else math.nan) for v in variants}, n, len(gaps) - n


def distance_to_current(params: dict[str, Any], current: dict[str, Any]) -> float:
    """Sum of |log(value / current value)| over the swept keys (0 = the current configuration)."""
    return sum(abs(math.log(params[k] / current[k])) for k in params)


def rank_table(run_dir: Path, grid: dict[str, list], algorithm: str, current: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per variant, best first: mean rank, mean gap, scenarios used; ties broken by distance to `current`."""
    variants = grid_variants(grid)
    names = [n for n, _ in variants]
    gaps = scenario_gaps(run_dir, names, algorithm)
    ranks, n_used, n_skipped = mean_ranks(gaps, names)
    rows = []
    for name, params in variants:
        used = [gaps[s][name] for s in gaps if all(v in gaps[s] for v in names)]
        rows.append({"variant": name, **params, "mean_rank": ranks[name],
                     "mean_gap_pct": float(np.mean(used)) if used else math.nan,
                     "n_scenarios": n_used, "n_incomplete": n_skipped,
                     "distance_to_current": distance_to_current(params, current)})
    rows.sort(key=lambda r: (r["mean_rank"], r["distance_to_current"]))
    return rows
