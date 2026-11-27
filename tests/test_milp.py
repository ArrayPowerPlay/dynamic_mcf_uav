"""Tests for the MILP baseline (src/algorithms/milp.py).

Checks:
- valid feasible solution on the square test network
- MILP objective >= LP lower bound (lower-bound property)
- empty demand list returns empty Solution
- unreachable demand is dropped (None path); params required; no overload even when a drop costs more
- no time left -> greedy fallback; candidate build time excluded (D24)
- greedy start (MIP-start emulation): a MILP result worse than greedy is not returned
- old_solution argument is ignored (solve-from-scratch)
- solution is accepted by evaluate with zero overload and zero invalid on a small sndlib instance
- HiGHS thread count (I31): `threads` of configs/milp.yaml reaches HiGHS for milp and milp_old; a second
  thread count in the same process raises instead of falling back silently
"""
import subprocess
import sys
import textwrap
from dataclasses import replace

import numpy as np
import pytest

import src.algorithms.milp as milp_mod
from src.algorithms.base import get_algorithm
from src.algorithms.milp import _enforce_capacity, solve
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.lp import solve_lp_bound
from src.core.network import Demand, Network, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e6, overload_penalty=1e6)


def test_milp_empty_demands():
    sol = get_algorithm("milp").solve(square(), [], params=P).solution
    assert sol.paths == ()


def test_milp_single_demand_feasible():
    """MILP must find a feasible solution (no overload, path goes 0->2)."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    cands = build_candidates(net, dem, k_paths=5)
    sol = get_algorithm("milp").solve(net, dem, params=P, candidates=cands).solution
    res = evaluate(net, dem, sol, params=P)
    assert res.feasible, f"Expected feasible, got overload={res.overload} invalid={res.n_invalid}"
    assert res.n_dropped == 0


def test_milp_two_demands_no_overload():
    """Two demands sharing the network must both be routed without overload."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    cands = build_candidates(net, dem, k_paths=5)
    sol = get_algorithm("milp").solve(net, dem, params=P, candidates=cands).solution
    res = evaluate(net, dem, sol, params=P)
    assert res.feasible
    assert res.n_dropped == 0


def test_milp_objective_above_lp_bound():
    """MILP objective must be >= LP lower bound."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    lp_res = solve_lp_bound(net, dem, P)
    cands = build_candidates(net, dem, k_paths=5)
    sol = get_algorithm("milp").solve(net, dem, params=P, candidates=cands).solution
    milp_res = evaluate(net, dem, sol, params=P)
    assert milp_res.objective >= lp_res.objective - 1e-3 * max(1.0, lp_res.objective), (
        f"MILP objective {milp_res.objective} below LP bound {lp_res.objective}"
    )


def test_milp_unreachable_demand_dropped():
    """A demand whose endpoints are disconnected must be dropped (path = None); the rest is still routed."""
    net = apply_event(square(), Event("link_failure", edges=(0, 3, 4)))  # node 0 isolated
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 1, 3, 2.0)]
    cands = build_candidates(net, dem, k_paths=5)
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cands)
    assert res.solution.paths[0] is None and res.solution.paths[1] is not None
    ev = evaluate(net, dem, res.solution, params=P)
    assert ev.feasible and ev.n_dropped == 1


def test_milp_ignores_old_solution():
    """old_solution is ignored; calling twice produces the same result."""
    net = square()
    dem = [Demand("a", 0, 2, 3.0)]
    dummy_old = Solution(((0, 1),))
    sol1 = get_algorithm("milp").solve(net, dem, old_solution=None, params=P).solution
    sol2 = get_algorithm("milp").solve(net, dem, old_solution=dummy_old, params=P).solution
    assert sol1.paths == sol2.paths


def test_milp_abilene_feasible():
    """On abilene at rho=0.4 the MILP should find a feasible solution within 30 s."""
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    sol = get_algorithm("milp").solve(net, dem, params=params, time_limit=30.0).solution
    res = evaluate(net, dem, sol, params=params)
    assert res.feasible, (
        f"abilene: overload={res.overload:.3f} invalid={res.n_invalid} dropped={res.n_dropped}"
    )
    lp_res = solve_lp_bound(net, dem, params)
    assert res.objective <= lp_res.objective * 10 + 1.0, (
        f"MILP objective {res.objective:.2f} far above LP bound {lp_res.objective:.2f}"
    )


def test_milp_drops_when_cheaper_than_routing():
    """When routing cost > drop penalty, MILP must drop the demand rather than route it."""
    net = Network("test", ("a", "b"), np.array([0]), np.array([1]),
                  np.array([10.0]), np.array([300.0]), np.ones(2, bool), np.ones(1, bool))
    dem = [Demand("a", 0, 1, 5.0)]
    p = EvalParams(lam=0.0, drop_penalty=100.0, overload_penalty=1000.0)
    sol = get_algorithm("milp").solve(net, dem, params=p).solution
    res = evaluate(net, dem, sol, params=p)
    assert sol.paths[0] is None, "Should drop: drop cost (500) < route cost (1500)"
    assert res.objective == pytest.approx(500.0)


def test_milp_requires_params():
    with pytest.raises(ValueError):
        get_algorithm("milp").solve(square(), [Demand("a", 0, 2, 1.0)])


def test_milp_drops_instead_of_overloading():
    """Capacity is a hard constraint: dropping 6 units (6e3) costs more than overloading the diagonal by 1
    unit (1e3), but the MILP must still return an overload-free solution."""
    net = square()  # sides capacity 10, diagonal capacity 5
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    cands = build_candidates(net, dem, k_paths=5)
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cands)
    ev = evaluate(net, dem, res.solution, params=P)
    assert res.status == "optimal" and ev.overload == 0.0 and ev.feasible and ev.n_dropped == 1
    assert res.meta["repaired"] == 0 and res.meta["fallback"] is None


def test_milp_no_time_falls_back_to_greedy():
    """With no budget left there is no incumbent: the result is the greedy solution, flagged as such."""
    net, dem = square(), [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    cands = build_candidates(net, dem, k_paths=5)
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cands, time_limit=0.0)
    assert res.status == "time_limit" and res.meta["fallback"] == "greedy"
    g = get_algorithm("greedy").solve(net, dem, params=P, candidates=cands).solution
    assert res.solution == g


def test_milp_budget_excludes_candidate_build_time():
    """D24: a prebuilt set's build time is neither charged to the budget nor added to the runtime."""
    net, dem = square(), [Demand("a", 0, 2, 4.0)]
    cs = replace(build_candidates(net, dem, k_paths=5), build_time=100.0)
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cs, time_limit=30.0)
    assert res.meta["fallback"] is None and res.runtime < 100.0


