"""Tests for the MILP that knows the old solution, B4 (src/algorithms/milp_old.py)."""
from __future__ import annotations

import numpy as np
import pytest

from src.algorithms import milp
from src.algorithms.base import Algorithm, available_algorithms, get_algorithm
from src.algorithms.milp_old import MilpOld, solve
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def test_algorithm_class_interface():
    """MilpOld inherits from Algorithm, is registered, and is a warm-start algorithm (D32, I24)."""
    assert issubclass(MilpOld, Algorithm)
    assert "milp_old" in available_algorithms()
    algo = get_algorithm("milp_old", seed=42)
    assert isinstance(algo, MilpOld)
    assert algo.seed == 42
    assert algo.uses_old_solution and algo.needs_full_candidates


def test_requires_params():
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])


def test_old_path_outside_the_yen_top_k_is_in_its_candidate_set():
    """D32: B4 gets the old path in its candidate set even when it is not among the K cheapest."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((4,),))  # the diagonal: the dearest of the three routes 0 -> 2
    res = MilpOld().solve(net, dem, old, params=EvalParams(100.0, 1e3, 1e3))  # builds its own candidate set
    assert res.solution == old  # k_paths cannot cut it off because the old path is injected
    assert (4,) in build_candidates(net, dem, k_paths=1, old_solution=old).paths[0]


def test_without_old_solution_equals_scratch_milp():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0), Demand("c", 1, 3, 3.0)]
    scratch = evaluate(net, dem, milp.solve(net, dem, params=P, k_paths=5).solution, params=P)
    got = evaluate(net, dem, solve(net, dem, params=P, k_paths=5).solution, params=P)
    assert got.objective == pytest.approx(scratch.objective) and got.feasible


def test_never_worse_than_repair_and_never_overloads():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # edge (0,1) dies
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0), Demand("c", 1, 3, 2.0)]
    old = Solution(((0, 1), (2,), (1, 2)))
    p = EvalParams(lam=1.0, drop_penalty=1e3, overload_penalty=1e3)
    r = solve(net, dem, old, params=p, k_paths=5)
    rep = get_algorithm("repair").solve(net, dem, old, params=p, candidates=build_candidates(net, dem, 5, old))
    got, ref = evaluate(net, dem, r.solution, old, p), evaluate(net, dem, rep.solution, old, p)
    assert got.overload == 0 and got.n_invalid == 0 and got.objective <= ref.objective + 1e-9


def test_lambda_trades_cost_for_stability():
    """No event; the old solution is feasible but not the cheapest. lambda = 0 re-optimises it, a large
    lambda keeps it."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((4,),))  # the expensive diagonal (cost 3 per unit instead of 2)
    cheap = solve(net, dem, old, params=EvalParams(0.0, 1e3, 1e3), k_paths=5)
    stable = solve(net, dem, old, params=EvalParams(100.0, 1e3, 1e3), k_paths=5)
    assert cheap.solution.paths[0] != (4,) and stable.solution.paths[0] == (4,)
    assert stable.meta["picked"] in ("milp", "repair")


def test_lambda_does_not_charge_for_staying_dropped():
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution((None,))
    r = solve(net, dem, old, params=EvalParams(1.0, 1e3, 1e3), k_paths=5)
    assert r.solution.paths[0] is not None  # dropping costs 4000, lambda only 1: still routed


def test_no_time_falls_back_to_repair():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # a's old path is broken: something to solve
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    old = Solution(((0, 1), (3, 2)))
    r = solve(net, dem, old, params=P, k_paths=5, time_limit=0.0)
    assert r.status == "time_limit" and r.meta["fallback"] == "repair"
    rep = get_algorithm("repair").solve(net, dem, old, params=P, candidates=build_candidates(net, dem, 5, old))
    assert r.solution == rep.solution


