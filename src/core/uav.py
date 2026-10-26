"""Turn a RawNetwork (topology file) into a UAV relay instance: (Network, demands).

Modelling choices (all configurable through UavConfig / configs/uav.yaml):
- every node becomes one UAV; lon/lat are mapped to the plane with an azimuthal equidistant projection and rescaled into an area_km box;
- edge cost per unit flow = cost_scale * (euclidean distance in km)^2 + cost_epsilon (the epsilon keeps
  every cost positive, so co-located UAVs still have a strictly positive link cost);
- edge capacity = first SNDlib module capacity (falls back to pre-installed capacity);
  parallel links between the same two nodes are merged (capacities summed);
- demand values are rescaled so that the fullest link of the best splittable routing is exactly
  `rho` full (load level, see `UavConfig.rho` and `calibrate_demands`), because raw SNDlib
  demands have arbitrary units. Flow sizes keep the raw demand proportions (no separate flow-size
  knob), so a single flow may still be larger than a link; such a flow is dropped and penalised.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import networkx as nx
import numpy as np

from .loaders.base import RawNetwork
from .lp import min_max_utilization
from .network import Demand, Network
from .utils import make_rng


@dataclass(frozen=True)
class UavConfig:
    """Parameters of the telecom-network -> UAV-network conversion.

    rho: load level, the utilisation z* of the fullest link under the best splittable routing
        that carries every demand (0 < rho < 1 means everything fits when flows may be split).
        It is applied once, when the instance is built, and never changed afterwards.
    cost_epsilon: constant added to every edge cost so that links between co-located nodes are not free.
    demand_scale: explicit multiplier for the raw demand values; None = calibrate to `rho`.
    num_demands: keep a random subset of K demands (None = all).
    """

    area_km: float = 10.0
    cost_scale: float = 1.0
    cost_epsilon: float = 1e-6
    rho: float = 0.6
    demand_scale: float | None = None
    num_demands: int | None = None

    @staticmethod
    def from_dict(d: dict) -> "UavConfig":
        """Build from a YAML dict, ignoring unknown keys."""
        fields = UavConfig.__dataclass_fields__
        kw = {k: v for k, v in d.items() if k in fields}
        return UavConfig(**kw)


def _project_km(lonlat: np.ndarray, area_km: float) -> np.ndarray:
    """Azimuthal equidistant projection about the mean point, shifted to the origin.

    Each node is placed at its true great-circle distance and true compass bearing from the centre
    (the normalised mean of the node unit vectors), so distances to the centre are exact and link
    lengths are nearly exact for regional networks. The result is then scaled uniformly so that the
    longest side of the bounding box equals `area_km` (a uniform scale only multiplies every cost
    by a constant, so it never changes which route is cheaper). See DATASETS_TO_UAV.md, Appendix A.
    """
    lon, lat = np.radians(lonlat[:, 0]), np.radians(lonlat[:, 1])
    unit = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=1)
    centre = unit.mean(axis=0)
    if np.linalg.norm(centre) < 1e-12:  # nodes cancel out (e.g. antipodal): fall back to the first node
        centre = unit[0]
    centre = centre / np.linalg.norm(centre)
    lat0, lon0 = math.asin(centre[2]), math.atan2(centre[1], centre[0])
    dlon = lon - lon0
    # angular distance c (atan2 form is accurate for small c) and bearing theta from north
    c = np.arctan2(np.hypot(np.cos(lat) * np.sin(dlon),
                            math.cos(lat0) * np.sin(lat) - math.sin(lat0) * np.cos(lat) * np.cos(dlon)),
                   math.sin(lat0) * np.sin(lat) + math.cos(lat0) * np.cos(lat) * np.cos(dlon))
    theta = np.arctan2(np.cos(lat) * np.sin(dlon),
                       math.cos(lat0) * np.sin(lat) - math.sin(lat0) * np.cos(lat) * np.cos(dlon))
    xy = np.stack([c * np.sin(theta), c * np.cos(theta)], axis=1)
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
    cost = cfg.cost_scale * dist**2 + cfg.cost_epsilon

    net = Network(raw.name, names, coords, edge_u, edge_v, capacity, cost,
                  np.ones(len(names), bool), np.ones(len(edge_u), bool))

    demands = [Demand(d.id, index[d.src], index[d.dst], d.value)
               for d in raw.demands if d.src in index and d.dst in index and d.src != d.dst and d.value > 0]
    if cfg.num_demands is not None and cfg.num_demands < len(demands):
        pick = np.sort(make_rng(seed, 2).choice(len(demands), cfg.num_demands, replace=False))
        demands = [demands[i] for i in pick]
    return net, _scale_demands(net, demands, cfg)


def calibrate_demands(net: Network, demands: list[Demand], rho: float) -> list[Demand]:
    """Multiply every demand by s = rho / z*_0 so that the min-max utilisation z* becomes rho.

    z* is linear in the demand values, so one LP solve is enough. Demands whose endpoints are not
    connected cannot be routed and are left out of z* (they are still scaled and kept).
    """
    if rho <= 0:
        raise ValueError("rho must be positive")
    g = net.graph()
    routable = [d for d in demands if d.src in g and d.dst in g and nx.has_path(g, d.src, d.dst)]
    z0 = min_max_utilization(net, routable)
    if z0 <= 0:
        return list(demands)
    s = rho / z0
    return [Demand(d.id, d.src, d.dst, d.value * s) for d in demands]


def _scale_demands(net: Network, demands: list[Demand], cfg: UavConfig) -> list[Demand]:
    """Rescale demand values: by `cfg.demand_scale` if set, else calibrate to `cfg.rho`."""
    if cfg.demand_scale is not None:
        return [Demand(d.id, d.src, d.dst, d.value * cfg.demand_scale) for d in demands]
    return calibrate_demands(net, demands, cfg.rho)
