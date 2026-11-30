"""Tests of src/experiments/static_report.py: loading static runs, coverage, Gap, B3 mean +- SD, groups, LaTeX."""
from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest
import yaml

from src.experiments import static_report as sr
from src.experiments.static import STATIC_FIELDS

BOUNDS = {"small": 200, "medium": 1000}
ALGS = ["greedy", "milp", "ga_scratch"]


def _row(instance: str, algorithm: str, seed: int = 0, objective: float = 110.0, dataset: str = "sndlib",
         n_flows: int = 50, n_dropped: int = 0, overload: float = 0.0, runtime: float = 1.0) -> dict:
    r = {f: "" for f in STATIC_FIELDS}
    r.update(experiment="static", dataset=dataset, instance=instance, algorithm=algorithm, seed=seed,
             objective=objective, lp_bound=100.0, ratio=objective / 100.0, cost=objective, overload=overload,
             n_dropped=n_dropped, n_invalid=0, churn=0, lam=0.0, feasible=overload == 0, runtime=runtime,
             status="done", n_evals=1, n_flows=n_flows, n_nodes=5, n_edges=6)
    return r


def _write_run(static_dir: Path, name: str, rows: list[dict]) -> None:
    run = static_dir / name
    run.mkdir(parents=True)
    (run / "run_meta.yaml").write_text(yaml.safe_dump({"experiments_config": {"time_limit": 30.0}}))
    by: dict[Path, list[dict]] = {}
    for r in rows:
        by.setdefault(run / r["dataset"] / f"{r['instance']}.csv", []).append(r)
    for path, rs in by.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=STATIC_FIELDS)
            w.writeheader()
            w.writerows(rs)
        (path.parent / f"{path.stem}_trace.csv").write_text("ignored\n")


def _full(instance: str, dataset: str = "sndlib", n_flows: int = 50, b3=(110.0, 120.0, 130.0)) -> list[dict]:
    return ([_row(instance, "greedy", objective=150.0, dataset=dataset, n_flows=n_flows),
             _row(instance, "milp", objective=100.0, dataset=dataset, n_flows=n_flows)]
            + [_row(instance, "ga_scratch", s, objective=o, dataset=dataset, n_flows=n_flows)
               for s, o in enumerate(b3)])


def test_network_table_gap_b3_mean_sd_and_ffr(tmp_path):
    rows = _full("a") + [_row("b", "greedy", objective=300.0, n_flows=500, n_dropped=2),
                         _row("b", "milp", objective=100.5, n_flows=500)]
    rows += [_row("b", "ga_scratch", s, objective=101.0, n_flows=500) for s in range(3)]
    _write_run(tmp_path, "static_20261128_000000", rows)
    loaded, problems = sr.load_static(tmp_path)
    assert len(loaded) == 10 and problems == []                     # trace files are not read
    nets = {n["instance"]: n for n in sr.network_table(loaded, ALGS, BOUNDS)}
    a, b = nets["a"], nets["b"]
    assert a["greedy_gap"] == pytest.approx(50.0) and a["milp_gap"] == pytest.approx(0.0)
    assert a["ga_scratch_gap"] == pytest.approx(20.0) and a["ga_scratch_gap_sd"] == pytest.approx(10.0)
    assert math.isnan(a["milp_gap_sd"]) and a["ga_scratch_n"] == 3
    assert a["size"] == "small" and b["size"] == "medium"
    assert b["greedy_ffr"] == 0.0 and b["greedy_n_dropped"] == 2.0 and b["milp_ffr"] == 100.0
    groups = {(g["dataset"], g["size"]): g for g in sr.group_table(list(nets.values()), ALGS)}
    assert list(groups) == [("sndlib", "small"), ("sndlib", "medium"), ("sndlib", "all"), ("all", "all")]
    tot = groups[("all", "all")]
    assert tot["n_networks"] == 2 and tot["greedy_mean_gap"] == pytest.approx((50.0 + 200.0) / 2)
    assert tot["greedy_median_gap"] == pytest.approx(125.0) and tot["greedy_nets_with_drop"] == 1
    assert tot["greedy_ffr"] == pytest.approx(50.0)


def test_coverage_duplicate_missing_extra(tmp_path):
    _write_run(tmp_path, "static_20261128_000000", _full("a"))
    _write_run(tmp_path, "static_20261129_000000", [_row("a", "milp", objective=999.0), _row("zz", "milp")])
    rows, problems = sr.load_static(tmp_path)
    assert [(p["problem"], p["algorithm"]) for p in problems] == [("duplicate", "milp")]
    kept = next(r for r in rows if r["instance"] == "a" and r["algorithm"] == "milp")
    assert kept["run"] == "static_20261128_000000"                   # earliest run kept
    cov = sr.check_static_coverage(rows, {"sndlib": ["a", "b"]}, {"greedy": 1, "milp": 1, "ga_scratch": 5})
    got = {(p["problem"], p["instance"], p["algorithm"], p["seed"]) for p in cov}
    assert ("missing", "a", "ga_scratch", 3) in got and ("missing", "a", "ga_scratch", 4) in got
    assert ("missing", "b", "milp", 0) in got and ("extra", "zz", "milp", 0) in got
    assert not any(p["instance"] == "a" and p["algorithm"] in ("greedy", "milp") for p in cov)


def test_num_format():
    assert sr._num(-1e-13) == "$0{,}00$" and sr._num(-0.5) == "$-0{,}50$" and sr._num(1735.18) == "$1\\,735{,}18$"
    assert sr._num(math.nan) == "--"


def test_size_class_bounds():
    assert [sr.size_class(k, BOUNDS) for k in (6, 199, 200, 999, 1000, 14311)] == \
        ["small", "small", "medium", "medium", "large", "large"]


def test_latex_tables_decimal_comma_and_escapes(tmp_path):
    rows = _full("a") + _full("Belnet2004#0", dataset="topology_zoo", n_flows=1500, b3=(1300.0, 1400.0, 1500.0))
    _write_run(tmp_path, "static_20261128_000000", rows)
    loaded, _ = sr.load_static(tmp_path)
    nets = sr.network_table(loaded, ALGS, BOUNDS)
    tex = sr.latex_tables(sr.group_table(nets, ALGS), nets, ALGS, {"greedy": "B1", "milp": "MILP",
                                                                   "ga_scratch": "B3"}, "ga_scratch")
    assert "\\label{tab:static-summary}" in tex and "\\label{tab:static-detail}" in tex
    assert "\\texttt{Belnet2004\\#0}" in tex and "$1\\,300{,}00$ $\\pm$ $100{,}00$" in tex
    assert "$50{,}00$" in tex and "Topology Zoo & lớn" in tex
    assert tex.count("\\begin{tabular}") == tex.count("\\end{tabular}") == 2
