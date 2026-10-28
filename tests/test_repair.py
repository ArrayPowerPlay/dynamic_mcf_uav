"""Tests for the repair-only baseline B2 (src/algorithms/repair.py)."""
import numpy as np
import pytest

from src.algorithms import greedy, milp
from src.algorithms.repair import EVICT_RULES, evict_overloaded, solve
from src.core.evaluate import EvalParams, default_params, evaluate, is_valid_path, path_validity
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def test_repair_without_old_solution_equals_greedy():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0), Demand("c", 1, 3, 3.0)]
    assert solve(net, dem, params=P, k_paths=5).solution == greedy.solve(net, dem, params=P, k_paths=5).solution


def test_repair_keeps_valid_solution_unchanged():
    """No event: a feasible old solution is returned as is (zero churn), even if it is not the cheapest."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    old = Solution(((4,), (1, 2)))  # a on the (expensive) diagonal, b via node 2
    r = solve(net, dem, old, params=P, k_paths=5)
    assert r.solution == old
    assert evaluate(net, dem, r.solution, old, P).churn == 0
    assert r.meta["n_kept"] == 2 and r.meta["n_broken"] == 0 and r.meta["n_evicted"] == 0


def test_repair_reroutes_only_broken_flows():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # edge 0 = (0,1) dies
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0)]
    old = Solution(((0, 1), (2,)))  # a: 0-1-2 (broken), b: 3-2 (fine)
    r = solve(net, dem, old, params=P, k_paths=5)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.feasible and ev.n_dropped == 0 and ev.churn == 1  # only a changed
    assert r.solution.paths[1] == (2,) and r.meta["n_broken"] == 1


def test_repair_evicts_largest_flow_on_congested_edge():
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, 6.0]))  # diagonal capacity 6
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 3.0), Demand("c", 0, 2, 2.0)]
    old = Solution(((4,), (4,), (4,)))  # load 9 on the diagonal: overload 3
    r = solve(net, dem, old, params=P, k_paths=5)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.feasible and ev.overload == 0 and ev.n_dropped == 0
    assert r.solution.paths[0] != (4,) and r.solution.paths[1] == (4,) and r.solution.paths[2] == (4,)
    assert r.meta["n_evicted"] == 1  # evicting a (4.0) alone fixes it; b and c stay


@pytest.mark.parametrize("rule", EVICT_RULES)
def test_evict_overloaded_ties_go_to_lowest_index(rule):
    net = square()
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 0, 2, 3.0)]
    kept = [(4,), (4,)]  # load 6 > 5
    assert evict_overloaded(net, dem, kept, rule) == [0]
    assert kept == [None, (4,)]


def test_evict_rules_pick_different_flows():
    """Diagonal (edge 4) capacity 5 carries 4 + 2 + 1 = 7 (excess 2); edge 0 also overloaded by flow c."""
    net = square().with_changes(capacity=np.array([0.5, 10, 10, 10, 5.0]))
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 2.0), Demand("c", 1, 2, 1.0)]
    base = [(4,), (4,), (1,)]
    expect = {"largest": [0], "smallest_sufficient": [1]}
    for rule, ev in expect.items():
        kept = list(base)
        assert evict_overloaded(net, dem, kept, rule) == ev, rule
    # a (0-1-2) crosses both overloaded edges 0 and 1; b uses only edge 0, c only edge 1 (excess 0.5 each)
    net2 = square().with_changes(capacity=np.array([3.5, 3.5, 10, 10, 5.0]))
    dem2 = [Demand("a", 0, 2, 1.0), Demand("b", 0, 1, 3.0), Demand("c", 1, 2, 3.0)]
    expect2 = {"largest": [1, 2], "most_edges": [0], "smallest_sufficient": [0], "most_edges_sufficient": [0]}
    for rule, ev in expect2.items():
        kept = [(0, 1), (0,), (1,)]
        assert evict_overloaded(net2, dem2, kept, rule) == ev, rule


def test_feasible_old_solution_on_capacity_margin_is_not_evicted():
    """Hardening: a load between capacity * (1 - fit_tol) and capacity is feasible and must stay."""
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, 5.0]))
    dem = [Demand("a", 0, 2, 5.0)]  # exactly fills the diagonal
    kept = [(4,)]
    for rule in EVICT_RULES:
        assert evict_overloaded(net, dem, list(kept), rule) == []


def test_evict_rejects_unknown_rule():
    with pytest.raises(ValueError):
        evict_overloaded(square(), [], [], "nope")


def test_repair_routes_previously_dropped_flow_when_room():
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    r = solve(net, dem, Solution((None,)), params=P, k_paths=5)
    assert r.solution.paths[0] is not None and r.meta["n_kept"] == 0


def test_repair_drops_when_nothing_fits_and_never_overloads():
    net = square()
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    old = Solution(((0, 1), (3, 2), (4,)))  # c on the diagonal (capacity 5) is overloaded
    r = solve(net, dem, old, params=P, k_paths=5)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.overload == 0 and ev.n_dropped == 1 and ev.feasible and r.meta["n_evicted"] == 1


def test_repair_requires_params():
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])


def test_path_validity_matches_is_valid_path():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)] * 4
    paths = ((0, 1), (0, 2), None, (4,))  # (0, 2) is not contiguous
    usable = net.usable_mask()
    expected = [p is not None and is_valid_path(net, usable, d, p) for d, p in zip(dem, paths)]
    assert path_validity(net, dem, paths) == expected == [True, False, False, True]


def test_repair_after_congestion_on_abilene_is_feasible_and_low_churn():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    old = milp.solve(net, dem, params=params).solution
    load = np.zeros(net.n_edges)
    for d, p in zip(dem, old.paths):
        for e in p or ():
            load[e] += d.value
    busiest = int(np.argmax(load / net.capacity))
    net2 = apply_event(net, Event("congestion", edges=(busiest,), factors=(0.3,)))
    r = solve(net2, dem, old, params=params)
    ev = evaluate(net2, dem, r.solution, old, params)
    assert ev.overload == 0 and ev.n_invalid == 0
    changed_by_repair = r.meta["n_broken"] + r.meta["n_evicted"] + sum(
        1 for p in old.paths if p is None)  # flows that had to move or were not routed before
    assert ev.churn <= changed_by_repair
    scratch = evaluate(net2, dem, greedy.solve(net2, dem, params=params).solution, old, params)
    assert ev.churn <= scratch.churn


def _abilene_after_events():
    """abilene, a MILP start and the network after the first events of a medium scenario."""
    from src.events.generator import generate_scenario, replay
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem)
    old = milp.solve(net, dem, params=params).solution
    sc = generate_scenario(net, dem, "medium", 1, load_config("configs/events.yaml"), params=params)
    return replay(net, sc.events), dem, params, old


def test_subset_candidates_give_the_same_repair_as_the_full_set():
    from src.core.candidates import build_candidates
    nets, dem, params, old = _abilene_after_events()
    for n_t in nets:
        lazy = solve(n_t, dem, old, params=params)  # builds candidates only for the unrouted demands
        full = solve(n_t, dem, old, params=params, candidates=build_candidates(n_t, dem, old_solution=old))
        assert lazy.solution == full.solution
        assert lazy.meta["n_candidates"] <= full.meta["n_candidates"]
        old = lazy.solution


def test_partial_candidate_set_is_rejected_where_it_cannot_be_used():
    from src.algorithms import ga_scratch
    from src.core.candidates import build_candidates
    net = apply_event(square(), Event("link_failure", edges=(0,)))
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0)]
    old = Solution(((0, 1), (2,)))  # a is broken: repair must route a
    wrong = build_candidates(net, dem, k_paths=5, subset=[1])
    with pytest.raises(ValueError):
        solve(net, dem, old, params=P, candidates=wrong)
    right = build_candidates(net, dem, k_paths=5, subset=[0])
    assert solve(net, dem, old, params=P, candidates=right).solution.paths[1] == (2,)
    for algo in (greedy.solve, milp.solve, ga_scratch.solve):
        with pytest.raises(ValueError):
            algo(net, dem, params=P, candidates=right)


def test_eviction_rechecks_loads_exactly_as_evaluate():
    """Regression: after evicting b, the running total (a + b + c) - b rounds to the capacity while
    evaluate's sum a + c is one ulp above it. Loads must be re-summed, not decremented."""
    a, b, c = 3.0671477163201097, 4.284603489856819, 0.3803647443400834
    cap = (a + b + c) - b
    assert a + c > cap  # the rounding trap this test is about
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, cap]))
    dem = [Demand("a", 0, 2, a), Demand("b", 0, 2, b), Demand("c", 0, 2, c)]
    old = Solution(((4,), (4,), (4,)))
    for rule in EVICT_RULES:
        r = solve(net, dem, old, params=P, k_paths=5, evict_rule=rule)
        ev = evaluate(net, dem, r.solution, old, P)
        assert ev.overload == 0.0 and ev.feasible, rule
