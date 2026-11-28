"""Full-graph edge-based MILP solver for I29 SOTA audit (no candidate-path restriction).

Unlike `src/algorithms/milp.py` and `milp_old.py` (which pick routes only from the shared
candidate set Pi+), this solver formulates unsplittable multi-commodity min-cost flow directly over
all directed arcs of the usable graph:

    f[k, a] in {0, 1}      demand k traverses directed arc a (u->v or v->u for each usable edge)
    y[k] in {0, 1}         demand k is dropped (incurs d_k * drop_penalty)
    same[k] in {0, 1}      optional (when old_solution & lam > 0): 1 iff k keeps its exact old path

Capacity is enforced per undirected usable edge e as sum_k d_k (f[k, e+] + f[k, e-]) <= u_e (1 - fit_tol).
The returned solution is always checked with `_enforce_capacity` and `evaluate`. This module is an
offline audit tool for I29 to measure whether restricting MILP/B4 to Pi+ misses better detours.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import networkx as nx
import numpy as np
from scipy.sparse import coo_matrix

from ..algorithms.milp import _enforce_capacity, run_highs
from ..core.evaluate import EvalParams, EvalResult, evaluate, path_validity
from ..core.network import Demand, Network, Path, Solution


@dataclass(frozen=True)
class EdgeMilpResult:
    """Result of one full-graph edge-based MILP solve."""

    solution: Solution
    eval_result: EvalResult
    status: str
    runtime: float
    n_vars: int
    n_rows: int


def _old_path_arcs(net: Network, demand: Demand, path: Path | None, edge_to_uidx: dict[int, int]) -> list[int] | None:
    """Return ordered directed arc indices along `path` from `demand.src` to `demand.dst`, or None if invalid."""
    if path is None or not path_validity(net, [demand], (path,))[0]:
        return None
    arcs: list[int] = []
    cur = demand.src
    for e in path:
        uidx = edge_to_uidx.get(e)
        if uidx is None:
            return None
        u, v = int(net.edge_u[e]), int(net.edge_v[e])
        if u == cur:
            arcs.append(2 * uidx)
            cur = v
        elif v == cur:
            arcs.append(2 * uidx + 1)
            cur = u
        else:
            return None
    return arcs if cur == demand.dst else None


def solve_edge_milp(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    params: EvalParams | None = None,
    *,
    time_limit: float = 60.0,
    mip_rel_gap: float = 1e-4,
    threads: int = 1,
    fit_tol: float = 1e-9,
) -> EdgeMilpResult:
    """Solve full-graph unsplittable MCF (with optional churn penalty) via HiGHS."""
    t0 = time.perf_counter()
    if params is None:
        params = EvalParams(0.0, 1e6, 1e6)
    n_dem = len(demands)
    if n_dem == 0:
        sol = Solution(())
        return EdgeMilpResult(sol, evaluate(network, demands, sol, old_solution, params), "optimal", 0.0, 0, 0)

    usable = np.flatnonzero(network.usable_mask())
    m_u = len(usable)
    edge_to_uidx = {int(e): i for i, e in enumerate(usable)}
    g = network.graph()

    out_arcs: dict[int, list[int]] = {}
    in_arcs: dict[int, list[int]] = {}
    arc_cost = np.empty(2 * m_u, dtype=float)
    for idx, e in enumerate(usable):
        u, v = int(network.edge_u[e]), int(network.edge_v[e])
        c_e = float(network.cost[e])
        a_fwd, a_rev = 2 * idx, 2 * idx + 1
        arc_cost[a_fwd] = c_e
        arc_cost[a_rev] = c_e
        out_arcs.setdefault(u, []).append(a_fwd)
        in_arcs.setdefault(v, []).append(a_fwd)
        out_arcs.setdefault(v, []).append(a_rev)
        in_arcs.setdefault(u, []).append(a_rev)

    conn_ids = [
        k for k, d in enumerate(demands)
        if d.src in g and d.dst in g and nx.has_path(g, d.src, d.dst)
    ]
    if not conn_ids:
        sol = Solution((None,) * n_dem)
        return EdgeMilpResult(sol, evaluate(network, demands, sol, old_solution, params),
                              "optimal", time.perf_counter() - t0, 0, 0)

    n_arcs = 2 * m_u
    alive_nodes = [int(n) for n in np.flatnonzero(network.node_alive)]
    use_churn = old_solution is not None and params.lam > 0.0

    # Assign column offsets per connected demand: [f_0..f_{n_arcs-1}, y_k (, same_k)]
    col_offset: dict[int, int] = {}
    old_arcs_map: dict[int, list[int] | None] = {}
    n_cols = 0
    for k in conn_ids:
        col_offset[k] = n_cols
        n_cols += n_arcs + 1
        if use_churn:
            oa = _old_path_arcs(network, demands[k], old_solution.paths[k], edge_to_uidx)
            old_arcs_map[k] = oa
            if oa is not None:
                n_cols += 1

    c = np.zeros(n_cols, dtype=float)
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    b_lo: list[float] = []
    b_hi: list[float] = []

    def add_row(entries: list[tuple[int, float]], lo: float, hi: float) -> None:
        r_idx = len(b_lo)
        for col, val in entries:
            rows.append(r_idx)
            cols.append(col)
            vals.append(val)
        b_lo.append(lo)
        b_hi.append(hi)

    for k in conn_ids:
        d = demands[k]
        base = col_offset[k]
        y_col = base + n_arcs
        c[base:base + n_arcs] = d.value * arc_cost
        c[y_col] = d.value * params.drop_penalty

        # Flow conservation at every alive node
        for v in alive_nodes:
            oa = out_arcs.get(v, ())
            ia = in_arcs.get(v, ())
            if not oa and not ia and v not in (d.src, d.dst):
                continue
            entries = [(base + a, 1.0) for a in oa] + [(base + a, -1.0) for a in ia]
            if v == d.src:
                entries.append((y_col, 1.0))
                add_row(entries, 1.0, 1.0)
            elif v == d.dst:
                entries.append((y_col, -1.0))
                add_row(entries, -1.0, -1.0)
            else:
                add_row(entries, 0.0, 0.0)

            # Simple-path degree bounds: no leaving dst, no entering src, out-degree <= 1 elsewhere
            if v == d.dst and oa:
                add_row([(base + a, 1.0) for a in oa], 0.0, 0.0)
            elif oa:
                add_row([(base + a, 1.0) for a in oa], 0.0, 1.0)
            if v == d.src and ia:
                add_row([(base + a, 1.0) for a in ia], 0.0, 0.0)

        # Churn indicator when old_solution and lam > 0
        if use_churn:
            oa_old = old_arcs_map[k]
            if oa_old is not None:
                same_col = y_col + 1
                c[same_col] = -params.lam
                oa_set = set(oa_old)
                # (1) same_k == 1 => all old arcs active
                add_row([(base + a, 1.0) for a in oa_old] + [(same_col, -float(len(oa_old)))], 0.0, np.inf)
                # (2) same_k == 1 => no arc outside old_arcs active
                outside = [(base + a, 1.0) for a in range(n_arcs) if a not in oa_set]
                if outside:
                    m_out = float(network.n_nodes)
                    add_row(outside + [(same_col, m_out)], -np.inf, m_out)
                # (3) same_k + y_k <= 1
                add_row([(y_col, 1.0), (same_col, 1.0)], -np.inf, 1.0)
            elif old_solution.paths[k] is None:
                # Staying dropped avoids churn
                c[y_col] -= params.lam

    # Edge capacity rows (shared across both directions of each usable edge)
    for idx, e in enumerate(usable):
        entries = []
        for k in conn_ids:
            base = col_offset[k]
            dv = demands[k].value
            entries.append((base + 2 * idx, dv))
            entries.append((base + 2 * idx + 1, dv))
        cap = float(network.capacity[e]) * (1.0 - fit_tol)
        add_row(entries, -np.inf, cap)

    A = coo_matrix((vals, (rows, cols)), shape=(len(b_lo), n_cols))
    z, status = run_highs(c, A, np.array(b_lo), np.array(b_hi), n_cols, time_limit, mip_rel_gap, threads)
    if z is None:
        sol = Solution((None,) * n_dem)
        return EdgeMilpResult(sol, evaluate(network, demands, sol, old_solution, params),
                              status, time.perf_counter() - t0, n_cols, len(b_lo))

    chosen: list[Path | None] = [None] * n_dem
    for k in conn_ids:
        base = col_offset[k]
        y_val = z[base + n_arcs]
        if y_val > 0.5:
            continue
        f_vec = z[base:base + n_arcs]
        # Walk from src to dst along active arcs (drops any disconnected zero-effect loops if suboptimal)
        next_arc: dict[int, tuple[int, int]] = {}
        for a in np.flatnonzero(f_vec > 0.5):
            uidx = int(a) // 2
            e = int(usable[uidx])
            u, v = int(network.edge_u[e]), int(network.edge_v[e])
            src_n, dst_n = (u, v) if a % 2 == 0 else (v, u)
            next_arc[src_n] = (dst_n, e)
        cur = demands[k].src
        path_edges: list[int] = []
        visited = {cur}
        while cur != demands[k].dst and cur in next_arc:
            nxt, e = next_arc[cur]
            if nxt in visited:
                path_edges = []
                break
            visited.add(nxt)
            path_edges.append(e)
            cur = nxt
        if cur == demands[k].dst and path_edges:
            chosen[k] = tuple(path_edges)

    _enforce_capacity(network, demands, chosen)
    sol = Solution(tuple(chosen))
    ev_res = evaluate(network, demands, sol, old_solution, params)
    return EdgeMilpResult(sol, ev_res, status, time.perf_counter() - t0, n_cols, len(b_lo))
