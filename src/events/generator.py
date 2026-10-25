"""Seeded generator of dynamic events (link failure, congestion, a UAV shuts down).

A scenario is a fixed list of Events for one (network, severity, seed). It is generated once,
offline, and every algorithm replays the same list, so all algorithms face the same events.

Events are drawn one at a time (event t is drawn on the network G_{t-1} left by the previous
ones). What an event hits is decided by a reference LP (src/core/lp.py, splittable flow), not by
any compared algorithm:
- link_failure : remove 1-3 edges among the `flow_top_frac` busiest ones (LP volume), never a bridge
- congestion   : cut the capacity of 1-3 edges among the `congestion_top_frac` fullest ones
                 (LP volume / capacity), capacity multiplied by a factor in [0.3, 0.7]
- uav_shutdown : remove one relay UAV (not the endpoint of any demand, not an articulation point)
                 among the `shutdown_top_frac` busiest ones (LP volume through the node)
The "top fraction" is taken over the safe, loaded candidates; the event is drawn uniformly inside
it, so different seeds give different scenarios. If the drawn kind has no safe target, the next
kind of the weighted order is tried for the same slot; generation stops early only when no kind
can be applied. Events never increase the number of connected components, and a congestion event
never hits an edge that is already congested (capacities do not compound).

Feasibility guard (`feasibility_guard: true`): a drawn event is kept only if the reference LP on
the damaged network does not have to drop more volume or overload more than before it. A rejected
draw is redrawn (up to `max_tries` times per kind, then the next kind is tried), so every G_t can
still carry all routable demands when flows may be split. The scenario stops early when no event
passes, so it may hold fewer than `n_events` events.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import networkx as nx
import numpy as np

from ..core.evaluate import EvalParams, default_params
from ..core.lp import LpResult, solve_lp_bound
from ..core.network import Demand, Network
from ..core.utils import make_rng

KINDS = ("link_failure", "congestion", "uav_shutdown")
_MIN_REL_LOAD = 1e-6  # an edge/node carrying less than this fraction of the max load counts as idle
_FEAS_TOL = 1e-6  # drop/overload may grow by at most this fraction of the total demand volume


@dataclass(frozen=True)
class Event:
    """One change of the network.

    `factors` is aligned with `edges` (congestion only). `drawn_kind` is the kind drawn from the
    weights (it differs from `kind` when the drawn kind had no safe target). `loads` is the LP
    volume of each hit edge/node when the event was drawn (kept for inspection).
    """

    kind: str
    edges: tuple[int, ...] = ()
    nodes: tuple[int, ...] = ()
    factors: tuple[float, ...] = field(default_factory=tuple)
    drawn_kind: str = ""
    loads: tuple[float, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Scenario:
    """A generated scenario: the events plus what is needed to score algorithms on it.

    lp_bounds[t] is the LP lower bound on G_t (t = 0..len(events)); drop_penalty and
    overload_penalty are the evaluate() weights the bounds were computed with. `meta` holds the
    configuration snapshot (filled by the caller) to detect stale files.
    """

    dataset: str
    instance: str
    severity: str
    seed: int
    events: tuple[Event, ...]
    lp_bounds: tuple[float, ...]
    drop_penalty: float
    overload_penalty: float
    meta: dict = field(default_factory=dict)


@dataclass(frozen=True)
class _Ctx:
    """Read-only context of one scenario generation (what stays fixed while events are drawn)."""

    demands: list[Demand]
    params: EvalParams
    terminals: set[int]
    base_capacity: np.ndarray  # capacities of the unchanged network (to spot already-congested edges)
    total_volume: float
    cfg: dict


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
    if event.kind == "uav_shutdown":
        alive = network.node_alive.copy()
        alive[list(event.nodes)] = False
        return network.with_changes(node_alive=alive)
    raise ValueError(f"unknown event kind {event.kind!r}")


def _top_group(cands: np.ndarray, score: np.ndarray, frac: float) -> np.ndarray:
    """The ceil(frac * len) candidates with the highest score (at least 1; ties by id)."""
    order = cands[np.argsort(-score[cands], kind="stable")]
    return order[: max(1, math.ceil(frac * len(order)))]


def _bridge_edges(network: Network) -> set[int]:
    """Ids of usable edges whose removal increases the number of connected components."""
    g = network.graph()
    return {int(g[u][v]["eid"]) for u, v in nx.bridges(g)}


def _hit_link_failure(network: Network, load: np.ndarray, sev: dict, frac: float,
                      rng: np.random.Generator) -> Event | None:
    """Remove 1-3 busy, non-bridge edges (one at a time, re-checking safety after each)."""
    lo, hi = sev["failure_edges"]
    want = int(rng.integers(lo, hi + 1))
    thr = _MIN_REL_LOAD * load.max()
    net, chosen = network, []
    for _ in range(want):
        usable = np.flatnonzero(net.usable_mask())
        bridges = _bridge_edges(net)
        cands = np.array([e for e in usable if e not in bridges and load[e] > thr], dtype=int)
        if len(cands) == 0:
            break
        pick = int(rng.choice(_top_group(cands, load, frac)))
        chosen.append(pick)
        net = apply_event(net, Event("link_failure", edges=(pick,)))
    if not chosen:
        return None
    chosen.sort()
    return Event("link_failure", edges=tuple(chosen), loads=tuple(float(load[e]) for e in chosen))


def _hit_congestion(network: Network, load: np.ndarray, sev: dict, frac: float,
                    base_capacity: np.ndarray, rng: np.random.Generator) -> Event | None:
    """Cut the capacity of 1-3 loaded, not yet congested edges among the fullest (LP volume / capacity)."""
    usable = np.flatnonzero(network.usable_mask())
    thr = _MIN_REL_LOAD * load.max()
    fresh = network.capacity >= base_capacity * (1 - 1e-9)  # never congest the same edge twice
    cands = usable[(load[usable] > thr) & fresh[usable]]
    if len(cands) == 0:
        return None
    lo, hi = sev["congestion_edges"]
    top = _top_group(cands, load / np.where(network.capacity > 0, network.capacity, 1.0), frac)
    n = min(int(rng.integers(lo, hi + 1)), len(top))
    edges = sorted(int(e) for e in rng.choice(top, n, replace=False))
    f_lo, f_hi = sev["congestion_factor"]
    return Event("congestion", edges=tuple(edges), loads=tuple(float(load[e]) for e in edges),
                 factors=tuple(float(x) for x in rng.uniform(f_lo, f_hi, n)))


def _hit_shutdown(network: Network, node_load: np.ndarray, terminals: set[int], frac: float,
                  rng: np.random.Generator) -> Event | None:
    """Shut down one busy relay UAV that is not an articulation point."""
    alive = np.flatnonzero(network.node_alive)
    if len(alive) <= 2:
        return None
    cut = set(nx.articulation_points(network.graph()))
    thr = _MIN_REL_LOAD * node_load.max()
    cands = np.array([v for v in alive if v not in terminals and v not in cut and node_load[v] > thr],
                     dtype=int)
    if len(cands) == 0:
        return None
    v = int(rng.choice(_top_group(cands, node_load, frac)))
    return Event("uav_shutdown", nodes=(v,), loads=(float(node_load[v]),))


def _make_event(kind: str, network: Network, lp: LpResult, sev: dict, ctx: _Ctx,
                rng: np.random.Generator) -> Event | None:
    """Draw one event of `kind` on `network`; None if it has no safe target."""
    cfg = ctx.cfg
    if kind == "link_failure":
        return _hit_link_failure(network, lp.edge_load, sev, cfg["flow_top_frac"], rng)
    if kind == "congestion":
        return _hit_congestion(network, lp.edge_load, sev, cfg["congestion_top_frac"], ctx.base_capacity, rng)
    if kind == "uav_shutdown":
        return _hit_shutdown(network, lp.node_load, ctx.terminals, cfg["shutdown_top_frac"], rng)
    raise ValueError(f"unknown event kind {kind!r}")


def _draw_accepted(kind: str, network: Network, lp: LpResult, sev: dict, ctx: _Ctx,
                   rng: np.random.Generator) -> tuple[Event, Network, LpResult] | None:
    """Draw an event of `kind` that passes the feasibility guard; returns (event, G_t, LP on G_t).

    Without the guard the first draw is accepted. With it, up to `max_tries` distinct draws are
    tried; a draw is accepted if the LP drops/overloads no more than before (up to a tolerance).
    """
    guard = ctx.cfg.get("feasibility_guard", False)
    tol = _FEAS_TOL * ctx.total_volume
    seen: set = set()
    for _ in range(int(ctx.cfg.get("max_tries", 1)) if guard else 1):
        ev = _make_event(kind, network, lp, sev, ctx, rng)
        if ev is None:
            return None
        key = (ev.edges, ev.nodes, ev.factors)
        if key in seen:
            continue
        seen.add(key)
        net2 = apply_event(network, ev)
        lp2 = solve_lp_bound(net2, ctx.demands, ctx.params)
        if not guard or (lp2.dropped_volume <= lp.dropped_volume + tol
                         and lp2.overload <= lp.overload + tol):
            return ev, net2, lp2
    return None


def generate_scenario(network: Network, demands: list[Demand], severity: str, seed: int, cfg: dict,
                      *, dataset: str = "", params: EvalParams | None = None,
                      root_lp: LpResult | None = None) -> Scenario:
    """Generate up to cfg['n_events'] events of the given severity ('light'|'medium'|'heavy').

    cfg is the dict loaded from configs/events.yaml. Deterministic for a fixed seed. `params`
    (penalty weights of the LP; default from `default_params` on `network`) and `root_lp` (the LP
    on the unchanged network, identical for every seed, so callers may compute it once) are optional.
    """
    sev = cfg["severities"][severity]
    kinds = list(sev["kind_weights"])
    w = np.array([sev["kind_weights"][k] for k in kinds], dtype=float)
    w /= w.sum()
    rng = make_rng(seed, 3, list(cfg["severities"]).index(severity))
    if params is None:
        params = default_params(network, demands, factor=cfg["penalty_factor"])
    ctx = _Ctx(demands, params, {d.src for d in demands} | {d.dst for d in demands},
               network.capacity, float(sum(d.value for d in demands)), cfg)

    net = network
    lp = root_lp if root_lp is not None else solve_lp_bound(net, demands, params)
    bounds = [lp.objective]
    events: list[Event] = []
    while len(events) < cfg["n_events"]:
        order = [str(k) for k in rng.choice(kinds, size=len(kinds), replace=False, p=w)]  # first = drawn kind
        got = next((g for k in order if (g := _draw_accepted(k, net, lp, sev, ctx, rng))), None)
        if got is None:  # nothing left to break
            break
        ev, net, lp = got
        events.append(replace(ev, drawn_kind=order[0]))
        bounds.append(lp.objective)
    return Scenario(dataset, network.name, severity, seed, tuple(events), tuple(bounds),
                    params.drop_penalty, params.overload_penalty)


def replay(network: Network, events: list[Event] | tuple[Event, ...]) -> list[Network]:
    """Networks G_1..G_T obtained by applying events one after another."""
    nets, net = [], network
    for ev in events:
        net = apply_event(net, ev)
        nets.append(net)
    return nets
