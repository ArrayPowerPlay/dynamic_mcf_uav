"""MILP baseline: unsplittable multi-commodity min-cost flow solved from scratch.

Each demand k is routed on exactly one simple path chosen from the shared candidate set
(core/candidates.py: Yen's k-shortest on the usable graph; no old path, D32). Formulation:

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

Starting point: the greedy solution (B1), built before the solve (a few ms; counted in the budget).
No MIP start is passed to HiGHS, so, to emulate one, the better of the MILP result and the greedy
solution is returned (Deb's rule on evaluate: feasible first, then objective; the churn term is left out
because this baseline ignores the old solution). The result is therefore never worse than greedy, as with a
real MIP start. `meta["picked"]` says which ("milp" or "greedy").

Budget: `time_limit` covers (candidate generation excluded, D24) the greedy start, model building and the solve. If the
solver ends with no incumbent (or no time is left), the greedy solution is returned and
`meta["fallback"] == "greedy"`.

`solve_model` is the shared model builder: it can optimise only a subset of the demands (`free`) on top of
fixed flows (`base_load`) and add a churn term (`old`, `lam`); milp_old.py (B4) uses those options.

Solver: HiGHS through highspy, so that the number of HiGHS threads can be set (`threads`, D38; I31: scipy.optimize.milp
has no such option and HiGHS then uses its default thread pool). lp.py keeps scipy's copy of HiGHS. This baseline never
reads `old_solution` (D32): its candidate set is plain Yen and its model has no churn term, but the reported objective
still includes lam * churn from evaluate.

HiGHS sets its thread pool once per process, at the first solve: a later solve in the same process that asks for another
`threads` value fails, and solve_model raises instead of silently falling back to the start solution.

Config: configs/milp.yaml (time_limit, mip_rel_gap, threads, fit_tol); candidate paths: configs/candidates.yaml.
"""
from __future__ import annotations

import time
from typing import Any

import highspy
import numpy as np
from scipy.sparse import coo_matrix

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate, load_in_demand_order
from ..core.network import Demand, Network, Path, Solution
from .base import Algorithm, SolveResult, register
from .greedy import Greedy, greedy_route

_MS = highspy.HighsModelStatus
# HiGHS model status -> our status (the same groups scipy.optimize.milp used: any stopping limit is "time_limit")
_STATUS = {_MS.kOptimal: "optimal", _MS.kTimeLimit: "time_limit", _MS.kIterationLimit: "time_limit",
           _MS.kSolutionLimit: "time_limit", _MS.kInterrupt: "time_limit", _MS.kInfeasible: "infeasible",
           _MS.kUnbounded: "unbounded", _MS.kUnboundedOrInfeasible: "unbounded"}


def run_highs(c: np.ndarray, A: coo_matrix, b_lo: np.ndarray, b_hi: np.ndarray, n_int: int, time_limit: float,
              mip_rel_gap: float, threads: int) -> tuple[np.ndarray | None, str]:
    """Minimise c @ z s.t. b_lo <= A z <= b_hi, 0 <= z <= 1, z[:n_int] integer, with HiGHS (highspy).

    `threads` is HiGHS's thread count (0 = HiGHS default); it must be the same for every solve of a process.
    Returns (z, status), z None when HiGHS has no feasible solution. Raises RuntimeError if HiGHS reports an
    error (e.g. another thread count than the first solve of the process).
    """
    n_row, n_col = A.shape
    csc = A.tocsc()
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = n_col, n_row
    lp.col_cost_ = np.asarray(c, dtype=float)
    lp.col_lower_, lp.col_upper_ = np.zeros(n_col), np.ones(n_col)
    lp.row_lower_ = np.where(np.isneginf(b_lo), -highspy.kHighsInf, b_lo)
    lp.row_upper_ = np.where(np.isposinf(b_hi), highspy.kHighsInf, b_hi)
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = csc.indptr, csc.indices, csc.data
    lp.integrality_ = [highspy.HighsVarType.kInteger] * n_int + [highspy.HighsVarType.kContinuous] * (n_col - n_int)
    h = highspy.Highs()
    for name, value in (("output_flag", False), ("time_limit", float(time_limit)),
                        ("mip_rel_gap", float(mip_rel_gap)), ("threads", int(threads))):
        if h.setOptionValue(name, value) != highspy.HighsStatus.kOk:
            raise RuntimeError(f"HiGHS rejected option {name}={value!r}")
    if h.passModel(lp) != highspy.HighsStatus.kOk:
        raise RuntimeError("HiGHS rejected the MILP model")
    if h.run() == highspy.HighsStatus.kError:
        raise RuntimeError(f"HiGHS failed (model status {h.getModelStatus()}); threads={threads} must be the same "
                           "for every solve of a process")
    status = _STATUS.get(h.getModelStatus(), "other")
    if h.getInfo().primal_solution_status != highspy.kSolutionStatusFeasible:
        return None, status
    return np.array(h.getSolution().col_value), status


