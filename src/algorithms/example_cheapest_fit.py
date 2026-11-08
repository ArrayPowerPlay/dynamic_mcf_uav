"""Example algorithm (template for new ones): each demand takes its cheapest candidate path that still has room.

Copy this file when writing a new algorithm. It shows the minimum: subclass Algorithm, decorate with
@register, implement `_solve`, and score the final solution with `self.score`. It is deliberately simple
(no search, no use of old_solution) and is only meant for trying the pipeline.
"""
from __future__ import annotations

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Solution
from .base import Algorithm, register


@register("example_cheapest_fit")
class ExampleCheapestFit(Algorithm):
    """Largest demand first; take the cheapest candidate whose edges all have room, else drop the demand."""

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Greedy capacity-aware routing over the shared candidate set."""
        load = [0.0] * network.n_edges
        cap = network.capacity.tolist()
        paths: list = [None] * len(demands)
        for k in sorted(range(len(demands)), key=lambda i: -demands[i].value):
            d = demands[k].value
            order = sorted(range(len(candidates.paths[k])), key=lambda i: candidates.unit_cost[k][i])
            for i in order:  # cheapest first
                p = candidates.paths[k][i]
                if all(load[e] + d <= cap[e] for e in p):
                    paths[k] = p
                    for e in p:
                        load[e] += d
                    break
        sol = Solution(tuple(paths))
        self.score(sol)  # one counted fitness call; also records the trace point
        return sol
