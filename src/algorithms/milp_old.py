"""MILP that knows the old solution (B4): the strongest classical rival of "keep the old solution and repair it".

One form only (D15, DECISION_LOG section 37): every demand is re-solved, and `lambda * churn` is added to the
MILP objective (lambda = params.lam): choosing the old path of a demand saves lambda, and so does staying
dropped. The model therefore matches evaluate's objective. With lambda = 0 it is the from-scratch MILP.

Starting point (D33): the repair-only solution (B2: keep_old + route_unrouted), built before the solve (a few
ms, counted in the budget). No MIP start is passed to HiGHS, so, to emulate one, the better of the MILP
result and the B2 solution (Deb's rule on evaluate: feasible first, then objective with params.lam) is
returned; `meta["picked"]` says which ("milp" or "repair"). B4 is therefore never worse than B2, even when
HiGHS runs out of time. Without `old_solution` B2 equals greedy and B4 reduces to the from-scratch MILP.

Candidates: B4 warm-starts from the old solution, so `uses_old_solution = True` (D32): its candidate set holds
the Yen paths plus the old path of each demand when it is still valid. The set must cover every demand.
Budget: `time_limit` (default configs/milp.yaml) covers the B2 start, model building and the solve (candidate
generation excluded, D24). With no incumbent in time the B2 solution is returned (`meta["fallback"] == "repair"`).
Capacity is a hard constraint as in milp.py, so the result never overloads an edge.

Config: configs/milp_old.yaml (B4 has no parameters of its own); time_limit, mip_rel_gap, threads, fit_tol from
configs/milp.yaml; evict_rule from configs/repair.yaml; greedy fit_tol from configs/greedy.yaml.
"""
from __future__ import annotations

import time
from typing import Any

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from .base import Algorithm, SolveResult, register
from .greedy import Greedy
from .milp import Milp, _enforce_capacity, solve_model
from .repair import Repair, keep_old, route_unrouted


@register("milp_old")
class MilpOld(Algorithm):
    """B4 baseline: MILP with a churn penalty, started from (and never worse than) the B2 solution."""

    uses_old_solution = True  # warm start: its candidate set also holds the old paths (D32)

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """As Algorithm, plus the shared MILP, repair and greedy settings read once (not inside the timed _solve)."""
        super().__init__(seed, config)
        milp_cfg = Milp.default_config()
        self.time_limit: float = float(milp_cfg["time_limit"])
        self.mip_rel_gap: float = float(milp_cfg["mip_rel_gap"])
        self.fit_tol: float = float(milp_cfg["fit_tol"])
        self.threads: int = int(milp_cfg["threads"])
        self.evict_rule: str = str(Repair.default_config()["evict_rule"])
        self.greedy_fit_tol: float = float(Greedy.default_config()["fit_tol"])

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Solve with a churn penalty; return the better of the MILP result and the B2 start."""
        n_dem = len(demands)
        if n_dem == 0:
            sol = Solution(())
            self.status = "optimal"
            self.score(sol)
            return sol

        # B2 start (MIP-start emulation): also the fallback when the solver has no incumbent
        kept, stats = keep_old(network, demands, old_solution, self.evict_rule)
        start = route_unrouted(network, demands, kept, candidates, self.greedy_fit_tol)
        self.meta.update({**stats, "fallback": None, "repaired": 0, "picked": "repair"})

        budget = float(self.time_limit if time_limit is None else time_limit)
        remaining = budget - (time.perf_counter() - self._t0)
        chosen, status = solve_model(network, demands, candidates, params.drop_penalty, remaining,
                                     self.mip_rel_gap, self.fit_tol, threads=self.threads,
                                     old=old_solution, lam=params.lam)
        self.status = status
        sol = start
        if chosen is None:
            self.meta["fallback"] = "repair"
        else:
            paths = [chosen[k] for k in range(n_dem)]
            self.meta["repaired"] = _enforce_capacity(network, demands, paths)
            cand = Solution(tuple(paths))
            r_cand = evaluate(network, demands, cand, old_solution, params)
            r_start = evaluate(network, demands, start, old_solution, params)
            # the MILP result replaces the B2 start only if it is no worse under Deb's rule
            if (not r_cand.feasible, r_cand.objective) <= (not r_start.feasible, r_start.objective):
                sol, self.meta["picked"] = cand, "milp"

        self.meta["n_dropped"] = sum(p is None for p in sol.paths)
        self.score(sol)
        return sol


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    candidates: CandidateSet | None = None,
) -> SolveResult:
    """Solve with the MILP that knows `old_solution` (see module docstring). `params` is required.

    `k_paths` overrides configs/candidates.yaml; a prebuilt `candidates` set is used as is (its build time is
    not charged, D24). Without one, the set is built from Yen plus the old paths, as the runner does for B4.
    """
    if candidates is None and k_paths is not None:
        candidates = build_candidates(network, demands, k_paths, old_solution, params=params)
    return MilpOld().solve(network, demands, old_solution, time_limit, params, candidates)
