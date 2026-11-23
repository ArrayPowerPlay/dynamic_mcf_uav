"""Repair + local search baseline (B5): start from the B2 solution, then rip up and reroute one flow at a time.

B5 is the "improve without evolution" control of WIR-GA (BASELINE.md section 7): if WIR-GA beats B5 within the
same budget, the gain comes from the evolutionary search, not from improving the repaired solution at all.

Steps (shared candidate set, see core/candidates.py):
  1. start = the B2 solution (repair.keep_old + repair.route_unrouted), always built and scored, even if that
     alone exceeds `time_limit` (grace rule, as the GAs' first individual), so an answer always exists;
  2. one pass tries every demand once, in `order`: rip demand k up (routed or dropped) and put it on the candidate
     with room left that minimises d_k * unit_cost + lam * [path != old path of k]; this is the part of the
     objective that depends on k's own path (dropping is never chosen: the drop penalty dominates any path).
     Room is checked as in greedy (load + d <= capacity * (1 - fit_tol)), only on the edges the current path
     of k does not already use. If that path differs from the current one, the trial solution is scored
     through `self.score`, and kept only if it is feasible and its objective is lower by more than
     `improve_tol` (relative), otherwise undone (first improvement);
  2b. make room (`make_room: true`): a dropped demand k that fits on no candidate is tried on each of its
     candidates, cheapest first: put k on it, evict the flows blocking it from overloaded edges
     (repair.evict_overloaded, `evict_rule`, other flows always before k), then route every unrouted demand
     greedily (greedy.greedy_route, as B2's step 3). The trial is scored and kept under the same rule as in
     step 2; the first kept candidate ends the attempt for k. This is the rip-up-and-reroute move a single-flow
     move cannot make: the blocking flows may have to move to dearer paths, which alone raises the objective;
  3. stop when a whole pass keeps no move (status "local_optimum") or at the time limit ("time_limit").
Only strict improvements are kept, so the search always ends and never moves a flow without a gain. Every
kept move is feasible, so the result never overloads an edge and is never worse than B2.

Candidates: B5 warm-starts from the old solution, so `uses_old_solution = True` (D32). It may reroute any
demand, so the set must cover every demand. Randomness (order "random" only): self.rng.

Config: configs/repair_ls.yaml (order, improve_tol, make_room); evict_rule from configs/repair.yaml, fit_tol from
configs/greedy.yaml (one source each, as in B2, B4 and the GAs).
"""
from __future__ import annotations

import math
import time
from typing import Any

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Path, Solution
from .base import Algorithm, register
from .greedy import Greedy, greedy_route
from .repair import Repair, evict_overloaded, keep_old, route_unrouted

ORDERS = ("largest", "random")


def edge_loads(network: Network, demands: list[Demand], paths: list) -> list[float]:
    """Load of every edge, summed in demand order (as greedy_route and evaluate do)."""
    load = [0.0] * network.n_edges
    for k, p in enumerate(paths):
        for e in p or ():
            load[e] += demands[k].value
    return load


def best_reroute(k: int, d: float, current: Path | None, old: Path | None, cands: CandidateSet,
                 load: list[float], limit: list[float], lam: float) -> Path | None:
    """Candidate of demand k with room left that minimises d * unit_cost + lam * [path != old].

    `load` includes k on `current`; edges of `current` keep their load when k moves within them, so only the
    other edges need room for d. The current path wins ties (no move without a gain); None if k is dropped
    and nothing fits.
    """
    used = set(current or ())
    best, best_key = None, math.inf
    paths, unit = cands.paths[k], cands.unit_cost[k].tolist()
    if current is not None and current in paths:
        best, best_key = current, d * unit[paths.index(current)] + (lam if current != old else 0.0)
    for path, cost in zip(paths, unit):
        key = d * cost + (lam if path != old else 0.0)
        if key < best_key and all(load[e] + d <= limit[e] for e in path if e not in used):
            best, best_key = path, key
    return best


def make_room(network: Network, demands: list[Demand], paths: list, k: int, path: Path, cands: CandidateSet,
              fit_tol: float, rule: str) -> Solution:
    """Put demand k on `path`, evict the flows that now overload an edge, and greedily route every unrouted demand.

    The flows other than k leave first (k is evicted only if `path` cannot hold it at all). `paths` must not
    overload any edge and is not changed. The result never overloads an edge.
    """
    trial = list(paths)
    trial[k] = path
    others = set(range(len(demands)))
    others.discard(k)
    evict_overloaded(network, demands, trial, rule, prefer=others)
    return greedy_route(network, demands, cands, fit_tol, base=Solution(tuple(trial)))


