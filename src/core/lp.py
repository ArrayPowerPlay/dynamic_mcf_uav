"""Splittable multi-commodity min-cost flow LP: the reference "load" and a lower bound.

The LP relaxes the problem (flows may be split over several paths), so its optimum is a lower
bound of the unsplittable objective. It is written per edge (arc-based), so it does not depend on
the candidate-path lists. It serves two purposes:
- the event generator uses its edge/node loads to decide what an event hits;
- its value is the lower bound used to compute the gap of an algorithm.

Two penalised "escape valves" keep the LP feasible on a damaged network, with the same penalty
weights as evaluate(): a demand may be dropped (drop_penalty per unit) and an edge may be
overloaded (overload_penalty per unit). Hence `objective` is a lower bound of evaluate().objective.

`min_max_utilization` solves the companion problem "carry everything while keeping the fullest edge
as empty as possible"; its optimum z* is what the hyperparameter rho (load level) is defined on.

Demands with the same source are aggregated into one commodity (valid for splittable flow because
the cost is linear and there are no per-demand constraints), so the LP has one flow variable per
(distinct source, arc).

`solve_lp_flows` returns the same optimum together with the per-arc flows, which core/lp_paths.py
decomposes into the paths of the candidate set (decision D37).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix, hstack, identity

from .evaluate import EvalParams
from .network import Demand, Network


@dataclass(frozen=True)
class LpResult:
    """Optimum of the LP on one network.

    objective: transport cost + drop_penalty * dropped_volume + overload_penalty * overload.
    edge_load: (m,) volume carried by each edge (both directions summed, overload included).
    node_load: (n,) volume entering each node; for a node that is no flow endpoint this is the
        volume passing through it.
    """

    objective: float
    cost: float
    dropped_volume: float
    overload: float
    edge_load: np.ndarray
    node_load: np.ndarray


@dataclass(frozen=True)
class LpFlows:
    """Optimal arc flows of the LP, in LP units (volumes and capacities divided by `scale`).

    f[i, a]: flow of source `sources[i]` on arc a; arcs 0..mu-1 go edge_u -> edge_v of edge `eid[a]`,
    arcs mu..2mu-1 go the other way, where eid are the usable edges. `delivered[(s, t)]` is the volume of
    the pair (s, t) the LP actually carries (pair volume minus its drop), also divided by `scale`.
    """

    sources: tuple[int, ...]
    eid: np.ndarray
    tail: np.ndarray
    head: np.ndarray
    f: np.ndarray
    delivered: dict[tuple[int, int], float]
    scale: float


@dataclass(frozen=True)
class _FlowSystem:
    """Per-arc flow variables and constraints shared by the LPs of this module.

    Variables are f[s, arc] for each distinct source s (arcs 0..mu-1 go u->v, mu..2mu-1 go v->u).
    a_flow/a_drop/b_eq are the flow-conservation rows (a_drop has one column per demand pair: the
    volume of that pair left undelivered); cap_flow sums both directions of all sources per edge.
    Volumes and capacities are divided by `scale` (mean pair volume) to keep HiGHS well scaled.
    """

    eid: np.ndarray
    pairs: list[tuple[int, int]]
    vol: dict[tuple[int, int], float]
    scale: float
    n_src: int
    n_flow: int
    tail: np.ndarray
    head: np.ndarray
    a_flow: csr_matrix
    a_drop: csr_matrix
    b_eq: np.ndarray
    cap_flow: csr_matrix


def _flow_system(network: Network, demands: list[Demand]) -> _FlowSystem | None:
    """Build the shared arc-based system on the usable part of `network` (None if no demand)."""
    n = network.n_nodes
    eid = np.flatnonzero(network.usable_mask())
    mu = len(eid)
    vol: dict[tuple[int, int], float] = {}
    for d in demands:
        vol[(d.src, d.dst)] = vol.get((d.src, d.dst), 0.0) + d.value
    if not vol:
        return None

    pairs = list(vol)
    # Rescale volumes to O(1) so HiGHS tolerances stay meaningful (SNDlib values reach 1e9).
    scale = float(np.mean(list(vol.values())))
    sources = sorted({s for s, _ in pairs})
    sidx = {s: i for i, s in enumerate(sources)}
    n_src, n_pair = len(sources), len(pairs)
    n_flow = n_src * 2 * mu

    tail = np.concatenate([network.edge_u[eid], network.edge_v[eid]])
    head = np.concatenate([network.edge_v[eid], network.edge_u[eid]])
    arc = np.arange(2 * mu)

    # Flow conservation per (source, node): out - in + drops = supply.
    rows, cols, vals = [], [], []
    for i in range(n_src):
        base = i * 2 * mu
        rows += [i * n + tail, i * n + head]
        cols += [base + arc, base + arc]
        vals += [np.ones(2 * mu), -np.ones(2 * mu)]
    a_flow = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                        shape=(n_src * n, n_flow)).tocsr()
    b_eq = np.zeros(n_src * n)
    rows, cols, vals = [], [], []
    for p, (s, t) in enumerate(pairs):
        i = sidx[s]
        rows += [i * n + t, i * n + s]
        cols += [p, p]
        vals += [-1.0, 1.0]
        b_eq[i * n + t] -= vol[(s, t)] / scale
        b_eq[i * n + s] += vol[(s, t)] / scale
    a_drop = coo_matrix((vals, (rows, cols)), shape=(n_src * n, n_pair)).tocsr()

    # Per usable edge: both directions of all sources.
    j = np.arange(mu)
    cap_flow = coo_matrix((np.ones(2 * mu * n_src),
                           (np.tile(j, 2 * n_src), np.concatenate([i * 2 * mu + arc for i in range(n_src)]))),
                          shape=(mu, n_flow)).tocsr()
    return _FlowSystem(eid, pairs, vol, scale, n_src, n_flow, tail, head, a_flow, a_drop, b_eq, cap_flow)


def _solve_lp(network: Network, demands: list[Demand], params: EvalParams
              ) -> tuple[_FlowSystem, np.ndarray, float] | None:
    """Solve the splittable LP; return (system, solution vector, objective), both in LP units.

    None if there is no demand. Variables, in order: arc flows, drop[pair], overload[usable edge].
    """
    sys_ = _flow_system(network, demands)
    if sys_ is None:
        return None
    eid, scale, n_flow = sys_.eid, sys_.scale, sys_.n_flow
    mu, n_pair = len(eid), len(sys_.pairs)

    a_eq = hstack([sys_.a_flow, sys_.a_drop, csr_matrix((sys_.a_flow.shape[0], mu))], format="csr")
    # Capacity per usable edge: load minus the overload valve.
    a_ub = hstack([sys_.cap_flow, csr_matrix((mu, n_pair)), -identity(mu)], format="csr")

    c = np.concatenate([np.tile(np.tile(network.cost[eid], 2), sys_.n_src),
                        np.full(n_pair, params.drop_penalty), np.full(mu, params.overload_penalty)])
    bounds = ([(0, None)] * n_flow + [(0, sys_.vol[p] / scale) for p in sys_.pairs] + [(0, None)] * mu)
    res = linprog(c, A_ub=a_ub, b_ub=network.capacity[eid] / scale, A_eq=a_eq, b_eq=sys_.b_eq,
                  bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP failed: {res.message}")
    return sys_, res.x, float(res.fun)


def solve_lp_bound(network: Network, demands: list[Demand], params: EvalParams) -> LpResult:
    """Solve the splittable LP on the usable part of `network` (see module docstring)."""
    n, m = network.n_nodes, network.n_edges
    solved = _solve_lp(network, demands, params)
    if solved is None:
        return LpResult(0.0, 0.0, 0.0, 0.0, np.zeros(m), np.zeros(n))
    sys_, x_lp, fun = solved
    eid, scale, n_flow = sys_.eid, sys_.scale, sys_.n_flow
    mu = len(eid)

    x = x_lp * scale  # back to original units
    f = x[:n_flow].reshape(sys_.n_src, 2 * mu)
    edge_load = np.zeros(m)
    edge_load[eid] = f[:, :mu].sum(axis=0) + f[:, mu:].sum(axis=0)
    node_load = np.bincount(sys_.head, weights=f.sum(axis=0), minlength=n)
    dropped = float(x[n_flow:n_flow + len(sys_.pairs)].sum())
    overload = float(x[n_flow + len(sys_.pairs):].sum())
    cost = float((np.tile(network.cost[eid], 2) * f.sum(axis=0)).sum())
    return LpResult(fun * scale, cost, dropped, overload, edge_load, node_load)


def solve_lp_flows(network: Network, demands: list[Demand], params: EvalParams) -> LpFlows | None:
    """Solve the same LP as `solve_lp_bound` and return its arc flows (None if there is no demand)."""
    solved = _solve_lp(network, demands, params)
    if solved is None:
        return None
    sys_, x, _ = solved
    n_flow = sys_.n_flow
    drop = x[n_flow:n_flow + len(sys_.pairs)]
    delivered = {p: max(sys_.vol[p] / sys_.scale - float(drop[i]), 0.0) for i, p in enumerate(sys_.pairs)}
    sources = tuple(sorted({s for s, _ in sys_.pairs}))
    return LpFlows(sources, sys_.eid, sys_.tail, sys_.head, x[:n_flow].reshape(sys_.n_src, -1),
                   delivered, sys_.scale)


def min_max_utilization(network: Network, demands: list[Demand]) -> float:
    """z* = smallest possible max_e load_e / u_e when every demand is fully carried (splittable).

    This is the quantity the hyperparameter rho refers to. It is linear in the demand values:
    multiplying every demand by s multiplies z* by s. Returns 0.0 without demands. Raises
    RuntimeError if some demand has no route at all (its source and destination are disconnected).
    """
    sys_ = _flow_system(network, demands)
    if sys_ is None:
        return 0.0
    eid, n_flow = sys_.eid, sys_.n_flow
    mu = len(eid)
    # Variables: flows, then z. Delivery is forced (no drop columns): load_e - z * u_e <= 0.
    a_eq = hstack([sys_.a_flow, csr_matrix((sys_.a_flow.shape[0], 1))], format="csr")
    u = network.capacity[eid] / sys_.scale
    a_ub = hstack([sys_.cap_flow, csr_matrix(-u.reshape(-1, 1))], format="csr")
    c = np.zeros(n_flow + 1)
    c[-1] = 1.0
    res = linprog(c, A_ub=a_ub, b_ub=np.zeros(mu), A_eq=a_eq, b_eq=sys_.b_eq,
                  bounds=[(0, None)] * (n_flow + 1), method="highs")
    if res.status != 0:
        raise RuntimeError(f"min-max-utilisation LP failed: {res.message}")
    return float(res.x[-1])
