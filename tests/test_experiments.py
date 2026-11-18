"""Tests for the experiment runner (src/experiments/run.py) on a tiny generated scenario."""
import itertools
from dataclasses import replace

import pytest

from src.core.evaluate import default_params
from src.core.network import Solution
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.initial import initial_path, save_initial
from src.experiments.run import (
    FIELDS,
    TRACE_FIELDS,
    build_scenario_instance,
    run_scenario,
)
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
           "algorithms": ["_test_cheapest"], "initial_algorithm": "_test_cheapest",
           "initial_dir": str(tmp_path / "initial")}  # never write a test S_0 into data/initial
    trace_rows: list[dict] = []
    rows = run_scenario("sndlib", "abilene", "medium", 0, cfg, ev_cfg, {}, {}, trace_rows)
    assert len(rows) == len(sc.events) and set(rows[0]) == set(FIELDS)
    assert {r["algorithm"] for r in rows} == {"_test_cheapest"}
    assert all(r["path_set_time"] > 0 and r["n_evals"] == 1 for r in rows)
    assert all(r["lp_path_time"] > 0 for r in rows)  # D37: the LP paths are rebuilt at every event, timed apart
    rows_yen = run_scenario("sndlib", "abilene", "medium", 0, {**cfg, "lp_paths": False}, ev_cfg, {}, {}, [])
    assert all(r["lp_path_time"] == 0 for r in rows_yen)  # Yen-only variant (D38)
    assert all(r["n_flows"] == len(dem) for r in rows)
    assert all(r["t_feas"] is None or r["t_feas"] >= 0 for r in rows)
    # anytime trace: at least one point per (event, algorithm), times non-decreasing and objective improving
    assert trace_rows and set(trace_rows[0]) == set(TRACE_FIELDS)
    for t in range(1, len(sc.events) + 1):
        pts = [r for r in trace_rows if r["t"] == t]
        assert pts and all(a["time"] <= b["time"] and a["objective"] > b["objective"] for a, b in itertools.pairwise(pts))


def test_run_scenario_initial_solution_disk_caching(tmp_path):
    """If S_0 is missing, run_scenario computes and saves it to initial_dir; if present, it loads it."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 1, "scenario_dir": str(tmp_path / "scenarios")}
    uav_cfg = load_config("configs/uav.yaml")
    init_dir = tmp_path / "initial"
    net, dem = build_scenario_instance("sndlib", "abilene", uav_cfg, 0)
    params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
    sc = generate_scenario(net, dem, "light", 0, ev_cfg, dataset="sndlib", params=params)
    meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": 0}
    save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, "sndlib", "abilene", "light", 0, uav_cfg["rho"]))

    cfg = {
        **load_config("configs/experiments.yaml"),
        "time_limit": 2.0,
        "initial_time_limit": 5.0,
        "algorithms": ["_test_cheapest"],
        "initial_algorithm": "_test_cheapest",
        "initial_dir": str(init_dir),
    }

    # Step 1: initial_dir has no S_0 file -> run_scenario computes and writes it
    s0_file = initial_path("sndlib", "abilene", uav_cfg["rho"], initial_dir=init_dir)
    assert not s0_file.exists()
    initial_cache: dict = {}
    rows1 = run_scenario("sndlib", "abilene", "light", 0, cfg, ev_cfg, initial_cache, {})
    assert len(rows1) == 1
    assert s0_file.exists()
    assert "abilene" in initial_cache

    # Step 2: Next run reloads existing file from disk
    initial_cache2: dict = {}
    rows2 = run_scenario("sndlib", "abilene", "light", 0, cfg, ev_cfg, initial_cache2, {})
    assert len(rows2) == 1
    assert initial_cache2["abilene"].paths == initial_cache["abilene"].paths


def test_run_scenario_initial_solution_validation_error(tmp_path):
    """If S_0 file exists on disk but has mismatched metadata, run_scenario raises ValueError."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 1, "scenario_dir": str(tmp_path / "scenarios")}
    uav_cfg = load_config("configs/uav.yaml")
    init_dir = tmp_path / "initial"
    net, dem = build_scenario_instance("sndlib", "abilene", uav_cfg, 0)
    params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
    sc = generate_scenario(net, dem, "light", 0, ev_cfg, dataset="sndlib", params=params)
    meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": 0}
    save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, "sndlib", "abilene", "light", 0, uav_cfg["rho"]))

    cfg = {
        **load_config("configs/experiments.yaml"),
        "algorithms": ["_test_cheapest"],
        "initial_dir": str(init_dir),
    }

    s0_file = initial_path("sndlib", "abilene", uav_cfg["rho"], initial_dir=init_dir)
    # Save a corrupt / mismatched S_0 (e.g. wrong number of flows)
    save_initial(Solution(((0, 1),)), s0_file, {"rho": uav_cfg["rho"], "k_paths": 10})

    with pytest.raises(ValueError, match="expected .* demands, but file has 1"):
        run_scenario("sndlib", "abilene", "light", 0, cfg, ev_cfg, {}, {})