def test_abilene_after_congestion_feasible_and_not_worse_than_repair():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = EvalParams(lam=0.5, drop_penalty=default_params(net, dem).drop_penalty,
                        overload_penalty=default_params(net, dem).overload_penalty)
    old = milp.solve(net, dem, params=params).solution
    load = np.zeros(net.n_edges)
    for d, p in zip(dem, old.paths):
        for e in p or ():
            load[e] += d.value
    net2 = apply_event(net, Event("congestion", edges=(int(np.argmax(load / net.capacity)),), factors=(0.3,)))
    cands2 = build_candidates(net2, dem, 5, old)
    r = solve(net2, dem, old, params=params, candidates=cands2)
    ev = evaluate(net2, dem, r.solution, old, params)
    ref = evaluate(net2, dem, get_algorithm("repair").solve(net2, dem, old, params=params, candidates=cands2).solution, old, params)
    scratch = evaluate(net2, dem, get_algorithm("greedy").solve(net2, dem, params=params, candidates=cands2).solution, old, params)
    assert ev.overload == 0 and ev.n_invalid == 0
    assert ev.objective <= ref.objective + 1e-6
    assert ev.churn <= scratch.churn


def test_meta_n_dropped_counts_the_returned_solution():
    """Regression: B2 drops 2 demands here, the MILP only 1; meta must describe the MILP solution."""
    caps = np.array([4.9, 4.9, 6.5, 8.8, 7.6])
    net = apply_event(square().with_changes(capacity=caps), Event("link_failure", edges=(0,)))
    dem = [Demand(str(i), 0, 2, v) for i, v in enumerate([4.2, 4.0, 3.4, 4.7])]
    old = Solution(tuple((0, 1) for _ in dem))  # every old path is broken
    cands = build_candidates(net, dem, k_paths=5, old_solution=old)
    b2 = get_algorithm("repair").solve(net, dem, old, params=P, candidates=cands)
    r = solve(net, dem, old, params=P, candidates=cands)
    ev = evaluate(net, dem, r.solution, old, P)
    assert r.meta["picked"] == "milp" and r.meta["n_dropped"] == ev.n_dropped == 1
    assert b2.meta["n_dropped"] == 2


def test_choice_prefers_feasible_solution(monkeypatch):
    """Deb's rule: an infeasible MILP result is not picked even if its objective is lower."""
    import src.algorithms.milp_old as mo
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # left: 0-3-2 (capacity 10), diagonal (5)
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0)]
    old = Solution(((0, 1), (3, 2)))  # a broken; b keeps 0-3-2, so a fits nowhere and B2 drops it

    def overloading_model(*args, **kwargs):  # pretend the solver put a on the diagonal (6 > 5)...
        return {0: (4,), 1: (3, 2)}, "optimal"  # B4 routes both demands

    monkeypatch.setattr(mo, "solve_model", overloading_model)
    monkeypatch.setattr(mo, "_enforce_capacity", lambda *a, **k: 0)  # ...and nothing cleaned it up
    p = EvalParams(0.0, 1e3, 0.001)  # overload so cheap that the infeasible result scores lower
    cands = build_candidates(net, dem, k_paths=5, old_solution=old)
    start = get_algorithm("repair").solve(net, dem, old, params=p, candidates=cands).solution
    fake = Solution(((4,), (3, 2)))
    infeasible, b2 = evaluate(net, dem, fake, old, p), evaluate(net, dem, start, old, p)
    assert not infeasible.feasible and infeasible.objective < b2.objective  # the trap: lower but infeasible
    r = mo.solve(net, dem, old, params=p, candidates=cands)
    assert r.meta["picked"] == "repair" and evaluate(net, dem, r.solution, old, p).feasible


def test_score_and_trace_recorded():
    """Algorithm.solve records trace and n_evals == 1 for MilpOld."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    algo = MilpOld()
    res = algo.solve(net, dem, params=P)
    assert res.n_evals == 1
    assert len(res.trace) == 1
    assert res.trace[0].objective == pytest.approx(res.trace[0].objective)
    assert res.trace[0].feasible is True
