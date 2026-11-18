"""The single scoring function used by every algorithm and experiment.

evaluate(network, demands, solution, old_solution, params) -> EvalResult reports
cost, overload, validity and churn. Nothing else in the code base may compute these.

Definitions (k = demand index, P_k = its path, d_k = its value, u_e = capacity of edge e):
- cost      = sum_k d_k * sum_{e in P_k} c_e          over routed, valid demands
- load_e    = sum of d_k over routed demands whose path uses e
- overload  = sum_e max(0, load_e - u_e)
- dropped   = demands with path None (allowed, but penalised in `objective`)
- invalid   = paths that are not a simple src->dst path over usable edges (infeasible)
- churn     = number of demands whose path differs from old_solution
- feasible  = no invalid path and overload == 0
- objective = cost + drop_penalty * (dropped + invalid demand volume) + lam * churn
              + overload_penalty * overload
  Lower is better; this is the single value every search (including GA fitness) minimises.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from .network import Demand, Network, Solution
from .paths import candidate_paths, path_unit_cost


@dataclass(frozen=True)
class EvalParams:
    """Weights of the objective. Penalties are per unit of demand / overload volume."""

    lam: float = 0.0
    drop_penalty: float = 1e3
    overload_penalty: float = 1e3


@dataclass(frozen=True)
class EvalResult:
    """Outcome of evaluate()."""

    cost: float
    overload: float
    n_dropped: int
    n_invalid: int
    churn: int
    feasible: bool
    objective: float


def _walk_ok(eu: list[int], ev: list[int], usable: list[bool], d: Demand, path: tuple[int, ...]) -> bool:
    """Core of is_valid_path on plain Python lists (fast inner loop of evaluate)."""
    if not path:
        return False
    cur, seen = d.src, {d.src}
    for e in path:
        if not usable[e]:
            return False
        u, v = eu[e], ev[e]
        if cur == u:
            cur = v
        elif cur == v:
            cur = u
        else:
            return False  # not contiguous
        if cur in seen:
            return False  # not simple
        seen.add(cur)
    return cur == d.dst


def is_valid_path(network: Network, usable: np.ndarray, d: Demand, path: tuple[int, ...]) -> bool:
    """True if `path` is a simple d.src -> d.dst path using only usable edges."""
    return _walk_ok(network.edge_u.tolist(), network.edge_v.tolist(), usable.tolist(), d, path)


def load_in_demand_order(demands: list[Demand], ids: Iterable[int]) -> float:
    """Load of one edge carrying demands `ids`, summed exactly as evaluate does (index order, plain adds).

    Use it to re-check an edge after removing flows: subtracting from a running total can round below the
    sum evaluate computes, so a solution that looks within capacity could still overload by one ulp.
    """
    total = 0.0
    for k in sorted(ids):
        total += demands[k].value
    return total


def path_validity(network: Network, demands: list[Demand], paths: tuple[tuple[int, ...] | None, ...]) -> list[bool]:
    """Per demand: True if its path is a valid simple src -> dst path over usable edges (None -> False).

    Same test as is_valid_path, converting the network arrays once for the whole list.
    """
    usable = network.usable_mask().tolist()
    eu, ev = network.edge_u.tolist(), network.edge_v.tolist()
    return [p is not None and _walk_ok(eu, ev, usable, d, p) for d, p in zip(demands, paths)]


def evaluate(network: Network, demands: list[Demand], solution: Solution,
             old_solution: Solution | None = None, params: EvalParams = EvalParams()) -> EvalResult:  # noqa: B008 (frozen, safe default)
    """Score `solution` on `network` (see module docstring for exact definitions).

    Works on Python lists and adds all loads in one np.add.at call (same order as per-demand adds), so
    results are bit-identical to the straightforward per-demand version but several times faster.
    """
    if len(solution.paths) != len(demands):
        raise ValueError("solution must have one path (or None) per demand")
    usable = network.usable_mask().tolist()
    eu, ev, unit = network.edge_u.tolist(), network.edge_v.tolist(), network.cost.tolist()
    eids: list[int] = []
    vols: list[float] = []
    cost = 0.0
    dropped_vol = 0.0
    n_dropped = n_invalid = 0
    for d, p in zip(demands, solution.paths):
        if p is None:
            n_dropped += 1
            dropped_vol += d.value
        elif _walk_ok(eu, ev, usable, d, p):
            eids.extend(p)
            vols.extend([d.value] * len(p))
            c = 0.0
            for e in p:  # plain sequential sum, as path_unit_cost (builtin sum() of floats is compensated)
                c += unit[e]
            cost += d.value * c
        else:
            n_invalid += 1
            dropped_vol += d.value
    load = np.zeros(network.n_edges)
    np.add.at(load, np.asarray(eids, dtype=np.int64), np.asarray(vols, dtype=float))
    overload = float(np.maximum(load - network.capacity, 0.0).sum())
    churn = 0 if old_solution is None else sum(a != b for a, b in zip(solution.paths, old_solution.paths))
    objective = (cost + params.drop_penalty * dropped_vol + params.lam * churn
                 + params.overload_penalty * overload)
    return EvalResult(cost, overload, n_dropped, n_invalid, int(churn), n_invalid == 0 and overload == 0.0,
                      objective)


def default_params(network: Network, demands: list[Demand], lam: float = 0.0, factor: float = 10.0) -> EvalParams:
    """Penalty weights = factor * (largest cheapest-path unit cost), so dropping/overloading
    one unit is always worse than routing it on any cheapest path."""
    cands = candidate_paths(network, demands, 1)
    unit = [path_unit_cost(network, c[0]) for c in cands if c]
    m = factor * (max(unit) if unit else 1.0)
    return EvalParams(lam=lam, drop_penalty=m, overload_penalty=m)