def test_milp_enforce_capacity_drops_smallest_flow_on_overloaded_edge():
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
    cands = build_candidates(net, dem, k_paths=5)
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cands)
    assert res.status == "optimal" and res.meta["picked"] == "milp" and res.meta["fallback"] is None


def test_milp_never_worse_than_greedy_start(monkeypatch):
    """A (time-limited) MILP incumbent worse than the greedy start is replaced by the greedy solution."""
    import src.algorithms.milp as m
    net, dem = square(), [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    cands = build_candidates(net, dem, k_paths=5)
    monkeypatch.setattr(m, "solve_model", lambda *a, **k: ({0: None, 1: None}, "time_limit"))  # drops all
    res = get_algorithm("milp").solve(net, dem, params=P, candidates=cands)
    g = get_algorithm("greedy").solve(net, dem, params=P, candidates=cands).solution
    assert res.meta["picked"] == "greedy" and res.meta["fallback"] is None and res.solution == g
    assert evaluate(net, dem, res.solution, params=P).n_dropped == 0


def test_milp_solve_wrapper():
    """Convenience wrapper solve(...) works and supports k_paths."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    res = solve(net, dem, params=P, k_paths=5)
    assert evaluate(net, dem, res.solution, params=P).feasible



def test_milp_and_milp_old_pass_configured_threads_to_highs(monkeypatch):
    """`threads` of configs/milp.yaml (1) is what both MILP baselines hand to HiGHS (I31)."""
    seen = []
    real = milp_mod.run_highs

    def spy(*args):
        seen.append(args[-1])  # threads is the last positional argument
        return real(*args)

    monkeypatch.setattr(milp_mod, "run_highs", spy)
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = get_algorithm("milp").solve(net, dem, params=P).solution
    get_algorithm("milp_old").solve(net, dem, old, params=P)
    assert seen == [int(load_config("configs/milp.yaml")["threads"])] * 2 == [1, 1]


def test_highs_second_thread_count_raises():
    """HiGHS fixes its thread pool at the first solve; another count later must raise, not drop to the start solution.

    Run in a fresh process so the thread pool of this test session is not touched.
    """
    code = textwrap.dedent("""
        import numpy as np
        from scipy.sparse import coo_matrix
        from src.algorithms.milp import run_highs
        A = coo_matrix(np.array([[1.0, 1.0]]))
        args = (np.array([-1.0, -1.0]), A, np.array([-np.inf]), np.array([1.5]), 2, 10.0, 1e-4)
        z, status = run_highs(*args, 1)
        assert status == "optimal" and sorted(z.round().tolist()) == [0.0, 1.0], (z, status)
        try:
            run_highs(*args, 2)
        except RuntimeError:
            print("raised")
    """)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "raised"
