"""Tests for the repair-only baseline B2 (src/algorithms/repair.py), incl. keep_old / route_unrouted."""
import numpy as np
import pytest

from src.algorithms.base import get_algorithm
from src.algorithms.repair import (
    EVICT_RULES,
    evict_overloaded,
    keep_old,
    route_unrouted,
    unrouted,
)
from src.core.candidates import build_candidates
from src.core.evaluate import (
    EvalParams,
    default_params,
    evaluate,
    is_valid_path,
    path_validity,
)
from src.core.network import Demand, Solution
from src.core.utils import load_config
from src.events.generator import Event, apply_event, generate_scenario, replay
from src.experiments.run import build_scenario_instance
from tests.test_core import square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def run(net, dem, old=None, rule=None, cands=None, name="repair"):
    """Run `name` on `net` with a 5-path candidate set (old paths injected, as the runner does)."""
    if cands is None:
        cands = build_candidates(net, dem, k_paths=5, old_solution=old)
    config = None if rule is None else {"evict_rule": rule}
    return get_algorithm(name, config=config).solve(net, dem, old, None, P, cands)


# --- keep_old / route_unrouted (shared with B4 and B5) ---

def test_keep_old_drops_broken_and_does_not_touch_input():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # edge 0 = (0,1) dies
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0), Demand("c", 1, 3, 1.0)]
    old = Solution(((0, 1), (2,), None))
    kept, stats = keep_old(net, dem, old, "largest")
    assert kept == [None, (2,), None] and old.paths == ((0, 1), (2,), None)
    assert stats == {"n_kept": 1, "n_broken": 1, "n_evicted": 0}
    assert unrouted(kept) == [0, 2]


def test_keep_old_without_old_solution_keeps_nothing():
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    kept, stats = keep_old(square(), dem, None, "largest")
    assert kept == [None, None] and stats == {"n_kept": 0, "n_broken": 0, "n_evicted": 0}


def test_route_unrouted_only_fills_none_entries():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    kept = [(4,), None]
    sol = route_unrouted(net, dem, kept, build_candidates(net, dem, k_paths=5), 1e-9)
    assert sol.paths[0] == (4,) and sol.paths[1] in ((0, 1), (3, 2))
    assert evaluate(net, dem, sol, params=P).feasible


def test_route_unrouted_rejects_set_not_covering_unrouted():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0)]
    with pytest.raises(ValueError):
        route_unrouted(net, dem, [(4,), None], build_candidates(net, dem, k_paths=5, subset=[0]), 1e-9)


# --- the Repair algorithm ---

def test_repair_without_old_solution_equals_greedy():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0), Demand("c", 1, 3, 3.0)]
    assert run(net, dem).solution == run(net, dem, name="greedy").solution


