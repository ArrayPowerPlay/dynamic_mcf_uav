"""Shared candidate path set (decisions D2, D32, D37): every path-based algorithm chooses from the same base.

For each demand, in this order:
1. the `k_paths` cheapest simple paths (Yen, on the currently usable network; paths tied in cost with the
   k-th are all kept, so a list may be longer than k). Capacity is ignored here;
2. the paths the splittable LP optimum uses for the demand's (src, dst) pair, not already listed (D37,
   `lp_paths: true`; core/lp_paths.py). The LP knows capacities, so these are the detours Yen misses;
3. the old solution's path when it is still a valid path and not already listed (so the old solution stays
   representable). Only warm-start algorithms get the old path (D32); from-scratch ones get the set without
   it (`old_solution=None`).
The set depends only on (network, demands, penalties, old_solution), never on the algorithm's name: the
caller decides whether to pass `old_solution`. With `lp_paths: false` it is the plain Yen set of D2, bit for bit.

The paths of one demand do not depend on the other demands, so a set may be built for a `subset` of the
demands only (the others get no candidate). Algorithms that route only some demands (repair-only B2) use this to skip the Yen work for demands they keep; their paths are identical to the ones a
full build would give. Algorithms that may route any demand must reject such a partial set (`covers`).

Config: configs/candidates.yaml.
"""
from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import dataclass, replace

import numpy as np

from .evaluate import EvalParams, default_params, path_validity
from .lp_paths import LpPaths, build_lp_paths
from .network import Demand, Network, Path, Solution
from .paths import candidate_paths, path_unit_cost
from .utils import load_config


@dataclass(frozen=True)
class CandidateSet:
    """Candidate paths per demand. `paths[k][i]` is path i of demand k, `unit_cost[k][i]` its cost per unit.

    `subset` is None for a full set; otherwise only the demands in it have candidates computed (the others
    have an empty list that does NOT mean "unreachable").
    """

    paths: tuple[tuple[Path, ...], ...]
    unit_cost: tuple[np.ndarray, ...]
    build_time: float  # seconds spent building the set, LP part included (reported separately, not algorithm runtime, D24)
    n_injected: int  # old paths appended because Yen did not list them
    subset: frozenset[int] | None = None
    n_lp: int = 0  # LP paths appended because Yen did not list them (summed over demands)
    lp_time: float = 0.0  # seconds of `build_time` spent on the LP and its decomposition (column lp_path_time)

    def counts(self) -> np.ndarray:
        """Number of candidates per demand."""
        return np.array([len(p) for p in self.paths], dtype=np.int64)

    def covers(self, demand_ids: Iterable[int]) -> bool:
        """True if candidates were computed for every demand in `demand_ids`."""
        return self.subset is None or set(demand_ids) <= self.subset


def lp_paths_enabled(override: bool | None = None) -> bool:
    """Whether the LP part is on: `override` if given, else `lp_paths` of configs/candidates.yaml (D37)."""
    return bool(load_config("configs/candidates.yaml")["lp_paths"] if override is None else override)


def build_candidates(network: Network, demands: list[Demand], k_paths: int | None = None,
                     old_solution: Solution | None = None, inject_old_path: bool | None = None,
                     subset: Iterable[int] | None = None, lp_paths: bool | None = None,
                     params: EvalParams | None = None) -> CandidateSet:
    """Build the shared candidate set; arguments left as None are read from configs/candidates.yaml.

    With `subset`, Yen runs only for those demand indices (see module docstring). With `lp_paths` the LP part
    is added: the LP is solved with `params` (the scenario's penalties; `default_params` if None) for all
    demands, then only the demands of `subset` take their paths.
    """
    cfg = load_config("configs/candidates.yaml")
    k = cfg["k_paths"] if k_paths is None else k_paths
    inject = cfg["inject_old_path"] if inject_old_path is None else inject_old_path
    use_lp = lp_paths_enabled(lp_paths)
    t0 = time.perf_counter()
    sub = None if subset is None else frozenset(int(i) for i in subset)
    ids = range(len(demands)) if sub is None else sorted(sub)
    yen: list[tuple[Path, ...]] = [()] * len(demands)
    for i, ps in zip(ids, candidate_paths(network, [demands[i] for i in ids], k, include_ties=True)):
        yen[i] = tuple(ps)
    unit = tuple(np.array([path_unit_cost(network, p) for p in ps], dtype=float) for ps in yen)
    cset = CandidateSet(tuple(yen), unit, 0.0, 0, sub)
    if use_lp:
        lp = build_lp_paths(network, demands, params or default_params(network, demands), cfg["lp_min_flow"])
        cset = add_lp_paths(network, demands, cset, lp)
    if inject:
        cset = add_old_paths(network, demands, cset, old_solution)
    return replace(cset, build_time=time.perf_counter() - t0)


