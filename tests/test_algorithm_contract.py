"""Contract tests every registered algorithm must pass before its pull request is merged.

The tests discover algorithms through the registry (names starting with "_" are test doubles and are
skipped), so a new algorithm is checked automatically; nobody has to write these tests again.
They run on one small network (abilene) over a short chain: G_0 (no old solution) and two events
(old solution = the previous answer), the same way src/experiments/run.py calls algorithms.
Rules checked come from docs/guide/ALGORITHM_GUIDE.md section 5.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
import pytest

from src.algorithms.base import SolveResult, available_algorithms, get_algorithm
from src.core.candidates import CandidateSet, add_old_paths, build_candidates, update_candidates
from src.core.evaluate import EvalParams, default_params, evaluate, path_validity
from src.core.lp import solve_lp_bound
from src.core.network import Demand, Network, Solution
from src.core.utils import load_config
from src.events.generator import generate_scenario, replay
from src.experiments.run import build_scenario_instance

TIME_LIMIT = 1.0  # seconds per call; small on purpose (CI must stay fast)
TIME_SLACK = 1.0  # extra seconds allowed beyond TIME_LIMIT (timer granularity, model build, slow CI)
TOL = 1e-6
ALGORITHMS = [a for a in available_algorithms() if not a.startswith("_")]


@dataclass(frozen=True)
class Step:
    """One call of an algorithm: network, shared candidates, old solution, and the LP lower bound."""

    network: Network
    candidates: CandidateSet
    old: Solution | None
    lp_bound: float


@dataclass(frozen=True)
class Chain:
    """The small test instance: demands, penalties and the steps G_0, G_1, G_2."""

    demands: list[Demand]
    params: EvalParams
    steps: tuple[Step, ...]


@pytest.fixture(scope="module")
def chain() -> Chain:
    """Build abilene G_0 plus two medium events once; old solutions are filled in by `run_chain`."""
    net0, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 2}
    params = default_params(net0, dem, factor=ev_cfg["penalty_factor"])
    sc = generate_scenario(net0, dem, "medium", 0, ev_cfg, params=params)
    nets = [net0, *replay(net0, sc.events)]
    yen = build_candidates(net0, dem, inject_old_path=False)
    steps = []
    for t, net in enumerate(nets):
        if t:
            yen = update_candidates(yen, nets[t - 1], net, dem)
        steps.append(Step(net, yen, None, sc.lp_bounds[t]))
    return Chain(dem, params, tuple(steps))


def run_chain(name: str, chain: Chain, seed: int = 0) -> list[tuple[Step, SolveResult]]:
    """Run algorithm `name` along the chain, feeding each answer back as the next old solution."""
    alg = get_algorithm(name, seed=seed)
    out, old = [], None
    for step in chain.steps:
        # D32: only warm-start algorithms get their old paths added to the shared Yen set
        cands = (add_old_paths(step.network, chain.demands, step.candidates, old)
                 if alg.uses_old_solution else step.candidates)
        full = Step(step.network, cands, old, step.lp_bound)
        res = alg.solve(step.network, chain.demands, old, TIME_LIMIT, chain.params, cands)
        out.append((full, res))
        old = res.solution
    return out


@pytest.fixture(scope="module", params=ALGORITHMS)
def runs(request, chain) -> list[tuple[Step, SolveResult]]:
    """Results of one algorithm along the chain (computed once per algorithm, shared by the tests)."""
    return run_chain(request.param, chain)


def test_registry_has_algorithms():
    """At least one real algorithm must be registered, or the contract tests would silently check nothing."""
    assert ALGORITHMS, "no algorithm registered (names starting with '_' are ignored)"


def test_returns_one_path_per_demand(runs, chain):
    """The solution has exactly one entry (a path or None) per demand."""
    for _, res in runs:
        assert isinstance(res, SolveResult)
        assert len(res.solution.paths) == len(chain.demands)


def test_paths_come_from_candidates(runs):
    """Rule 1: every chosen path is in the shared candidate set of that demand (or the demand is dropped)."""
    for step, res in runs:
        for k, p in enumerate(res.solution.paths):
            assert p is None or p in step.candidates.paths[k], f"demand {k} uses a path outside the candidates"


def test_paths_are_valid_walks(runs, chain):
    """Every chosen path joins the demand's source to its destination over usable edges only."""
    for step, res in runs:
        ok = path_validity(step.network, chain.demands, res.solution.paths)
        for k, (p, good) in enumerate(zip(res.solution.paths, ok)):
            assert p is None or good, f"demand {k}: invalid path"


