"""Tests for the repair + local search baseline B5 (src/algorithms/repair_ls.py)."""
import numpy as np
import pytest

from src.algorithms.base import Algorithm, available_algorithms, get_algorithm
from src.algorithms.repair_ls import RepairLS, best_reroute, edge_loads, make_room
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.network import Demand, Solution
from src.core.utils import load_config
from src.events.generator import Event, apply_event, generate_scenario, replay
from src.experiments.run import build_scenario_instance
from tests.test_core import square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


def run(net, dem, old=None, params=P, time_limit=None, name="repair_ls", seed=0, **override):
    """Run `name` with a 5-path candidate set (old paths injected, as the runner does for warm starts)."""
    cands = build_candidates(net, dem, k_paths=5, old_solution=old)
    config = {**RepairLS.default_config(), **override} if override else None
    return get_algorithm(name, seed=seed, config=config).solve(net, dem, old, time_limit, params, cands)


def score(net, dem, res, old, params=P):
    return evaluate(net, dem, res.solution, old, params)


def test_algorithm_class_interface():
    """Registered, inherits Algorithm, warm start (D32) that may route any demand (full candidate set)."""
    assert issubclass(RepairLS, Algorithm) and "repair_ls" in available_algorithms()
    algo = get_algorithm("repair_ls", seed=7)
    assert isinstance(algo, RepairLS) and algo.seed == 7
    assert algo.uses_old_solution and algo.needs_full_candidates
    assert algo.config["order"] in ("largest", "random")


def test_rejects_bad_config():
    with pytest.raises(ValueError):
        RepairLS(config={**RepairLS.default_config(), "order": "nope"})
    with pytest.raises(ValueError):
        RepairLS(config={**RepairLS.default_config(), "improve_tol": -1.0})


def test_rejects_partial_candidate_set():
    net = square()
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    with pytest.raises(ValueError):
        get_algorithm("repair_ls").solve(net, dem, None, None, P, build_candidates(net, dem, 5, subset=[0]))


def test_moves_flow_off_expensive_old_path_when_lambda_is_zero():
    """No event; the old path (diagonal, cost 3/unit) is feasible but not the cheapest (2/unit).
    B2 keeps it, B5 moves it."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((4,),))
    b2, b5 = run(net, dem, old, name="repair"), run(net, dem, old)
    assert b2.solution == old
    assert b5.solution.paths[0] in ((0, 1), (3, 2))
    assert score(net, dem, b5, old).objective < score(net, dem, b2, old).objective
    assert b5.meta["n_moves"] == 1 and b5.status == "local_optimum"


def test_large_lambda_keeps_old_path():
    """Same case with lambda = 100: saving 4 in cost is not worth one churn, so nothing is even tried."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((4,),))
    p = EvalParams(lam=100.0, drop_penalty=1e3, overload_penalty=1e3)
    r = run(net, dem, old, params=p)
    assert r.solution == old and r.meta["n_tried"] == 0 and r.n_evals == 1


def test_lambda_brings_a_flow_back_to_its_old_path():
    """best_reroute prefers the old path when it costs the same as the current one, since it saves the churn."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    p = EvalParams(lam=1.0, drop_penalty=1e3, overload_penalty=1e3)
    cands = build_candidates(net, dem, k_paths=5)
    load = edge_loads(net, dem, [(0, 1)])
    limit = (net.capacity * (1 - 1e-9)).tolist()
    # current (0, 1), old (3, 2), same cost: the old path wins thanks to lambda
    assert best_reroute(0, 4.0, (0, 1), (3, 2), cands, load, limit, p.lam) == (3, 2)
    # with lambda = 0 the current path wins the tie: no move without a gain
    assert best_reroute(0, 4.0, (0, 1), (3, 2), cands, load, limit, 0.0) == (0, 1)


def test_equal_cost_alternative_is_not_a_move():
    """lambda = 0 and the old path ties with another: zero churn and no trial scored."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((3, 2),))
    r = run(net, dem, old)
    assert r.solution == old and r.meta["n_tried"] == 0 and score(net, dem, r, old).churn == 0


