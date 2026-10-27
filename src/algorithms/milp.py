"""MILP baseline: unsplittable multi-commodity min-cost flow solved from scratch.

Each demand k is routed on exactly one simple path chosen from up to `k_paths`
candidate paths (Yen's k-shortest by cost on the usable graph). Formulation:

    x[k, i] in {0, 1}                               demand k uses candidate path i
    sum_i x[k, i] + y[k] = 1                        route or drop (y[k] in {0, 1} is drop indicator)
    sum_{k,i: e in path(k,i)} d_k x[k,i] - s[e] <= u_e   capacity per usable edge (s[e] >= 0 slack)
    minimise  sum_{k,i} cost(k,i) x[k,i]
            + overload_penalty * sum_e s[e]
            + drop_penalty    * sum_k d_k y[k]

Solver: HiGHS (scipy.optimize.milp), same engine used by lp.py.

old_solution is accepted for interface compatibility but is not used; this baseline
always solves from scratch. See docs/PROJECT_ARCHITECTURE.md section 8 (Cach them thanh phan moi)
and docs/DECISION_LOG.md item I5.

Config: configs/milp.yaml
  k_paths    : candidate paths per demand  (default 10)
  time_limit : solver wall-clock limit (s) (default 30.0)
"""
from __future__ import annotations


import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Path, Solution
from ..core.paths import candidate_paths
from ..core.utils import load_config

_DEFAULT_CFG: dict = {"k_paths": 10, "time_limit": 30.0}


def _load_cfg() -> dict:
    try:
        cfg = load_config("configs/milp.yaml")
        return {**_DEFAULT_CFG, **{k: v for k, v in cfg.items() if k in _DEFAULT_CFG}}
    except FileNotFoundError:
        return _DEFAULT_CFG


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
) -> Solution:
    """Solve the unsplittable MCF from scratch via a path-indexed MILP (HiGHS).

    Parameters
    ----------
    network      : current UAV network; only usable edges are used.
    demands      : list of K demands; a demand left unrouted appears as None in the result.
    old_solution : ignored (solve-from-scratch baseline); kept for interface compatibility.
    time_limit   : solver wall-clock budget (s); overrides configs/milp.yaml.
    params       : EvalParams with drop_penalty / overload_penalty; defaults to 1e6 if None.
    k_paths      : candidate paths per demand; overrides configs/milp.yaml.

    Returns
    -------
    Solution with one Path (tuple of edge ids) or None per demand.
    """
    cfg = _load_cfg()
    K: int = cfg["k_paths"] if k_paths is None else k_paths
    T: float = cfg["time_limit"] if time_limit is None else time_limit
    dp: float = params.drop_penalty if params is not None else 1e6
    op: float = params.overload_penalty if params is not None else 1e6

    n_dem = len(demands)
    if n_dem == 0:
        return Solution(())

    # ------------------------------------------------------------------ #
    # 1. Candidate paths                                                   #
    # ------------------------------------------------------------------ #
    cands: list[list[Path]] = candidate_paths(network, demands, K)
    # entries[idx] = (demand_index, path)
    entries: list[tuple[int, Path]] = [
        (ki, path)
        for ki, paths in enumerate(cands)
        for path in paths
    ]
    n_x = len(entries)   # number of binary x variables

    usable_ids: np.ndarray = np.flatnonzero(network.usable_mask())
    m_u = len(usable_ids)  # usable edges
    # n_s = m_u  (overload slack, one per usable edge)
    # n_y = n_dem (drop slack, one per demand)
    n_total = n_x + m_u + n_dem

    if n_x == 0:
        return Solution(tuple(None for _ in demands))

    # ------------------------------------------------------------------ #
    # 2. Objective  c @ z,  z = [x | s | y]                              #
    # ------------------------------------------------------------------ #
    c_x = np.array(
        [demands[ki].value * float(sum(network.cost[e] for e in path))
         for ki, path in entries],
        dtype=float,
    )
    c_s = np.full(m_u, op, dtype=float)
    c_y = np.array([demands[ki].value * dp for ki in range(n_dem)], dtype=float)
    c = np.concatenate([c_x, c_s, c_y])

    # ------------------------------------------------------------------ #
    # 3. Constraints (sparse matrix A, lower <= A z <= upper)             #
    # ------------------------------------------------------------------ #
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    b_lo: list[float] = []
    b_hi: list[float] = []

    # (a) Assignment / drop: sum_i x[k,i] + y[k] = 1  for each demand k
    for idx, (ki, _) in enumerate(entries):
        rows.append(ki)
        cols.append(idx)
        vals.append(1.0)
    for ki in range(n_dem):
        y_col = n_x + m_u + ki
        rows.append(ki)
        cols.append(y_col)
        vals.append(1.0)
        b_lo.append(1.0)
        b_hi.append(1.0)
    n_rows_a = n_dem

    # (b) Capacity: sum_{k,i: e in path} d_k x[k,i] - s[e] <= u_e
    edge_to_col: dict[int, int] = {int(e): j for j, e in enumerate(usable_ids)}
    # build edge -> list of (col, d_k) for all entries that use that edge
    edge_entries: dict[int, list[tuple[int, float]]] = {j: [] for j in range(m_u)}
    for idx, (ki, path) in enumerate(entries):
        dk = demands[ki].value
        for e in path:
            ej = edge_to_col.get(int(e))
            if ej is not None:
                edge_entries[ej].append((idx, dk))

    for ej in range(m_u):
        row = n_rows_a + ej
        for x_col, dk in edge_entries[ej]:
            rows.append(row); cols.append(x_col); vals.append(dk)
        # -s[ej]
        rows.append(row); cols.append(n_x + ej); vals.append(-1.0)
        b_lo.append(-np.inf)
        b_hi.append(float(network.capacity[int(usable_ids[ej])]))
    n_rows_b = m_u

    A = coo_matrix(
        (vals, (rows, cols)),
        shape=(n_rows_a + n_rows_b, n_total),
    ).tocsr()

    constraints = LinearConstraint(A, np.asarray(b_lo), np.asarray(b_hi))

    # ------------------------------------------------------------------ #
    # 4. Bounds and integrality                                           #
    # ------------------------------------------------------------------ #
    lb = np.zeros(n_total)
    ub = np.ones(n_total)
    # s variables: continuous, unbounded above
    ub[n_x: n_x + m_u] = np.inf
    # y variables: continuous in [0, 1] (already set by ub = np.ones)

    bounds = Bounds(lb=lb, ub=ub)
    integrality = np.zeros(n_total)
    integrality[:n_x] = 1  # x variables are binary

    # ------------------------------------------------------------------ #
    # 5. Solve                                                            #
    # ------------------------------------------------------------------ #
    result = milp(
        c,
        constraints=constraints,
        integrality=integrality,
        bounds=bounds,
        options={"time_limit": T, "disp": False},
    )

    # ------------------------------------------------------------------ #
    # 6. Extract solution                                                 #
    # ------------------------------------------------------------------ #
    if result.x is None:
        # No incumbent found (infeasible or timed out before first solution)
        return Solution(tuple(None for _ in demands))

    x_vals = result.x[:n_x]
    chosen: dict[int, Path] = {}
    for idx, (ki, path) in enumerate(entries):
        if x_vals[idx] > 0.5:
            chosen[ki] = path

    return Solution(tuple(chosen.get(ki) for ki in range(n_dem)))
