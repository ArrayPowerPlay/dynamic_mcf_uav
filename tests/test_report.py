"""Tests of src/experiments/report.py and plots.py: descriptive tables, tests on Y[b, a], sensitivity ΔGap."""
from __future__ import annotations

import csv
import json

import numpy as np
import pytest

from src.experiments import aggregate as ag
from src.experiments import report
from tests.stats_helpers import CFG, _row, _write_run


def _means_for_sensitivity() -> dict:
    """Two networks, base variant gap 10/20, variant 'hi' gap 13/26 for algorithm a."""
    out = {}
    for v, vals, params in (("base", (10.0, 20.0), {"rho": 0.4}), ("hi", (13.0, 26.0), {"rho": 0.8})):
        for inst, g in zip(("x", "y"), vals):
            out[("a", v, "sndlib", inst, "medium", 0)] = {"gap": g, "churn_rate": 1.0, "ffr": 100.0,
                                                          "t_feas_cap": 1.0, "variant_params": json.dumps(params)}
    return out


def test_sensitivity_delta_gap():
    rows = report.sensitivity(_means_for_sensitivity(), "base", CFG)
    hi = next(r for r in rows if r["variant"] == "hi")
    assert hi["gap"] == pytest.approx(19.5) and hi["delta_gap"] == pytest.approx(4.5)
    assert hi["delta_gap_ci_lo"] >= 3.0 and hi["delta_gap_ci_hi"] <= 6.0
    assert json.loads(hi["variant_params"]) == {"rho": 0.8}
    base = next(r for r in rows if r["variant"] == "base")
    assert base["delta_gap"] == 0.0 and base["delta_churn_rate"] == 0.0
    with pytest.raises(ValueError):
        report.sensitivity(_means_for_sensitivity(), "nope", CFG)


def test_descriptive_and_write_table(tmp_path):
    rows = [{**_row(t=t), **ag.event_metrics(_row(t=t, t_feas=t_feas), 30.0, False)}
            for t, t_feas in ((1, 0.5), (2, ""), (3, 1.5))]
    (d,) = report.descriptive(rows)
    assert d["n_events"] == 3 and d["n_scenarios"] == 1
    assert d["reach_rate"] == pytest.approx(200 / 3) and d["median_t_feas"] == 1.0
    assert d["mean_t_feas_cap"] == pytest.approx((0.5 + 30 + 1.5) / 3)
    path = report.write_table(tmp_path / "s" / "d.csv", [d])
    assert next(csv.DictReader(path.open()))["median_t_1pct"] == ""   # nan -> empty
    with pytest.raises(FileExistsError):
        report.write_table(path, [d])                                # never overwrite


def test_tests_end_to_end_on_fake_runs(tmp_path):
    rows = []
    for inst in ("x", "y", "z", "w", "v", "u"):
        for seed in (0, 1):
            for alg, obj in (("p", 105.0), ("b1", 120.0), ("b2", 130.0)):
                rows.append(_row(instance=inst, seed=seed, algorithm=alg, objective=obj + seed + ord(inst) % 3))
    _write_run(tmp_path, "r_20261101_000000", rows)
    res = ag.load_results(tmp_path)
    means = ag.scenario_means(ag.with_metrics(res, []))
    fr, pairs, blocks, tables = report.tests(means, ["p", "b1", "b2"], "p", ["b1", "b2"], CFG)
    assert [f["metric"] for f in fr] == list(report.TESTED)
    gap = next(f for f in fr if f["metric"] == "gap")
    assert gap["n_blocks"] == 6 and gap["rank_p"] == 1.0
    assert all(p["wins"] == 6 for p in pairs if p["metric"] == "gap")
    assert len(blocks) == 6 * len(report.TESTED) and tables["gap"][1].shape == (6, 3)


def test_figures_are_written(tmp_path):
    from src.experiments import plots
    y = np.arange(12.0).reshape(4, 3)
    assert plots.block_boxplot(tmp_path / "b.png", y, ["p", "b1", "b2"], "gap").stat().st_size > 0
    assert plots.diff_histograms(tmp_path / "d.png", y, ["p", "b1", "b2"], "p", ["b1", "b2"], "gap").is_file()
    sens = report.sensitivity(_means_for_sensitivity(), "base", CFG)
    out = plots.sensitivity_plots(tmp_path / "sens", sens, "base", ["gap"])
    assert [p.name for p in out] == ["sens_rho_gap.png"]


def test_ablation_rows_and_tests_on_fake_runs(tmp_path):
    """Variants of wir_ga become the compared units: reference 'full' beats 'no_x' on every network."""
    rows = []
    for inst in ("x", "y", "z", "w", "v", "u"):
        for seed in (0, 1):
            for variant, obj in (("full", 105.0), ("no_x", 112.0), ("b3_like", 120.0)):
                rows.append(_row(experiment="ablation", instance=inst, seed=seed, algorithm="wir_ga", variant=variant,
                                 objective=obj + seed + ord(inst) % 3))
    _write_run(tmp_path, "abl_20261101_000000", rows)
    res = ag.load_results(tmp_path)
    metric_rows = report.ablation_rows(ag.with_metrics(res, ["wir_ga"]))
    assert {r["algorithm"] for r in metric_rows} == {"full", "no_x", "b3_like"} and {r["variant"] for r in metric_rows} == {""}
    means = ag.scenario_means(metric_rows)
    fr, pairs, _, tables = report.tests(means, ["full", "no_x", "b3_like"], "full", ["no_x", "b3_like"], CFG,
                                             ("gap", "churn_rate"))
    assert [f["metric"] for f in fr] == ["gap", "churn_rate"] and fr[0]["n_blocks"] == 6
    gap = {p["baseline"]: p for p in pairs if p["metric"] == "gap"}
    assert gap["no_x"]["median_d"] < 0 and gap["no_x"]["wins"] == 6 and gap["b3_like"]["wins"] == 6
    assert tables["gap"][1].shape == (6, 3)