@register("repair_ls")
class RepairLS(Algorithm):
    """B5: the B2 solution improved by first-improvement rip-up-and-reroute of single flows."""

    uses_old_solution = True  # warm start: its candidate set also holds the old paths (D32)

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """As Algorithm, plus the shared repair and greedy settings read once (not inside the timed _solve)."""
        super().__init__(seed, config)
        if self.config["order"] not in ORDERS:
            raise ValueError(f"order must be one of {ORDERS}, got {self.config['order']!r}")
        if self.config["improve_tol"] < 0:
            raise ValueError("improve_tol must be >= 0")
        self.fit_tol: float = float(Greedy.default_config()["fit_tol"])
        self.evict_rule: str = str(Repair.default_config()["evict_rule"])

    def _order(self, demands: list[Demand]) -> list[int]:
        """Demand indices in the order one pass tries them."""
        if self.config["order"] == "random":
            return self.rng.permutation(len(demands)).tolist()
        return sorted(range(len(demands)), key=lambda k: (-demands[k].value, k))

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Repair `old_solution`, then hill-climb until a local optimum or the time limit."""
        deadline = math.inf if time_limit is None else time.perf_counter() + time_limit
        n_dem = len(demands)

        # step 1: the B2 solution (grace rule: always built and scored)
        kept, stats = keep_old(network, demands, old_solution, self.evict_rule)
        cur = list(route_unrouted(network, demands, kept, candidates, self.fit_tol).paths)
        cur_obj = self.score(Solution(tuple(cur))).objective
        start_dropped = sum(p is None for p in cur)

        old = list(old_solution.paths) if old_solution is not None else [None] * n_dem
        limit = (network.capacity * (1.0 - self.fit_tol)).tolist()
        load = edge_loads(network, demands, cur)
        tol = float(self.config["improve_tol"])
        room = bool(self.config["make_room"])
        count = {"n_tried": 0, "n_moves": 0, "n_room_tried": 0, "n_room_moves": 0}
        n_passes = 0
        self.status = "local_optimum"

        def keep_if_better(trial: list, kind: str) -> bool:
            """Score `trial`; adopt it if it is feasible and strictly better than the current solution."""
            nonlocal cur, cur_obj, load
            count[f"n_{kind}tried"] += 1
            res = self.score(Solution(tuple(trial)))
            if res.feasible and res.objective < cur_obj - tol * max(1.0, abs(cur_obj)):
                cur, cur_obj = trial, res.objective
                load = edge_loads(network, demands, cur)  # re-summed, never patched: no rounding drift
                count[f"n_{kind}moves"] += 1
                return True
            return False

        def out_of_time() -> bool:
            if time.perf_counter() >= deadline:
                self.status = "time_limit"
                return True
            return False

        # steps 2-3: passes of rip-up and reroute until a pass keeps no move
        improved = n_dem > 0
        while improved and not out_of_time():
            improved = False
            n_passes += 1
            for k in self._order(demands):
                if out_of_time():
                    break
                d = demands[k].value
                new = best_reroute(k, d, cur[k], old[k], candidates, load, limit, params.lam)
                if new is not None:  # step 2: single-flow move
                    if new != cur[k]:
                        trial = list(cur)
                        trial[k] = new
                        improved |= keep_if_better(trial, "")
                    continue
                # step 2b: k is dropped and fits on no candidate; make room for it (never for a routed flow)
                if not room or cur[k] is not None:
                    continue
                unit = candidates.unit_cost[k].tolist()
                for i in sorted(range(len(unit)), key=lambda i: (unit[i], i)):
                    if out_of_time():
                        break
                    path = candidates.paths[k][i]
                    if any(d > limit[e] for e in path):  # k alone does not fit: no eviction can help
                        continue
                    trial = list(make_room(network, demands, cur, k, path, candidates, self.fit_tol,
                                           self.evict_rule).paths)
                    if keep_if_better(trial, "room_"):
                        improved = True
                        break

        self.meta.update(stats, n_passes=n_passes, **count, start_dropped=start_dropped,
                         n_dropped=sum(p is None for p in cur))
        return Solution(tuple(cur))
