"""MILP baseline: unsplittable multi-commodity min-cost flow solved from scratch.

Each demand k is routed on exactly one simple path chosen from the shared candidate set
(core/candidates.py: Yen's k-shortest on the usable graph plus the old path). Formulation:

    x[k, i] in {0, 1}                               demand k uses candidate path i
    sum_i x[k, i] + y[k] = 1                        route or drop (y[k] in [0, 1]; integral at any vertex)
    sum_{k,i: e in path(k,i)} d_k x[k,i] <= u_e (1 - fit_tol)    hard capacity per usable edge
    minimise  sum_{k,i} d_k cost(k,i) x[k,i] + drop_penalty * sum_k d_k y[k]

Capacity is a hard constraint and dropping a demand is the only relief, so a returned solution never
overloads an edge (an overload slack with the same per-unit penalty as a drop would make the solver prefer a
small overload to a drop). For overload-free solutions the model objective equals evaluate's objective.
The relative margin `fit_tol` keeps HiGHS's feasibility tolerance from producing an overload that evaluate's
exact `overload == 0` test would flag; if one still appears after rounding, the smallest flows on the
overloaded edge are dropped (`meta["repaired"]` counts them).

Budget: `time_limit` covers candidate generation, model building and the solve. If the solver ends with no
incumbent (or no time is left), the greedy solution (B1) is returned and `meta["fallback"] == "greedy"`.

Solver: HiGHS (scipy.optimize.milp), same engine used by lp.py. `old_solution` only enters the candidate set
(old path injected); the model has no churn term and the baseline always solves from scratch.

Config: configs/milp.yaml (time_limit, mip_rel_gap, fit_tol); candidate paths: configs/candidates.yaml.
Returns SolveResult (no anytime trace: scipy.optimize.milp has no callback).
"""
from __future__ import annotations

import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Path, Solution
from ..core.utils import load_config
from .base import SolveResult
from .greedy import greedy_route

_STATUS = {0: "optimal", 1: "time_limit", 2: "infeasible", 3: "unbounded", 4: "other"}


def _enforce_capacity(network: Network, demands: list[Demand], chosen: list[Path | None]) -> int:
    """Drop the smallest flows on any edge loaded above its capacity; returns how many were dropped."""
    cap = network.capacity.tolist()
    load = [0.0] * network.n_edges
    for d, p in zip(demands, chosen):
        for e in p or ():
            load[e] += d.value
    dropped = 0
    while True:
        over = [e for e in range(network.n_edges) if load[e] > cap[e]]
        if not over:
            return dropped
        e = over[0]
        users = sorted((k for k, p in enumerate(chosen) if p is not None and e in p),
                       key=lambda k: (demands[k].value, k))
        k = users[0]
        for f in chosen[k]:
            load[f] -= demands[k].value
        chosen[k] = None
        dropped += 1


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    candidates: CandidateSet | None = None,
) -> SolveResult:
    """Solve the unsplittable MCF from scratch via a path-indexed MILP (HiGHS).

    Parameters
    ----------
    network      : current UAV network; only usable edges are used.
    demands      : list of K demands; a demand left unrouted appears as None in the result.
    old_solution : only used to build the candidate set (old path injected); the model ignores it.
    time_limit   : total wall-clock budget (s), candidate generation included; overrides configs/milp.yaml.
    params       : EvalParams, required; only drop_penalty is used (use the scenario's penalties).
    k_paths      : candidate paths per demand; overrides configs/candidates.yaml.
    candidates   : prebuilt candidate set (its build time is charged to the budget and the runtime).

    Returns
    -------
    SolveResult whose solution has one Path (tuple of edge ids) or None per demand.
    """
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    t_start = time.perf_counter()
    cfg = load_config("configs/milp.yaml")
    T = float(cfg["time_limit"] if time_limit is None else time_limit)
    fit_tol = float(cfg["fit_tol"])
    dp = params.drop_penalty
    n_dem = len(demands)
    if n_dem == 0:
        return SolveResult(Solution(()), time.perf_counter() - t_start, "optimal")

    cset = candidates if candidates is not None else build_candidates(network, demands, k_paths, old_solution)
    prior = candidates.build_time if candidates is not None else 0.0

    def spent() -> float:
        return time.perf_counter() - t_start + prior

    meta = {"n_candidates": int(cset.counts().sum()), "cand_time": cset.build_time, "fallback": None,
            "repaired": 0}

    def finish(chosen: list[Path | None], status: str) -> SolveResult:
        return SolveResult(Solution(tuple(chosen)), spent(), status, (), 0, meta)

    # entries[idx] = (demand index, path); costs from the shared set (identical to path_unit_cost)
    entries: list[tuple[int, Path]] = [(k, p) for k, ps in enumerate(cset.paths) for p in ps]
    n_x = len(entries)
    if n_x == 0:
        return finish([None] * n_dem, "optimal")
    n_total = n_x + n_dem  # z = [x | y]
    unit = np.concatenate([u for u in cset.unit_cost])
    value = np.array([demands[k].value for k, _ in entries])
    c = np.concatenate([value * unit, np.array([d.value * dp for d in demands])])

    # (a) assignment / drop rows 0..n_dem-1; (b) one capacity row per edge used by some candidate
    rows = [k for k, _ in entries] + list(range(n_dem))
    cols = list(range(n_x)) + [n_x + k for k in range(n_dem)]
    vals = [1.0] * (n_x + n_dem)
    edge_row: dict[int, int] = {}
    for idx, (k, path) in enumerate(entries):
        for e in path:
            r = edge_row.setdefault(e, n_dem + len(edge_row))
            rows.append(r)
            cols.append(idx)
            vals.append(demands[k].value)
    n_rows = n_dem + len(edge_row)
    b_lo = np.concatenate([np.ones(n_dem), np.full(len(edge_row), -np.inf)])
    b_hi = np.concatenate([np.ones(n_dem),
                           np.array([network.capacity[e] * (1.0 - fit_tol) for e in edge_row])])
    A = coo_matrix((vals, (rows, cols)), shape=(n_rows, n_total)).tocsr()

    integrality = np.zeros(n_total)
    integrality[:n_x] = 1  # x binary; y continuous in [0, 1]
    remaining = T - spent()
    result = None
    if remaining > 0:
        result = milp(c, constraints=LinearConstraint(A, b_lo, b_hi), integrality=integrality,
                      bounds=Bounds(np.zeros(n_total), np.ones(n_total)),
                      options={"time_limit": remaining, "disp": False, "mip_rel_gap": cfg["mip_rel_gap"]})
    status = "time_limit" if result is None else _STATUS.get(result.status, "other")

    if result is None or result.x is None:
        # no incumbent (out of time before the first solution, or numerical failure): greedy fallback
        meta["fallback"] = "greedy"
        sol = greedy_route(network, demands, cset, load_config("configs/greedy.yaml")["fit_tol"])
        return finish(list(sol.paths), status)

    chosen: list[Path | None] = [None] * n_dem
    for idx in np.flatnonzero(result.x[:n_x] > 0.5):
        k, path = entries[int(idx)]
        chosen[k] = path
    meta["repaired"] = _enforce_capacity(network, demands, chosen)
    return finish(chosen, status)