def test_moving_one_flow_makes_room_for_a_dropped_one():
    """Diagonal dead. x (0->1) stays on its long old path 0-3-2-1, so y (0->2) fits nowhere and B2 drops it.
    B5 moves x to edge (0,1), which frees 0-3-2 for y."""
    net = apply_event(square(), Event("link_failure", edges=(4,)))
    dem = [Demand("x", 0, 1, 6.0), Demand("y", 0, 2, 6.0)]
    old = Solution(((3, 2, 1), (4,)))
    b2, b5 = run(net, dem, old, name="repair"), run(net, dem, old)
    assert b2.solution.paths == ((3, 2, 1), None)
    assert b5.solution.paths == ((0,), (3, 2))
    ev = score(net, dem, b5, old)
    assert ev.feasible and ev.overload == 0 and ev.n_dropped == 0
    assert b5.meta["start_dropped"] == 1 and b5.meta["n_dropped"] == 0 and b5.meta["n_moves"] == 2


def test_never_overloads_when_nothing_fits():
    """Three flows of 6 on routes of capacity 10, 10 and 5: one must stay dropped, no edge is overloaded."""
    net = square()
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 6.0)]
    old = Solution(((0, 1), (3, 2), (4,)))  # c overloads the diagonal
    ev = score(net, dem, run(net, dem, old), old)
    assert ev.overload == 0 and ev.feasible and ev.n_dropped == 1


def test_without_old_solution_starts_from_greedy_and_is_not_worse():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 0, 2, 4.0), Demand("c", 1, 3, 3.0)]
    g, r = run(net, dem, name="greedy"), run(net, dem)
    assert score(net, dem, r, None).objective <= score(net, dem, g, None).objective
    assert score(net, dem, r, None).feasible


def test_zero_time_returns_the_b2_solution():
    """Grace rule: the B2 start is always built and scored; nothing else runs after the deadline."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0)]
    old = Solution(((4,),))
    r = run(net, dem, old, time_limit=0.0)
    assert r.status == "time_limit" and r.solution == old
    assert r.n_evals == 1 and r.meta["n_passes"] == 0


def test_every_trial_goes_through_score_and_trace_decreases():
    net = apply_event(square(), Event("link_failure", edges=(4,)))
    dem = [Demand("x", 0, 1, 6.0), Demand("y", 0, 2, 6.0)]
    r = run(net, dem, Solution(((3, 2, 1), (4,))))
    assert r.n_evals == 1 + r.meta["n_tried"] + r.meta["n_room_tried"]
    objs = [tp.objective for tp in r.trace]
    times = [tp.t for tp in r.trace]
    assert objs == sorted(objs, reverse=True) and times == sorted(times)
    assert len(r.trace) == 1 + r.meta["n_moves"] + r.meta["n_room_moves"]


# --- step 2b: make room for a dropped demand ---

def _blocked_case():
    """x (0->2, 4) on 0-1-2 and z (0->2, 4) on 0-3-2 leave 6 on each side; y (0->2, 7) fits nowhere (diagonal
    capacity 5). Moving x alone to 0-3-2 costs the same, so a single-flow move never happens. Putting y on 0-1-2
    and moving x next to z (load 8 <= 10) routes everybody."""
    net = square()
    dem = [Demand("x", 0, 2, 4.0), Demand("y", 0, 2, 7.0), Demand("z", 0, 2, 4.0)]
    old = Solution(((0, 1), None, (3, 2)))
    return net, dem, old


def test_make_room_routes_a_blocked_dropped_flow():
    net, dem, old = _blocked_case()
    b2, b5 = run(net, dem, old, name="repair"), run(net, dem, old)
    assert b2.solution.paths[1] is None
    ev = score(net, dem, b5, old)
    assert ev.feasible and ev.n_dropped == 0 and ev.objective < score(net, dem, b2, old).objective
    assert b5.solution.paths == ((3, 2), (0, 1), (3, 2))
    assert b5.meta["n_room_moves"] == 1 and b5.meta["n_moves"] == 0


def test_make_room_off_keeps_single_flow_moves_only():
    net, dem, old = _blocked_case()
    r = run(net, dem, old, make_room=False)
    assert r.solution == run(net, dem, old, name="repair").solution
    assert r.meta["n_room_tried"] == 0 and r.solution.paths[1] is None


def test_make_room_evicts_other_flows_first_and_never_overloads():
    net, dem, old = _blocked_case()
    cands = build_candidates(net, dem, k_paths=5, old_solution=old)
    sol = make_room(net, dem, list(old.paths), 1, (0, 1), cands, 1e-9, "largest")
    assert sol.paths[1] == (0, 1)  # y stays although it is the largest flow on the overloaded edges
    assert evaluate(net, dem, sol, old, P).overload == 0
    assert old.paths == ((0, 1), None, (3, 2))  # input untouched


def test_make_room_skipped_when_the_flow_alone_does_not_fit():
    """y (0->2, 11) exceeds every route's capacity: nothing is tried, y stays dropped."""
    net = square()
    dem = [Demand("x", 0, 2, 4.0), Demand("y", 0, 2, 11.0)]
    old = Solution(((0, 1), None))
    r = run(net, dem, old)
    assert r.solution.paths[1] is None and r.meta["n_room_tried"] == 0


