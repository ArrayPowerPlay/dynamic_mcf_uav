"""Tests for the MILP baseline (src/algorithms/milp.py).

Checks:
- valid feasible solution on the square test network
- MILP objective >= LP lower bound (lower-bound property)
- empty demand list returns empty Solution
- unreachable demand is dropped (None path); params required; no overload even when a drop costs more
- no time left -> greedy fallback; the budget includes candidate generation
- greedy start (MIP-start emulation): a MILP result worse than greedy is not returned
- old_solution argument is ignored (solve-from-scratch)
- solution is accepted by evaluate with zero overload and zero invalid on a small sndlib instance
"""
from pathlib import Path

import numpy as np
import pytest

from src.algorithms.milp import solve
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.lp import solve_lp_bound
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e6, overload_penalty=1e6)


def test_milp_empty_demands():
    sol = solve(square(), [], params=P).solution
    assert sol.paths == ()


def test_milp_single_demand_feasible():
    """MILP must find a feasible solution (no overload, path goes 0->2)."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    sol = solve(net, dem, params=P, k_paths=5).solution
    res = evaluate(net, dem, sol, params=P)
    assert res.feasible, f"Expected feasible, got overload={res.overload} invalid={res.n_invalid}"
    assert res.n_dropped == 0


def test_milp_two_demands_no_overload():
    """Two demands sharing the network must both be routed without overload."""
    net = square()
    # edge capacities are 10 (sides) and 5 (diagonal)
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    sol = solve(net, dem, params=P, k_paths=5).solution
    res = evaluate(net, dem, sol, params=P)
    assert res.feasible
    assert res.n_dropped == 0


def test_milp_objective_above_lp_bound():
    """MILP objective must be >= LP lower bound."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    lp_res = solve_lp_bound(net, dem, P)
    sol = solve(net, dem, params=P, k_paths=5).solution
    milp_res = evaluate(net, dem, sol, params=P)
    assert milp_res.objective >= lp_res.objective - 1e-3 * max(1.0, lp_res.objective), (
        f"MILP objective {milp_res.objective} below LP bound {lp_res.objective}"
    )


def test_milp_unreachable_demand_dropped():
    """A demand whose endpoints are disconnected must be dropped (path = None); the rest is still routed."""
    from src.events.generator import Event, apply_event
    net = apply_event(square(), Event("link_failure", edges=(0, 3, 4)))  # node 0 isolated
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 1, 3, 2.0)]
    res = solve(net, dem, params=P, k_paths=5)
    assert res.solution.paths[0] is None and res.solution.paths[1] is not None
    ev = evaluate(net, dem, res.solution, params=P)
    assert ev.feasible and ev.n_dropped == 1


def test_milp_ignores_old_solution():
    """old_solution is ignored; calling twice produces the same result."""
    net = square()
    dem = [Demand("a", 0, 2, 3.0)]
    dummy_old = Solution(((0, 1),))
    sol1 = solve(net, dem, old_solution=None, params=P, k_paths=5).solution
    sol2 = solve(net, dem, old_solution=dummy_old, params=P, k_paths=5).solution
    assert sol1.paths == sol2.paths


def test_milp_abilene_feasible():
    """On abilene at rho=0.4 the MILP should find a feasible solution within 30 s."""
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    sol = solve(net, dem, params=params, k_paths=10, time_limit=30.0).solution
    res = evaluate(net, dem, sol, params=params)
    assert res.feasible, (
        f"abilene: overload={res.overload:.3f} invalid={res.n_invalid} dropped={res.n_dropped}"
    )
    # Gap vs LP lower bound should be reasonable (< 10 x the LP cost)
    lp_res = solve_lp_bound(net, dem, params)
    assert res.objective <= lp_res.objective * 10 + 1.0, (
        f"MILP objective {res.objective:.2f} far above LP bound {lp_res.objective:.2f}"
    )


def test_milp_drops_when_cheaper_than_routing():
    """When routing cost > drop penalty, MILP must drop the demand rather than route it."""
    from src.core.network import Network
    net = Network("test", ("a", "b"), np.zeros((2, 2)), np.array([0]), np.array([1]),
                  np.array([10.0]), np.array([300.0]), np.ones(2, bool), np.ones(1, bool))
    dem = [Demand("a", 0, 1, 5.0)]
    p = EvalParams(lam=0.0, drop_penalty=100.0, overload_penalty=1000.0)
    sol = solve(net, dem, params=p).solution
    res = evaluate(net, dem, sol, params=p)
    assert sol.paths[0] is None, "Should drop: drop cost (500) < route cost (1500)"
    assert res.objective == pytest.approx(500.0)



