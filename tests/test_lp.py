"""Tests for the splittable LP (src/core/lp.py): values, escape valves and lower-bound property."""
import numpy as np

from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.lp import solve_lp_bound
from src.core.network import Demand
from src.core.paths import cheapest_path_solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from tests.test_core import ABILENE, square

P = EvalParams(0.0, 100.0, 100.0)


def test_lp_single_demand_loads():
    r = solve_lp_bound(square(), [Demand("a", 0, 2, 4.0)], P)
    assert abs(r.objective - 8.0) < 1e-6 and r.dropped_volume < 1e-6 and r.overload < 1e-6
    assert r.edge_load[4] < 1e-6 and abs(r.edge_load.sum() - 8.0) < 1e-6  # 4 units over a 2-edge path
    assert abs(r.node_load[2] - 4.0) < 1e-6 and r.node_load[0] < 1e-6


def test_lp_splits_flow_over_paths():
    r = solve_lp_bound(square(), [Demand("a", 0, 2, 12.0)], P)  # one path holds only 10
    assert abs(r.objective - 24.0) < 1e-6 and r.edge_load.max() <= 10 + 1e-9


def test_lp_drops_when_capacity_is_short():
    r = solve_lp_bound(square(), [Demand("a", 0, 2, 30.0)], P)  # max flow 0->2 is 25
    assert abs(r.dropped_volume - 5.0) < 1e-6 and abs(r.objective - (55.0 + 500.0)) < 1e-6


def test_lp_dead_node_drops_its_demand_and_empty_input():
    from src.events.generator import Event, apply_event
    net = apply_event(square(), Event("uav_shutdown", nodes=(2,)))
    r = solve_lp_bound(net, [Demand("a", 0, 2, 3.0)], P)
    assert abs(r.dropped_volume - 3.0) < 1e-6 and abs(r.objective - 300.0) < 1e-6
    z = solve_lp_bound(square(), [], P)
    assert z.objective == 0.0 and not z.edge_load.any()


def test_lp_is_lower_bound_of_any_solution():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    lp = solve_lp_bound(net, dem, params)
    res = evaluate(net, dem, cheapest_path_solution(net, dem), params=params)
    assert lp.objective <= res.objective + 1e-6 * max(1.0, res.objective)
    assert np.all(lp.edge_load <= net.capacity * (1 + 1e-6) + 1e-6)
