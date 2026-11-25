"""Tests for WIR-GA (src/algorithms/wir_ga.py), the warm-started GA built on the shared loop of ga_base.py."""
from collections import Counter

import numpy as np
import pytest

from src.algorithms.base import get_algorithm
from src.algorithms.ga_base import cost_order, decode, random_genes, repair_solution
from src.algorithms.repair import evict_overloaded
from src.algorithms.wir_ga import (WIRGA, gene_weights, path_index, translate_memory, variant_config, variant_names,
                                   variant_overrides, wir_variant)
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, default_params, evaluate
from src.core.network import Demand, Solution
from src.core.utils import load_config, make_rng
from src.events.generator import Event, apply_event
from src.experiments.run import VARIANT_NAME, build_scenario_instance
from tests.test_core import square

ALL_OFF = {"anchor": "none", "warm_start": False, "impact_weight": [1, 1], "revert_prob": 0.0,
           "prefer_changed": False}


def wir(seed: int = 0, **override) -> WIRGA:
    """WIR-GA with the default configs, some keys overridden."""
    return get_algorithm("wir_ga", seed=seed, config={**WIRGA.default_config(), **override})


def _scenario(lam: float = 0.0):
    """Abilene: old = greedy solution on G_0, then the 2 busiest edges fail and 2 others drop to 50 %."""
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    p = default_params(net, dem, lam=lam)
    old = get_algorithm("greedy").solve(net, dem, None, None, p).solution
    use = Counter(e for q in old.paths if q for e in q)
    busy = [e for e, _ in use.most_common(4)]
    net1 = apply_event(net, Event("link_failure", edges=tuple(busy[:2])))
    net1 = apply_event(net1, Event("congestion", edges=tuple(busy[2:]), factors=(0.5, 0.5)))
    return net1, dem, p, old, build_candidates(net1, dem, None, old)


def test_is_registered_warm_start_and_shares_the_ga_parameters():
    algo = get_algorithm("wir_ga")
    assert isinstance(algo, WIRGA) and algo.uses_old_solution
    ga_cfg = load_config("configs/ga.yaml")
    assert all(algo.config[k] == v for k, v in ga_cfg.items())  # same GA values as B3 (D40)
    assert {"anchor", "memory_frac", "impact_weight"} <= set(algo.config)


def test_all_components_off_is_b3():
    """Same population and same operators as B3 (D32 aside: WIR-GA's candidate set holds the old paths)."""
    net, dem, p, old, cands = _scenario(lam=1.0)
    off, b3 = wir(3, **ALL_OFF), get_algorithm("ga_scratch", seed=3)
    a = off.solve(net, dem, old, 0.0, p, cands)
    b = b3.solve(net, dem, old, 0.0, p, cands)
    assert a.solution == b.solution and a.n_evals == b.n_evals == 1  # only the greedy individual in time 0
    n = len(dem)
    assert np.array_equal(off.mutation_rates(n), b3.mutation_rates(n))
    shape, counts, order = (7, n), cands.counts(), cost_order(cands)
    off.rng, b3.rng = make_rng(1, 4), make_rng(1, 4)
    assert np.array_equal(off.fresh_genes(shape, counts, order), b3.fresh_genes(shape, counts, order))
    assert not off.prefer_changed and not isinstance(b3, WIRGA)


@pytest.mark.parametrize("limit", [0.0, 0.5])
@pytest.mark.parametrize("lam", [0.0, 1.0])
def test_never_worse_than_repair_only(limit, lam):
    """T1: the anchor is the B2 solution and is scored first, so even a budget of one scoring cannot lose."""
    net, dem, p, old, cands = _scenario(lam)
    b2 = evaluate(net, dem, get_algorithm("repair").solve(net, dem, old, None, p, cands).solution, old, p)
    r = wir().solve(net, dem, old, limit, p, cands)
    w = evaluate(net, dem, r.solution, old, p)
    assert (not w.feasible, w.objective) <= (not b2.feasible, b2.objective)
    assert r.trace[0].feasible and r.trace[0].objective == pytest.approx(b2.objective)  # first scored = S_rep
    assert all(t.feasible for t in r.trace)  # every individual is repaired before scoring (T3)


def test_every_repaired_individual_is_within_capacity():
    net, dem, p, old, cands = _scenario()
    counts = cands.counts()
    rng = make_rng(0, 99)
    for _ in range(30):
        genes = random_genes(rng, (len(dem),), counts, 0.5, 0.05)
        changed = rng.random(len(dem)) < 0.2
        sol = repair_solution(net, dem, decode(genes, cands, counts), cands, 1e-9, "largest",
                              set(np.flatnonzero(changed).tolist()))
        res = evaluate(net, dem, sol, old, p)
        assert res.feasible and res.overload == 0.0


