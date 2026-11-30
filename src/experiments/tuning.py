"""Parameter tuning on the tuning split (HYPERPARAMETERS.md section 5.2, I12, D11).

A small grid of one algorithm's parameters (configs/tuning.yaml for the GA, configs/tuning_<algorithm>.yaml for
the others) is run with the normal runner on the tuning networks
(rho = 0.4, one severity, a few seeds, lambda = lam_mult * cbar). Each grid point is a variant of one tuning run:
results/tuning/<run>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv (DATA_LAYOUT.md B.5).

Scoring by mean rank: for each scenario (dataset, instance, severity, seed) take each variant's mean gap over the
events, rank the variants (1 = best, ties get the average rank), then average the ranks over all scenarios that
every variant finished with the same number of events (a run with none raises an error). Ranks, not raw cost,
so large networks (much larger costs) do not outweigh small ones. Ties in mean rank go to the variant closest to
the values the run started from (snapshot in its run_meta.yaml): ga.yaml overridden by the tuned algorithm's own
file (`algorithm_config` of the tuning config, else <algorithm>.yaml when it exists).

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
import yaml

from ..events.store import load_scenario, scenario_path

SHORT = {"pop_size": "pop", "mutation_genes": "mut", "cheap_bias": "bias", "tournament": "tour",
         "crossover_prob": "cx", "n_elite": "elite", "mutation_drop_prob": "drop",
         "impact_weight": "iw", "memory_frac": "mem", "make_room": "room", "improve_tol": "tol"}


def _fmt(v: Any) -> str:
    """2.0 -> '2', 0.5 -> '0.5', 20 -> '20', [16, 4] -> '16-4' (a folder-name-safe text)."""
    if isinstance(v, (list, tuple)):
        return "-".join(_fmt(x) for x in v)
    return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def variant_name(params: dict[str, Any]) -> str:
    """Folder name listing every swept value in the given key order.

    E.g. {'pop_size': 50, 'mutation_genes': 2.0} -> 'pop50_mut2'.
    """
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


def scenario_gaps(run_dir: Path, variants: list[str], algorithm: str) -> dict[tuple, dict[str, tuple[float, int]]]:
    """{scenario: {variant: (mean gap % over its events, number of event rows)}} from the CSVs of `algorithm`.

    A scenario = (dataset, instance, severity, seed). Events whose ratio is not finite (LP bound not positive) are
    left out of the mean; a scenario with no usable event is left out for that variant. The row count lets the
    caller drop scenarios that a variant did not finish (e.g. a CSV cut short by a crash).
    """
    out: dict[tuple, dict[str, tuple[float, int]]] = defaultdict(dict)
    for v in variants:
        for f in sorted((run_dir / v).glob("*/*/*_seed*.csv")):
            if f.name.endswith("_trace.csv"):
                continue
            with f.open(newline="") as fh:
                rows = [r for r in csv.DictReader(fh) if r["algorithm"] == algorithm]
            gaps = [100 * (float(r["ratio"]) - 1) for r in rows if math.isfinite(float(r["ratio"]))]
            if gaps:
                r = rows[0]
                out[(r["dataset"], r["instance"], r["severity"], int(r["seed"]))][v] = (float(np.mean(gaps)), len(rows))
    return dict(out)


def complete_scenarios(raw: dict[tuple, dict[str, tuple[float, int]]], variants: list[str],
                       n_events: dict[tuple, int] | None = None) -> dict[tuple, dict[str, float]]:
    """Scenarios every variant finished, as {scenario: {variant: mean gap}}.

    Finished = one row per event: the count stored in the scenario file when `n_events` is given, otherwise
    at least the same count for every variant.
    """
    def done(s: tuple, by_v: dict) -> bool:
        if not all(v in by_v for v in variants):
            return False
        counts = {by_v[v][1] for v in variants}
        return counts == {n_events[s]} if n_events is not None and s in n_events else len(counts) == 1
    return {s: {v: by_v[v][0] for v in variants} for s, by_v in raw.items() if done(s, by_v)}


def mean_ranks(gaps: dict[tuple, dict[str, float]], variants: list[str]) -> tuple[dict[str, float], int, int]:
    """(mean rank per variant, scenarios used, scenarios skipped because some variant is missing)."""
    complete = [s for s in gaps if all(v in gaps[s] for v in variants)]
    total = {v: 0.0 for v in variants}
    for s in complete:
        for v, r in zip(variants, _average_ranks([gaps[s][v] for v in variants])):
            total[v] += r
    n = len(complete)
    return {v: (total[v] / n if n else math.nan) for v in variants}, n, len(gaps) - n


def _distance(a: Any, b: Any) -> float:
    """|log(a / b)| for positive numbers, |a - b| when one is not positive (log undefined), summed over lists;
    0 / 1 (equal / not) for anything that is not a number (names such as B5's order, bools)."""
    if isinstance(a, (list, tuple)):
        return sum(_distance(x, y) for x, y in zip(a, b))
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)):
        return float(a != b)
    return abs(math.log(a / b)) if a > 0 and b > 0 else abs(a - b)


