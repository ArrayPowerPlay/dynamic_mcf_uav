"""Tests for the event generator and scenario files (reference-LP based, see docs/events/)."""
import itertools

import networkx as nx
import numpy as np

from src.core.evaluate import default_params
from src.core.loaders.sndlib import load_sndlib
from src.core.lp import min_max_utilization, solve_lp_bound
from src.core.network import Demand, Network
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import generate_scenario, replay
from src.events.store import load_scenario, save_scenario, scenario_path
from tests.test_core import ABILENE

EC = load_config("configs/events.yaml")


def ring_with_relays() -> tuple[Network, list[Demand]]:
    """Ring 0-1-2-3-4-5 plus chord 1-4; only nodes 0 and 3 are flow endpoints (1,2,4,5 are relays)."""
    u, v = np.array([0, 1, 2, 3, 4, 5, 1]), np.array([1, 2, 3, 4, 5, 0, 4])
    net = Network("ring", tuple("abcdef"), u, v, np.full(7, 10.0),
                  np.array([1., 1, 1, 1, 1, 1, 3]), np.ones(6, bool), np.ones(7, bool))
    return net, [Demand("a", 0, 3, 6.0), Demand("b", 3, 0, 4.0)]


def abilene():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    return build_instance(load_sndlib(ABILENE), cfg, 0)


def test_deterministic_and_seeds_differ():
    net, dem = abilene()
    for sev in EC["severities"]:
        a = generate_scenario(net, dem, sev, 3, EC)
        assert a == generate_scenario(net, dem, sev, 3, EC) and 0 < len(a.events) <= EC["n_events"]
    scs = {generate_scenario(net, dem, "medium", s, EC).events for s in range(5)}
    assert len(scs) > 1
    assert net.usable_mask().all()  # original untouched


def test_bounds_and_root_lp():
    net, dem = abilene()
    sc = generate_scenario(net, dem, "light", 1, EC)
    assert len(sc.lp_bounds) == len(sc.events) + 1
    root = solve_lp_bound(net, dem, default_params(net, dem, factor=EC["penalty_factor"]))
    assert sc.lp_bounds[0] == root.objective
    assert generate_scenario(net, dem, "light", 1, EC, root_lp=root) == sc


def test_never_increases_components_and_hits_loaded_edges():
    net, dem = ring_with_relays()
    for sev in EC["severities"]:
        for seed in range(8):
            sc = generate_scenario(net, dem, sev, seed, EC)
            comps = [nx.number_connected_components(n.graph()) for n in [net, *replay(net, sc.events)]]
            assert all(b <= a for a, b in itertools.pairwise(comps))
            for e in sc.events:
                assert all(x > 0 for x in e.loads)
                if e.kind == "congestion":
                    lo, hi = EC["severities"][sev]["congestion_factor"]
                    assert all(lo <= f <= hi for f in e.factors)


def test_shutdown_only_relays():
    net, dem = ring_with_relays()
    seen = set()
    for seed in range(20):
        for e in generate_scenario(net, dem, "heavy", seed, EC).events:
            if e.kind == "uav_shutdown":
                seen.update(e.nodes)
    assert seen and seen <= {1, 2, 4, 5}


def test_no_shutdown_when_every_node_is_an_endpoint():
    net, dem = abilene()  # all-pairs demands: no relay-only UAV
    drawn_shutdown_replaced = 0
    for seed in range(10):
        for e in generate_scenario(net, dem, "heavy", seed, EC).events:
            assert e.kind != "uav_shutdown"
            drawn_shutdown_replaced += e.drawn_kind == "uav_shutdown"
    assert drawn_shutdown_replaced > 0  # the drawn kind was replaced by another kind in the same slot


def test_stops_early_without_demands():
    net, _ = ring_with_relays()
    assert generate_scenario(net, [], "medium", 0, EC).events == ()


def test_scenario_file_roundtrip_and_no_overwrite(tmp_path):
    net, dem = abilene()
    cfg = {**EC, "scenario_dir": str(tmp_path)}
    sc = generate_scenario(net, dem, "medium", 2, cfg, dataset="sndlib")
    path = scenario_path(cfg, "sndlib", net.name, "medium", 2, 0.4)
    assert path == tmp_path / "rho0.4" / "sensitivity" / "sndlib" / net.name / "medium_seed2.json"  # abilene: sensitivity set (D31)
    save_scenario(sc, path)
    assert load_scenario(path) == sc
    try:
        save_scenario(sc, path)
    except FileExistsError:
        pass
    else:
        raise AssertionError("scenario file was overwritten")


def test_guard_keeps_every_network_carrying_all_demands():
    net, dem = abilene()  # rho from configs/uav.yaml
    assert min_max_utilization(net, dem) < 1
    for sev in EC["severities"]:
        for seed in range(4):
            sc = generate_scenario(net, dem, sev, seed, EC)
            assert 0 < len(sc.events) <= EC["n_events"]
            for g in replay(net, sc.events):
                assert min_max_utilization(g, dem) <= 1 + 1e-6  # splittable LP needs no drop/overload


def test_without_guard_events_can_break_the_network():
    net, dem = abilene()
    # Fixed harsh settings (independent of how far configs/events.yaml is relaxed): the test is
    # about the guard, so the unguarded generator must be able to break the network.
    harsh = {**EC["severities"]["heavy"], "congestion_factor": [0.3, 0.5]}
    off = {**EC, "feasibility_guard": False, "flow_top_frac": 0.25, "congestion_top_frac": 0.25,
           "severities": {**EC["severities"], "heavy": harsh}}
    broken = 0
    for seed in range(6):
        sc = generate_scenario(net, dem, "heavy", seed, off)
        assert len(sc.events) >= 8  # far longer than with the guard
        broken += min_max_utilization(replay(net, sc.events)[-1], dem) > 1
    assert broken > 0


def test_congestion_never_repeats_an_edge():
    net, dem = abilene()
    for sev in EC["severities"]:
        for seed in range(6):
            hit = [e for ev in generate_scenario(net, dem, sev, seed, EC).events
                   if ev.kind == "congestion" for e in ev.edges]
            assert len(hit) == len(set(hit))
