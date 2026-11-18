"""Reader for REPETITA files (Topology Zoo maps with capacities and traffic matrices).

REPETITA stores one network as `<Name>.graph` (nodes, directed edges) and five traffic matrices
`<Name>.000k.demands`. The loader translates them into a RawNetwork and applies the cleaning
rules of docs/datasets/DATA_PREPARATION.md section 3:
- nodes at coordinates (0, 0) are placeholders for "unknown location": they and their edges are dropped;
- the two directed edges of a physical link become one undirected link whose capacity is shared
  by both directions (R3-a); if the directions disagree the smaller capacity is used;
- demands with a dropped endpoint, with both ends in different connected pieces (R1-a), with
  src == dst or with a non-positive value are not part of the problem and are left out.
All remaining nodes are kept, even if they end up isolated. Costs, link lengths and rho are applied
later by src/core/uav.py.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

import networkx as nx

from .base import RawDemand, RawLink, RawNetwork

_MATRIX = re.compile(r"\.(\d+)\.demands$")


class EmptyNetworkError(ValueError):
    """Raised when no node is left after removing the nodes at (0, 0)."""


def _body(path: Path, keyword: str) -> list[list[str]]:
    """Rows of the section that starts with `keyword n`, after its header line."""
    lines = [ln.split() for ln in path.read_text().splitlines() if ln.strip()]
    for i, row in enumerate(lines):
        if row[0] == keyword:
            n = int(row[1])
            return lines[i + 2: i + 2 + n]  # i + 1 is the column header line
    raise ValueError(f"{path.name}: no {keyword} section")


def matrix_id(demands_path: str | Path) -> int:
    """Matrix number of a demands file name (`Abilene.0003.demands` -> 3)."""
    m = _MATRIX.search(Path(demands_path).name)
    if not m:
        raise ValueError(f"not a REPETITA demands file name: {demands_path}")
    return int(m.group(1))


def load_repetita(graph_path: str | Path, demands_path: str | Path | None = None) -> RawNetwork:
    """Parse one REPETITA network (and optionally one traffic matrix) into a cleaned RawNetwork.

    The result is named `<Name>` or, with a matrix, `<Name>#<matrix number>` (e.g. `Abilene#3`).
    Raises EmptyNetworkError if every node sits at (0, 0).
    """
    graph_path = Path(graph_path)
    index_name: dict[int, str] = {}
    nodes: dict[str, tuple[float, float] | None] = {}
    for i, row in enumerate(_body(graph_path, "NODES")):
        x, y = float(row[1]), float(row[2])
        if x == 0.0 and y == 0.0:
            continue
        index_name[i] = row[0]
        nodes[row[0]] = (x, y)
    if not nodes:
        raise EmptyNetworkError(f"{graph_path.stem}: every node is at (0, 0)")

    # directed edges grouped per direction of each unordered node pair
    directed: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in _body(graph_path, "EDGES"):
        a, b = int(row[1]), int(row[2])
        if a in index_name and b in index_name and a != b:
            directed[(index_name[a], index_name[b])].append(float(row[4]))
    links: list[RawLink] = []
    for (a, b) in sorted(directed):
        if (b, a) in directed and (b, a) < (a, b):
            continue  # the pair is handled from its other direction
        forward = sorted(directed[(a, b)])
        backward = sorted(directed.get((b, a), []))
        for j in range(max(len(forward), len(backward))):  # parallel links pair up in sorted order
            caps = [c[j] for c in (forward, backward) if j < len(c)]
            links.append(RawLink(f"{a}--{b}#{j}", a, b, min(caps)))

    demands: list[RawDemand] = []
    name = graph_path.stem
    if demands_path is not None:
        comp = _component_of(nodes, links)
        for row in _body(Path(demands_path), "DEMANDS"):
            s, t, value = int(row[1]), int(row[2]), float(row[3])
            if (s in index_name and t in index_name and s != t and value > 0
                    and comp[index_name[s]] == comp[index_name[t]]):
                demands.append(RawDemand(row[0], index_name[s], index_name[t], value))
        name = f"{name}#{matrix_id(demands_path)}"
    return RawNetwork(name, nodes, links, demands)


def _component_of(nodes: dict[str, tuple[float, float] | None], links: list[RawLink]) -> dict[str, int]:
    """Map each node to the number of its connected piece."""
    g = nx.Graph()
    g.add_nodes_from(nodes)
    g.add_edges_from((l.src, l.dst) for l in links)
    return {n: i for i, piece in enumerate(nx.connected_components(g)) for n in piece}


def all_pairs_flow_count(raw: RawNetwork) -> int:
    """Number of flows of the full REPETITA matrix after cleaning: sum over pieces of m * (m - 1).

    Every REPETITA matrix has one flow per ordered node pair (checked on all 260 networks), so this
    count needs only the graph file.
    """
    sizes = defaultdict(int)
    for piece in _component_of(raw.nodes, raw.links).values():
        sizes[piece] += 1
    return sum(m * (m - 1) for m in sizes.values())