def _small_run(tmp_path, **kwargs):
    """run_experiment on one stored abilene scenario with the fast test algorithm; results and S_0 in tmp_path."""
    from src.experiments.run import run_experiment
    overrides = {"algorithms": ["_test_cheapest"], "initial_algorithm": "_test_cheapest", "time_limit": 2.0,
                 "initial_time_limit": 5.0, "results_dir": str(tmp_path / "results"),
                 "initial_dir": str(tmp_path / "initial"), **kwargs.pop("overrides", {})}
    return run_experiment("sndlib", ["abilene"], ["medium"], [0], name="t", overrides=overrides, **kwargs)


def _rows(path):
    import csv
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def test_run_experiment_main_layout_meta_and_lambda(tmp_path):
    """results/main/<run>/<dataset>/<instance>/... (no variant level), run_meta.yaml, lam = lam_mult * cbar."""
    import yaml
    run = _small_run(tmp_path, overrides={"lam_mult": 2.0})
    assert run.parent == tmp_path / "results" / "main" and run.name.startswith("t_")
    rows = _rows(run / "sndlib" / "abilene" / "medium_seed0.csv")
    trace = _rows(run / "sndlib" / "abilene" / "medium_seed0_trace.csv")
    assert rows and set(rows[0]) == set(FIELDS) and trace and set(trace[0]) == set(TRACE_FIELDS)
    assert all(r["experiment"] == "main" and r["variant"] == "" and r["variant_params"] == "" for r in rows)
    assert all(float(r["cbar"]) > 0 and float(r["lam"]) == pytest.approx(2.0 * float(r["cbar"])) for r in rows)
    meta = yaml.safe_load((run / "run_meta.yaml").read_text())
    assert meta["experiment"] == "main" and meta["lam_mult"] == 2.0 and "git_commit" in meta
    assert "experiments.yaml" in meta["configs"] and meta["experiments_config"]["algorithms"] == ["_test_cheapest"]


def test_run_experiment_variants_share_one_run(tmp_path):
    """Tuning: a variant level under one run folder, swept parameters as JSON in every row."""
    import json
    run = _small_run(tmp_path, experiment="tuning", variant="pop20", variant_params={"pop_size": 20})
    again = _small_run(tmp_path, experiment="tuning", variant="pop50", variant_params={"pop_size": 50}, run_dir=run)
    assert again == run and run.parent == tmp_path / "results" / "tuning"
    for v, size in (("pop20", 20), ("pop50", 50)):
        rows = _rows(run / v / "sndlib" / "abilene" / "medium_seed0.csv")
        assert all(r["experiment"] == "tuning" and r["variant"] == v for r in rows)
        assert json.loads(rows[0]["variant_params"]) == {"pop_size": size}
    with pytest.raises(FileExistsError):  # never overwrite a finished scenario
        _small_run(tmp_path, experiment="tuning", variant="pop20", variant_params={"pop_size": 20}, run_dir=run)


