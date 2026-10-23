"""Format-neutral container for a topology as read from a dataset file.

Loaders (sndlib.py, ...) only translate a file format into a RawNetwork. They know nothing
about UAVs, costs or capacities scaling; that is the job of src/core/uav.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class RawLink:
    """One undirected link as stored in the dataset file."""

    id: str
    src: str
    dst: str
    capacity: float = 0.0  # pre-installed capacity (0 if the file has none)
    modules: list[tuple[float, float]] = field(default_factory=list)  # (capacity, cost)


@dataclass
class RawDemand:
    """One point-to-point demand as stored in the dataset file."""

    id: str
    src: str
    dst: str
    value: float


@dataclass
class RawNetwork:
    """Topology exactly as in the file: named nodes, undirected links, optional demands."""

    name: str
    nodes: dict[str, tuple[float, float] | None]  # node name -> (lon, lat) or None
    links: list[RawLink]
    demands: list[RawDemand] = field(default_factory=list)