def test_evict_prefer_changes_who_leaves():
    net = square()  # diagonal (edge 4) capacity 5
    dem = [Demand("a", 0, 2, 3.0), Demand("b", 0, 2, 3.0)]
    kept = [(4,), (4,)]  # load 6 > 5
    assert evict_overloaded(net, dem, list(kept), "largest") == [0]
    assert evict_overloaded(net, dem, list(kept), "largest", prefer={1}) == [1]


def test_memory_chain_and_event_zero_reset():
    """The memory of one event feeds the next event of the same instance; event 0 clears it."""
    net, dem, p, old, cands = _scenario(lam=1.0)
    algo = wir(2)
    a = algo.solve(net, dem, old, 0.5, p, cands)
    pop = algo.config["pop_size"]
    assert 0 < len(algo._memory) <= int(algo.config["memory_frac"] * pop) and a.meta["n_memory_in"] == 0
    assert len({m.paths for m in algo._memory}) == len(algo._memory)  # distinct
    stored = len(algo._memory)
    edge = next(e for q in a.solution.paths if q for e in q)
    net2 = apply_event(net, Event("link_failure", edges=(edge,)))
    c = algo.solve(net2, dem, a.solution, 0.5, p, build_candidates(net2, dem, None, a.solution))
    assert c.meta["n_memory_in"] == min(stored, int(algo.config["memory_frac"] * pop))
    assert evaluate(net2, dem, c.solution, a.solution, p).feasible
    first = algo.solve(net, dem, None, 0.3, p, build_candidates(net, dem, None, None))
    assert first.meta["n_memory_in"] == 0 and first.meta["n_t1"] == len(dem)  # event 0: everything affected


def test_translate_memory():
    net = square()
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    cands = build_candidates(net, dem, 5)
    counts, idx = cands.counts(), path_index(cands)
    p0, p1 = cands.paths[0][1], cands.paths[1][0]
    mem = [Solution((p0, p1)), Solution(((99,), None))]  # second: unknown path and a drop
    rows = translate_memory(mem, idx, counts)
    assert rows.tolist() == [[1, 0], [counts[0], counts[1]]]
    assert translate_memory([], idx, counts).shape == (0, 2)


def test_stops_only_on_time_limit():
    """D47: WIR-GA shares the B3 loop, so it runs until the time limit and needs one."""
    net, dem, p, old, cands = _scenario()
    r = wir().solve(net, dem, old, 0.5, p, cands)
    assert r.status == "time_limit" and 0.5 <= r.runtime <= 0.5 + 0.3
    with pytest.raises(ValueError):
        wir().solve(net, dem, old, None, p, cands)


def test_impact_rates_keep_the_expected_number_of_mutated_genes():
    tier = np.array([1] * 3 + [2] * 10 + [3] * 87)
    w = gene_weights(tier, (16, 4))
    prob = np.minimum(1.0, 2.0 * w / w.sum())
    assert prob.max() < 1.0 and prob.sum() == pytest.approx(2.0)
    assert prob[0] / prob[-1] == pytest.approx(16.0) and prob[5] / prob[-1] == pytest.approx(4.0)
    net, dem, p, old, cands = _scenario()
    algo = wir()
    algo.solve(net, dem, old, 0.2, p, cands)
    rates = algo.mutation_rates(len(dem))
    assert rates.sum() <= algo.config["mutation_genes"] + 1e-9 and rates.max() > rates.min()  # focused on T1
    assert algo.meta["n_broken"] > 0 and algo.meta["n_t1"] >= algo.meta["n_broken"]


def test_first_event_anchor_is_greedy_and_empty_input():
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    p = default_params(net, dem)
    cands = build_candidates(net, dem, None, None)
    g = evaluate(net, dem, get_algorithm("greedy").solve(net, dem, None, None, p, cands).solution, None, p)
    r = wir().solve(net, dem, None, 0.3, p, cands)
    assert r.trace[0].objective == pytest.approx(g.objective)  # S_rep without an old solution is B1
    assert wir().solve(square(), [], None, 0.1, EvalParams(), build_candidates(square(), [], 5)).solution == Solution(())