def test_make_room_not_tried_for_a_routed_flow_off_the_candidate_set():
    """x sits on the diagonal, which is not among its candidates (k_paths=1 keeps only the two 0-1-2 / 0-3-2 ties),
    and both candidates are blocked by z and w. best_reroute finds nothing, but x is routed, not dropped:
    no room-making move may be tried for it."""
    net = square()
    dem = [Demand("x", 0, 2, 4.0), Demand("z", 0, 2, 8.0), Demand("w", 0, 2, 8.0)]
    cands = build_candidates(net, dem, k_paths=1)
    assert (4,) not in cands.paths[0]
    old = Solution(((4,), (0, 1), (3, 2)))
    r = get_algorithm("repair_ls").solve(net, dem, old, None, P, cands)
    assert r.solution == old and r.meta["n_room_tried"] == 0


def test_empty_demand_list():
    r = get_algorithm("repair_ls").solve(square(), [], None, 1.0, P, build_candidates(square(), [], 5))
    assert r.solution.paths == () and r.n_evals == 1


def test_random_order_is_reproducible_and_never_worse_than_b2():
    nets, dem, params, old = _abilene_chain()
    n_t = nets[0]
    cands = build_candidates(n_t, dem, old_solution=old)
    cfg = {**RepairLS.default_config(), "order": "random"}
    a = get_algorithm("repair_ls", seed=5, config=cfg).solve(n_t, dem, old, None, params, cands)
    b = get_algorithm("repair_ls", seed=5, config=cfg).solve(n_t, dem, old, None, params, cands)
    b2 = get_algorithm("repair").solve(n_t, dem, old, None, params, cands)
    assert a.solution == b.solution
    assert evaluate(n_t, dem, a.solution, old, params).objective <= \
        evaluate(n_t, dem, b2.solution, old, params).objective + 1e-9


# --- abilene, after real events ---

def _abilene_chain():
    """abilene, a greedy start and the networks of a medium scenario (as in test_repair.py)."""
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    params = default_params(net, dem)
    old = get_algorithm("greedy").solve(net, dem, None, None, params).solution
    sc = generate_scenario(net, dem, "medium", 1, load_config("configs/events.yaml"), params=params)
    return replay(net, sc.events), dem, params, old


@pytest.mark.parametrize("lam", [0.0, 1.0])
def test_abilene_chain_feasible_and_never_worse_than_b2(lam):
    """Along a medium scenario, from the same old solution: B5 is feasible and its objective <= B2's."""
    nets, dem, base, old = _abilene_chain()
    params = EvalParams(lam=lam * float(np.mean([d.value for d in dem])), drop_penalty=base.drop_penalty,
                        overload_penalty=base.overload_penalty)
    b5 = get_algorithm("repair_ls")
    for n_t in nets:
        cands = build_candidates(n_t, dem, old_solution=old)
        r = b5.solve(n_t, dem, old, 30.0, params, cands)
        ref = get_algorithm("repair").solve(n_t, dem, old, None, params, cands)
        ev, ev2 = evaluate(n_t, dem, r.solution, old, params), evaluate(n_t, dem, ref.solution, old, params)
        assert ev.overload == 0.0 and ev.n_invalid == 0 and ev.feasible
        assert ev.objective <= ev2.objective + 1e-9 * max(1.0, abs(ev2.objective))
        assert r.status == "local_optimum"
        old = r.solution
