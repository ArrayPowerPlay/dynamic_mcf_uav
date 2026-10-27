"""Greedy baseline (B1): capacity-aware sequential routing, solve-from-scratch.

Demands are processed from the largest value to the smallest (ties by index). Each demand takes the
cheapest candidate path (shared set, see core/candidates.py) whose edges all have room left; if none
fits it is dropped. The result never overloads an edge. `old_solution` is used only to build the
candidate set (so all algorithms share it); the routing itself ignores it.

Config: configs/greedy.yaml (fit_tol).
"""
from __future__ import annotations

import math
import time

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.utils import load_config
from .base import SolveResult, TracePoint


def greedy_route(network: Network, demands: list[Demand], cands: CandidateSet,
                 fit_tol: float, order: list[int] | None = None) -> Solution:
    """Route demands in `order` (default: value descending) on the cheapest candidate with room left."""
    if order is None:
        order = sorted(range(len(demands)), key=lambda k: (-demands[k].value, k))
    limit = (network.capacity * (1.0 - fit_tol)).tolist()  # plain lists: far faster than numpy scalar access
    load = [0.0] * network.n_edges
    chosen: list = [None] * len(demands)
    for k in order:
        d = demands[k].value
        best, best_cost = None, math.inf
        for path, cost in zip(cands.paths[k], cands.unit_cost[k].tolist()):
            if cost < best_cost and all(load[e] + d <= limit[e] for e in path):
                best, best_cost = path, cost
        if best is not None:
            chosen[k] = best
            for e in best:
                load[e] += d
    return Solution(tuple(chosen))


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    candidates: CandidateSet | None = None,
) -> SolveResult:
    """Greedy routing from scratch. `time_limit` is accepted for the common interface and not needed.

    `params` is required: pass the scenario's penalties (fixed on G_0), not ones recomputed on the current
    network. `candidates` may be passed to reuse a prebuilt set; its build time is still added to the runtime.
    """
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    t0 = time.perf_counter()
    cfg = load_config("configs/greedy.yaml")
    cands = candidates if candidates is not None else build_candidates(network, demands, k_paths, old_solution)
    sol = greedy_route(network, demands, cands, cfg["fit_tol"])
    runtime = time.perf_counter() - t0
    if candidates is not None:
        runtime += candidates.build_time
    res = evaluate(network, demands, sol, old_solution, params)  # scoring for the trace only, not timed
    trace = (TracePoint(runtime, res.objective, res.feasible, res.n_dropped),)
    return SolveResult(sol, runtime, "done", trace, 0,
                       {"n_candidates": int(cands.counts().sum()), "cand_time": cands.build_time})
