"""Summary tables of an experiment (descriptive, tests, sensitivity) built from aggregate.py rows.

Descriptive (EVAL_METHODS.md sections 1-4, 7): over event rows, per algorithm and optionally per severity or event
kind; Mean Gap, SD and P90 of Gap, churn rate, FFR, FR, dropped volume and flows, reach rate and median t_feas over reached
events, mean runtime, t_1pct reach rate and median (anytime algorithms only).
Tests (STATISTICAL_TESTING_PLAN.md): one Friedman + Wilcoxon/Holm family per tested metric, on Y[b, a].
Ablation: the WIR-GA variants play the role of algorithms (ablation_rows), so descriptive() and tests() are reused:
Friedman over the variants, then the reference variant (full) against each other one.
Sensitivity (EVAL_METHODS.md section 6): per variant and algorithm, mean over networks of each metric and its
difference to the base variant (ΔGap, ...), with a bootstrap CI over networks.
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np

from .aggregate import block_table
from .stat_tests import bootstrap_ci, compare_to_baselines

TESTED = ("gap", "churn_rate", "t_feas_cap")        # the three Holm families (D34)
SENSITIVITY_METRICS = ("gap", "churn_rate", "ffr", "t_feas_cap")


def _q(values: list[float], q: float) -> float:
    """Quantile ignoring nan; nan if empty."""
    v = [x for x in values if not math.isnan(x)]
    return float(np.quantile(v, q)) if v else math.nan


def _mean(values: list[float]) -> float:
    v = [x for x in values if not math.isnan(x)]
    return float(np.mean(v)) if v else math.nan


def descriptive(rows: list[dict[str, Any]], by: Iterable[str] = ()) -> list[dict[str, Any]]:
    """One line per (algorithm, variant, *by): event-level summary of every metric (module docstring)."""
    by = tuple(by)
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["algorithm"], r.get("variant") or "", *(r[k] for k in by))].append(r)
    out = []
    for key in sorted(groups):
        rs = groups[key]
        gaps = [r["gap"] for r in rs]
        reached_t = [r["t_feas_cap"] for r in rs if r["reached"] == 100.0]
        any_1 = [r for r in rs if not math.isnan(r["reached_1pct"])]
        out.append({
            "algorithm": key[0], "variant": key[1], **dict(zip(by, key[2:])),
            "n_scenarios": len({(r["dataset"], r["instance"], r["severity"], r["seed"]) for r in rs}),
            "n_events": len(rs),
            "mean_gap": _mean(gaps), "sd_gap": float(np.nanstd(gaps, ddof=1)) if len(gaps) > 1 else math.nan,
            "p90_gap": _q(gaps, 0.9),
            "churn_rate": _mean([r["churn_rate"] for r in rs]),
            "ffr": _mean([r["ffr"] for r in rs]), "fr": _mean([r["fr"] for r in rs]),
            "dropped_vol": _mean([r["dropped_vol"] for r in rs]),
            "dropped_flows": _mean([r["dropped_flows"] for r in rs]),
            "reach_rate": _mean([r["reached"] for r in rs]),
            "median_t_feas": float(np.median(reached_t)) if reached_t else math.nan,
            "mean_t_feas_cap": _mean([r["t_feas_cap"] for r in rs]),
            "mean_runtime": _mean([r["runtime"] for r in rs]),
            "reach_rate_1pct": _mean([r["reached_1pct"] for r in any_1]) if any_1 else math.nan,
            "median_t_1pct": _q([r["t_1pct"] for r in any_1], 0.5) if any_1 else math.nan,
        })
    return out


def tests(means: dict[tuple, dict[str, float]], algorithms: list[str], proposed: str, baselines: list[str],
          cfg: dict, metrics: Iterable[str] = TESTED, variant: str = ""
          ) -> tuple[list[dict], list[dict], list[dict], dict[str, tuple]]:
    """(Friedman rows, pairwise rows, block rows, {metric: (blocks, Y)}) for each tested metric.

    The same seed starts every metric (cfg["seed"] + metric index), so adding a metric does not move the others.
    """
    friedman, pairs, block_rows, tables = [], [], [], {}
    for i, m in enumerate(metrics):
        blocks, y, dropped = block_table(means, algorithms, m, variant)
        tables[m] = (blocks, y)
        rng = np.random.default_rng(int(cfg["seed"]) + i)
        fr, rows = compare_to_baselines(y, algorithms, proposed, baselines, cfg, rng)
        friedman.append({"metric": m, "n_blocks": fr["n_blocks"], "k": fr["k"], "statistic": fr["statistic"],
                         "p_perm": fr["p_perm"], "p_chi2": fr["p_chi2"], "n_perm": fr["n_perm"],
                         "seed": int(cfg["seed"]) + i, "blocks_dropped": len(dropped),
                         **{f"rank_{a}": r for a, r in zip(algorithms, fr["mean_ranks"])}})
        pairs += [{"metric": m, **r} for r in rows]
        block_rows += [{"metric": m, "dataset": b[0], "instance": b[1], **dict(zip(algorithms, row))}
                       for b, row in zip(blocks, y)]
    return friedman, pairs, block_rows, tables


def ablation_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Copy of the ablation rows with `algorithm` = variant name and `variant` empty (the variant is the compared unit).

    Call it after aggregate.with_metrics, whose anytime metrics are keyed by the real algorithm (wir_ga).
    """
    return [{**r, "algorithm": r["variant"], "variant": ""} for r in rows]


