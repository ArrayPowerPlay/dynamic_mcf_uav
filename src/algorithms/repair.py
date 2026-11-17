"""Repair-only baseline (B2): keep the old solution, fix only what the event broke, no search.

Steps after an event (shared candidate set, see core/candidates.py):
  1. keep every old path that is still a valid path on the new network;
  2. while an edge carries more than its (reduced) capacity, evict a flow from it, chosen by `evict_rule`
     (see evict_overloaded);
  3. route the unrouted demands (broken, evicted, or dropped before) largest first, each on the cheapest
     candidate with room left, otherwise drop it (same rule as the greedy baseline B1).
Without `old_solution` nothing is kept and the result equals B1. The result never overloads an edge.
This is the warm-started GA (WIR-GA) without the GA: if WIR-GA does not beat it, the search adds nothing.

Steps 1-2 (`keep_old`) and step 3 (`route_unrouted`) are module-level functions so that B4 (milp_old)
and B5 (repair + local search) can reuse them.

Config: configs/repair.yaml (evict_rule); the capacity margin `fit_tol` for new placements is read from
the greedy baseline's config (configs/greedy.yaml), so both use one value.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams, load_in_demand_order, path_validity
from ..core.network import Demand, Network, Solution
from .base import Algorithm, register
from .greedy import Greedy, greedy_route


EVICT_RULES = ("largest", "smallest_sufficient", "most_edges", "most_edges_sufficient")


def evict_overloaded(network: Network, demands: list[Demand], kept: list, rule: str,
                     prefer: Collection[int] | None = None) -> list[int]:
    """Set flows in `kept` to None until no edge carries more than its capacity; returns the evicted indices.

    The threshold is the capacity itself (what evaluate checks), not the fit_tol margin used for new
    placements, so a feasible old solution is never touched. Loads are summed in demand order, as in
    evaluate, and re-summed (never decremented) after each eviction, so "within capacity" here means
    exactly what evaluate computes. Which flow leaves an overloaded edge e (excess = load - capacity)
    depends on `rule`:
      largest                the largest flow on e;
      smallest_sufficient    the smallest flow that alone removes the excess, else the largest;
      most_edges             the flow crossing the most overloaded edges, then the largest;
      most_edges_sufficient  the flow crossing the most overloaded edges, then as smallest_sufficient.
    Remaining ties go to the lowest demand index. With `prefer` (used by WIR-GA: the flows whose gene just
    changed), flows in it leave first and `rule` only breaks ties inside each group; None keeps the plain rule.
    `kept` is modified in place.
    """
    if rule not in EVICT_RULES:
        raise ValueError(f"evict rule must be one of {EVICT_RULES}, got {rule!r}")
    cap = network.capacity.tolist()
    load = [0.0] * network.n_edges
    users: dict[int, set[int]] = {}
    for k, p in enumerate(kept):
        for e in p or ():
            load[e] += demands[k].value
            users.setdefault(e, set()).add(k)

    def base_key(j: int, excess: float) -> tuple:
        v = demands[j].value
        size = (-v, j) if rule in ("largest", "most_edges") else ((0, v, j) if v >= excess else (1, -v, j))
        if rule.startswith("most_edges"):
            return (-sum(load[f] > cap[f] for f in kept[j]), *size)
        return size

    def key(j: int, excess: float) -> tuple:
        return base_key(j, excess) if prefer is None else (j not in prefer, *base_key(j, excess))

    evicted: list[int] = []
    for e in sorted((e for e in users if load[e] > cap[e]), key=lambda e: (cap[e] - load[e], e)):
        while load[e] > cap[e] and users[e]:
            excess = load[e] - cap[e]
            k = min(users[e], key=lambda j: key(j, excess))
            for f in kept[k]:
                users[f].discard(k)
                # re-sum instead of subtracting: a running difference can round below evaluate's sum
                load[f] = load_in_demand_order(demands, users[f])
            kept[k] = None
            evicted.append(k)
    return evicted


def keep_old(network: Network, demands: list[Demand], old_solution: Solution | None,
             rule: str) -> tuple[list, dict[str, int]]:
    """Steps 1-2: old paths that are still valid and fit after evicting flows from overloaded edges (`rule`).

    Returns the kept paths (None where a demand is unrouted; a new list, `old_solution` is not changed)
    and counts {n_kept, n_broken, n_evicted}. The kept paths never overload an edge.
    """
    if old_solution is None:
        old_solution = Solution((None,) * len(demands))
    valid = path_validity(network, demands, old_solution.paths)
    kept = [p if ok else None for p, ok in zip(old_solution.paths, valid)]
    n_broken = sum(1 for p, ok in zip(old_solution.paths, valid) if p is not None and not ok)
    evicted = evict_overloaded(network, demands, kept, rule)
    return kept, {"n_kept": sum(p is not None for p in kept), "n_broken": n_broken, "n_evicted": len(evicted)}


def unrouted(kept: list) -> list[int]:
    """Indices of demands without a kept path: the only ones step 3 needs candidates for."""
    return [k for k, p in enumerate(kept) if p is None]


def route_unrouted(network: Network, demands: list[Demand], kept: list, cands: CandidateSet,
                   fit_tol: float) -> Solution:
    """Step 3: greedy routing (as B1) of the unrouted demands on the capacity the kept paths leave free.

    `cands` may be a partial set, but it must cover every unrouted demand.
    """
    if not cands.covers(unrouted(kept)):
        raise ValueError("candidate set does not cover every unrouted demand")
    return greedy_route(network, demands, cands, fit_tol, base=Solution(tuple(kept)))


@register("repair")
class Repair(Algorithm):
    """B2: keep valid old paths, evict flows from overloaded edges, greedily route the rest."""

    uses_old_solution = True  # warm start: its candidate set also holds the old paths (D32)
    needs_full_candidates = False  # only the unrouted demands need candidates (checked in route_unrouted)

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """As Algorithm, plus `fit_tol` read once from configs/greedy.yaml (not inside the timed _solve)."""
        super().__init__(seed, config)
        self.fit_tol: float = Greedy.default_config()["fit_tol"]

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Repair `old_solution` for `network`; `time_limit` is not needed (one pass, milliseconds)."""
        kept, stats = keep_old(network, demands, old_solution, self.config["evict_rule"])
        sol = route_unrouted(network, demands, kept, candidates, self.fit_tol)
        self.meta.update(stats, n_dropped=sum(p is None for p in sol.paths))
        self.score(sol)  # single final answer: one counted fitness call
        return sol
