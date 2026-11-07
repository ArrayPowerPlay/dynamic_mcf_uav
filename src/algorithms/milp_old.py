"""MILP that knows the old solution (B4): the strongest classical rival of "keep the old solution and repair it".

Two modes (config `mode`, or the `mode` argument), both built on milp.solve_model and the shared candidate set:
  fix    keep every old path that is still valid and fits (the repair-only step 1-2 of B2), then solve the
         remaining demands (broken, evicted, previously dropped) exactly, on the capacity the kept flows leave.
         Fast; the churn it causes is the minimum forced by the event plus the evictions.
  churn  re-solve every demand, with `lambda * churn` added to the objective (lambda = params.lam): choosing
         the old path of a demand saves lambda. With lambda = 0 this is the from-scratch MILP.
Starting point: the repair-only solution (B2). scipy.optimize.milp has no warm start, so, to emulate one, the
better of the MILP result and the B2 solution (Deb's rule on evaluate: feasible first, then objective with
params.lam) is returned; `meta["picked"]` says which and `meta["n_dropped"]` counts the returned solution. Without `old_solution` both modes reduce to the from-scratch MILP.

Candidates: in mode "fix" only the demands it routes need paths, so without a prebuilt set Yen runs only
for them (core/candidates.py, subset build: same paths as a full build); mode "churn" builds the full set.
Budget: `time_limit` (default configs/milp.yaml) covers model building and the solve (candidate generation excluded, D24).
With no incumbent in time the B2 solution is returned (`meta["fallback"] == "repair"`). Capacity is a hard
constraint as in milp.py, so the result never overloads an edge.

Config: configs/milp_old.yaml (mode); time_limit, mip_rel_gap, fit_tol from configs/milp.yaml.
"""
from __future__ import annotations

import time

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.utils import load_config
from .base import SolveResult, TracePoint
from .milp import _enforce_capacity, solve_model
from .repair import keep_old, route_unrouted, unrouted

MODES = ("fix", "churn")


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    candidates: CandidateSet | None = None,
    mode: str | None = None,
) -> SolveResult:
    """MILP that uses `old_solution` (see module docstring). `params` is required (scenario penalties)."""
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    mode = load_config("configs/milp_old.yaml")["mode"] if mode is None else mode
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    t0 = time.perf_counter()
    cfg = load_config("configs/milp.yaml")
    T = float(cfg["time_limit"] if time_limit is None else time_limit)
    fit_tol = float(cfg["fit_tol"])
    n_dem = len(demands)
    if n_dem == 0:
        return SolveResult(Solution(()), time.perf_counter() - t0, "optimal")

    # B2 steps 1-2 once: the kept paths serve both the B2 start and, in mode "fix", the fixed flows
    rule = load_config("configs/repair.yaml")["evict_rule"]
    kept, stats = keep_old(network, demands, old_solution, rule)
    free = unrouted(kept)
    if candidates is not None:
        if not candidates.covers(free if mode == "fix" else range(n_dem)):
            raise ValueError(f"candidate set does not cover the demands mode {mode!r} routes")
        cset = candidates
    else:  # mode "fix" only routes the unrouted demands, so Yen runs only for them
        cset = build_candidates(network, demands, k_paths, old_solution, subset=free if mode == "fix" else None)
    skip = cset.build_time if candidates is None else 0.0  # D24: set build time is not algorithm time
    start = route_unrouted(network, demands, kept, cset, fit_tol)  # B2: the warm-start emulation
    meta = {**stats, "mode": mode, "n_candidates": int(cset.counts().sum()), "cand_time": cset.build_time,
            "fallback": None, "repaired": 0, "picked": "repair", "n_free": n_dem}

    if mode == "fix":
        base_load = [0.0] * network.n_edges
        for d, p in zip(demands, kept):
            for e in p or ():
                base_load[e] += d.value
        model_kw = {"free": free, "base_load": base_load}
        meta["n_free"] = len(free)
    else:
        kept = [None] * n_dem
        model_kw = {"old": old_solution, "lam": params.lam}

    remaining = T - (time.perf_counter() - t0 - skip)
    chosen, status = solve_model(network, demands, cset, params.drop_penalty, remaining, cfg["mip_rel_gap"],
                                 fit_tol, **model_kw)
    sol, res = start, evaluate(network, demands, start, old_solution, params)
    if chosen is None:
        meta["fallback"] = "repair"
    else:
        paths = list(kept)
        for k, p in chosen.items():
            paths[k] = p
        meta["repaired"] = _enforce_capacity(network, demands, paths)
        cand = Solution(tuple(paths))
        r_cand = evaluate(network, demands, cand, old_solution, params)
        # the MILP result replaces the B2 start only if it is no worse under Deb's rule (feasible first,
        # then objective): both are built to be feasible, this guards the choice if one is not
        if (not r_cand.feasible, r_cand.objective) <= (not res.feasible, res.objective):
            sol, res, meta["picked"] = cand, r_cand, "milp"
    meta["n_dropped"] = res.n_dropped  # of the returned solution
    runtime = time.perf_counter() - t0 - skip
    return SolveResult(sol, runtime, status, (TracePoint(runtime, res.objective, res.feasible, res.n_dropped),),
                       0, meta)