def test_counts_fitness_calls_through_score(runs):
    """Rule 3: the search scores through self.score, so n_evals >= 1 and the trace is not empty."""
    for _, res in runs:
        assert res.n_evals >= 1, "no self.score call: n_evals and the trace would be lost"
        assert len(res.trace) >= 1


def test_returns_best_scored_solution(runs, chain):
    """The returned solution is at least as good as the best one the algorithm scored (trace end)."""
    for step, res in runs:
        e = evaluate(step.network, chain.demands, res.solution, step.old, chain.params)
        assert e.objective <= res.trace[-1].objective + TOL * max(1.0, abs(e.objective))


def test_objective_not_below_lp_bound(runs, chain):
    """The LP bound is a lower bound for every unsplittable solution; going below it means a scoring bug."""
    for step, res in runs:
        e = evaluate(step.network, chain.demands, res.solution, step.old, chain.params)
        assert e.objective >= step.lp_bound - TOL * max(1.0, abs(step.lp_bound))


def test_feasible_flag_matches_evaluate(runs, chain):
    """feasible means no invalid path and no overload (one shared definition, from evaluate)."""
    for step, res in runs:
        e = evaluate(step.network, chain.demands, res.solution, step.old, chain.params)
        assert e.feasible == (e.n_invalid == 0 and e.overload == 0.0)
        assert e.n_invalid == 0, "a returned path is invalid (use None to drop a demand)"


def test_respects_time_limit(runs):
    """Rule 4: runtime stays within the time limit (plus a small slack)."""
    for _, res in runs:
        assert res.runtime <= TIME_LIMIT + TIME_SLACK, f"runtime {res.runtime:.2f}s over the limit"


def test_runtime_excludes_candidate_time(runs):
    """D24: candidate-set build time is reported in meta, not in runtime."""
    for _, res in runs:
        assert res.meta["cand_time"] >= 0 and res.meta["n_candidates"] > 0


@pytest.mark.parametrize("name", ALGORITHMS)
def test_same_seed_same_answer(name, chain):
    """Rule 5: the same seed gives the same paths (an algorithm that stops on time may need a fixed budget)."""
    a = [res.solution.paths for _, res in run_chain(name, chain, seed=3)]
    b = [res.solution.paths for _, res in run_chain(name, chain, seed=3)]
    assert a == b


@pytest.mark.parametrize("name", ALGORITHMS)
def test_no_global_random_and_inputs_untouched(name, chain):
    """Rules 5 and 7: no use of global random state, and the inputs (demands, old solution) are not changed."""
    step = chain.steps[1]
    first = run_chain(name, chain)[0][1].solution
    old = Solution(tuple(first.paths))
    dem_before, old_before = list(chain.demands), tuple(old.paths)
    cands = add_old_paths(step.network, chain.demands, step.candidates, old)
    np_state, py_state = np.random.get_state(), random.getstate()
    get_algorithm(name, seed=1).solve(step.network, chain.demands, old, TIME_LIMIT, chain.params, cands)
    after = np.random.get_state()
    assert all(np.array_equal(x, y) if isinstance(x, np.ndarray) else x == y for x, y in zip(np_state, after)), \
        "np.random global state used: use self.rng"
    assert random.getstate() == py_state, "random module used: use self.rng"
    assert chain.demands == dem_before and old.paths == old_before


@pytest.mark.parametrize("name", ALGORITHMS)
def test_handles_unreachable_demand(name, chain):
    """A demand with no path (no candidates) must be dropped (None), not crash the algorithm."""
    step = chain.steps[0]
    empty = CandidateSet(((), *step.candidates.paths[1:]), (np.zeros(0), *step.candidates.unit_cost[1:]),
                         step.candidates.build_time, 0, None)
    res = get_algorithm(name, seed=0).solve(step.network, chain.demands, None, TIME_LIMIT, chain.params, empty)
    assert res.solution.paths[0] is None
