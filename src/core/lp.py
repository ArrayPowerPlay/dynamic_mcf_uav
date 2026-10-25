"""Splittable multi-commodity min-cost flow LP: the reference "load" and a lower bound.

The LP relaxes the problem (flows may be split over several paths), so its optimum is a lower
bound of the unsplittable objective. It is written per edge (arc-based), so it does not depend on
the candidate-path lists. It serves two purposes:
- the event generator uses its edge/node loads to decide what an event hits;
- its value is the lower bound used to compute the gap of an algorithm.

Two penalised "escape valves" keep the LP feasible on a damaged network, with the same penalty
weights as evaluate(): a demand may be dropped (drop_penalty per unit) and an edge may be
overloaded (overload_penalty per unit). Hence `objective` is a lower bound of evaluate().fitness.

Demands with the same source are aggregated into one commodity (valid for splittable flow because
the cost is linear and there are no per-demand constraints), so the LP has one flow variable per
(distinct source, arc).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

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


def solve_lp_bound(network: Network, demands: list[Demand], params: EvalParams) -> LpResult:
    """Solve the splittable LP on the usable part of `network` (see module docstring)."""
    n, m = network.n_nodes, network.n_edges
    eid = np.flatnonzero(network.usable_mask())
    mu = len(eid)
    vol: dict[tuple[int, int], float] = {}
    for d in demands:
        vol[(d.src, d.dst)] = vol.get((d.src, d.dst), 0.0) + d.value
    if not vol:
        return LpResult(0.0, 0.0, 0.0, 0.0, np.zeros(m), np.zeros(n))

    pairs = list(vol)
    # Rescale volumes to O(1) so HiGHS tolerances stay meaningful (SNDlib values reach 1e9).
    scale = float(np.mean(list(vol.values())))
    sources = sorted({s for s, _ in pairs})
    sidx = {s: i for i, s in enumerate(sources)}
    n_src, n_pair = len(sources), len(pairs)
    n_flow = n_src * 2 * mu  # f[s, arc]; arcs 0..mu-1 go u->v, mu..2mu-1 go v->u
    n_var = n_flow + n_pair + mu  # then drop[pair], overload[usable edge]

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
    b_eq = np.zeros(n_src * n)
    for p, (s, t) in enumerate(pairs):
        i = sidx[s]
        rows += [np.array([i * n + t, i * n + s])]
        cols += [np.full(2, n_flow + p)]
        vals += [np.array([-1.0, 1.0])]
        b_eq[i * n + t] -= vol[(s, t)] / scale
        b_eq[i * n + s] += vol[(s, t)] / scale
    a_eq = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(n_src * n, n_var)).tocsr()

    # Capacity per usable edge: both directions of all sources, minus the overload valve.
    j = np.arange(mu)
    rows = [np.tile(j, 2 * n_src), j]
    cols = [np.concatenate([i * 2 * mu + arc for i in range(n_src)]), n_flow + n_pair + j]
    vals = [np.ones(2 * mu * n_src), -np.ones(mu)]
    a_ub = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(mu, n_var)).tocsr()

    c = np.concatenate([np.tile(np.tile(network.cost[eid], 2), n_src),
                        np.full(n_pair, params.drop_penalty), np.full(mu, params.overload_penalty)])
    bounds = ([(0, None)] * n_flow + [(0, vol[p] / scale) for p in pairs] + [(0, None)] * mu)
    res = linprog(c, A_ub=a_ub, b_ub=network.capacity[eid] / scale, A_eq=a_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP failed: {res.message}")

    x = res.x * scale  # back to original units
    f = x[:n_flow].reshape(n_src, 2 * mu)
    edge_load = np.zeros(m)
    edge_load[eid] = f[:, :mu].sum(axis=0) + f[:, mu:].sum(axis=0)
    node_load = np.bincount(head, weights=f.sum(axis=0), minlength=n)
    dropped = float(x[n_flow:n_flow + n_pair].sum())
    overload = float(x[n_flow + n_pair:].sum())
    cost = float((np.tile(network.cost[eid], 2) * f.sum(axis=0)).sum())
    return LpResult(float(res.fun) * scale, cost, dropped, overload, edge_load, node_load)
