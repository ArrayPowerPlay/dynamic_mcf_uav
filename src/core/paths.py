"""Path helpers: Yen k-shortest candidate paths, path cost, and cheapest-path routing.

Candidate paths are computed per demand on the *current* usable network (capacity is ignored),
using networkx.shortest_simple_paths with edge `cost` as weight (Yen's algorithm).
"""
from __future__ import annotations

from itertools import islice

import networkx as nx

from .network import Demand, Network, Path, Solution


def _edge_path(g: nx.Graph, nodes: list[int]) -> Path:
    """Convert a node path into a tuple of edge ids."""
    return tuple(g[a][b]["eid"] for a, b in zip(nodes, nodes[1:]))


def candidate_paths(network: Network, demands: list[Demand], k: int) -> list[list[Path]]:
    """Up to k cheapest simple paths per demand (empty list if dst is unreachable/dead)."""
    g = network.graph()
    result: list[list[Path]] = []
    for d in demands:
        if d.src not in g or d.dst not in g:
            result.append([])
            continue
        try:
            gen = nx.shortest_simple_paths(g, d.src, d.dst, weight="cost")
            result.append([_edge_path(g, p) for p in islice(gen, k)])
        except nx.NetworkXNoPath:
            result.append([])
    return result


def path_unit_cost(network: Network, path: Path) -> float:
    """Cost of sending one unit of flow along `path`."""
    return float(sum(network.cost[e] for e in path))


def path_nodes(network: Network, path: Path, src: int) -> list[int]:
    """Node sequence of `path` starting at `src` (raises ValueError if it is not a walk)."""
    nodes = [src]
    for e in path:
        u, v = int(network.edge_u[e]), int(network.edge_v[e])
        cur = nodes[-1]
        if cur == u:
            nodes.append(v)
        elif cur == v:
            nodes.append(u)
        else:
            raise ValueError("path is not contiguous")
    return nodes


def cheapest_path_solution(network: Network, demands: list[Demand]) -> Solution:
    """Route every demand on its cheapest path, ignoring capacity (None if unreachable)."""
    cands = candidate_paths(network, demands, 1)
    return Solution(tuple(c[0] if c else None for c in cands))
