"""Paths of the LP solution: the LP part of the candidate set (decision D37, PATH_REPRESENTATION.md section 9).

The splittable LP (core/lp.py) knows capacities, so the paths its optimum really uses are good candidates
that a capacity-blind Yen list can miss. This module turns the arc flows of the LP into simple paths by
flow decomposition, per source and per destination:

    while some destination t still has volume r(t) to receive:
        walk from the source along arcs with positive flow (always the arc with the smallest index);
        a node seen twice closes a cycle: subtract its smallest flow from the cycle and go on;
        the first node t with r(t) > 0 ends a path P: take delta = min(flow on P, r(t)).

Cycles can only have cost 0 (costs are >= 0), so removing them changes neither cost nor load, and every
path is simple. The result is deterministic: no random numbers, a fixed arc order. Paths of one (src, dst)
pair are shared by all demands of that pair (the LP merges them). They are sorted by unit cost, ties by edge
ids, which keeps the whole candidate list in non-decreasing cost after the Yen part.

Config: lp_min_flow in configs/candidates.yaml.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from .evaluate import EvalParams
from .lp import LpFlows, solve_lp_flows
from .network import Demand, Network, Path
from .paths import path_unit_cost

FLOW_TOL = 1e-9  # flows (in LP units, volumes are ~1) at or below this are numerical noise


@dataclass(frozen=True)
class LpPaths:
    """LP paths per (src, dst) pair, cheapest first, and the seconds spent (LP solve + decomposition)."""

    paths: dict[tuple[int, int], tuple[Path, ...]]
    time: float


def _decompose_source(src: int, flow: np.ndarray, tail: np.ndarray, head: np.ndarray, eid: np.ndarray,
                      need: dict[int, float]) -> dict[int, dict[Path, float]]:
    """Decompose the flow of one source into paths; `need[t]` is the volume destination t must receive.

    Returns {t: {path: delta}} with delta > 0 (LP units). Stops early if the flow has no more route
    (numerical noise left a rest below the tolerance).
    """
    mu = len(eid)
    flow = flow.copy()
    out: dict[int, list[int]] = {}
    for a in np.flatnonzero(flow > FLOW_TOL):  # ascending arc index: the walk is deterministic
        out.setdefault(int(tail[a]), []).append(int(a))
    need = dict(need)
    found: dict[int, dict[Path, float]] = {}
    while any(v > FLOW_TOL for v in need.values()):
        nodes, arcs, pos = [src], [], {src: 0}
        while True:
            node = nodes[-1]
            if node != src and need.get(node, 0.0) > FLOW_TOL:
                break  # destination reached: arcs form a path
            a = next((a for a in out.get(node, ()) if flow[a] > FLOW_TOL), None)
            if a is None:
                return found  # dead end: only noise is left
            nxt = int(head[a])
            if nxt in pos:  # cycle: remove its smallest flow and continue from where it started
                cyc = arcs[pos[nxt]:] + [a]
                low = min(flow[x] for x in cyc)
                for x in cyc:
                    flow[x] -= low
                del nodes[pos[nxt] + 1:], arcs[pos[nxt]:]
                pos = {v: i for i, v in enumerate(nodes)}
                continue
            arcs.append(a)
            nodes.append(nxt)
            pos[nxt] = len(nodes) - 1
        delta = min(min(flow[a] for a in arcs), need[node])
        for a in arcs:
            flow[a] -= delta
        need[node] -= delta
        path = tuple(int(eid[a % mu]) for a in arcs)
        found.setdefault(node, {})
        found[node][path] = found[node].get(path, 0.0) + delta
    return found


def decompose_flows(flows: LpFlows) -> dict[tuple[int, int], dict[Path, float]]:
    """Decompose the LP flows of every (src, dst) pair into {path: flow} (LP units, flows > 0)."""
    by_src: dict[int, dict[int, float]] = {}
    for (s, t), v in flows.delivered.items():
        if v > FLOW_TOL:
            by_src.setdefault(s, {})[t] = v
    result: dict[tuple[int, int], dict[Path, float]] = {}
    for i, s in enumerate(flows.sources):
        if s not in by_src:
            continue
        per_dst = _decompose_source(s, flows.f[i], flows.tail, flows.head, flows.eid, by_src[s])
        for t, per_path in per_dst.items():
            result[(s, t)] = {p: d for p, d in per_path.items() if d > FLOW_TOL}
    return result


def lp_path_decomposition(network: Network, flows: LpFlows, min_flow: float = 0.0
                          ) -> dict[tuple[int, int], tuple[Path, ...]]:
    """Paths of every (src, dst) pair used by the LP flows, cheapest first (see module docstring).

    A path is kept when it carries at least `min_flow` times the volume the LP delivers for its pair
    (0 = keep all, which keeps the LP solution representable).
    """
    result: dict[tuple[int, int], tuple[Path, ...]] = {}
    for (s, t), per_path in decompose_flows(flows).items():
        keep = [p for p, d in per_path.items() if d >= min_flow * flows.delivered[(s, t)]]
        if keep:
            result[(s, t)] = tuple(sorted(keep, key=lambda p: (path_unit_cost(network, p), p)))
    return result


def build_lp_paths(network: Network, demands: list[Demand], params: EvalParams, min_flow: float = 0.0) -> LpPaths:
    """Solve the LP on `network` and decompose it; `params` are the scenario's penalties (as for lp_bounds)."""
    t0 = time.perf_counter()
    flows = solve_lp_flows(network, demands, params)
    paths = {} if flows is None else lp_path_decomposition(network, flows, min_flow)
    return LpPaths(paths, time.perf_counter() - t0)


def path_lp_objective(network: Network, demands: list[Demand], cset, params: EvalParams) -> float:
    """Optimum of the splittable LP restricted to the paths of `cset` (a full CandidateSet), same valves as the arc LP.

    Check of property T2 (PATH_REPRESENTATION.md section 9): on a set that holds the LP paths this equals the arc LP
    objective `solve_lp_bound(...).objective`; on a Yen-only set it can only be larger. Demands of one (src, dst) pair
    are merged, as in the arc LP.
    """
    pairs: dict[tuple[int, int], list[int]] = {}
    for k, d in enumerate(demands):
        pairs.setdefault((d.src, d.dst), []).append(k)
    keys = list(pairs)
    cols = [(pi, path) for pi, key in enumerate(keys) for path in cset.paths[pairs[key][0]]]
    m, n_col, n_pair = network.n_edges, len(cols), len(keys)
    c = np.concatenate([[path_unit_cost(network, path) for _, path in cols], np.full(n_pair, params.drop_penalty),
                        np.full(m, params.overload_penalty)])
    volume = [sum(demands[k].value for k in pairs[key]) for key in keys]
    a_eq = np.zeros((n_pair, n_col + n_pair + m))
    for j, (pi, _) in enumerate(cols):
        a_eq[pi, j] = 1.0
    a_eq[np.arange(n_pair), n_col + np.arange(n_pair)] = 1.0  # drop valve of each pair
    a_ub = np.zeros((m, n_col + n_pair + m))
    for j, (_, path) in enumerate(cols):
        for e in path:
            a_ub[e, j] = 1.0
    a_ub[np.arange(m), n_col + n_pair + np.arange(m)] = -1.0  # overload valve of each edge
    res = linprog(c, A_ub=a_ub, b_ub=np.where(network.usable_mask(), network.capacity, 0.0), A_eq=a_eq,
                  b_eq=volume, bounds=[(0, None)] * (n_col + n_pair + m), method="highs")
    if res.status != 0:
        raise RuntimeError(f"path LP failed: {res.message}")
    return float(res.fun)
