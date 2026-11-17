"""Tests for the shared GA loop (src/algorithms/ga_base.py) and the GA-from-scratch baseline B3 (ga_scratch.py)."""
import time

import numpy as np
import pytest

from src.algorithms.base import get_algorithm
from src.algorithms.ga_base import GeneticAlgorithm, cost_order, decode, encode, random_genes
from src.algorithms.ga_scratch import GAScratch
from src.core.candidates import CandidateSet, build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.network import Demand, Solution
from src.core.utils import load_config, make_rng
from src.experiments.run import build_scenario_instance
from tests.test_core import square

P = EvalParams(lam=0.0, drop_penalty=1e3, overload_penalty=1e3)


@pytest.fixture(scope="module")
def abilene():
    """Abilene G_0, its scenario-style penalties and the plain Yen set (B3 is from scratch, D32)."""
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    params = default_params(net, dem, factor=10.0)
    return net, dem, params, build_candidates(net, dem, inject_old_path=False)


def ga(seed: int = 0, **override) -> GAScratch:
    """B3 with configs/ga.yaml, some keys overridden."""
    return get_algorithm("ga_scratch", seed=seed, config={**GAScratch.default_config(), **override})


def test_encode_decode_round_trip(abilene):
    net, dem, _, cands = abilene
    counts = cands.counts()
    genes = random_genes(make_rng(0, 9), (len(dem),), counts, 0.5, drop_prob=0.2)
    sol = decode(genes, cands, counts)
    assert any(p is None for p in sol.paths)  # some genes were drops
    assert np.array_equal(encode(sol, cands, counts), genes)


def test_random_genes_stay_in_range_and_drop_without_candidates():
    counts = np.array([3, 1, 0])
    genes = random_genes(make_rng(0, 9), (500, 3), counts, 0.3, drop_prob=0.1)
    assert (genes >= 0).all() and (genes <= counts).all()
    assert (genes[:, 2] == 0).all()  # no candidate: gene 0 = n_k = 0 means drop
    assert (genes[:, 0] == 3).any() and (genes[:, 0] < 3).any()  # drops and real paths both occur


def test_random_genes_follow_cost_rank_not_list_position():
    """An injected old path sits last in its list; if it is the cheapest, it must be drawn most often."""
    unit = (np.array([5.0, 7.0, 1.0]),)  # cheapest candidate is index 2
    cands = CandidateSet((((0,), (1,), (2,)),), unit, 0.0, 1, None)
    order = cost_order(cands)
    assert order.tolist() == [[2, 0, 1]]
    genes = random_genes(make_rng(0, 9), (2000, 1), cands.counts(), 0.5, order=order)
    assert np.bincount(genes[:, 0], minlength=3).argmax() == 2


def test_beats_greedy_when_greedy_must_drop():
    """Greedy (largest first, safety margin fit_tol) drops c; the GA puts c on the diagonal exactly at capacity."""
    net = square()  # sides cost 1 / cap 10, diagonal cost 3 / cap 5
    dem = [Demand("a", 0, 2, 6.0), Demand("b", 0, 2, 6.0), Demand("c", 0, 2, 5.0)]
    cands = build_candidates(net, dem, k_paths=5)
    greedy = evaluate(net, dem, get_algorithm("greedy").solve(net, dem, None, None, P, cands).solution, params=P)
    res = get_algorithm("ga_scratch", seed=0).solve(net, dem, None, 5.0, P, cands)
    e = evaluate(net, dem, res.solution, params=P)
    assert greedy.n_dropped == 1
    assert e.feasible and e.n_dropped == 0 and e.objective < greedy.objective


def test_never_returns_overload_even_when_cheaper():
    """Bug R1: overloading a 10-capacity side by 1 scores 2022, dropping scores 11000; the GA must still drop."""
    net = square()
    dem = [Demand("a", 0, 2, 11.0)]  # no path has room for 11
    cands = build_candidates(net, dem, k_paths=5)
    res = get_algorithm("ga_scratch", seed=0).solve(net, dem, None, 2.0, P, cands)
    e = evaluate(net, dem, res.solution, params=P)
    assert e.feasible and e.overload == 0 and e.n_dropped == 1
    assert all(p.feasible for p in res.trace)  # every scored (repaired) solution is overload-free