@pytest.mark.parametrize("override", [{"anchor": "none"}, {"warm_start": False}, {"impact_weight": [1, 1]},
                                      {"memory_frac": 0.0}, {"revert_prob": 0.0}, {"prefer_changed": False}])
def test_every_ablation_runs_and_stays_feasible(override):
    net, dem, p, old, cands = _scenario(lam=1.0)
    r = wir(**override).solve(net, dem, old, 0.3, p, cands)
    assert evaluate(net, dem, r.solution, old, p).feasible and r.trace


def test_rejects_bad_settings():
    for bad in ({"anchor": "nope"}, {"impact_weight": [16]}, {"impact_weight": [0, 4]}, {"memory_frac": 1.5},
                {"perturb_max": 0}, {"hot_util": 0.0}):
        with pytest.raises(ValueError):
            wir(**bad)


# ---- named variants (ablation, WIR_GA.md s.8): configs/wir_ga.yaml `variants`, label for the CSV column `variant`

EXPECTED_VARIANTS = {"full": {}, "no_anchor": {"anchor": "none"}, "no_prefer": {"prefer_changed": False},
                     "no_impact": {"impact_weight": [1, 1]}, "no_memory": {"memory_frac": 0.0},
                     "no_warm": {"warm_start": False}, "no_revert": {"revert_prob": 0.0}, "b3_like": ALL_OFF}


def test_variant_names_and_overrides_match_the_ablation_table():
    assert variant_names() == list(EXPECTED_VARIANTS)  # "full" first, order as in the table
    for name, expected in EXPECTED_VARIANTS.items():
        assert variant_overrides(name) == expected
    with pytest.raises(KeyError):
        variant_overrides("nope")


def test_variant_names_are_valid_csv_labels():
    """Each name is one safe folder name, so run_experiment can write it to `variant` and use it as a folder."""
    from src.experiments.run import check_variant
    for name in variant_names():
        assert VARIANT_NAME.fullmatch(name)
        check_variant("sensitivity", name, variant_overrides(name) or {"full": True})  # must not raise


def test_variants_are_not_algorithm_parameters():
    """The `variants` table is not part of the config the algorithm sees, and its keys are real parameters."""
    base = WIRGA.default_config()
    assert "variants" not in base
    for name in variant_names():
        assert set(variant_overrides(name)) <= set(base)


@pytest.mark.parametrize("name", list(EXPECTED_VARIANTS))
def test_variant_config_differs_from_full_only_in_its_keys(name):
    full, cfg = variant_config("full"), variant_config(name)
    assert full == WIRGA.default_config()
    assert {k for k in cfg if cfg[k] != full[k]} <= set(EXPECTED_VARIANTS[name])
    assert all(cfg[k] == v for k, v in EXPECTED_VARIANTS[name].items())
    cfg["pop_size"] = -1  # a fresh dict: editing it must not change the defaults
    assert variant_config("full")["pop_size"] != -1


def test_wir_variant_builds_a_labelled_algorithm():
    algo = wir_variant("no_prefer", seed=5)
    assert isinstance(algo, WIRGA) and algo.variant == "no_prefer" and not algo.prefer_changed
    assert algo.seed == 5 and wir_variant("full").variant == "full"
    assert wir().variant == "full"  # a plain WIR-GA is the full variant
    with pytest.raises(KeyError):
        wir_variant("nope")


def test_b3_like_variant_is_b3():
    """The all-off variant equals B3 (T5), now reached by name."""
    net, dem, p, old, cands = _scenario(lam=1.0)
    a = wir_variant("b3_like", seed=3).solve(net, dem, old, 0.0, p, cands)
    b = get_algorithm("ga_scratch", seed=3).solve(net, dem, old, 0.0, p, cands)
    assert a.solution == b.solution and a.n_evals == b.n_evals


@pytest.mark.parametrize("name", list(EXPECTED_VARIANTS))
def test_every_named_variant_runs_feasible(name):
    net, dem, p, old, cands = _scenario(lam=1.0)
    r = wir_variant(name, seed=1).solve(net, dem, old, 0.3, p, cands)
    assert evaluate(net, dem, r.solution, old, p).feasible and r.trace


def test_variant_flows_through_the_runner_config():
    """algorithm_config turns a variant's overrides into the config the runner gives to the algorithm."""
    from src.experiments.run import algorithm_config
    cfg = algorithm_config("wir_ga", {"algorithm_configs": {"wir_ga": variant_overrides("no_impact")}})
    assert cfg["impact_weight"] == [1, 1] and cfg["anchor"] == "repair"
