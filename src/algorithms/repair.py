"""Repair-only baseline (B2): keep the old solution, fix only what the event broke, no search.

Steps after an event (shared candidate set, see core/candidates.py):
  1. keep every old path that is still a valid path on the new network;
  2. while an edge carries more than its (reduced) capacity, evict a flow from it, chosen by `evict_rule`
     (see evict_overloaded);
  3. route the unrouted demands (broken, evicted, or dropped before) largest first, each on the cheapest
     candidate with room left, otherwise drop it (same rule as the greedy baseline B1).
Without `old_solution` nothing is kept and the result equals B1. The result never overloads an edge.
This is the warm-started GA (WIR-GA) without the GA: if WIR-GA does not beat it, the search adds nothing.

Config: configs/repair.yaml (evict_rule); the capacity margin `fit_tol` for new placements is shared with the
greedy baseline (configs/greedy.yaml).
"""
from __future__ import annotations

import time

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate, load_in_demand_order, path_validity
from ..core.network import Demand, Network, Solution
from ..core.utils import load_config
from .base import SolveResult, TracePoint
from .greedy import greedy_route


EVICT_RULES = ("largest", "smallest_sufficient", "most_edges", "most_edges_sufficient")


def evict_overloaded(network: Network, demands: list[Demand], kept: list, rule: str) -> list[int]:
    """Set flows to None until no edge carries more than its capacity; returns the evicted indices.

    The threshold is the capacity itself (what evaluate checks), not the fit_tol margin used for new
    placements, so a feasible old solution is never touched. Loads are summed in demand order, as in
    evaluate, and re-summed (never decremented) after each eviction, so "within capacity" here means
    exactly what evaluate computes. Which flow leaves an overloaded edge e (excess = load - capacity) depends on `rule`:
      largest                the largest flow on e;
      smallest_sufficient    the smallest flow that alone removes the excess, else the largest;
      most_edges             the flow crossing the most overloaded edges, then the largest;
      most_edges_sufficient  the flow crossing the most overloaded edges, then as smallest_sufficient.
    Remaining ties go to the lowest demand index.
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

    def key(j: int, excess: float) -> tuple:
        v = demands[j].value
        size = (-v, j) if rule in ("largest", "most_edges") else ((0, v, j) if v >= excess else (1, -v, j))
        if rule.startswith("most_edges"):
            return (-sum(load[f] > cap[f] for f in kept[j]), *size)
        return size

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

    Returns the kept paths (None where a demand is unrouted) and counts (n_kept, n_broken, n_evicted).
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
    """Step 3: greedy routing of the unrouted demands on top of the kept paths."""
    if not cands.covers(unrouted(kept)):
        raise ValueError("candidate set does not cover every unrouted demand")
    return greedy_route(network, demands, cands, fit_tol, base=Solution(tuple(kept)))


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    candidates: CandidateSet | None = None,
    evict_rule: str | None = None,
) -> SolveResult:
    """Repair `old_solution` for `network`. `time_limit` is accepted for the common interface and not needed.

    `params` is required (the scenario's penalties). Without `candidates`, Yen runs only for the demands that
    step 3 routes (subset build, same paths as a full build). A prebuilt `candidates` set (full, or covering
    those demands) is used as is and its build time is not counted in the runtime (D24). `evict_rule` overrides
    configs/repair.yaml.
    """
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    t0 = time.perf_counter()
    fit_tol = load_config("configs/greedy.yaml")["fit_tol"]
    rule = load_config("configs/repair.yaml")["evict_rule"] if evict_rule is None else evict_rule
    kept, stats = keep_old(network, demands, old_solution, rule)
    cands = candidates if candidates is not None else build_candidates(
        network, demands, k_paths, old_solution, subset=unrouted(kept))
    skip = cands.build_time if candidates is None else 0.0  # D24: set build time is not algorithm time
    sol = route_unrouted(network, demands, kept, cands, fit_tol)
    stats["n_dropped"] = sum(p is None for p in sol.paths)
    runtime = time.perf_counter() - t0 - skip
    res = evaluate(network, demands, sol, old_solution, params)  # scoring for the trace only, not timed
    trace = (TracePoint(runtime, res.objective, res.feasible, res.n_dropped),)
    return SolveResult(sol, runtime, "done", trace, 0,
                       {**stats, "n_candidates": int(cands.counts().sum()), "cand_time": cands.build_time})
