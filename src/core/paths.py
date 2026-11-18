"""Path helpers: Yen k-shortest candidate paths, path cost, and cheapest-path routing.

Candidate paths are computed per demand on the *current* usable network (capacity is ignored),
using networkx.shortest_simple_paths with edge `cost` as weight (Yen's algorithm). With `include_ties`
the list is not cut inside a group of equal-cost paths at the k-th place: every path whose cost equals the
k-th cost is kept, so the result never depends on how Yen happens to order tied paths.
"""
from __future__ import annotations

import math
from itertools import islice, pairwise

import networkx as nx

from .network import Demand, Network, Path, Solution


def _edge_path(g: nx.Graph, nodes: list[int]) -> Path:
    """Convert a node path into a tuple of edge ids."""
    return tuple(g[a][b]["eid"] for a, b in pairwise(nodes))


def _take_k(gen, g: nx.Graph, k: int, include_ties: bool) -> list[list[int]]:
    """First k node paths of a cost-ordered generator; with `include_ties` also all later paths tied with the k-th."""
    paths = list(islice(gen, k))
    if not include_ties or len(paths) < k:
        return paths

    def cost(p: list[int]) -> float:
        return sum(g[a][b]["cost"] for a, b in pairwise(p))

    kth = cost(paths[-1])
    for p in gen:  # Yen yields in non-decreasing cost, so stop at the first strictly dearer path
        if not math.isclose(cost(p), kth, rel_tol=1e-9, abs_tol=0.0):
            break
        paths.append(p)
    return paths


def candidate_paths(network: Network, demands: list[Demand], k: int,
                    include_ties: bool = False) -> list[list[Path]]:
    """Up to k cheapest simple paths per demand (empty list if dst is unreachable/dead).

    With `include_ties`, paths tied in cost with the k-th one are kept too (list may be longer than k).
    """
    g = network.graph()
    result: list[list[Path]] = []
    for d in demands:
        if d.src not in g or d.dst not in g:
            result.append([])
            continue
        try:
            gen = nx.shortest_simple_paths(g, d.src, d.dst, weight="cost")
            result.append([_edge_path(g, p) for p in _take_k(gen, g, k, include_ties)])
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
