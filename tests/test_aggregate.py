"""Tests of src/experiments/aggregate.py: merging runs, coverage (missing, duplicate, ...), per-event metrics."""
from __future__ import annotations

import math

import pytest

from src.core.evaluate import EvalParams, evaluate
from src.core.network import Solution
from src.core.paths import candidate_paths
from src.core.utils import load_config
from src.events.store import load_scenario, scenario_path
from src.experiments import aggregate as ag
from src.experiments.run import build_scenario_instance
from tests.stats_helpers import _row, _write_run


def test_load_merges_runs_and_reports_duplicates(tmp_path):
    _write_run(tmp_path, "m1_20261101_000000", [_row(seed=0), _row(seed=0, algorithm="b")])
    _write_run(tmp_path, "m2_20261102_000000", [_row(seed=1), _row(seed=0, objective=999.0)])
    (tmp_path / "analysis_20261103_000000" / "summary").mkdir(parents=True)  # no run_meta: skipped
    res = ag.load_results(tmp_path)
    assert {(r["algorithm"], int(r["seed"])) for r in res.rows} == {("a", 0), ("b", 0), ("a", 1)}
    assert len(res.rows) == 3                                       # traces are not read
    dup = ("a", "", "sndlib", "abilene", "medium", 0)
    assert list(res.duplicates) == [dup]
    kept = next(r for r in res.rows if ag.unit_of(r) == dup)
    assert kept["run"] == "m1_20261101_000000" and float(kept["objective"]) == 110.0   # earliest run kept
    assert [p["problem"] for p in res.problems] == ["duplicate"]


def test_runs_sorted_by_timestamp_not_prefix(tmp_path):
    _write_run(tmp_path, "zz_20261101_000000", [_row()])
    _write_run(tmp_path, "aa_20261105_000000", [_row()])
    assert [p.name for p in ag.find_runs(tmp_path)] == ["zz_20261101_000000", "aa_20261105_000000"]
    with pytest.raises(FileNotFoundError):
        ag.find_runs(tmp_path, ["nope"])


def test_check_coverage_missing_incomplete_extra():
    rows = [_row(t=1), _row(t=2), _row(seed=1, t=1), _row(seed=7, t=1)]
    expected = {("sndlib", "abilene", "medium", 0): 2, ("sndlib", "abilene", "medium", 1): 2,
                ("sndlib", "abilene", "medium", 2): 3, ("sndlib", "abilene", "medium", 3): 0}
    probs = {(p["problem"], p["seed"]) for p in ag.check_coverage(rows, expected, ["a"])}
    assert probs == {("incomplete", 1), ("missing", 2), ("extra", 7)}   # 0-event scenario: nothing expected


def test_expected_scenarios_reads_event_counts():
    ev = load_config("configs/events.yaml")
    exp = ag.expected_scenarios("tuning", 0.4, ["medium"], [0], ev, datasets=["sndlib"])
    assert ("sndlib", "polska", "medium", 0) in exp and len(exp) == 4
    assert all(0 <= n <= ev["n_events"] for n in exp.values())


def test_event_metrics_gap_excludes_churn_penalty_and_caps_t_feas():
    r = _row(objective=110.0 + 3 * 4.0, churn=3, lam=4.0, t_feas="", n_dropped=1, t_1pct=2.0)
    m = ag.event_metrics(r, t_max=30.0, anytime=True)
    assert m["gap"] == pytest.approx(10.0)                  # (122 - 12) / 100 - 1
    assert m["churn_rate"] == pytest.approx(30.0)
    assert m["ffr"] == 0.0 and m["fr"] == 100.0 and m["dropped_flows"] == pytest.approx(10.0)
    assert math.isnan(m["dropped_vol"])                      # a drop but no scenario info: flagged, not guessed
    assert m["t_feas_cap"] == 30.0 and m["reached"] == 0.0   # NR -> T_max
    assert m["t_1pct"] == 2.0 and m["reached_1pct"] == 100.0
    late = ag.event_metrics(_row(t_feas=31.0), 30.0, anytime=False)
    assert late["t_feas_cap"] == 30.0 and late["reached"] == 0.0 and math.isnan(late["t_1pct"])
    assert math.isnan(ag.event_metrics(_row(lp_bound=0.0), 30.0, False)["gap"])


