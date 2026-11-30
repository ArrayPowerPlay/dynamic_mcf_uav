"""Tests of the scalability analysis (I33): level table and ratios, path set table, LaTeX, figures, expected scenarios."""
from __future__ import annotations

import json
import math

import pytest

from src.experiments import aggregate as ag
from src.experiments import latex_tables as lt
from src.experiments import plots
from src.experiments import scalability_report as scr
from tests.stats_helpers import _row, _write_run

SCFG = {"dataset": "sndlib", "network": "brain", "levels": [1000, 2000, 4000], "severity": "medium", "n_seeds": 2}
LABELS = {"fast": "Fast", "slow": "Slow"}


def _rows(tmp_path, slow_reach=(True, True, True)):
    """Two algorithms over three levels: `fast` doubles its T with K, `slow` quadruples and may miss events."""
    rows = []
    for i, k in enumerate(SCFG["levels"]):
        for seed in (0, 1):
            for t, kind in ((1, "link_failure"), (2, "congestion")):
                shared = {"instance": f"brain@K{k}", "seed": seed, "t": t, "event_kind": kind,
                          "path_set_time": 2.0 * (i + 1) if kind == "link_failure" else 0.001, "lp_path_time": 0.1 * (i + 1)}
                rows.append(_row(algorithm="fast", t_feas=0.01 * 2 ** i, **shared))
                rows.append(_row(algorithm="slow", t_feas=0.1 * 4 ** i if slow_reach[i] else "",
                                 n_dropped=0 if slow_reach[i] else 3, **shared))
    _write_run(tmp_path, "scal_20261130_000000", rows)
    return ag.with_metrics(ag.load_results(tmp_path), [])


def test_level_table_ratios_and_exponent(tmp_path):
    out = scr.level_table(_rows(tmp_path), ["fast", "slow"], SCFG, 50.0)
    fast = [r for r in out if r["algorithm"] == "fast"]
    assert [r["K"] for r in fast] == [1000, 2000, 4000] and math.isnan(fast[0]["t_ratio"])
    assert fast[1]["t_ratio"] == pytest.approx(2.0) and fast[1]["k_ratio"] == 2.0 and fast[1]["exponent"] == pytest.approx(1.0)
    slow = [r for r in out if r["algorithm"] == "slow"]
    assert slow[2]["t_ratio"] == pytest.approx(4.0) and slow[2]["exponent"] == pytest.approx(2.0)
    assert slow[0]["reach_rate"] == 100.0 and slow[0]["ffr"] == 100.0 and slow[0]["median_t_feas"] == pytest.approx(0.1)


def test_ratio_skipped_when_a_level_is_mostly_not_reached(tmp_path):
    out = scr.level_table(_rows(tmp_path, slow_reach=(True, False, True)), ["slow"], SCFG, 50.0)
    assert [r["reach_rate"] for r in out] == [100.0, 0.0, 100.0] and [r["ffr"] for r in out] == [100.0, 0.0, 100.0]
    assert math.isnan(out[1]["median_t_feas"])
    assert not out[1]["ratio_valid"] and not out[2]["ratio_valid"]
    assert math.isnan(out[1]["t_ratio"]) and math.isnan(out[2]["exponent"])


def test_path_set_table_counts_each_event_once(tmp_path):
    out = scr.path_set_table(_rows(tmp_path), SCFG)
    lf = [r for r in out if r["event_kind"] == "link_failure"]
    assert [r["n_events"] for r in lf] == [2, 2, 2]                       # 2 seeds, not 2 seeds x 2 algorithms
    assert [r["median_path_set_time"] for r in lf] == [2.0, 4.0, 6.0]
    assert lf[1]["path_set_ratio"] == pytest.approx(2.0) and math.isnan(lf[0]["path_set_ratio"])
    cg = [r for r in out if r["event_kind"] == "congestion"]
    assert all(r["median_path_set_time"] == pytest.approx(0.001) for r in cg)
    assert next(r for r in out if r["K"] == 4000 and r["event_kind"] == "all")["max_path_set_time"] == 6.0


def test_tables_and_figures_render(tmp_path):
    rows = _rows(tmp_path)
    levels = scr.level_table(rows, ["fast", "slow"], SCFG, 50.0)
    paths = scr.path_set_table(rows, SCFG)
    tex = lt.scalability_tables(levels, paths, ["fast", "slow"], LABELS, [0], 5, 50.0)
    assert "Bản tạm" in tex and "$1/5$ seed: $0$" in tex and "\\label{tab:scal}" in tex and "\\label{tab:scal-path}" in tex
    assert "Slow & $0{,}100$ & $0{,}400$ & $1{,}600$" in tex and "Slow & -- & $4{,}00$ & $4{,}00$" in tex
    assert tex.count("\\begin{tabular}") == tex.count("\\end{tabular}") == 2
    figs = plots.scalability_plots(tmp_path / "fig", levels, paths, LABELS, "ts")
    assert [p.name for p in figs] == ["scal_t_feas_ts.png", "scal_ffr_ts.png", "scal_path_set_ts.png"]
    assert all(p.stat().st_size > 0 for p in figs)


def test_expected_scenarios_reads_event_counts(tmp_path):
    ev_cfg = {"scenario_dir": str(tmp_path)}
    for k, n in ((1000, 3), (2000, 4), (4000, 5)):
        for seed in (0, 1):
            p = tmp_path / "rho0.4" / "excluded" / "sndlib" / f"brain@K{k}" / f"medium_seed{seed}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"events": [{}] * n}))
    out = scr.expected_scenarios(SCFG, ev_cfg, 0.4, [0, 1])
    assert len(out) == 6 and out[("sndlib", "brain@K2000", "medium", 1)] == 4
