"""Tests for the static Phase 1 table (src/experiments/static.py, scripts/run_static.py, configs/static.yaml; I30)."""
import csv
import json
import shutil
from pathlib import Path

import pytest

from src.core.evaluate import EvalParams
from src.core.lp import solve_lp_bound
from src.core.utils import load_config
from src.events.store import load_scenario, scenario_path
from src.experiments.instances import build_named_instance
from src.experiments.run import TRACE_FIELDS
from src.experiments.static import (
    STATIC_FIELDS,
    check_algorithms,
    run_static_network,
    static_lp_bound,
    static_rows,
)
from tests.dummy_algo import _Cheapest  # noqa: F401  (registers "_test_cheapest")

NET = ("sndlib", "abilene")  # small network with stored scenarios (sensitivity set; any split works here)


def _cfg(**kw) -> dict:
    """configs/static.yaml with test overrides."""
    return {**load_config("configs/static.yaml"), **kw}


def test_config_matches_the_design():
    """DECISION_LOG.md section 66: B1, MILP, B3 from scratch, B3 5 seeds, the Phase 2 budget, test split."""
    cfg = load_config("configs/static.yaml")
    assert cfg["algorithms"] == ["greedy", "milp", "ga_scratch"]
    assert cfg["n_seeds"] == {"greedy": 1, "milp": 1, "ga_scratch": 5}
    assert cfg["time_limit"] == load_config("configs/experiments.yaml")["time_limit"]
    assert cfg["split"] == "test"
    check_algorithms(cfg)


def test_warm_start_algorithm_is_refused():
    """B2, B4, B5, WIR-GA need an old solution, which t = 0 does not have."""
    for algo in ("repair", "milp_old", "repair_ls", "wir_ga"):
        with pytest.raises(ValueError, match="old solution"):
            check_algorithms(_cfg(algorithms=[algo]))


def test_lp_bound_recomputed_matches_stored_scenarios():
    """lp_bounds[0] read from the scenario files equals the LP of core/lp.py solved again on G_0."""
    ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
    rho = float(uav_cfg["rho"])
    sc = load_scenario(scenario_path(ev_cfg, *NET, "medium", 0, rho))
    net0, dem = build_named_instance(*NET, uav_cfg, sc.meta["instance_seed"])
    lp = solve_lp_bound(net0, dem, EvalParams(0.0, sc.drop_penalty, sc.overload_penalty))
    stored = static_lp_bound(*NET, rho, ev_cfg)
    assert lp.objective == pytest.approx(stored, rel=1e-6)


def test_lp_bound_disagreement_between_scenario_files_raises(tmp_path):
    """Two scenario files of one network with different lp_bounds[0] stop the run."""
    ev_cfg = load_config("configs/events.yaml")
    rho = float(load_config("configs/uav.yaml")["rho"])
    src = scenario_path(ev_cfg, *NET, "medium", 0, rho)
    tmp_cfg = {**ev_cfg, "scenario_dir": str(tmp_path)}
    dst = scenario_path(tmp_cfg, *NET, "medium", 0, rho)
    dst.parent.mkdir(parents=True)
    shutil.copy(src, dst)
    assert static_lp_bound(*NET, rho, tmp_cfg) == pytest.approx(load_scenario(src).lp_bounds[0])
    doc = json.loads(src.read_text())
    doc["lp_bounds"][0] *= 1.01
    dst.with_name("heavy_seed0.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="differs"):
        static_lp_bound(*NET, rho, tmp_cfg)


def test_static_rows_solve_t0_from_scratch():
    """One row per (algorithm, seed); no churn; every objective at or above the LP bound; MILP not worse than B1."""
    cfg = _cfg(algorithms=["greedy", "milp", "ga_scratch"], n_seeds={"ga_scratch": 2}, time_limit=2.0)
    rows, traces = static_rows(*NET, cfg)
    assert [(r["algorithm"], r["seed"]) for r in rows] == [("greedy", 0), ("milp", 0), ("ga_scratch", 0),
                                                            ("ga_scratch", 1)]
    ev_cfg = load_config("configs/events.yaml")
    lb = static_lp_bound(*NET, float(load_config("configs/uav.yaml")["rho"]), ev_cfg)
    for r in rows:
        assert set(r) == set(STATIC_FIELDS)
        assert r["lp_bound"] == lb and r["churn"] == 0 and r["lam"] == 0.0
        assert r["objective"] >= lb * (1 - 1e-7)
        assert r["runtime"] <= 2.0 + 5.0  # budget plus slack (HiGHS presolve, GA's last generation)
        assert r["path_set_time"] > 0 and r["n_flows"] > 0
    by = {(r["algorithm"], r["seed"]): r for r in rows}
    assert by[("milp", 0)]["objective"] <= by[("greedy", 0)]["objective"] * (1 + 1e-9)
    assert traces and all(set(t) == set(TRACE_FIELDS) and t["t"] == 0 for t in traces)


def test_run_static_network_writes_once_and_resumes(tmp_path: Path):
    """The CSV and its trace are written; a second run refuses to overwrite, --resume skips the network."""
    cfg = _cfg(algorithms=["_test_cheapest"], n_seeds={}, time_limit=1.0)
    msg = run_static_network(tmp_path, *NET, cfg)
    out = tmp_path / NET[0] / f"{NET[1]}.csv"
    assert "1 rows" in msg and out.exists() and out.with_name(f"{NET[1]}_trace.csv").exists()
    with out.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1 and list(rows[0]) == STATIC_FIELDS and rows[0]["experiment"] == "static"
    with pytest.raises(FileExistsError):
        run_static_network(tmp_path, *NET, cfg)
    assert "skipped" in run_static_network(tmp_path, *NET, cfg, resume=True)