def _enforce_capacity(network: Network, demands: list[Demand], chosen: list[Path | None]) -> int:
    """Drop the smallest flows on any edge loaded above its capacity; returns how many were dropped.

    Loads are summed as evaluate sums them and re-summed after each drop (never decremented), so the
    result has evaluate's overload exactly 0.
    """
    cap = network.capacity.tolist()
    load = [0.0] * network.n_edges
    users: dict[int, set[int]] = {}
    for k, p in enumerate(chosen):
        for e in p or ():
            load[e] += demands[k].value
            users.setdefault(e, set()).add(k)
    dropped = 0
    while True:
        over = [e for e in users if load[e] > cap[e]]
        if not over:
            return dropped
        e = min(over)
        k = min(users[e], key=lambda j: (demands[j].value, j))
        for f in chosen[k]:
            users[f].discard(k)
            load[f] = load_in_demand_order(demands, users[f])
        chosen[k] = None
        dropped += 1


def solve_model(network: Network, demands: list[Demand], cset: CandidateSet, drop_penalty: float,
                time_limit: float, mip_rel_gap: float, fit_tol: float, *, threads: int = 1,
                free: list[int] | None = None, base_load: list[float] | None = None, old: Solution | None = None,
                lam: float = 0.0) -> tuple[dict[int, Path | None] | None, str]:
    """Build and solve the path-indexed MILP for the demands in `free` (default: all), with `threads` HiGHS threads.

    base_load[e] is the load already placed on edge e by flows outside `free` (they stay as they are and
    use up capacity). With `old` and `lam > 0`, each change with respect to `old` costs `lam` (the churn
    term of evaluate): choosing the old path saves `lam`, and so does dropping a demand that `old` dropped.
    Returns ({demand: path or None} for the free demands, status), or (None, status) without an incumbent.
    """
    free = list(range(len(demands))) if free is None else list(free)
    if not free:
        return {}, "optimal"
    if time_limit <= 0:
        return None, "time_limit"
    nf = len(free)
    entries: list[tuple[int, int, Path]] = [(j, k, p) for j, k in enumerate(free) for p in cset.paths[k]]
    n_x = len(entries)
    if n_x == 0:
        return {k: None for k in free}, "optimal"
    n_total = n_x + nf  # z = [x | y]
    unit = np.concatenate([cset.unit_cost[k] for k in free])
    value = np.array([demands[k].value for _, k, _ in entries])
    c = np.concatenate([value * unit, np.array([demands[k].value * drop_penalty for k in free])])
    if old is not None and lam > 0:
        for idx, (j, k, p) in enumerate(entries):
            if old.paths[k] is not None and p == old.paths[k]:
                c[idx] -= lam  # keeping the old path avoids one unit of churn
        for j, k in enumerate(free):
            if old.paths[k] is None:
                c[n_x + j] -= lam  # staying dropped avoids one unit of churn

    # (a) assignment / drop rows 0..nf-1; (b) one capacity row per edge used by some candidate
    rows = [j for j, _, _ in entries] + list(range(nf))
    cols = list(range(n_x)) + [n_x + j for j in range(nf)]
    vals = [1.0] * (n_x + nf)
    edge_row: dict[int, int] = {}
    for idx, (_, k, path) in enumerate(entries):
        for e in path:
            r = edge_row.setdefault(e, nf + len(edge_row))
            rows.append(r)
            cols.append(idx)
            vals.append(demands[k].value)
    b_lo = np.concatenate([np.ones(nf), np.full(len(edge_row), -np.inf)])
    room = [max(network.capacity[e] * (1.0 - fit_tol) - (base_load[e] if base_load is not None else 0.0), 0.0)
            for e in edge_row]
    b_hi = np.concatenate([np.ones(nf), np.array(room)])
    A = coo_matrix((vals, (rows, cols)), shape=(nf + len(edge_row), n_total))

    # x binary (integer in [0, 1]); y continuous in [0, 1]
    z, status = run_highs(c, A, b_lo, b_hi, n_x, time_limit, mip_rel_gap, threads)
    if z is None:
        return None, status
    chosen: dict[int, Path | None] = {k: None for k in free}
    for idx in np.flatnonzero(z[:n_x] > 0.5):
        _, k, path = entries[int(idx)]
        chosen[k] = path
    return chosen, status


