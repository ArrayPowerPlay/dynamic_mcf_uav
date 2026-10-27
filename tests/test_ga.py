"""Tests for the GA from scratch (src/algorithms/ga_scratch.py)."""
import math

import pytest

from src.algorithms import greedy
from src.algorithms.ga_scratch import _check_cfg, solve
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def _abilene():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    return net, dem, default_params(net, dem)


def test_ga_respects_eval_budget_and_is_feasible():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0), Demand("c", 1, 3, 3.0)]
    r = solve(net, dem, params=P, k_paths=5, max_evals=300, time_limit=60.0)
    # tiny search space: the GA may stop early once every child was already evaluated
    assert r.n_evals <= 300 and r.status in ("max_evals", "converged")
    assert evaluate(net, dem, r.solution, params=P).feasible


def test_ga_prefers_feasible_drop_over_cheaper_overload():
    """Deb's rule: overloading the diagonal by 1 unit (penalty 1e3) is cheaper than dropping 6 units
    (6e3), but the GA must still return the feasible solution that drops one demand."""
    net = square()  # sides capacity 10, diagonal capacity 5
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    r = solve(net, dem, params=P, k_paths=5, max_evals=500, time_limit=60.0)
    res = evaluate(net, dem, r.solution, params=P)
    assert res.feasible and res.overload == 0.0 and res.n_dropped == 1


def test_ga_deterministic_given_seed():
    net, dem, p = _abilene()
    a = solve(net, dem, params=p, seed=3, max_evals=400, time_limit=60.0)
    b = solve(net, dem, params=p, seed=3, max_evals=400, time_limit=60.0)
    assert a.solution == b.solution and [t.objective for t in a.trace] == [t.objective for t in b.trace]


def test_ga_never_worse_than_greedy_seed_and_trace_monotone():
    net, dem, p = _abilene()
    g = greedy.solve(net, dem, params=p)
    r = solve(net, dem, params=p, max_evals=400, time_limit=60.0)
    last, first_g = r.trace[-1], g.trace[0]
    assert (not last.feasible, last.objective) <= (not first_g.feasible, first_g.objective)
    keys = [(not t.feasible, t.objective) for t in r.trace]
    assert keys == sorted(keys, reverse=True)  # Deb order strictly improves along the trace
    # reported objective of the final solution equals the last trace point (one shared evaluate)
    assert evaluate(net, dem, r.solution, params=p).objective == last.objective
    assert r.n_evals <= 400 and r.meta["cache_hits"] >= 0


def test_ga_time_limit_returns_a_solution():
    net, dem, p = _abilene()
    r = solve(net, dem, params=p, max_evals=None, time_limit=0.5)
    assert r.status == "time_limit" and len(r.solution.paths) == len(dem) and r.runtime < 5.0


def test_ga_handles_unreachable_demand_and_empty_input():
    from src.events.generator import Event, apply_event
    net = apply_event(square(), Event("link_failure", edges=(0, 3, 4)))  # node 0 isolated
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    r = solve(net, dem, params=P, k_paths=5, max_evals=100, time_limit=30.0)
    assert r.solution.paths[0] is None
    assert solve(square(), [], params=P).solution.paths == ()


def test_ga_rejects_bad_settings():
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])  # params missing
    with pytest.raises(ValueError):
        _check_cfg({"pop_size": 2, "n_elite": 2}, 100, 10.0)  # no room for children
    with pytest.raises(ValueError):
        _check_cfg({"pop_size": 50, "n_elite": 2}, None, math.inf)  # never stops