def test_run_experiment_checks_variant_and_old_lam_key(tmp_path):
    with pytest.raises(ValueError, match="needs variant"):
        _small_run(tmp_path, experiment="tuning")
    with pytest.raises(ValueError, match="takes no variant"):
        _small_run(tmp_path, experiment="main", variant="x")
    with pytest.raises(ValueError, match="lam_mult"):
        _small_run(tmp_path, overrides={"lam": 0.0})


def test_check_variant_rejects_unsafe_or_unlabelled_variants():
    """Variant = one folder name inside the run; variant experiments must say what they swept."""
    from src.experiments.run import check_variant
    check_variant("tuning", "pop20_mut1", {"pop_size": 20})
    check_variant("main", None, None)
    for bad in ("../main", "/abs", "a/b", "..", ".hidden", ""):
        with pytest.raises(ValueError):
            check_variant("tuning", bad, {"pop_size": 20})
    with pytest.raises(ValueError, match="needs variant_params"):
        check_variant("sensitivity", "rho0.6", None)
    with pytest.raises(ValueError, match="must be one of"):
        check_variant("bogus", None, None)


def test_existing_run_dir_must_be_the_same_experiment(tmp_path):
    run = _small_run(tmp_path, experiment="tuning", variant="pop20", variant_params={"pop_size": 20})
    with pytest.raises(ValueError, match="is a 'tuning' run"):
        _small_run(tmp_path, experiment="scalability", run_dir=run)


def test_k_paths_reaches_s0_and_every_candidate_set(tmp_path, monkeypatch):
    """A k_paths override must change the Yen sets the algorithms search, not only the S_0 file name."""
    import src.experiments.run as run_mod
    seen = []
    build, update = run_mod.build_candidates, run_mod.update_candidates

    def spy_build(*a, **kw):
        seen.append(kw.get("k_paths"))
        return build(*a, **kw)

    def spy_update(*a, **kw):
        seen.append(kw.get("k_paths"))
        return update(*a, **kw)

    monkeypatch.setattr(run_mod, "build_candidates", spy_build)
    monkeypatch.setattr(run_mod, "update_candidates", spy_update)
    run = _small_run(tmp_path, overrides={"k_paths": 3})
    assert seen and set(seen) == {3}
    assert (tmp_path / "initial" / "rho0.4_k3_lp" / "sndlib" / "abilene.json").exists()
    assert (run / "sndlib" / "abilene" / "medium_seed0.csv").exists()


def test_algorithm_config_overrides_are_merged_and_checked():
    from src.algorithms.ga_scratch import GAScratch
    from src.experiments.run import algorithm_config
    assert algorithm_config("ga_scratch", {}) is None
    merged = algorithm_config("ga_scratch", {"algorithm_configs": {"ga_scratch": {"pop_size": 20}}})
    assert merged == {**GAScratch.default_config(), "pop_size": 20}
    with pytest.raises(KeyError, match="unknown parameter"):
        algorithm_config("ga_scratch", {"algorithm_configs": {"ga_scratch": {"pop": 20}}})


def _fake_scenario(calls: list, fail_on: tuple | None = None):
    """Stand-in for run_scenario: records the scenario, optionally raises on one to simulate an interruption."""
    def fake(dataset, instance, severity, seed, cfg, ev_cfg, initial, cache, trace_rows=None):
        if (severity, seed) == fail_on:
            raise KeyboardInterrupt
        calls.append((severity, seed))
        trace_rows.append({k: 0 for k in TRACE_FIELDS})
        return [{**{k: 0 for k in FIELDS}, "severity": severity, "seed": seed}]
    return fake


