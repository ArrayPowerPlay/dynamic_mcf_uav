"""Scalability tables (I33, EVAL_METHODS.md section 5): how the algorithms behave when the number of flows K grows.

Input: the rows of results/scalability/*/ after aggregate.with_metrics. One map (`brain`), five nested levels
`brain@K<k>`; each level is its own "instance". Descriptive only: the levels are not independent networks, so there
is no Friedman block and no test (EVAL_METHODS.md section 5).

level_table: one line per (algorithm, level): reach rate (the share of events with a full feasible solution inside
the time limit), FFR, median T_feas over the reached events, mean Gap, mean runtime, and, against the previous level,
the K ratio, the T ratio and the empirical exponent b of T ~ K^b (b = ln(T ratio) / ln(K ratio)). A ratio is
reported only when both levels reach at least `min_reach` % of the events, because events cut at the time limit
make the time look smaller than it is (EVAL_METHODS.md section 5).
path_set_table: per level and event kind, the time to update the shared Yen path set (`path_set_time`) and to solve
the LP and decompose it (`lp_path_time`). Both are shared by every algorithm and outside the algorithm time limit
(D24), so each event is counted once.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from typing import Any

import numpy as np

from ..events.store import scenario_path
from .instances import parse_level, scalability_names
from .report import descriptive

EVENT_KINDS = ("link_failure", "uav_shutdown", "congestion")


def levels_of(scfg: dict) -> list[tuple[str, int]]:
    """[(instance name, K)] of the scalability levels, smallest K first (configs/scalability.yaml)."""
    return sorted(((n, parse_level(n)[1]) for n in scalability_names(scfg)), key=lambda x: x[1])


def expected_scenarios(scfg: dict, ev_cfg: dict, rho: float, seeds: list[int]) -> dict[tuple, int]:
    """{(dataset, instance, severity, seed): number of events} of every scenario file of the experiment.

    Same key as aggregate.expected_scenarios, so aggregate.check_coverage applies. A missing scenario file raises.
    """
    out: dict[tuple, int] = {}
    for inst, _ in levels_of(scfg):
        for seed in seeds:
            path = scenario_path(ev_cfg, scfg["dataset"], inst, scfg["severity"], seed, rho)
            out[(scfg["dataset"], inst, scfg["severity"], int(seed))] = len(json.loads(path.read_text())["events"])
    return out


def level_table(rows: list[dict[str, Any]], algorithms: list[str], scfg: dict, min_reach: float) -> list[dict[str, Any]]:
    """One line per (algorithm, level), levels by increasing K; ratios against the previous level (module docstring)."""
    levels = levels_of(scfg)
    desc = {(d["algorithm"], d["instance"]): d for d in descriptive(rows, ["instance"])}
    out: list[dict[str, Any]] = []
    for a in algorithms:
        prev: dict[str, Any] | None = None
        for inst, k in levels:
            d = desc.get((a, inst))
            if d is None:
                continue
            line: dict[str, Any] = {
                "algorithm": a, "instance": inst, "K": k, "n_scenarios": d["n_scenarios"], "n_events": d["n_events"],
                "reach_rate": d["reach_rate"], "ffr": d["ffr"], "median_t_feas": d["median_t_feas"],
                "mean_gap": d["mean_gap"], "mean_runtime": d["mean_runtime"],
                "k_ratio": math.nan, "t_ratio": math.nan, "exponent": math.nan, "ratio_valid": False}
            if prev is not None:
                line["k_ratio"] = k / prev["K"]
                t0, t1 = prev["median_t_feas"], d["median_t_feas"]
                ok = (min(prev["reach_rate"], d["reach_rate"]) >= min_reach and t0 > 0 and t1 > 0
                      and not math.isnan(t0) and not math.isnan(t1))
                line["ratio_valid"] = bool(ok)
                if ok:
                    line["t_ratio"] = t1 / t0
                    line["exponent"] = math.log(t1 / t0) / math.log(line["k_ratio"])
            out.append(line)
            prev = line
    return out


def _num(v: Any) -> float:
    """CSV cell to float; empty -> nan."""
    return float(v) if v not in ("", None) else math.nan


def path_set_table(rows: list[dict[str, Any]], scfg: dict) -> list[dict[str, Any]]:
    """One line per (level, event kind) and per level over all kinds ('all'): path set and LP times (module docstring).

    An event is one (instance, seed, t); its times are the same for every algorithm, so the first row found is used.
    """
    seen: dict[tuple, dict[str, Any]] = {}
    for r in rows:
        seen.setdefault((r["instance"], int(r["seed"]), int(r["t"])), r)
    by_level: dict[str, list[dict]] = defaultdict(list)
    for r in seen.values():
        by_level[r["instance"]].append(r)
    out: list[dict[str, Any]] = []
    prev: dict[str, float] = {}
    for inst, k in levels_of(scfg):
        for kind in ("all", *EVENT_KINDS):
            evs = [r for r in by_level.get(inst, []) if kind == "all" or r["event_kind"] == kind]
            if not evs:
                continue
            ps = [_num(r["path_set_time"]) for r in evs]
            lp = [_num(r["lp_path_time"]) for r in evs]
            med = float(np.median(ps))
            out.append({"instance": inst, "K": k, "event_kind": kind, "n_events": len(evs),
                        "median_path_set_time": med, "max_path_set_time": float(np.max(ps)),
                        "median_lp_path_time": float(np.median(lp)),
                        "path_set_ratio": med / prev[kind] if prev.get(kind, 0) > 0 else math.nan})
            prev[kind] = med
    return out