@register("milp")
class Milp(Algorithm):
    """MILP baseline: unsplittable multi-commodity min-cost flow solved from scratch via HiGHS."""

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """As Algorithm, plus `greedy_fit_tol` read once from configs/greedy.yaml."""
        super().__init__(seed, config)
        self.greedy_fit_tol: float = float(Greedy.default_config().get("fit_tol", 1e-9))

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Solve MCF from scratch. Pick paths from candidates; emulates MIP start via greedy."""
        n_dem = len(demands)
        if n_dem == 0:
            sol = Solution(())
            self.status = "optimal"
            self.score(sol)
            return sol

        T = float(self.config["time_limit"] if time_limit is None else time_limit)
        fit_tol = float(self.config["fit_tol"])
        mip_rel_gap = float(self.config["mip_rel_gap"])
        threads = int(self.config["threads"])

        self.meta.update({"fallback": None, "repaired": 0, "picked": "greedy"})

        # greedy start (MIP-start emulation): also the fallback when the solver has no incumbent
        start = greedy_route(network, demands, candidates, self.greedy_fit_tol)
        remaining = T - (time.perf_counter() - self._t0)
        chosen, status = solve_model(network, demands, candidates, params.drop_penalty, remaining,
                                     mip_rel_gap, fit_tol, threads=threads)
        sol = start
        self.status = status
        if chosen is None:
            self.meta["fallback"] = "greedy"
        else:
            paths = [chosen[k] for k in range(n_dem)]
            self.meta["repaired"] = _enforce_capacity(network, demands, paths)
            cand = Solution(tuple(paths))
            r_cand = evaluate(network, demands, cand, None, params)
            r_start = evaluate(network, demands, start, None, params)
            # the MILP result replaces the greedy start only if it is no worse under Deb's rule
            if (not r_cand.feasible, r_cand.objective) <= (not r_start.feasible, r_start.objective):
                sol, self.meta["picked"] = cand, "milp"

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
    """Solve the unsplittable MCF from scratch via a path-indexed MILP (HiGHS).

    Parameters
    ----------
    network      : current UAV network; only usable edges are used.
    demands      : list of K demands; a demand left unrouted appears as None in the result.
    old_solution : ignored by the model and the candidate set (D32); only evaluate uses it, to count churn.
    time_limit   : wall-clock budget (s) for the search, candidate generation excluded (D24); overrides configs/milp.yaml.
    params       : EvalParams, required; only drop_penalty is used (use the scenario's penalties).
    k_paths      : candidate paths per demand; overrides configs/candidates.yaml.
    candidates   : prebuilt candidate set (its build time is not charged, D24).

    Returns
    -------
    SolveResult whose solution has one Path (tuple of edge ids) or None per demand.
    """
    if candidates is None and k_paths is not None:
        candidates = build_candidates(network, demands, k_paths, None, params=params)  # no old paths (D32)
    return Milp().solve(network, demands, old_solution, time_limit, params, candidates)