def add_lp_paths(network: Network, demands: list[Demand], cset: CandidateSet, lp: LpPaths) -> CandidateSet:
    """Append each demand's LP paths that `cset` does not list yet, cheapest first (before any old path).

    `cset` is the Yen set (without old paths); `lp` is computed once per network state and shared by every
    algorithm. For a partial set only the demands in its subset are touched. The build time grows by the LP time.
    """
    paths = [list(ps) for ps in cset.paths]
    unit = list(cset.unit_cost)
    n_lp = cset.n_lp
    for i, d in enumerate(demands):
        if cset.subset is not None and i not in cset.subset:
            continue
        new = [p for p in lp.paths.get((d.src, d.dst), ()) if p not in paths[i]]
        if new:
            paths[i].extend(new)
            unit[i] = np.append(unit[i], [path_unit_cost(network, p) for p in new])
            n_lp += len(new)
    return replace(cset, paths=tuple(tuple(ps) for ps in paths), unit_cost=tuple(unit),
                   build_time=cset.build_time + lp.time, n_lp=n_lp, lp_time=cset.lp_time + lp.time)


def add_old_paths(network: Network, demands: list[Demand], cset: CandidateSet,
                  old_solution: Solution | None) -> CandidateSet:
    """Append each demand's old path to `cset` if it is still valid and not listed yet (the D2/D32 rule: warm-start algorithms only).

    Lets callers compute the Yen lists once and inject different old solutions into them. For a partial
    set only the demands in its subset are touched.
    """
    if old_solution is None:
        return cset
    paths = [list(ps) for ps in cset.paths]
    unit = list(cset.unit_cost)
    valid = path_validity(network, demands, old_solution.paths)
    n_injected = cset.n_injected
    for i, (old, ok) in enumerate(zip(old_solution.paths, valid)):
        if ok and (cset.subset is None or i in cset.subset) and old not in paths[i]:
            paths[i].append(old)
            unit[i] = np.append(unit[i], path_unit_cost(network, old))
            n_injected += 1
    return replace(cset, paths=tuple(tuple(ps) for ps in paths), unit_cost=tuple(unit), n_injected=n_injected)


def update_candidates(prev: CandidateSet, old_net: Network, new_net: Network, demands: list[Demand],
                      k_paths: int | None = None) -> CandidateSet:
    """Incremental Yen update after an event (decision D21): recompute only the affected demands.

    `prev` must be a full Yen-only set (built with inject_old_path=False, lp_paths=False) for `old_net`; the
    result is the same kind of set for `new_net`, identical to
    `build_candidates(new_net, demands, inject_old_path=False, lp_paths=False)`. Callers add the LP paths
    (`add_lp_paths`, solved again for every event: capacities changed) and then the old paths (`add_old_paths`).

    Why it is exact: events only remove edges (dead edge, dead node) or lower a capacity, so the usable
    graph of `new_net` is a sub-graph of `old_net`'s. If none of a demand's k listed paths touches a removed
    edge, all of them still exist and were the k cheapest before, hence still are. A demand with a listed
    path through a removed edge is recomputed with Yen. Falls back to a full rebuild if the assumption
    breaks (an edge became usable, or costs changed). Because ties at the k-th place are all kept, the set of
    paths equals a full rebuild's; only the order inside a group of equal-cost paths may differ.
    """
    if prev.subset is not None:
        raise ValueError("update_candidates needs a full candidate set, not a subset")
    k = load_config("configs/candidates.yaml")["k_paths"] if k_paths is None else k_paths
    old_ok, new_ok = old_net.usable_mask(), new_net.usable_mask()
    if (new_ok & ~old_ok).any() or not np.array_equal(old_net.cost, new_net.cost):
        return build_candidates(new_net, demands, k, inject_old_path=False, lp_paths=False)
    t0 = time.perf_counter()
    removed = np.flatnonzero(old_ok & ~new_ok)
    gone = set(int(e) for e in removed)
    hit = [i for i, ps in enumerate(prev.paths) if gone and any(not gone.isdisjoint(p) for p in ps)]
    paths = list(prev.paths)
    unit = list(prev.unit_cost)
    for i, ps in zip(hit, candidate_paths(new_net, [demands[i] for i in hit], k, include_ties=True)):
        paths[i] = tuple(ps)
        unit[i] = np.array([path_unit_cost(new_net, p) for p in ps], dtype=float)
    return CandidateSet(tuple(paths), tuple(unit), time.perf_counter() - t0, 0, None)