def test_milp_requires_params():
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])


def test_milp_drops_instead_of_overloading():
    """Capacity is a hard constraint: dropping 6 units (6e3) costs more than overloading the diagonal by 1
    unit (1e3), but the MILP must still return an overload-free solution."""
    net = square()  # sides capacity 10, diagonal capacity 5
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    res = solve(net, dem, params=P, k_paths=5)
    ev = evaluate(net, dem, res.solution, params=P)
    assert res.status == "optimal" and ev.overload == 0.0 and ev.feasible and ev.n_dropped == 1
    assert res.meta["repaired"] == 0 and res.meta["fallback"] is None


def test_milp_no_time_falls_back_to_greedy():
    """With no budget left there is no incumbent: the result is the greedy solution, flagged as such."""
    from src.algorithms import greedy
    net, dem = square(), [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    res = solve(net, dem, params=P, k_paths=5, time_limit=0.0)
    assert res.status == "time_limit" and res.meta["fallback"] == "greedy"
    assert res.solution == greedy.solve(net, dem, params=P, k_paths=5).solution


def test_milp_budget_includes_candidate_build_time():
    """A prebuilt candidate set whose build time exceeds the budget leaves no time for the solver."""
    from dataclasses import replace
    from src.core.candidates import build_candidates
    net, dem = square(), [Demand("a", 0, 2, 4.0)]
    cs = replace(build_candidates(net, dem, k_paths=5), build_time=100.0)
    res = solve(net, dem, params=P, candidates=cs, time_limit=30.0)
    assert res.meta["fallback"] == "greedy" and res.runtime >= 100.0


def test_milp_enforce_capacity_drops_smallest_flow_on_overloaded_edge():
    from src.algorithms.milp import _enforce_capacity
    net = square()  # edge 4 (diagonal, capacity 5)
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 0, 2, 4.0)]
    chosen = [(4,), (4,)]
    assert _enforce_capacity(net, dem, chosen) == 1
    assert chosen == [None, (4,)]  # a (3.0) dropped, b (4.0) fits
    ok = [(0, 1), (3, 2)]
    assert _enforce_capacity(net, dem, ok) == 0 and ok == [(0, 1), (3, 2)]


def test_enforce_capacity_rechecks_loads_exactly_as_evaluate():
    """Regression: after dropping c, the running total (a + b + c) - c rounds to the capacity while
    evaluate's sum a + b is one ulp above it. Loads must be re-summed, not decremented."""
    from src.algorithms.milp import _enforce_capacity
    a, b, c = 7.280409986954765, 6.573273509577104, 4.369144812896321
    cap = (a + b + c) - c
    assert a + b > cap
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, cap]))
    dem = [Demand("a", 0, 2, a), Demand("b", 0, 2, b), Demand("c", 0, 2, c)]
    chosen = [(4,), (4,), (4,)]
    _enforce_capacity(net, dem, chosen)
    assert evaluate(net, dem, Solution(tuple(chosen)), params=P).overload == 0.0


def test_milp_picks_milp_when_it_is_better():
    """Normal case: the optimal MILP result is at least as good as greedy and is the one returned."""
    net, dem = square(), [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    res = solve(net, dem, params=P, k_paths=5)
    assert res.status == "optimal" and res.meta["picked"] == "milp" and res.meta["fallback"] is None


def test_milp_never_worse_than_greedy_start(monkeypatch):
    """A (time-limited) MILP incumbent worse than the greedy start is replaced by the greedy solution."""
    import src.algorithms.milp as m
    from src.algorithms import greedy
    net, dem = square(), [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    monkeypatch.setattr(m, "solve_model", lambda *a, **k: ({0: None, 1: None}, "time_limit"))  # drops all
    res = m.solve(net, dem, params=P, k_paths=5)
    g = greedy.solve(net, dem, params=P, k_paths=5).solution
    assert res.meta["picked"] == "greedy" and res.meta["fallback"] is None and res.solution == g
    assert evaluate(net, dem, res.solution, params=P).n_dropped == 0
