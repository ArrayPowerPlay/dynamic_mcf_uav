"""Tests for the greedy baseline B1 (src/algorithms/greedy.py)."""
import pytest

from src.algorithms.base import get_algorithm
from src.algorithms.greedy import greedy_route
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.network import Demand, Solution
from src.core.utils import load_config
from src.experiments.run import build_scenario_instance
from tests.test_core import square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def run(net, dem, old=None):
    """Greedy on `net` with a plain 5-path Yen set (from scratch: no old path added, D32, as the runner does)."""
    cands = build_candidates(net, dem, k_paths=5)
    return get_algorithm("greedy").solve(net, dem, old, None, P, cands)


def test_greedy_prefers_cheapest_when_room():
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    r = run(net, dem)
    assert evaluate(net, dem, r.solution, params=P).cost == 8.0  # 4 * cost 2 (via 1 or 3)
    assert r.status == "done" and r.n_evals == 1 and len(r.trace) == 1 and r.trace[0].feasible


def test_greedy_splits_across_paths_when_capacity_binds():
    net = square()  # capacities: sides 10, diagonal 5 (cost 3)
    dem = [Demand("a", 0, 2, 8.0), Demand("b", 0, 2, 8.0), Demand("c", 0, 2, 4.0)]
    res = evaluate(net, dem, run(net, dem).solution, params=P)
    assert res.feasible and res.n_dropped == 0  # a via 1, b via 3, c on the diagonal


def test_greedy_drops_when_nothing_fits_and_never_overloads():
    net = square()
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]  # diagonal (5) fits none
    r = run(net, dem)
    res = evaluate(net, dem, r.solution, params=P)
    assert res.overload == 0 and res.n_dropped == 1 and res.feasible and r.meta["n_dropped"] == 1


def test_greedy_ignores_old_solution_for_routing():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    assert run(net, dem).solution == run(net, dem, Solution(((4,),))).solution


def test_greedy_route_keeps_base_paths_and_their_load():
    """With `base`, fixed paths stay and use capacity first: b cannot join a on the diagonal (5)."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    cands = build_candidates(net, dem, k_paths=5)
    base = Solution(((4,), None))
    sol = greedy_route(net, dem, cands, 1e-9, base=base)
    assert sol.paths[0] == (4,) and sol.paths[1] in ((0, 1), (3, 2))


def test_greedy_rejects_partial_candidate_set():
    net = square()
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    part = build_candidates(net, dem, k_paths=5, subset=[0])
    with pytest.raises(ValueError):
        get_algorithm("greedy").solve(net, dem, None, None, P, part)


def test_greedy_abilene_no_overload():
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    params = default_params(net, dem)
    r = get_algorithm("greedy").solve(net, dem, None, None, params)
    res = evaluate(net, dem, r.solution, params=params)
    assert res.overload == 0.0 and res.n_invalid == 0
    assert r.meta["n_candidates"] > 0


def test_solve_builds_plain_yen_set_for_from_scratch_and_old_paths_for_warm_start(monkeypatch):
    """D32: Algorithm.solve passes `old_solution` to the candidate builder only if `uses_old_solution`."""
    import src.algorithms.base as base

    seen = []
    real = base.build_candidates
    monkeypatch.setattr(base, "build_candidates",
                        lambda net, dem, k, old=None, **kw: seen.append(old) or real(net, dem, k, old, **kw))
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    old = Solution(((4,),))
    for name, warm in (("greedy", False), ("repair", True)):
        seen.clear()
        alg = get_algorithm(name)
        assert alg.uses_old_solution is warm
        alg.solve(net, dem, old, None, P)
        assert seen == [old if warm else None]
