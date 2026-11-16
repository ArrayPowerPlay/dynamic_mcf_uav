"""MILP that knows the old solution (B4): the strongest classical rival of "keep the old solution and repair it".

Two modes (config `mode`, or the `mode` argument), both built on milp.solve_model and the shared candidate set:
  churn  (default) re-solve every demand, with `lambda * churn` added to the objective (lambda = params.lam):
         choosing the old path of a demand saves lambda. With lambda = 0 this is the from-scratch MILP.
  fix    keep every old path that is still valid and fits (the repair-only step 1-2 of B2), then solve the
         remaining demands (broken, evicted, previously dropped) exactly, on the capacity the kept flows leave.
         Fast; the churn it causes is the minimum forced by the event plus the evictions.

Starting point: the repair-only solution (B2). scipy.optimize.milp has no MIP start, so, to emulate one, the
better of the MILP result and the B2 solution (Deb's rule on evaluate: feasible first, then objective with
params.lam) is returned; `meta["picked"]` says which and `meta["n_dropped"]` counts the returned solution.
Without `old_solution` both modes reduce to the from-scratch MILP.

Candidates: in mode "fix" only the demands it routes need paths, so without a prebuilt set Yen runs only
for them (core/candidates.py, subset build: same paths as a full build); mode "churn" requires the full set.
Budget: `time_limit` (default configs/milp.yaml) covers the B2 start, model building and the solve (candidate
generation excluded, D24). With no incumbent in time the B2 solution is returned (`meta["fallback"] == "repair"`).
Capacity is a hard constraint as in milp.py, so the result never overloads an edge.

Config: configs/milp_old.yaml (mode); time_limit, mip_rel_gap, fit_tol from configs/milp.yaml;
evict_rule from configs/repair.yaml; greedy_fit_tol from configs/greedy.yaml.
"""
from __future__ import annotations

import time
from typing import Any

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Path, Solution
from .base import Algorithm, SolveResult, register
from .greedy import Greedy
from .milp import Milp, _enforce_capacity, solve_model
from .repair import Repair, keep_old, route_unrouted, unrouted

MODES = ("churn", "fix")


@register("milp_old")
class MilpOld(Algorithm):
    """B4 baseline: old-solution-aware MILP with warm-start emulation from B2."""

    needs_full_candidates = False  # mode 'fix' accepts subset candidates; mode 'churn' checks full coverage

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """Initialize parameters once from configs to avoid disk I/O in _solve."""
        base_cfg = {
            **Milp.default_config(),
            "evict_rule": Repair.default_config().get("evict_rule", "largest"),
            "greedy_fit_tol": Greedy.default_config().get("fit_tol", 1e-9),
            **self.default_config(),
        }
        if config is not None:
            base_cfg.update(config)
        super().__init__(seed, base_cfg)

        self.time_limit: float = float(self.config.get("time_limit", 30.0))
        self.mip_rel_gap: float = float(self.config.get("mip_rel_gap", 1e-4))
        self.fit_tol: float = float(self.config.get("fit_tol", 1e-9))
        self.greedy_fit_tol: float = float(self.config.get("greedy_fit_tol", 1e-9))
        self.evict_rule: str = str(self.config.get("evict_rule", "largest"))
        self.mode: str = str(self.config.get("mode", "churn"))
        if self.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {self.mode!r}")

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Solve MCF using old solution information; picks better of MILP and B2 repair."""
        n_dem = len(demands)
        if n_dem == 0:
            sol = Solution(())
            self.status = "optimal"
            self.score(sol)
            return sol

        # Step 1: B2 start (warm-start emulation)
        kept, stats = keep_old(network, demands, old_solution, self.evict_rule)
        free = unrouted(kept)

        # Check candidate coverage
        if self.mode == "churn":
            if not candidates.covers(range(n_dem)):
                raise ValueError("candidate set does not cover every demand in mode 'churn'")
        else:  # mode == "fix"
            if not candidates.covers(free):
                raise ValueError(f"candidate set does not cover every unrouted demand in mode 'fix'")

        start = route_unrouted(network, demands, kept, candidates, self.greedy_fit_tol)
        n_free = n_dem if self.mode == "churn" else len(free)
        self.meta.update({**stats, "mode": self.mode, "fallback": None, "repaired": 0,
                          "picked": "repair", "n_free": n_free})

        # Step 2: If fix mode and nothing was broken/evicted, return kept solution immediately
        if self.mode == "fix" and len(free) == 0:
            self.status = "optimal"
            self.meta["n_dropped"] = sum(1 for p in start.paths if p is None)
            self.score(start)
            return start

        # Step 3: Model setup
        if self.mode == "fix":
            base_load = [0.0] * network.n_edges
            for d, p in zip(demands, kept):
                for e in p or ():
                    base_load[e] += d.value
            model_kw = {"free": free, "base_load": base_load}
            kept_paths = list(kept)
        else:
            model_kw = {"old": old_solution, "lam": params.lam}
            kept_paths = [None] * n_dem

        # Step 4: Solve with remaining time budget
        T = float(self.time_limit if time_limit is None else time_limit)
        remaining = T - (time.perf_counter() - self._t0)
        chosen, status = solve_model(network, demands, candidates, params.drop_penalty, remaining,
                                     self.mip_rel_gap, self.fit_tol, **model_kw)
        self.status = status

        # Step 5: Deb's rule comparison between MILP result and B2 start
        sol = start
        if chosen is None:
            self.meta["fallback"] = "repair"
        else:
            paths = list(kept_paths)
            for k, p in chosen.items():
                paths[k] = p
            self.meta["repaired"] = _enforce_capacity(network, demands, paths)
            cand = Solution(tuple(paths))
            r_cand = evaluate(network, demands, cand, old_solution, params)
            r_start = evaluate(network, demands, start, old_solution, params)

            # Deb's rule: feasible first, then objective with params.lam
            if (not r_cand.feasible, r_cand.objective) <= (not r_start.feasible, r_start.objective):
                sol, self.meta["picked"] = cand, "milp"

        self.meta["n_dropped"] = sum(1 for p in sol.paths if p is None)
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
    mode: str | None = None,
) -> SolveResult:
    """MILP that uses `old_solution` (see module docstring). `params` is required (scenario penalties)."""
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    config: dict[str, Any] = {}
    if mode is not None:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
        config["mode"] = mode
    algo = MilpOld(config=config)
    if candidates is None and k_paths is not None:
        if algo.mode == "fix":
            kept, _ = keep_old(network, demands, old_solution, algo.evict_rule)
            subset = unrouted(kept)
        else:
            subset = None
        candidates = build_candidates(network, demands, k_paths, old_solution, subset=subset)
    return algo.solve(network, demands, old_solution, time_limit, params, candidates)
