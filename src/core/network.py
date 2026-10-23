"""Core data structures of the problem: Network, Demand, Solution.

Conventions
- Nodes are integer ids 0..n-1; edges are integer ids 0..m-1 (undirected, one capacity shared by
  both directions, no parallel edges).
- A path is a tuple of edge ids; Solution.paths[k] is the path of demand k, or None if the demand
  is dropped.
- Network is immutable: events return a new Network that shares the fixed arrays.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import networkx as nx
import numpy as np

Path = tuple[int, ...]  # sequence of edge ids


@dataclass(frozen=True)
class Demand:
    """One flow k: send `value` units from node `src` to node `dst` over a single path."""

    id: str
    src: int
    dst: int
    value: float


@dataclass(frozen=True)
class Network:
    """UAV relay network at one point in time.

    edge_u/edge_v are the endpoints of each edge. `capacity` and `cost` are per edge (cost is
    per unit of flow). `node_alive`/`edge_alive` mark what events have removed; an edge is
    usable only if it is alive, both endpoints are alive and its capacity is positive.
    """

    name: str
    node_names: tuple[str, ...]
    coords: np.ndarray  # (n, 2) in km, inside the area box
    battery: np.ndarray  # (n,) battery level per UAV
    edge_u: np.ndarray  # (m,) int
    edge_v: np.ndarray  # (m,) int
    capacity: np.ndarray  # (m,)
    cost: np.ndarray  # (m,)
    node_alive: np.ndarray  # (n,) bool
    edge_alive: np.ndarray  # (m,) bool

    def __post_init__(self) -> None:
        for arr in (self.coords, self.battery, self.edge_u, self.edge_v, self.capacity,
                    self.cost, self.node_alive, self.edge_alive):
            arr.flags.writeable = False

    @property
    def n_nodes(self) -> int:
        return len(self.node_names)

    @property
    def n_edges(self) -> int:
        return len(self.edge_u)

    def usable_mask(self) -> np.ndarray:
        """Boolean mask (m,) of edges that can currently carry flow."""
        return (self.edge_alive & self.node_alive[self.edge_u] & self.node_alive[self.edge_v]
                & (self.capacity > 0))

    def graph(self) -> nx.Graph:
        """networkx view of the usable part of the network (edge attrs: eid, cost)."""
        g = nx.Graph()
        g.add_nodes_from(int(i) for i in np.flatnonzero(self.node_alive))
        for e in np.flatnonzero(self.usable_mask()):
            g.add_edge(int(self.edge_u[e]), int(self.edge_v[e]), eid=int(e), cost=float(self.cost[e]))
        return g

    def with_changes(self, *, capacity: np.ndarray | None = None, node_alive: np.ndarray | None = None,
                     edge_alive: np.ndarray | None = None) -> "Network":
        """Return a copy with some dynamic arrays replaced (used by events)."""
        return replace(
            self,
            capacity=self.capacity if capacity is None else capacity,
            node_alive=self.node_alive if node_alive is None else node_alive,
            edge_alive=self.edge_alive if edge_alive is None else edge_alive,
        )


@dataclass(frozen=True)
class Solution:
    """A routing: one path (tuple of edge ids) per demand, or None if the demand is dropped."""

    paths: tuple[Path | None, ...]
