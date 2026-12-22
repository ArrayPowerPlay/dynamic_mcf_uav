"""Tests for the WIR-GA ablation runner (src/experiments/ablation.py, scripts/run_ablation.py, TASKS I32)."""
import csv
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.algorithms.wir_ga import variant_names, variant_overrides
from src.core.evaluate import default_params
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.ablation import ablation_instances, ablation_variants, run_variant, variant_params
from src.experiments.machines import machine_seeds
from src.experiments.run import (
    FIELDS,
    build_scenario_instance,
    check_ablation_matches,
    run_experiment,
)
from src.experiments.sensitivity import check_resume

ROOT = Path(__file__).resolve().parents[1]


def test_config_lists_every_wir_ga_variant_full_first():
    names = [n for n, _ in ablation_variants(load_config("configs/ablation.yaml"))]
    assert names == variant_names() and names[0] == "full"
    assert dict(ablation_variants(load_config("configs/ablation.yaml")))["full"] == {}


def test_bad_variant_lists_are_refused():
    with pytest.raises(KeyError, match="unknown WIR-GA variant"):
        ablation_variants({"variants": ["full", "no_such"]})
    with pytest.raises(ValueError, match="twice"):
        ablation_variants({"variants": ["full", "full"]})


def test_variant_params_are_never_empty():
    assert variant_params("full", {}) == {"wir_ga_variant": "full"}
    assert variant_params("no_memory", {"memory_frac": 0.0}) == {"wir_ga_variant": "no_memory", "memory_frac": 0.0}


def test_label_must_match_applied_overrides():
    ok = {"algorithms": ["wir_ga"], "algorithm_configs": {"wir_ga": variant_overrides("no_warm")}}
    check_ablation_matches(ok, "no_warm")
    check_ablation_matches({"algorithms": ["wir_ga"]}, "full")
    with pytest.raises(ValueError, match="does not match"):
        check_ablation_matches(ok, "no_memory")
    with pytest.raises(ValueError, match="WIR-GA only"):
        check_ablation_matches({**ok, "algorithms": ["wir_ga", "repair"]}, "no_warm")
    with pytest.raises(ValueError, match="does not match"):  # run_experiment applies the same guard before any work
        run_experiment("sndlib", ["abilene"], ["medium"], [0], experiment="ablation", variant="no_warm",
                       variant_params={"wir_ga_variant": "no_warm"}, overrides={"algorithms": ["wir_ga"]})


def test_ablation_seeds_per_machine():
    assert [list(machine_seeds(m, "ablation")) for m in range(1, 6)] == [[0, 1], [2, 3], [4, 5], [6, 7], [8, 9]]


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    """One stored abilene `medium` scenario with 2 events in tmp_path; run_experiment reads it."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 2, "scenario_dir": str(tmp_path / "scenarios")}
    uav = load_config("configs/uav.yaml")
    net, dem = build_scenario_instance("sndlib", "abilene", uav, 0)
    sc = generate_scenario(net, dem, "medium", 0, ev_cfg, dataset="sndlib",
                           params=default_params(net, dem, factor=ev_cfg["penalty_factor"]))
    save_scenario(replace(sc, meta={"events_config": ev_cfg, "uav_config": uav, "instance_seed": 0}),
                  scenario_path(ev_cfg, "sndlib", "abilene", "medium", 0, uav["rho"]))
    import src.experiments.run as run_mod
    real = run_mod.load_config
    monkeypatch.setattr(run_mod, "load_config", lambda p: ev_cfg if str(p).endswith("events.yaml") else real(p))
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run_meta.yaml").write_text(yaml.safe_dump({"experiment": "ablation"}))
    shared = {"time_limit": 0.5, "initial_algorithm": "greedy", "initial_time_limit": 5.0,
              "initial_dir": str(tmp_path / "initial")}
    return run_dir, shared


def test_two_variants_run_and_are_labelled(tiny):
    """Each variant gets its own folder; every row says which variant ran and what it changed."""
    run_dir, shared = tiny
    acfg = load_config("configs/ablation.yaml")
    for name in ("full", "no_memory"):
        msg = run_variant(run_dir, "sndlib", "abilene", name, variant_overrides(name), [0], acfg, shared)
        assert "1 of 1 seeds run" in msg
        with open(run_dir / name / "sndlib" / "abilene" / "medium_seed0.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        assert rows and set(rows[0]) == set(FIELDS)
        assert all(r["experiment"] == "ablation" and r["variant"] == name and r["algorithm"] == "wir_ga" for r in rows)
        assert json.loads(rows[0]["variant_params"]) == variant_params(name, variant_overrides(name))
        assert all(float(r["lam"]) == pytest.approx(float(r["cbar"])) for r in rows)  # lambda = 1 x cbar
    with pytest.raises(FileExistsError):  # never overwrite
        run_variant(run_dir, "sndlib", "abilene", "full", {}, [0], acfg, shared)
    assert "0 of 1 seeds run" in run_variant(run_dir, "sndlib", "abilene", "full", {}, [0], acfg, shared, resume=True)


def test_resume_check_uses_the_ablation_config(tmp_path):
    acfg = load_config("configs/ablation.yaml")
    exp_cfg = {**load_config("configs/experiments.yaml"), "algorithms": ["wir_ga"]}
    meta = {"experiment": "ablation", "ablation_config": acfg, "experiments_config": exp_cfg,
            "configs": {p.name: load_config(p) for p in sorted((ROOT / "configs").glob("*.yaml"))}, "git_commit": ""}
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    check_resume(tmp_path, acfg, exp_cfg, experiment="ablation", config_key="ablation_config")
    with pytest.raises(ValueError, match="ablation_config"):
        check_resume(tmp_path, {**acfg, "n_seeds": 3}, exp_cfg, experiment="ablation", config_key="ablation_config")
    with pytest.raises(ValueError, match="not 'sensitivity'"):
        check_resume(tmp_path, acfg, exp_cfg)


def _main(monkeypatch, argv):
    spec = importlib.util.spec_from_file_location("run_ablation_script", ROOT / "scripts" / "run_ablation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(sys, "argv", ["run_ablation.py", *argv])
    return mod


def test_cli_dry_run_runs_nothing(monkeypatch, capsys):
    mod = _main(monkeypatch, ["--dry-run", "--instances", "abilene", "--machine", "4"])
    monkeypatch.setattr(mod, "new_run_dir", lambda *a, **k: pytest.fail("a dry run must not create a folder"))
    mod.main()
    out = capsys.readouterr().out
    assert "8 variants" in out and "seeds 6-7" in out and "b3_like" in out


def test_cli_rejects_manual_seeds_with_machine_and_unknown_variants(monkeypatch, capsys):
    with pytest.raises(SystemExit):
        _main(monkeypatch, ["--machine", "2", "--n-seeds", "2"]).main()
    assert "--machine" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        _main(monkeypatch, ["--variants", "no_such", "--dry-run"]).main()
    assert "unknown variant" in capsys.readouterr().err


def test_v2_config_primary_variants_and_networks():
    acfg = load_config("configs/ablation_v2.yaml")
    assert [n for n, _ in ablation_variants(acfg)] == ["full", "no_warm", "no_impact", "no_prefer", "b3_like"]
    instances = ablation_instances(acfg)
    everything = ablation_instances({**acfg, "min_flows": 0})
    assert sum(map(len, everything.values())) == 68
    assert sum(map(len, instances.values())) == 42
    assert all(set(names) <= set(everything[ds]) for ds, names in instances.items())