def test_never_worse_than_greedy(abilene):
    net, dem, params, cands = abilene
    greedy = get_algorithm("greedy").solve(net, dem, None, None, params, cands).solution
    res = get_algorithm("ga_scratch", seed=0).solve(net, dem, None, 5.0, params, cands)
    assert (evaluate(net, dem, res.solution, None, params).objective
            <= evaluate(net, dem, greedy, None, params).objective)


def test_stops_on_time_without_stall_rule(abilene):
    net, dem, params, cands = abilene
    res = ga(stall_generations=None).solve(net, dem, None, 0.3, params, cands)
    assert res.status == "time_limit" and res.runtime <= 0.3 + 0.2


def test_stops_after_exactly_stall_generations(abilene):
    """On abilene G_0 greedy is already the best routing found, so no generation improves: stop after exactly 3."""
    net, dem, params, cands = abilene
    res = ga(stall_generations=3).solve(net, dem, None, 30.0, params, cands)
    assert res.status == "stalled" and res.meta["generations"] == 3 and res.runtime < 30.0
    assert res.meta["cache_size"] == res.n_evals


def test_out_of_time_after_slow_start_scores_only_the_first_row(abilene):
    """If building the initial population already used the budget, only its first row is scored, no generation."""

    class SlowStart(GAScratch):
        def initial_population(self, *args):
            time.sleep(0.05)
            return super().initial_population(*args)

    net, dem, params, cands = abilene
    alone = SlowStart(0, GAScratch.default_config())
    t0 = time.perf_counter()
    alone.initial_population(net, dem, None, cands, cands.counts())  # the grace step on its own
    grace = time.perf_counter() - t0
    res = SlowStart(0, GAScratch.default_config()).solve(net, dem, None, 0.01, params, cands)
    assert res.n_evals == 1 and res.meta["generations"] == 0 and res.status == "time_limit"
    assert res.runtime <= grace + 0.05  # only the first row is repaired and scored past the deadline


def test_trace_improves_monotonically(abilene):
    net, dem, params, cands = abilene
    res = get_algorithm("ga_scratch", seed=2).solve(net, dem, None, 2.0, params, cands)
    times = [p.t for p in res.trace]
    objs = [p.objective for p in res.trace]
    assert times == sorted(times) and all(b < a for a, b in zip(objs, objs[1:]))


def test_ignores_old_solution_when_lam_is_zero(abilene):
    """From scratch: with lam = 0 (no churn term) the old solution cannot change the answer (D32)."""
    net, dem, params, cands = abilene
    old = decode(np.zeros(len(dem), dtype=np.int64), cands, cands.counts())
    a = get_algorithm("ga_scratch", seed=1).solve(net, dem, None, 2.0, params, cands).solution
    b = get_algorithm("ga_scratch", seed=1).solve(net, dem, old, 2.0, params, cands).solution
    assert not GAScratch.uses_old_solution and a == b


def test_empty_demand_list():
    net = square()
    cands = CandidateSet((), (), 0.0, 0, None)
    res = get_algorithm("ga_scratch").solve(net, [], None, 1.0, P, cands)
    assert res.solution == Solution(()) and res.n_evals == 1


def test_rejects_bad_settings(abilene):
    net, dem, params, cands = abilene
    with pytest.raises(ValueError):
        ga(pop_size=2, n_elite=2)
    with pytest.raises(ValueError):
        ga(cheap_bias=0.0)
    with pytest.raises(ValueError):
        ga(stall_generations=None).solve(net, dem, None, None, params, cands)


def test_shared_loop_is_abstract():
    """The shared loop has no initial population of its own: only concrete variants (B3, later WIR-GA) run."""
    with pytest.raises(TypeError):
        GeneticAlgorithm(0, GAScratch.default_config())
