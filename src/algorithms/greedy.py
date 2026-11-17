"""Greedy baseline (B1): capacity-aware sequential routing, solve-from-scratch.

Demands are processed from the largest value to the smallest (ties by index). Each demand takes the
cheapest candidate path (shared set, see core/candidates.py) whose edges all have room left; if none
fits it is dropped. The result never overloads an edge. Greedy is from scratch: it ignores `old_solution`,
and its candidate set is the plain Yen set without the old path (D32).

`greedy_route` is the shared routing step: B2 (repair.py) uses it with `base` = the kept old paths.

Config: configs/greedy.yaml (fit_tol).
"""
from __future__ import annotations

import math

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Solution
from .base import Algorithm, register


def greedy_route(network: Network, demands: list[Demand], cands: CandidateSet,
                 fit_tol: float, order: list[int] | None = None, base: Solution | None = None) -> Solution:
    """Route demands in `order` (default: value descending) on the cheapest candidate with room left.

    `base` (optional) holds paths that stay fixed and use up capacity first; by default only the demands
    without a path in `base` are routed. The paths in `base` must already fit within the capacities.
    A path fits only if load + d <= capacity * (1 - fit_tol) on every edge.
    """
    chosen: list = [None] * len(demands) if base is None else list(base.paths)
    if order is None:
        order = sorted((k for k in range(len(demands)) if chosen[k] is None),
                       key=lambda k: (-demands[k].value, k))
    limit = (network.capacity * (1.0 - fit_tol)).tolist()  # plain lists: far faster than numpy scalar access
    load = [0.0] * network.n_edges
    for k, p in enumerate(chosen):
        for e in p or ():
            load[e] += demands[k].value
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


@register("greedy")
class Greedy(Algorithm):
    """B1: largest demand first, each on its cheapest candidate with room left, else dropped."""

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Greedy routing from scratch; `time_limit` is not needed (one pass, milliseconds)."""
        sol = greedy_route(network, demands, candidates, self.config["fit_tol"])
        self.meta["n_dropped"] = sum(p is None for p in sol.paths)
        self.score(sol)  # single final answer: one counted fitness call
        return sol
