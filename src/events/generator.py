"""Seeded generator of dynamic events (link failure, congestion, UAV out of battery).

A scenario is a list of Events. Events are generated sequentially: each one is chosen on the
network that results from the previous ones (e.g. a failing link is picked among links that
currently carry many flows). Replaying the list with apply_event() reproduces every network G_t.

Event kinds
- link_failure : remove `edges` (those carrying the most flows under cheapest-path routing)
- congestion   : multiply the capacity of 1-3 random edges by a factor in [0.3, 0.7]
- uav_depleted : remove the alive UAV with the lowest battery (and all its edges)
Demands whose endpoint dies or become unreachable are not removed here; the solver drops them
(penalised in evaluate()).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.network import Demand, Network
from ..core.paths import cheapest_path_solution
from ..core.utils import make_rng

KINDS = ("link_failure", "congestion", "uav_depleted")


@dataclass(frozen=True)
class Event:
    """One change of the network. `factors` is aligned with `edges` (congestion only)."""

    kind: str
    edges: tuple[int, ...] = ()
    nodes: tuple[int, ...] = ()
    factors: tuple[float, ...] = field(default_factory=tuple)


def apply_event(network: Network, event: Event) -> Network:
    """Return the network after `event` (the input network is not modified)."""
    if event.kind == "link_failure":
        alive = network.edge_alive.copy()
        alive[list(event.edges)] = False
        return network.with_changes(edge_alive=alive)
    if event.kind == "congestion":
        cap = network.capacity.copy()
        cap[list(event.edges)] *= np.array(event.factors)
        return network.with_changes(capacity=cap)
    if event.kind == "uav_depleted":
        alive = network.node_alive.copy()
        alive[list(event.nodes)] = False
        return network.with_changes(node_alive=alive)
    raise ValueError(f"unknown event kind {event.kind!r}")


def _flows_per_edge(network: Network, demands: list[Demand]) -> np.ndarray:
    """Number of demands crossing each edge under cheapest-path routing on `network`."""
    count = np.zeros(network.n_edges)
    for p in cheapest_path_solution(network, demands).paths:
        if p:
            count[list(p)] += 1
    return count


def _make_event(kind: str, network: Network, demands: list[Demand], sev: dict, top_frac: float,
                rng: np.random.Generator) -> Event | None:
    """Draw one event of `kind` on `network`; None if it is impossible (nothing left to hit)."""
    usable = np.flatnonzero(network.usable_mask())
    if kind == "link_failure":
        if len(usable) == 0:
            return None
        count = _flows_per_edge(network, demands)[usable]
        top = usable[np.argsort(-count, kind="stable")[: max(1, int(np.ceil(top_frac * len(usable))))]]
        lo, hi = sev["failure_edges"]
        n = min(int(rng.integers(lo, hi + 1)), len(top))
        return Event(kind, edges=tuple(sorted(int(e) for e in rng.choice(top, n, replace=False))))
    if kind == "congestion":
        if len(usable) == 0:
            return None
        lo, hi = sev["congestion_edges"]
        n = min(int(rng.integers(lo, hi + 1)), len(usable))
        edges = sorted(int(e) for e in rng.choice(usable, n, replace=False))
        f_lo, f_hi = sev["congestion_factor"]
        return Event(kind, edges=tuple(edges), factors=tuple(float(x) for x in rng.uniform(f_lo, f_hi, n)))
    if kind == "uav_depleted":
        alive = np.flatnonzero(network.node_alive)
        if len(alive) <= 2:
            return None
        return Event(kind, nodes=(int(alive[np.argmin(network.battery[alive])]),))
    raise ValueError(f"unknown event kind {kind!r}")


def generate_scenario(network: Network, demands: list[Demand], severity: str, seed: int,
                      cfg: dict) -> list[Event]:
    """Generate cfg['n_events'] events of the given severity ('light'|'medium'|'heavy').

    cfg is the dict loaded from configs/events.yaml. Deterministic for a fixed seed.
    """
    sev = cfg["severities"][severity]
    kinds = list(sev["kind_weights"])
    w = np.array([sev["kind_weights"][k] for k in kinds], dtype=float)
    w /= w.sum()
    rng = make_rng(seed, 3, list(cfg["severities"]).index(severity))
    events: list[Event] = []
    net = network
    while len(events) < cfg["n_events"]:
        order = [str(k) for k in rng.choice(kinds, size=len(kinds), replace=False, p=w)]  # first = drawn kind
        ev = next((e for k in order if (e := _make_event(k, net, demands, sev, cfg["flow_top_frac"], rng))), None)
        if ev is None:  # nothing left to break
            break
        events.append(ev)
        net = apply_event(net, ev)
    return events


def replay(network: Network, events: list[Event]) -> list[Network]:
    """Networks G_1..G_T obtained by applying events one after another."""
    nets, net = [], network
    for ev in events:
        net = apply_event(net, ev)
        nets.append(net)
    return nets