def distance_to_current(params: dict[str, Any], current: dict[str, Any]) -> float:
    """Distance of a grid point to the current configuration (0 = the current one), summed over the swept keys.

    Per value (_distance): numbers |log(a / b)|, or |a - b| when one is not positive (memory_frac = 0); lists
    (impact_weight) element by element; names and bools (B5's order) 0 if equal, 1 if not.
    """
    return sum(_distance(params[k], current[k]) for k in params)


def rank_table(run_dir: Path, grid: dict[str, list], algorithm: str, current: dict[str, Any],
               expected: dict[tuple, int] | None = None) -> list[dict[str, Any]]:
    """One row per variant, best first: mean rank, mean gap, scenarios used; ties broken by distance to `current`.

    `expected` ({scenario: number of events}, every scenario the run should contain) makes a scenario count
    only when each variant has a row for every event, and counts scenarios with no CSV at all.
    Raises ValueError when no scenario was finished by every variant (nothing to rank).
    """
    variants = grid_variants(grid)
    names = [n for n, _ in variants]
    raw = scenario_gaps(run_dir, names, algorithm)
    gaps = complete_scenarios(raw, names, expected)
    ranks, n_used, _ = mean_ranks(gaps, names)
    if n_used == 0:
        raise ValueError(f"no scenario in {run_dir} was finished by every variant: nothing to rank")
    n_missing = len(set(expected) - set(raw)) if expected is not None else 0
    rows = []
    for name, params in variants:
        rows.append({"variant": name, **params, "mean_rank": ranks[name],
                     "mean_gap_pct": float(np.mean([g[name] for g in gaps.values()])),
                     "n_scenarios": n_used, "n_incomplete": len(raw) - n_used, "n_missing": n_missing,
                     "distance_to_current": distance_to_current(params, current)})
    rows.sort(key=lambda r: (r["mean_rank"], r["distance_to_current"]))
    return rows


def load_tuning_meta(run_dir: Path) -> tuple[dict[str, Any], dict[str, Any], dict[tuple, int]]:
    """(tuning config, tuned algorithm's config, {expected scenario: number of events}) as when the run started.

    The algorithm's config is ga.yaml overridden by the algorithm's own file: `algorithm_config` of the tuning
    config, else <algorithm>.yaml when the snapshot has it (wir_ga.yaml); plain ga.yaml for the GA (ga_scratch).

    Scoring reads these snapshots, not today's configs/*.yaml, so re-scoring an old run gives the same table.
    """
    with (run_dir / "run_meta.yaml").open() as f:
        meta = yaml.safe_load(f)
    tcfg = meta["tuning_config"]
    # values the run started from: the shared GA parameters, overridden by the tuned algorithm's own file
    # (algorithm_config, else <algorithm>.yaml when it exists: wir_ga.yaml, repair_ls.yaml)
    own = tcfg.get("algorithm_config", f"{tcfg['algorithm']}.yaml")
    algo_cfg = {**meta["configs"]["ga.yaml"], **meta["configs"].get(own, {})}
    ev_cfg, rho = meta["configs"]["events.yaml"], meta["configs"]["uav.yaml"]["rho"]
    seeds = range(tcfg["first_seed"], tcfg["first_seed"] + tcfg["n_seeds"])
    expected = {(ds, inst, tcfg["severity"], s):
                len(load_scenario(scenario_path(ev_cfg, ds, inst, tcfg["severity"], s, rho)).events)
                for ds, names in meta["networks"].items() for inst in names for s in seeds}
    return tcfg, algo_cfg, expected
