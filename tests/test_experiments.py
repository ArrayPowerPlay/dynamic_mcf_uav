"""Tests for the experiment runner (src/experiments/run.py) on a tiny generated scenario."""
from dataclasses import replace

import yaml

from src.core.evaluate import default_params
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.run import FIELDS, TRACE_FIELDS, build_scenario_instance, run_scenario
from tests.dummy_algo import _Cheapest  # noqa: F401  (registers "_test_cheapest")


def test_run_scenario_one_row_per_event_and_algorithm(tmp_path):
    """Rows cover every (event, algorithm); runtime excludes the shared path-set time (D24)."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 2, "scenario_dir": str(tmp_path)}
    uav_cfg = load_config("configs/uav.yaml")
    net, dem = build_scenario_instance("sndlib", "abilene", uav_cfg, 0)
    params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
    sc = generate_scenario(net, dem, "medium", 0, ev_cfg, dataset="sndlib", params=params)
    meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": 0}
    save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, "sndlib", "abilene", "medium", 0, uav_cfg["rho"]))
    cfg = {**load_config("configs/experiments.yaml"), "time_limit": 2.0, "initial_time_limit": 5.0,
           "algorithms": ["_test_cheapest"], "initial_algorithm": "_test_cheapest"}
    trace_rows: list[dict] = []
    rows = run_scenario("sndlib", "abilene", "medium", 0, cfg, ev_cfg, {}, {}, trace_rows)
    assert len(rows) == len(sc.events) and set(rows[0]) == set(FIELDS)
    assert {r["algorithm"] for r in rows} == {"_test_cheapest"}
    assert all(r["path_set_time"] > 0 and r["n_evals"] == 1 for r in rows)
    assert all(r["n_flows"] == len(dem) for r in rows)
    assert all(r["t_feas"] is None or r["t_feas"] >= 0 for r in rows)
    # anytime trace: at least one point per (event, algorithm), times non-decreasing and objective improving
    assert trace_rows and set(trace_rows[0]) == set(TRACE_FIELDS)
    for t in range(1, len(sc.events) + 1):
        pts = [r for r in trace_rows if r["t"] == t]
        assert pts and all(a["time"] <= b["time"] and a["objective"] > b["objective"] for a, b in zip(pts, pts[1:]))


def _fake_scenario(calls: list, fail_on: tuple | None = None):
    """Stand-in for run_scenario: records the scenario, optionally raises on one to simulate an interruption."""
    def fake(dataset, instance, severity, seed, cfg, ev_cfg, initial, cache, trace_rows=None):
        if (severity, seed) == fail_on:
            raise KeyboardInterrupt
        calls.append((severity, seed))
        trace_rows.append({k: 0 for k in TRACE_FIELDS})
        return [{**{k: 0 for k in FIELDS}, "severity": severity, "seed": seed}]
    return fake


def test_resume_skips_finished_scenarios_and_writes_atomically(tmp_path, monkeypatch):
    """An interrupted run continues in the same folder; finished CSVs are kept, no .tmp is left behind."""
    import pytest
    import src.experiments.run as run_mod

    over = {"results_dir": str(tmp_path), "algorithms": ["_test_cheapest"]}
    grid = ("sndlib", ["abilene"], ["light", "medium"], [0, 1])
    calls: list = []
    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario(calls, fail_on=("medium", 0)))
    with pytest.raises(KeyboardInterrupt):
        run_mod.run_experiment(*grid, name="t", overrides=over, command="first")
    (run_dir,) = tmp_path.iterdir()
    done = run_dir / "sndlib" / "abilene"
    assert calls == [("light", 0), ("light", 1)]
    assert sorted(p.name for p in done.iterdir()) == ["light_seed0.csv", "light_seed0_trace.csv",
                                                       "light_seed1.csv", "light_seed1_trace.csv"]
    (done / "medium_seed0.csv.tmp").write_text("partial")  # stale temp file of an interrupted write

    calls.clear()
    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario(calls))
    assert run_mod.run_experiment(*grid, overrides=over, resume=run_dir, command="second") == run_dir
    assert calls == [("medium", 0), ("medium", 1)]
    assert not list(done.glob("*.tmp")) and len(list(done.glob("*_seed?.csv"))) == 4
    meta = yaml.safe_load((run_dir / "run_meta.yaml").read_text(encoding="utf-8"))
    assert meta["command"] == "first" and [r["command"] for r in meta["resumed"]] == ["second"]

    with pytest.raises(ValueError, match="time_limit"):  # other settings: resuming would mix two setups
        run_mod.run_experiment(*grid, overrides={**over, "time_limit": 1.0}, resume=run_dir)