def test_repair_keeps_valid_solution_unchanged():
    """No event: a feasible old solution is returned as is (zero churn), even if it is not the cheapest."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    old = Solution(((4,), (1, 2)))  # a on the (expensive) diagonal, b via node 2
    r = run(net, dem, old)
    assert r.solution == old
    assert evaluate(net, dem, r.solution, old, P).churn == 0
    assert r.meta["n_kept"] == 2 and r.meta["n_broken"] == 0 and r.meta["n_evicted"] == 0
    assert r.n_evals == 1 and len(r.trace) == 1


def test_repair_reroutes_only_broken_flows():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # edge 0 = (0,1) dies
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0)]
    old = Solution(((0, 1), (2,)))  # a: 0-1-2 (broken), b: 3-2 (fine)
    r = run(net, dem, old)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.feasible and ev.n_dropped == 0 and ev.churn == 1  # only a changed
    assert r.solution.paths[1] == (2,) and r.meta["n_broken"] == 1


def test_repair_evicts_largest_flow_on_congested_edge():
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, 6.0]))  # diagonal capacity 6
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 3.0), Demand("c", 0, 2, 2.0)]
    old = Solution(((4,), (4,), (4,)))  # load 9 on the diagonal: overload 3
    r = run(net, dem, old)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.feasible and ev.overload == 0 and ev.n_dropped == 0
    assert r.solution.paths[0] != (4,) and r.solution.paths[1] == (4,) and r.solution.paths[2] == (4,)
    assert r.meta["n_evicted"] == 1  # evicting a (4.0) alone fixes it; b and c stay


def test_repair_reads_evict_rule_from_config():
    """Same case as above with smallest_sufficient: c (2.0) is too small alone, b (3.0) is the smallest that fixes it."""
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, 6.0]))
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 3.0), Demand("c", 0, 2, 2.0)]
    old = Solution(((4,), (4,), (4,)))
    r = run(net, dem, old, rule="smallest_sufficient")
    assert r.solution.paths[0] == (4,) and r.solution.paths[1] != (4,) and r.solution.paths[2] == (4,)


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
    """A load between capacity * (1 - fit_tol) and capacity is feasible and must stay."""
    net = square().with_changes(capacity=np.array([10.0, 10, 10, 10, 5.0]))
    dem = [Demand("a", 0, 2, 5.0)]  # exactly fills the diagonal
    for rule in EVICT_RULES:
        assert evict_overloaded(net, dem, [(4,)], rule) == []


def test_evict_rejects_unknown_rule():
    with pytest.raises(ValueError):
        evict_overloaded(square(), [], [], "nope")


def test_repair_routes_previously_dropped_flow_when_room():
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    r = run(net, dem, Solution((None,)))
    assert r.solution.paths[0] is not None and r.meta["n_kept"] == 0


def test_repair_drops_when_nothing_fits_and_never_overloads():
    net = square()
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    old = Solution(((0, 1), (3, 2), (4,)))  # c on the diagonal (capacity 5) is overloaded
    r = run(net, dem, old)
    ev = evaluate(net, dem, r.solution, old, P)
    assert ev.overload == 0 and ev.n_dropped == 1 and ev.feasible
    assert r.meta["n_evicted"] == 1 and r.meta["n_dropped"] == 1


def test_path_validity_matches_is_valid_path():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)] * 4
    paths = ((0, 1), (0, 2), None, (4,))  # (0, 2) is not contiguous
    usable = net.usable_mask()
    expected = [p is not None and is_valid_path(net, usable, d, p) for d, p in zip(dem, paths)]
    assert path_validity(net, dem, paths) == expected == [True, False, False, True]


def test_partial_candidate_set_accepted_only_if_it_covers_unrouted():
    net = apply_event(square(), Event("link_failure", edges=(0,)))
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 3, 2, 3.0)]
    old = Solution(((0, 1), (2,)))  # a is broken: repair must route a
    with pytest.raises(ValueError):
        run(net, dem, old, cands=build_candidates(net, dem, k_paths=5, subset=[1]))
    right = build_candidates(net, dem, k_paths=5, subset=[0])
    assert run(net, dem, old, cands=right).solution.paths[1] == (2,)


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
        ev = evaluate(net, dem, run(net, dem, old, rule=rule).solution, old, P)
        assert ev.overload == 0.0 and ev.feasible, rule


# --- abilene, after real events ---

def _abilene_chain():
    """abilene, a greedy start (MILP is not re-implemented yet) and the networks of a medium scenario."""
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    params = default_params(net, dem)
    old = get_algorithm("greedy").solve(net, dem, None, None, params).solution
    sc = generate_scenario(net, dem, "medium", 1, load_config("configs/events.yaml"), params=params)
    return replay(net, sc.events), dem, params, old


def test_repair_on_abilene_is_feasible_low_churn_and_subset_safe():
    """Along a medium scenario: no overload, churn bounded by the forced moves, and a subset candidate set
    (built only for the unrouted demands) gives the same repair as the full set."""
    nets, dem, params, old = _abilene_chain()
    alg = get_algorithm("repair")
    for n_t in nets:
        full = alg.solve(n_t, dem, old, None, params, build_candidates(n_t, dem, old_solution=old))
        ev = evaluate(n_t, dem, full.solution, old, params)
        assert ev.overload == 0.0 and ev.n_invalid == 0
        forced = full.meta["n_broken"] + full.meta["n_evicted"] + sum(p is None for p in old.paths)
        assert ev.churn <= forced
        kept, _ = keep_old(n_t, dem, old, alg.config["evict_rule"])
        sub = build_candidates(n_t, dem, old_solution=old, subset=unrouted(kept))
        assert alg.solve(n_t, dem, old, None, params, sub).solution == full.solution
        old = full.solution
