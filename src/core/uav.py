"""Turn a RawNetwork (topology file) into a UAV relay instance: (Network, demands).

Modelling choices (all configurable through UavConfig / configs/uav.yaml):
- every node becomes one UAV; link length = great-circle (haversine) distance, rescaled so the two farthest nodes are area_km apart;
- edge cost per unit flow = cost_scale * (link length in km)^2 + cost_epsilon (the epsilon keeps
  every cost positive, so co-located UAVs still have a strictly positive link cost);
- edge capacity = first SNDlib module capacity (falls back to pre-installed capacity);
  parallel links between the same two nodes are merged (capacities summed);
- demand values are rescaled so that the fullest link of the best splittable routing is exactly
  `rho` full (load level, see `UavConfig.rho` and `calibrate_demands`), because raw SNDlib
  demands have arbitrary units. Flow sizes keep the raw demand proportions (no separate flow-size
  knob), so a single flow may still be larger than a link; such a flow is dropped and penalised.
"""
from __future__ import annotations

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
    num_demands: keep a random subset of K demands (None = all). The subsets are nested: one seeded shuffle, then the
        first K, so the set of K1 < K2 demands is inside that of K2 (scalability levels, D23).
    """

    area_km: float = 10.0
    cost_scale: float = 1.0
    cost_epsilon: float = 1e-6
    rho: float = 0.6
    demand_scale: float | None = None
    num_demands: int | None = None

    @staticmethod
    def from_dict(d: dict) -> UavConfig:
        """Build from a YAML dict, ignoring unknown keys."""
        fields = UavConfig.__dataclass_fields__
        kw = {k: v for k, v in d.items() if k in fields}
        return UavConfig(**kw)


def _angular_distance(lonlat_a: np.ndarray, lonlat_b: np.ndarray) -> np.ndarray:
    """Great-circle (haversine) angular distance in radians between paired lon/lat points (degrees)."""
    lon_a, lat_a = np.radians(lonlat_a[..., 0]), np.radians(lonlat_a[..., 1])
    lon_b, lat_b = np.radians(lonlat_b[..., 0]), np.radians(lonlat_b[..., 1])
    h = np.sin((lat_b - lat_a) / 2) ** 2 + np.cos(lat_a) * np.cos(lat_b) * np.sin((lon_b - lon_a) / 2) ** 2
    h = np.clip(h, 0.0, 1.0)
    return 2 * np.arctan2(np.sqrt(h), np.sqrt(1 - h))


def link_lengths_km(lonlat: np.ndarray, u: np.ndarray, v: np.ndarray, area_km: float) -> np.ndarray:
    """Haversine length of links (u[i], v[i]) in km, scaled so the two farthest nodes are `area_km` apart.

    lonlat is the (n, 2) array [lon, lat] in degrees. Lengths are exact great-circle distances up to
    one common factor (a uniform scale only multiplies every cost by a constant, so it never changes
    which route is cheaper). All nodes co-located: every length is 0. See docs/datasets/PROJECTION.md.
    """
    ang = _angular_distance(lonlat[:, None, :], lonlat[None, :, :])
    extent = float(ang.max()) if len(lonlat) else 0.0
    if extent <= 0:
        return np.zeros(len(u))
    return _angular_distance(lonlat[u], lonlat[v]) * (area_km / extent)


def build_instance(raw: RawNetwork, cfg: UavConfig, seed: int) -> tuple[Network, list[Demand]]:
    """Build the initial (time 0) UAV network and demand list from a RawNetwork."""
    names = tuple(raw.nodes)
    index = {n: i for i, n in enumerate(names)}
    lonlat = np.array([raw.nodes[n] for n in names], dtype=float)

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
    dist = link_lengths_km(lonlat, edge_u, edge_v, cfg.area_km)
    cost = cfg.cost_scale * dist**2 + cfg.cost_epsilon

    net = Network(raw.name, names, edge_u, edge_v, capacity, cost,
                  np.ones(len(names), bool), np.ones(len(edge_u), bool))

    demands = [Demand(d.id, index[d.src], index[d.dst], d.value)
               for d in raw.demands if d.src in index and d.dst in index and d.src != d.dst and d.value > 0]
    if cfg.num_demands is not None and cfg.num_demands < len(demands):
        pick = np.sort(make_rng(seed, 2).permutation(len(demands))[:cfg.num_demands])  # prefix of one shuffle: nested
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