def _grid_run(tmp_path, **kwargs):
    """run_experiment over 2 severities x 2 seeds of abilene (run_scenario is monkeypatched by the caller)."""
    from src.experiments.run import run_experiment
    overrides = {"algorithms": ["_test_cheapest"], "results_dir": str(tmp_path / "results"),
                 **kwargs.pop("overrides", {})}
    return run_experiment("sndlib", ["abilene"], ["light", "medium"], [0, 1], name="t", overrides=overrides,
                          **kwargs)


def test_resume_skips_finished_scenarios_and_writes_atomically(tmp_path, monkeypatch):
    """An interrupted run continues in the same folder; finished CSVs are kept, no .tmp is left behind."""
    import yaml

    import src.experiments.run as run_mod

    calls: list = []
    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario(calls, fail_on=("medium", 0)))
    with pytest.raises(KeyboardInterrupt):
        _grid_run(tmp_path)
    (run_dir,) = (tmp_path / "results" / "main").iterdir()
    done = run_dir / "sndlib" / "abilene"
    assert calls == [("light", 0), ("light", 1)]
    assert sorted(p.name for p in done.iterdir()) == ["light_seed0.csv", "light_seed0_trace.csv",
                                                       "light_seed1.csv", "light_seed1_trace.csv"]
    (done / "medium_seed0.csv.tmp").write_text("partial")  # stale temp file of an interrupted write

    calls.clear()
    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario(calls))
    assert _grid_run(tmp_path, run_dir=run_dir, resume=True) == run_dir
    assert calls == [("medium", 0), ("medium", 1)]  # finished scenarios were not run again
    assert not list(done.glob("*.tmp")) and len(list(done.glob("*_seed?.csv"))) == 4
    meta = yaml.safe_load((run_dir / "run_meta.yaml").read_text(encoding="utf-8"))
    assert len(meta["resumed"]) == 1 and {"time", "command", "git_commit"} <= set(meta["resumed"][0])


def test_resume_refuses_other_settings_and_bad_use(tmp_path, monkeypatch):
    """Rows of two setups must not share a folder; resume needs a run folder; variants are not resumable."""
    import yaml

    import src.experiments.run as run_mod

    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario([]))
    run_dir = _grid_run(tmp_path)
    with pytest.raises(ValueError, match="experiments_config.time_limit"):
        _grid_run(tmp_path, overrides={"time_limit": 1.0}, run_dir=run_dir, resume=True)
    meta_path = run_dir / "run_meta.yaml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    meta["configs"]["events.yaml"]["n_events"] = 99  # a config file changed since the first run
    meta_path.write_text(yaml.safe_dump(meta), encoding="utf-8")
    with pytest.raises(ValueError, match="configs/events.yaml"):
        _grid_run(tmp_path, run_dir=run_dir, resume=True)
    with pytest.raises(ValueError, match="needs the run folder"):
        _grid_run(tmp_path, resume=True)
    with pytest.raises(FileNotFoundError, match="no run_meta.yaml"):
        _grid_run(tmp_path, run_dir=tmp_path, resume=True)
    tuning = _grid_run(tmp_path, experiment="tuning", variant="v", variant_params={"a": 1})
    with pytest.raises(ValueError, match="not supported"):
        _grid_run(tmp_path, experiment="tuning", variant="w", variant_params={"a": 2}, run_dir=tuning, resume=True)


def test_existing_scenario_without_resume_is_an_error_before_any_work(tmp_path, monkeypatch):
    """Never overwrite: a finished scenario stops a normal run before it spends time on it."""
    import src.experiments.run as run_mod

    calls: list = []
    monkeypatch.setattr(run_mod, "run_scenario", _fake_scenario(calls))
    run_dir = _grid_run(tmp_path)
    calls.clear()
    with pytest.raises(FileExistsError, match="--resume"):
        _grid_run(tmp_path, run_dir=run_dir)
    assert calls == []
