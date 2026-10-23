"""Turn a RawNetwork (topology file) into a UAV relay instance: (Network, demands).

Modelling choices (all configurable through UavConfig / configs/uav.yaml):
- every node becomes one UAV; lon/lat are projected to km and rescaled into an area_km box;
- edge cost per unit flow = cost_scale * (euclidean distance in km)^2;
- edge capacity = first SNDlib module capacity (falls back to pre-installed capacity);
  parallel links between the same two nodes are merged (capacities summed);
- demand values are rescaled (see `demand_scale`) because raw SNDlib demands can exceed any
  link capacity, which would make an unsplittable instance infeasible by construction;
- battery of each UAV is drawn uniformly from battery_range using the seed.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import networkx as nx
import numpy as np

from .loaders.base import RawNetwork
from .network import Demand, Network
from .utils import make_rng


@dataclass(frozen=True)
class UavConfig:
    """Parameters of the telecom-network -> UAV-network conversion.

    demand_scale: float multiplier, or None for auto (scale so that routing every demand on its
        cheapest path gives mean utilisation `target_util` = sum(load)/sum(capacity)).
    max_demand_frac: after scaling, each demand is clipped to this fraction of the median
        capacity so every single flow fits on at least some links.
    num_demands: keep a random subset of K demands (None = all).
    """

    area_km: float = 10.0
    cost_scale: float = 1.0
    battery_range: tuple[float, float] = (0.2, 1.0)
    demand_scale: float | None = None
    target_util: float = 0.3
    max_demand_frac: float = 0.5
    num_demands: int | None = None

    @staticmethod
    def from_dict(d: dict) -> "UavConfig":
        """Build from a YAML dict, ignoring unknown keys."""
        fields = UavConfig.__dataclass_fields__
        kw = {k: v for k, v in d.items() if k in fields}
        if "battery_range" in kw:
            kw["battery_range"] = tuple(kw["battery_range"])
        return UavConfig(**kw)


def _project_km(lonlat: np.ndarray, area_km: float) -> np.ndarray:
    """Equirectangular projection to km, shifted to the origin, longest side = area_km."""
    lat0 = math.radians(lonlat[:, 1].mean())
    x = np.radians(lonlat[:, 0]) * math.cos(lat0)
    y = np.radians(lonlat[:, 1])
    xy = np.stack([x, y], axis=1)
    xy -= xy.min(axis=0)
    extent = xy.max()
    return xy * (area_km / extent) if extent > 0 else xy


def build_instance(raw: RawNetwork, cfg: UavConfig, seed: int) -> tuple[Network, list[Demand]]:
    """Build the initial (time 0) UAV network and demand list from a RawNetwork."""
    names = tuple(raw.nodes)
    index = {n: i for i, n in enumerate(names)}
    lonlat = np.array([raw.nodes[n] for n in names], dtype=float)
    coords = _project_km(lonlat, cfg.area_km)

    # merge parallel links into one UAV link
    merged: dict[tuple[int, int], float] = {}
    for l in raw.links:
        a, b = sorted((index[l.src], index[l.dst]))
        if a == b:
            continue
        cap = l.modules[0][0] if l.modules else l.capacity
        merged[(a, b)] = merged.get((a, b), 0.0) + cap
    edge_u = np.array([k[0] for k in merged], dtype=int)
    edge_v = np.array([k[1] for k in merged], dtype=int)
    capacity = np.array(list(merged.values()), dtype=float)
    dist = np.linalg.norm(coords[edge_u] - coords[edge_v], axis=1)
    cost = cfg.cost_scale * dist**2 + 1e-6

    rng_bat = make_rng(seed, 1)
    lo, hi = cfg.battery_range
    battery = rng_bat.uniform(lo, hi, size=len(names))
    net = Network(raw.name, names, coords, battery, edge_u, edge_v, capacity, cost,
                  np.ones(len(names), bool), np.ones(len(edge_u), bool))

    demands = [Demand(d.id, index[d.src], index[d.dst], d.value)
               for d in raw.demands if d.src in index and d.dst in index and d.src != d.dst and d.value > 0]
    if cfg.num_demands is not None and cfg.num_demands < len(demands):
        pick = np.sort(make_rng(seed, 2).choice(len(demands), cfg.num_demands, replace=False))
        demands = [demands[i] for i in pick]
    return net, _scale_demands(net, demands, cfg)


def _scale_demands(net: Network, demands: list[Demand], cfg: UavConfig) -> list[Demand]:
    """Rescale demand values (auto or fixed factor), then clip to max_demand_frac * median cap."""
    scale = cfg.demand_scale
    if scale is None:
        g = net.graph()
        load = 0.0
        for d in demands:
            if nx.has_path(g, d.src, d.dst):
                load += d.value * (len(nx.shortest_path(g, d.src, d.dst, weight="cost")) - 1)
        scale = cfg.target_util * net.capacity.sum() / load if load > 0 else 1.0
    cap_limit = cfg.max_demand_frac * float(np.median(net.capacity))
    return [Demand(d.id, d.src, d.dst, min(d.value * scale, cap_limit)) for d in demands]
