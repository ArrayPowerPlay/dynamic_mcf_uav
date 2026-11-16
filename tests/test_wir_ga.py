"""Tests for WIR-GA (src/algorithms/wir_ga.py) and the shared GA engine (src/algorithms/ga_core.py)."""
from collections import Counter

import numpy as np
import pytest

from src.algorithms import ga_scratch, greedy, repair
from src.algorithms.ga_core import decode, path_index, random_genes
from src.algorithms.repair import evict_overloaded, repair_individual
from src.algorithms.wir_ga import gene_probs, impact_tiers, solve, translate_memory
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config, make_rng
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square

ALL_OFF = {"anchor": "none", "warm_start": False, "impact_weight": [1, 1], "repair_mode": "off",
           "revert_prob": 0.0}


def _scenario(lam: float = 0.0):
    """Abilene, old = greedy solution on G_0, then the 2 busiest edges fail and 2 others drop to 50 %."""
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    p = default_params(net, dem, lam=lam)
    old = greedy.solve(net, dem, params=p).solution
    use = Counter(e for q in old.paths if q for e in q)
    busy = [e for e, _ in use.most_common(4)]
    net1 = apply_event(net, Event("link_failure", edges=tuple(busy[:2])))
    net1 = apply_event(net1, Event("congestion", edges=tuple(busy[2:]), factors=(0.5, 0.5)))
    return net1, dem, p, old


def test_all_components_off_equals_b3_bit_for_bit():
    net, dem, p, old = _scenario(lam=1.0)
    for seed in (0, 5):
        a = ga_scratch.solve(net, dem, old, params=p, seed=seed, max_evals=400, time_limit=1e9)
        b = solve(net, dem, old, params=p, seed=seed, max_evals=400, time_limit=1e9, overrides=ALL_OFF)
        assert a.solution == b.solution and a.n_evals == b.n_evals and a.status == b.status
        assert [(t.objective, t.feasible) for t in a.trace] == [(t.objective, t.feasible) for t in b.trace]


@pytest.mark.parametrize("budget", [1, 50, 400])
@pytest.mark.parametrize("lam", [0.0, 1.0])
def test_never_worse_than_repair_only(budget, lam):
    net, dem, p, old = _scenario(lam)
    b2 = evaluate(net, dem, repair.solve(net, dem, old, params=p).solution, old, p)
    r = solve(net, dem, old, params=p, max_evals=budget, time_limit=1e9)
    w = evaluate(net, dem, r.solution, old, p)
    assert (not w.feasible, w.objective) <= (not b2.feasible, b2.objective)
    assert r.n_evals <= budget and r.trace[0].feasible  # the first evaluated individual is S_rep
    assert w.objective == r.trace[-1].objective


def test_every_repaired_individual_is_within_capacity():
    net, dem, p, old = _scenario()
    cands = build_candidates(net, dem, None, old)
    counts = cands.counts()
    rng = make_rng(0, 99)
    fit_tol = load_config("configs/greedy.yaml")["fit_tol"]
    for _ in range(30):
        genes = random_genes(rng, (1, len(dem)), counts, 0.5, 0.05)[0]
        changed = rng.random(len(dem)) < 0.2
        sol = repair_individual(net, dem, list(decode(genes, cands, counts).paths), cands, fit_tol,
                                "largest", set(np.flatnonzero(changed).tolist()))
        res = evaluate(net, dem, sol, old, p)
        assert res.feasible and res.overload == 0.0
    # with in-loop repair every point of the trace is feasible
    r = solve(net, dem, old, params=p, max_evals=300, time_limit=1e9)
    assert all(t.feasible for t in r.trace)


