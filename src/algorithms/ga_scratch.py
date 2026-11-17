"""GA from scratch (B3): the evolutionary rival of WIR-GA that never starts from the old solution.

Same loop, repair, operators and parameters as every GA (ga_base.py); only the initial population is specific:
one greedy chromosome (B1), followed by cheap-biased random ones. Because the best chromosome scored is
returned, B3 is never worse than greedy. B3 is from scratch (D32): its candidate set has no old path, only the shared Yen and LP paths,
and it never reads `old_solution` (the churn term still enters the shared objective through
self.score). Each event starts a new population; nothing is carried over from the previous event.

Config: configs/ga.yaml (shared GA parameters); greedy fit_tol from configs/greedy.yaml.
"""
from __future__ import annotations

import numpy as np

from ..core.candidates import CandidateSet
from ..core.network import Demand, Network, Solution
from .base import register
from .ga_base import GeneticAlgorithm, encode
from .greedy import greedy_route


@register("ga_scratch")
class GAScratch(GeneticAlgorithm):
    """B3: greedy chromosome plus random cheap-biased chromosomes, then the shared GA loop."""

    def initial_population(self, network: Network, demands: list[Demand], old_solution: Solution | None,
                           candidates: CandidateSet, counts: np.ndarray) -> np.ndarray:
        """One greedy chromosome; the GA loop adds the random ones."""
        greedy = greedy_route(network, demands, candidates, self.fit_tol)
        return encode(greedy, candidates, counts)[None, :]