def sensitivity(means: dict[tuple, dict[str, float]], base_variant: str, cfg: dict,
                metrics: Iterable[str] = SENSITIVITY_METRICS) -> list[dict[str, Any]]:
    """Per (algorithm, variant): mean of each metric over networks and its difference to `base_variant`.

    Network value = mean over seeds per severity, severities with equal weight (block_table with one algorithm).
    The difference uses the networks both variants have (paired). CI: percentile bootstrap of the mean over
    networks (cfg n_boot, seed), as EVAL_METHODS.md section 6.
    """
    variants = sorted({u[1] for u in means})
    algorithms = sorted({u[0] for u in means})
    if base_variant not in variants:
        raise ValueError(f"base variant {base_variant!r} not among the variants {variants}")
    out = []
    for a in algorithms:
        for v in variants:
            row: dict[str, Any] = {"algorithm": a, "variant": v, "variant_params": _params_of(means, a, v)}
            for i, m in enumerate(metrics):
                rng = np.random.default_rng(int(cfg["seed"]) + i)
                nb, yv, _ = block_table(means, [a], m, v)
                bb, yb, _ = block_table(means, [a], m, base_variant)
                row["n_networks"] = len(nb)
                row[m] = float(yv.mean()) if len(nb) else math.nan
                row[f"{m}_ci_lo"], row[f"{m}_ci_hi"] = bootstrap_ci(yv[:, 0], int(cfg["n_boot"]), rng, np.mean)
                base = dict(zip(bb, yb[:, 0]))
                d = np.array([val - base[b] for b, val in zip(nb, yv[:, 0]) if b in base])
                row[f"delta_{m}"] = float(d.mean()) if len(d) else math.nan
                row[f"delta_{m}_ci_lo"], row[f"delta_{m}_ci_hi"] = bootstrap_ci(d, int(cfg["n_boot"]), rng, np.mean)
            out.append(row)
    return out


def _params_of(means: dict[tuple, dict[str, Any]], algorithm: str, variant: str) -> str:
    """variant_params JSON of a (algorithm, variant) pair, as stored by the runner ('' if absent)."""
    for u, m in means.items():
        if u[0] == algorithm and u[1] == variant:
            return m.get("variant_params", "")
    return ""


def write_table(path: Path, rows: list[dict[str, Any]]) -> Path:
    """Write rows to a CSV (columns = union of keys in first-seen order); floats as repr, nan as empty."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for r in rows:
        fields += [k for k in r if k not in fields]

    def cell(v: Any) -> Any:
        if isinstance(v, float) and math.isnan(v):
            return ""
        if isinstance(v, (list, tuple, dict)):
            return json.dumps(v)
        return v
    with path.open("x", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows({k: cell(v) for k, v in r.items()} for r in rows)
    return path
