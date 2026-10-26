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

from dataclasses import dataclass

import numpy as np

from .network import Demand, Network, Solution
from .paths import candidate_paths, path_nodes, path_unit_cost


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


def _valid(network: Network, usable: np.ndarray, d: Demand, path: tuple[int, ...]) -> bool:
    """True if `path` is a simple d.src -> d.dst path using only usable edges."""
    if not path or not all(usable[e] for e in path):
        return False
    try:
        nodes = path_nodes(network, path, d.src)
    except ValueError:
        return False
    return nodes[-1] == d.dst and len(set(nodes)) == len(nodes)


def evaluate(network: Network, demands: list[Demand], solution: Solution,
             old_solution: Solution | None = None, params: EvalParams = EvalParams()) -> EvalResult:
    """Score `solution` on `network` (see module docstring for exact definitions)."""
    if len(solution.paths) != len(demands):
        raise ValueError("solution must have one path (or None) per demand")
    usable = network.usable_mask()
    load = np.zeros(network.n_edges)
    cost = 0.0
    dropped_vol = 0.0
    n_dropped = n_invalid = 0
    for d, p in zip(demands, solution.paths):
        if p is None:
            n_dropped += 1
            dropped_vol += d.value
        elif _valid(network, usable, d, p):
            np.add.at(load, list(p), d.value)
            cost += d.value * path_unit_cost(network, p)
        else:
            n_invalid += 1
            dropped_vol += d.value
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
