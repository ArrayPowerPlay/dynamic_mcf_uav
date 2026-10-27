"""Tests for the greedy baseline B1 (src/algorithms/greedy.py)."""
import numpy as np

from src.algorithms.greedy import solve
import pytest

from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def test_greedy_prefers_cheapest_when_room():
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    r = solve(net, dem, params=P, k_paths=5)
    assert evaluate(net, dem, r.solution, params=P).cost == 8.0  # 4 * cost 2 (via 1 or 3)
    assert r.status == "done" and len(r.trace) == 1 and r.trace[0].feasible


def test_greedy_splits_across_paths_when_capacity_binds():
    net = square()  # capacities: sides 10, diagonal 5 (cost 3)
    dem = [Demand("a", 0, 2, 8.0), Demand("b", 0, 2, 8.0), Demand("c", 0, 2, 4.0)]
    r = solve(net, dem, params=P, k_paths=5)
    res = evaluate(net, dem, r.solution, params=P)
    assert res.feasible and res.n_dropped == 0  # a via 1, b via 3, c on the diagonal


def test_greedy_drops_when_nothing_fits_and_never_overloads():
    net = square()
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]  # diagonal (5) fits none
    r = solve(net, dem, params=P, k_paths=5)
    res = evaluate(net, dem, r.solution, params=P)
    assert res.overload == 0 and res.n_dropped == 1 and res.feasible


def test_greedy_ignores_old_solution_for_routing():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    r1 = solve(net, dem, params=P, k_paths=5)
    r2 = solve(net, dem, old_solution=Solution(((4,),)), params=P, k_paths=5)
    assert r1.solution == r2.solution


def test_greedy_abilene_no_overload():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    r = solve(net, dem, params=params)
    res = evaluate(net, dem, r.solution, params=params)
    assert res.overload == 0.0 and res.n_invalid == 0
    assert r.meta["n_candidates"] > 0


def test_greedy_requires_params():
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])
