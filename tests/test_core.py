"""Tests for loader, UAV conversion, evaluate, candidate paths and the event generator."""
from pathlib import Path

import numpy as np
import pytest

from src.core.evaluate import EvalParams, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Network, Solution
from src.core.paths import candidate_paths
from src.core.uav import UavConfig, build_instance
from src.core.utils import EvalCounter, load_config, make_rng
from src.events.generator import apply_event, generate_scenario, replay

ABILENE = Path(__file__).resolve().parents[1] / "data/raw/sndlib/abilene.txt"


def square() -> Network:
    """Square 0-1-2-3-0 with a diagonal 0-2; edge ids: 0:(0,1) 1:(1,2) 2:(2,3) 3:(3,0) 4:(0,2)."""
    u, v = np.array([0, 1, 2, 3, 0]), np.array([1, 2, 3, 0, 2])
    return Network("sq", tuple("abcd"), np.zeros((4, 2)), np.array([.4, .3, .9, .8]), u, v,
                   np.array([10., 10, 10, 10, 5]), np.array([1., 1, 1, 1, 3]),
                   np.ones(4, bool), np.ones(5, bool))


def test_loader_abilene():
    raw = load_sndlib(ABILENE)
    assert (len(raw.nodes), len(raw.links), len(raw.demands)) == (12, 15, 132)


def test_uav_deterministic_and_in_box():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    a, da = build_instance(load_sndlib(ABILENE), cfg, 7)
    b, db = build_instance(load_sndlib(ABILENE), cfg, 7)
    c, _ = build_instance(load_sndlib(ABILENE), cfg, 8)
    assert np.array_equal(a.battery, b.battery) and da == db
    assert not np.array_equal(a.battery, c.battery)
    assert a.coords.min() >= 0 and a.coords.max() <= cfg.area_km + 1e-9
    assert max(d.value for d in da) <= cfg.max_demand_frac * np.median(a.capacity) + 1e-9


def test_evaluate_valid_overload_dropped_invalid():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    p = EvalParams(lam=2.0, drop_penalty=100.0, overload_penalty=10.0)
    ok = evaluate(net, dem, Solution(((0, 1), (3, 2))), params=p)  # cost 4*2 + 4*2
    assert (ok.cost, ok.overload, ok.feasible) == (16.0, 0.0, True)
    over = evaluate(net, dem, Solution(((4,), (4,))), params=p)  # load 8 > 5 on diagonal
    assert (over.cost, over.overload, over.feasible) == (24.0, 3.0, False)
    assert over.fitness == over.objective + 30.0
    drop = evaluate(net, dem, Solution(((0, 1), None)), params=p)
    assert (drop.n_dropped, drop.feasible, drop.objective) == (1, True, 8.0 + 400.0)
    bad = evaluate(net, dem, Solution(((0, 2), (0, 1))), params=p)  # (0,2) is not contiguous
    assert (bad.n_invalid, bad.feasible) == (1, False)


def test_evaluate_churn_and_dead_edge():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    old = Solution(((0, 1),))
    new = Solution(((4,),))
    assert evaluate(net, dem, new, old).churn == 1 and evaluate(net, dem, old, old).churn == 0
    from src.events.generator import Event
    net2 = apply_event(net, Event("link_failure", edges=(0,)))
    assert evaluate(net2, dem, old).n_invalid == 1  # old path uses the dead edge


def test_candidate_paths_sorted_and_k():
    net = square()
    cands = candidate_paths(net, [Demand("a", 0, 2, 1.0)], 3)[0]
    costs = [sum(net.cost[e] for e in p) for p in cands]
    assert costs == sorted(costs) and len(cands) == 3 and cands[0] in {(0, 1), (3, 2)}


def test_events_deterministic_and_apply():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    ec = load_config("configs/events.yaml")
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    for sev in ec["severities"]:
        ev = generate_scenario(net, dem, sev, 3, ec)
        assert ev == generate_scenario(net, dem, sev, 3, ec) and len(ev) == ec["n_events"]
        last = replay(net, ev)[-1]
        assert last.usable_mask().sum() < net.usable_mask().sum()
    assert net.usable_mask().all()  # original untouched


def test_utils():
    assert make_rng(1, 2).integers(1000) == make_rng(1, 2).integers(1000)
    c = EvalCounter(lambda x: x, budget=2)
    c(1); assert not c.exhausted
    c(2); assert c.exhausted and c.calls == 2


def test_evaluate_length_mismatch():
    with pytest.raises(ValueError):
        evaluate(square(), [Demand("a", 0, 2, 1.0)], Solution(()))
