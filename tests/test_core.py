"""Tests for loader, UAV conversion, evaluate, candidate paths and utilities."""
from pathlib import Path

import numpy as np
import pytest

from src.core.evaluate import EvalParams, evaluate
from src.core.lp import min_max_utilization
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Network, Solution
from src.core.paths import candidate_paths
from src.core.uav import UavConfig, build_instance
from src.core.utils import EvalCounter, load_config, make_rng
from src.events.generator import apply_event

ABILENE = Path(__file__).resolve().parents[1] / "data/raw/sndlib/abilene.txt"


def square() -> Network:
    """Square 0-1-2-3-0 with a diagonal 0-2; edge ids: 0:(0,1) 1:(1,2) 2:(2,3) 3:(3,0) 4:(0,2)."""
    u, v = np.array([0, 1, 2, 3, 0]), np.array([1, 2, 3, 0, 2])
    return Network("sq", tuple("abcd"), np.zeros((4, 2)), u, v,
                   np.array([10., 10, 10, 10, 5]), np.array([1., 1, 1, 1, 3]),
                   np.ones(4, bool), np.ones(5, bool))


def test_loader_abilene():
    raw = load_sndlib(ABILENE)
    assert (len(raw.nodes), len(raw.links), len(raw.demands)) == (12, 15, 132)


def test_uav_deterministic_and_in_box():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    a, da = build_instance(load_sndlib(ABILENE), cfg, 7)
    b, db = build_instance(load_sndlib(ABILENE), cfg, 7)
    assert da == db and np.array_equal(a.capacity, b.capacity)
    assert a.coords.min() >= 0 and a.coords.max() <= cfg.area_km + 1e-9
    assert abs(min_max_utilization(a, da) - cfg.rho) < 1e-6  # demands are calibrated to rho


def test_evaluate_valid_overload_dropped_invalid():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    p = EvalParams(lam=2.0, drop_penalty=100.0, overload_penalty=10.0)
    ok = evaluate(net, dem, Solution(((0, 1), (3, 2))), params=p)  # cost 4*2 + 4*2
    assert (ok.cost, ok.overload, ok.feasible) == (16.0, 0.0, True)
    over = evaluate(net, dem, Solution(((4,), (4,))), params=p)  # load 8 > 5 on diagonal
    assert (over.cost, over.overload, over.feasible) == (24.0, 3.0, False)
    assert over.objective == 24.0 + 30.0  # cost + overload_penalty * overload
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


def test_utils():
    assert make_rng(1, 2).integers(1000) == make_rng(1, 2).integers(1000)
    c = EvalCounter(lambda x: x, budget=2)
    c(1); assert not c.exhausted
    c(2); assert c.exhausted and c.calls == 2


def test_evaluate_length_mismatch():
    with pytest.raises(ValueError):
        evaluate(square(), [Demand("a", 0, 2, 1.0)], Solution(()))


def test_min_max_utilization_hand_values_and_linearity():
    net = square()  # 0 -> 2 can use 0-1-2 (cap 10), 0-3-2 (cap 10) and the diagonal (cap 5)
    z = min_max_utilization(net, [Demand("a", 0, 2, 10.0)])
    assert abs(z - 0.4) < 1e-6  # 10 units split 4 / 4 / 2 over 10 / 10 / 5 -> every edge 40% full
    assert abs(min_max_utilization(net, [Demand("a", 0, 2, 25.0)]) - 1.0) < 1e-6  # max flow is 25
    assert abs(min_max_utilization(net, [Demand("a", 0, 2, 5.0)]) - 0.2) < 1e-6  # linear in demand
    assert min_max_utilization(net, []) == 0.0


def test_min_max_utilization_unroutable_demand_raises():
    from src.events.generator import Event
    net = apply_event(square(), Event("uav_shutdown", nodes=(2,)))
    with pytest.raises(RuntimeError):
        min_max_utilization(net, [Demand("a", 0, 2, 1.0)])


@pytest.mark.parametrize("rho", [0.4, 0.8])
def test_calibrate_demands_hits_rho(rho):
    cfg = UavConfig.from_dict({**load_config("configs/uav.yaml"), "rho": rho})
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    assert abs(min_max_utilization(net, dem) - rho) < 1e-6


def _haversine(a: np.ndarray, b: np.ndarray) -> float:
    """Great-circle angle (radians) between two (lon, lat) points given in degrees."""
    lo1, la1, lo2, la2 = np.radians([a[0], a[1], b[0], b[1]])
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return float(2 * np.arcsin(np.sqrt(h)))


def test_project_km_keeps_link_lengths_and_box():
    from src.core.uav import _project_km
    # four European cities (lon, lat): Paris, Berlin, Rome, Madrid
    ll = np.array([[2.35, 48.86], [13.40, 52.52], [12.50, 41.90], [-3.70, 40.42]])
    xy = _project_km(ll, 10.0)
    assert xy.min() >= -1e-9 and abs((xy.max(axis=0) - xy.min(axis=0)).max() - 10.0) < 1e-9
    pairs = [(i, j) for i in range(4) for j in range(i + 1, 4)]
    ratio = np.array([np.linalg.norm(xy[i] - xy[j]) / _haversine(ll[i], ll[j]) for i, j in pairs])
    assert ratio.max() / ratio.min() < 1.1  # one common scale up to a few % of distortion


def test_project_km_distances_to_centre_are_exact():
    from src.core.uav import _project_km
    ll = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0], [-10.0, 0.0], [0.0, -10.0]])  # node 0 = centre
    xy = _project_km(ll, 10.0)
    r = np.array([np.linalg.norm(xy[k] - xy[0]) / _haversine(ll[0], ll[k]) for k in range(1, 5)])
    assert r.max() / r.min() < 1.0 + 1e-6