def test_deterministic_given_seed_and_memory_chain():
    net, dem, p, old = _scenario(lam=1.0)
    a = solve(net, dem, old, params=p, seed=2, max_evals=300, time_limit=1e9)
    b = solve(net, dem, old, params=p, seed=2, max_evals=300, time_limit=1e9)
    assert a.solution == b.solution and [t.objective for t in a.trace] == [t.objective for t in b.trace]
    mem = a.meta["memory"]
    assert 0 < len(mem) <= int(0.3 * load_config("configs/ga.yaml")["pop_size"])
    assert len({m.paths for m in mem}) == len(mem)  # distinct
    # next event: a further failure, chained with the previous solution and memory
    net2 = apply_event(net, Event("link_failure", edges=(next(e for q in a.solution.paths if q for e in q),)))
    c = solve(net2, dem, a.solution, params=p, seed=2, max_evals=300, time_limit=1e9, memory=mem)
    assert c.meta["n_memory_in"] == len(mem) and evaluate(net2, dem, c.solution, a.solution, p).feasible


def test_translate_memory():
    net = square()
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    cands = build_candidates(net, dem, 5)
    counts, idx = cands.counts(), path_index(cands)
    p0, p1 = cands.paths[0][1], cands.paths[1][0]
    mem = [Solution((p0, p1)), Solution(((99,), None))]  # second: unknown path, drop
    rows = translate_memory(mem, idx, counts)
    assert rows.tolist() == [[1, 0], [counts[0], counts[1]]]
    assert translate_memory([], idx, counts).shape == (0, 2)


def test_respects_budget_and_time_limit():
    net, dem, p, old = _scenario()
    r = solve(net, dem, old, params=p, max_evals=120, time_limit=1e9)
    assert r.n_evals <= 120 and r.status in ("max_evals", "converged")
    t = solve(net, dem, old, params=p, max_evals=None, time_limit=0.5)
    assert t.status in ("time_limit", "converged") and t.runtime < 5.0
    s = solve(net, dem, old, params=p, max_evals=None, time_limit=60.0, overrides={"stall_gens": 3})
    assert s.status in ("stalled", "converged")


def test_expected_mutated_genes_equals_mutation_genes():
    tier = np.array([1] * 3 + [2] * 10 + [3] * 87)
    w, prob = gene_probs(tier, (16, 4), 2.0)
    assert prob.max() < 1.0 and prob.sum() == pytest.approx(2.0)
    rng = make_rng(0, 1)
    draws = (rng.random((20000, len(tier))) < prob).sum(axis=1)
    assert draws.mean() == pytest.approx(2.0, abs=0.05)
    assert prob[0] / prob[-1] == pytest.approx(16.0) and prob[5] / prob[-1] == pytest.approx(4.0)


def test_tiers_mark_broken_demands():
    net, dem, p, old = _scenario()
    cands = build_candidates(net, dem, None, old)
    kept, broken, evicted = repair.keep_old_detail(net, dem, old, "largest")
    s_rep = repair.route_unrouted(net, dem, kept, cands, 1e-9)
    tier, n_hot = impact_tiers(net, dem, old, s_rep, cands, broken, evicted, 0.8)
    assert broken and all(tier[k] == 1 for k in broken + evicted)
    assert impact_tiers(net, dem, None, s_rep, cands, [], [], 0.8)[0].tolist() == [1] * len(dem)


def test_evict_prefer_changes_who_leaves():
    net = square()  # diagonal (edge 4) capacity 5
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 0, 2, 3.0)]
    kept = [(4,), (4,)]  # load 6 > 5
    assert evict_overloaded(net, dem, list(kept), "largest") == [0]
    assert evict_overloaded(net, dem, list(kept), "largest", prefer={1}) == [1]


def test_first_event_and_empty_input():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    p = default_params(net, dem)
    g = evaluate(net, dem, greedy.solve(net, dem, params=p).solution, None, p)
    r = solve(net, dem, None, params=p, max_evals=200, time_limit=1e9)
    assert r.meta["n_t1"] == len(dem) and r.trace[0].objective == g.objective  # anchor = B1
    assert solve(square(), [], params=EvalParams()).solution.paths == ()
    with pytest.raises(ValueError):
        solve(square(), [Demand("a", 0, 2, 1.0)])  # params missing
    with pytest.raises(ValueError):
        solve(net, dem, params=p, max_evals=10, overrides={"anchor": "nope"})