def test_dropped_volume_is_backed_out_of_the_row():
    info = lambda row: (1000.0, 500.0, 50.0)                # (drop_penalty, overload_penalty, total volume)
    # objective = cost 110 + lam*churn 12 + drop_penalty * 2 (volume) + overload_penalty * 0.4
    r = _row(objective=110.0 + 12.0 + 1000.0 * 2.0 + 500.0 * 0.4, churn=3, lam=4.0, overload=0.4, n_dropped=1)
    assert ag.event_metrics(r, 30.0, False, info)["dropped_vol"] == pytest.approx(100 * 2.0 / 50.0)
    calls = []
    clean = ag.event_metrics(_row(), 30.0, False, lambda row: calls.append(row))
    assert clean["dropped_vol"] == 0.0 and not calls        # nothing dropped: the scenario is not even read
    below = _row(objective=110.0 - 1e-9, n_dropped=1)       # rounding noise below zero is cut to 0
    assert ag.event_metrics(below, 30.0, False, info)["dropped_vol"] == 0.0


def test_dropped_volume_matches_evaluate_on_a_real_instance():
    """Back-out of ag.VolumeInfo + event_metrics equals the volume evaluate() penalised (drops, churn, overload)."""
    ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
    info = ag.VolumeInfo(ev_cfg, uav_cfg, 0.4)
    key = {"dataset": "sndlib", "instance": "polska", "severity": "medium", "seed": 0, "variant_params": ""}
    drop_pen, over_pen, total = info(key)
    sc = load_scenario(scenario_path(ev_cfg, "sndlib", "polska", "medium", 0, 0.4))
    assert (drop_pen, over_pen) == (sc.drop_penalty, sc.overload_penalty) and total > 0
    net, dem = build_scenario_instance("sndlib", "polska", uav_cfg, sc.meta["instance_seed"])
    cheapest = tuple(c[0] for c in candidate_paths(net, dem, 1))
    solution = Solution(tuple(None if k < 3 else p for k, p in enumerate(cheapest)))   # 3 dropped, rest unchecked
    e = evaluate(net, dem, solution, Solution(cheapest), EvalParams(2.5, drop_pen, over_pen))
    row = _row(dataset="sndlib", instance="polska", seed=0, objective=e.objective, cost=e.cost,
               overload=e.overload, n_dropped=e.n_dropped, n_invalid=e.n_invalid, churn=e.churn, lam=2.5)
    true_share = 100 * sum(dem[k].value for k in range(3)) / sum(d.value for d in dem)
    assert e.n_dropped == 3 and e.churn == 3
    assert ag.event_metrics(row, 30.0, False, info)["dropped_vol"] == pytest.approx(true_share, rel=1e-9)


def test_bad_volumes_flags_missing_and_over_100():
    rows = [{**_row(), "dropped_vol": v} for v in (0.0, 35.0, math.nan, 120.0)]
    assert len(ag.bad_volumes(rows)) == 2


def test_bad_gaps_flags_negative_and_nan():
    rows = [{**_row(), "gap": g} for g in (5.0, -0.5, math.nan)]
    assert len(ag.bad_gaps(rows)) == 2


def test_block_table_pairs_scenarios_and_weights_severities_equally():
    means = {}
    for alg, light, heavy in (("a", [1.0, 3.0], [10.0]), ("b", [2.0, 2.0], [20.0])):
        for seed, v in enumerate(light):
            means[(alg, "", "sndlib", "x", "light", seed)] = {"gap": v}
        for seed, v in enumerate(heavy):
            means[(alg, "", "sndlib", "x", "heavy", seed)] = {"gap": v}
    means[("a", "", "sndlib", "x", "heavy", 5)] = {"gap": 99.0}       # only a has it: not paired, left out
    means[("a", "", "sndlib", "y", "light", 0)] = {"gap": 1.0}        # b has nothing on y: block dropped
    blocks, y, dropped = ag.block_table(means, ["a", "b"], "gap")
    assert blocks == [("sndlib", "x")]
    assert y.tolist() == [[(2.0 + 10.0) / 2, (2.0 + 20.0) / 2]]
    assert [d["instance"] for d in dropped] == ["y"]
