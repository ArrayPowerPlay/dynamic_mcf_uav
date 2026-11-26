"""Tests for the sensitivity runner (src/experiments/sensitivity.py, scripts/run_sensitivity.py, I25)."""
import csv
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.core.evaluate import default_params
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.initial import initial_path
from src.experiments.machines import machine_seeds
from src.experiments.run import (
    FIELDS,
    build_scenario_instance,
    check_variant_matches_settings,
    effective_settings,
    run_experiment,
)
from src.experiments.sensitivity import (
    check_resume,
    initial_files,
    missing_initial,
    run_variant,
    sensitivity_variants,
    variant_name,
    variant_overrides,
)
from tests.dummy_algo import _Cheapest  # noqa: F401  (registers "_test_cheapest")

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ["rho0.4_lam1_k10", "rho0.6_lam1_k10", "rho0.8_lam1_k10", "rho0.4_lam0_k10", "rho0.4_lam0.5_k10",
            "rho0.4_lam2_k10", "rho0.4_lam1_k5", "rho0.4_lam1_k20"]  # DATA_LAYOUT.md B.5


def test_config_gives_the_eight_variants_of_the_data_layout():
    """Base once plus 2 + 3 + 2 one-factor changes, named as DATA_LAYOUT.md B.5, every other value at base."""
    variants = sensitivity_variants(load_config("configs/sensitivity.yaml"))
    assert [n for n, _ in variants] == EXPECTED
    base = variants[0][1]
    assert base == {"rho": 0.4, "lam_mult": 1.0, "k_paths": 10}
    for name, p in variants[1:]:
        assert sum(p[k] != base[k] for k in base) == 1, name  # one factor at a time
        assert variant_name(p) == name


def test_variant_checks_reject_bad_sweeps():
    cfg = load_config("configs/sensitivity.yaml")
    with pytest.raises(ValueError, match="base value"):
        sensitivity_variants({**cfg, "sweeps": {**cfg["sweeps"], "rho": [0.6, 0.8]}})
    with pytest.raises(ValueError, match="exactly"):
        sensitivity_variants({**cfg, "sweeps": {"rho": [0.4]}})
    with pytest.raises(ValueError, match="share a name"):
        sensitivity_variants({**cfg, "sweeps": {**cfg["sweeps"], "k_paths": [5, 5, 10]}})


def test_overrides_use_the_runner_keys_and_types():
    ov = variant_overrides({"rho": 0.6, "lam_mult": 2, "k_paths": 20.0})
    assert ov == {"rho": 0.6, "lam_mult": 2.0, "k_paths": 20}
    assert isinstance(ov["k_paths"], int) and isinstance(ov["lam_mult"], float)


def test_label_must_match_applied_settings():
    """The guard behind 'apply the parameters, then label': a wrong label is refused before any work."""
    cfg = {"lam_mult": 1.0}
    assert effective_settings(cfg) == {"rho": 0.4, "lam_mult": 1.0, "k_paths": 10}  # defaults of the config files
    check_variant_matches_settings({**cfg, "rho": 0.6, "k_paths": 5},
                                   {"rho": 0.6, "lam_mult": 1.0, "k_paths": 5})
    for wrong in ({"rho": 0.6}, {"lam_mult": 2.0}, {"k_paths": 5}):
        with pytest.raises(ValueError, match="does not match"):
            check_variant_matches_settings(cfg, wrong)
    with pytest.raises(ValueError, match="may only name"):
        check_variant_matches_settings(cfg, {"pop_size": 20})
    with pytest.raises(ValueError, match="does not match"):  # run_experiment applies the same guard
        run_experiment("sndlib", ["abilene"], ["medium"], [0], experiment="sensitivity", variant="rho0.6_lam1_k10",
                       variant_params={"rho": 0.6, "lam_mult": 1.0, "k_paths": 10}, overrides={"algorithms": []})


def _scenarios(tmp_path, rhos=(0.4, 0.6, 0.8), seeds=(0, 1), n_events=1):
    """Store tiny abilene `medium` scenarios of every rho in tmp_path; return (ev_cfg, scfg for the fast test algorithm)."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": n_events, "scenario_dir": str(tmp_path / "scenarios")}
    for rho in rhos:
        uav_cfg = {**load_config("configs/uav.yaml"), "rho": rho}
        net, dem = build_scenario_instance("sndlib", "abilene", uav_cfg, 0)
        params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
        for s in seeds:
            sc = generate_scenario(net, dem, "medium", s, ev_cfg, dataset="sndlib", params=params)
            meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": 0}
            save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, "sndlib", "abilene", "medium", s, rho))
    scfg = {**load_config("configs/sensitivity.yaml"), "algorithms": ["_test_cheapest"]}
    return ev_cfg, scfg


def _overrides(tmp_path, ev_cfg):
    """Settings shared by all variants of a test run: fast algorithm, S_0 and scenarios inside tmp_path."""
    return {"initial_algorithm": "_test_cheapest", "time_limit": 2.0, "initial_time_limit": 5.0,
            "results_dir": str(tmp_path / "results"), "initial_dir": str(tmp_path / "initial")}


def _run_folder(tmp_path):
    """An empty sensitivity run folder with the minimal run_meta.yaml run_experiment looks for."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run_meta.yaml").write_text(yaml.safe_dump({"experiment": "sensitivity"}))
    return run_dir


def _rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def events_in_tmp(tmp_path, monkeypatch):
    """Make run_experiment read configs/events.yaml with scenario_dir and n_events of the tiny test scenarios."""
    ev_cfg, scfg = _scenarios(tmp_path)
    import src.experiments.run as run_mod
    real = run_mod.load_config
    monkeypatch.setattr(run_mod, "load_config", lambda p: ev_cfg if str(p).endswith("events.yaml") else real(p))
    return ev_cfg, scfg


def test_eight_variants_one_network_one_seed(tmp_path, events_in_tmp):
    """The trial of I25: 1 network x 8 variants x 1 seed -> 8 variant folders, each row labelled with what ran."""
    ev_cfg, scfg = events_in_tmp
    variants = sensitivity_variants(scfg)
    ov = _overrides(tmp_path, ev_cfg)
    run_dir = _run_folder(tmp_path)
    for name, params in variants:
        run_variant(run_dir, "sndlib", "abilene", name, params, [0], scfg, ov)
    assert sorted(p.name for p in run_dir.iterdir() if p.is_dir()) == sorted(EXPECTED)
    for name, params in variants:
        rows = _rows(run_dir / name / "sndlib" / "abilene" / "medium_seed0.csv")
        assert rows and set(rows[0]) == set(FIELDS)
        assert all(r["experiment"] == "sensitivity" and r["variant"] == name for r in rows)
        assert json.loads(rows[0]["variant_params"]) == params
        # lambda really is lam_mult x cbar, and S_0 was taken at this variant's own (rho, k_paths)
        assert all(float(r["lam"]) == pytest.approx(params["lam_mult"] * float(r["cbar"])) for r in rows)
        assert initial_path("sndlib", "abilene", params["rho"], k_paths=params["k_paths"],
                            initial_dir=tmp_path / "initial", lp_paths=True).exists()
    # every distinct S_0 exists exactly once: rho 0.4/0.6/0.8 at k10, plus k5 and k20 at rho 0.4
    made = sorted(p.parent.parent.name for p in (tmp_path / "initial").rglob("abilene.json"))
    assert made == sorted(["rho0.4_lp", "rho0.6_lp", "rho0.8_lp", "rho0.4_k5_lp", "rho0.4_k20_lp"])


def test_resume_skips_finished_and_checks_the_setup(tmp_path, events_in_tmp):
    ev_cfg, scfg = events_in_tmp
    name, params = sensitivity_variants(scfg)[0]
    ov = _overrides(tmp_path, ev_cfg)
    run_dir = _run_folder(tmp_path)
    assert "2 of 2 seeds run" in run_variant(run_dir, "sndlib", "abilene", name, params, [0, 1], scfg, ov)
    out = run_dir / name / "sndlib" / "abilene"
    assert sorted(p.name for p in out.glob("*_seed?.csv")) == ["medium_seed0.csv", "medium_seed1.csv"]
    with pytest.raises(FileExistsError):  # no resume: never overwrite
        run_variant(run_dir, "sndlib", "abilene", name, params, [0], scfg, ov)
    assert "0 of 2 seeds run" in run_variant(run_dir, "sndlib", "abilene", name, params, [0, 1], scfg, ov, resume=True)
    for f in ("medium_seed1.csv", "medium_seed1_trace.csv"):  # a scenario that never finished
        (out / f).unlink()
    assert "1 of 2 seeds run" in run_variant(run_dir, "sndlib", "abilene", name, params, [0, 1], scfg, ov, resume=True)


def test_check_resume_refuses_other_settings(tmp_path):
    scfg = load_config("configs/sensitivity.yaml")
    exp_cfg = {**load_config("configs/experiments.yaml"), "algorithms": scfg["algorithms"]}
    meta = {"experiment": "sensitivity", "sensitivity_config": scfg, "experiments_config": exp_cfg,
            "configs": {p.name: load_config(p) for p in sorted((ROOT / "configs").glob("*.yaml"))},
            "git_commit": ""}
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    check_resume(tmp_path, scfg, exp_cfg)
    assert len(yaml.safe_load((tmp_path / "run_meta.yaml").read_text())["resumed"]) == 1
    with pytest.raises(ValueError, match="sensitivity_config"):
        check_resume(tmp_path, {**scfg, "n_seeds": 3}, exp_cfg)
    with pytest.raises(ValueError, match="experiments_config"):
        check_resume(tmp_path, scfg, {**exp_cfg, "time_limit": 1.0})
    with pytest.raises(FileNotFoundError, match="no run_meta.yaml"):
        check_resume(tmp_path / "nowhere", scfg, exp_cfg)
    meta["experiment"] = "main"
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    with pytest.raises(ValueError, match="not 'sensitivity'"):
        check_resume(tmp_path, scfg, exp_cfg)


def test_initial_files_cover_every_rho_and_k_per_network(tmp_path):
    """S_0 per (network, rho, k_paths): 5 distinct combos of the 8 variants (rho 0.4/0.6/0.8 at k10, k5, k20)."""
    scfg = load_config("configs/sensitivity.yaml")
    exp_cfg = {"initial_dir": str(tmp_path)}
    inst = {"sndlib": ["abilene", "sun"], "topology_zoo": ["Epoch#3"]}
    files = initial_files(inst, sensitivity_variants(scfg), exp_cfg)
    assert len(files) == 3 * 5
    assert {(r, k) for _, _, r, k, _ in files} == {(0.4, 10), (0.6, 10), (0.8, 10), (0.4, 5), (0.4, 20)}
    assert len(missing_initial(inst, sensitivity_variants(scfg), exp_cfg)) == 15
    (tmp_path / "rho0.4_k5_lp" / "sndlib").mkdir(parents=True)
    (tmp_path / "rho0.4_k5_lp" / "sndlib" / "abilene.json").write_text("{}")
    assert len(missing_initial(inst, sensitivity_variants(scfg), exp_cfg)) == 14


def test_sensitivity_seeds_per_machine():
    """RUN_NOTES.md section 1: machine m runs sensitivity seeds 2(m-1) and 2(m-1)+1; together 0-9."""
    assert [list(machine_seeds(m, "sensitivity")) for m in range(1, 6)] == [[0, 1], [2, 3], [4, 5], [6, 7], [8, 9]]


# --- command line of scripts/run_sensitivity.py -------------------------------------------------------------------

def _script():
    spec = importlib.util.spec_from_file_location("run_sensitivity_script", ROOT / "scripts" / "run_sensitivity.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _main(monkeypatch, argv):
    mod = _script()
    monkeypatch.setattr(sys, "argv", ["run_sensitivity.py", *argv])
    return mod, mod.main


def test_cli_dry_run_lists_variants_and_runs_nothing(monkeypatch, capsys, tmp_path):
    mod, main = _main(monkeypatch, ["--dry-run", "--instances", "abilene", "--n-seeds", "1"])
    monkeypatch.setattr(mod, "new_run_dir", lambda *a, **k: pytest.fail("a dry run must not create a folder"))
    main()
    out = capsys.readouterr().out
    assert "8 variants" in out and "rho0.4_lam1_k20" in out and "S_0 files missing" in out


def test_cli_machine_needs_shared_s0_and_excludes_manual_seeds(monkeypatch, capsys, tmp_path):
    mod, main = _main(monkeypatch, ["--machine", "2", "--n-seeds", "2", "--instances", "abilene"])
    with pytest.raises(SystemExit):
        main()
    assert "--machine" in capsys.readouterr().err
    mod, main = _main(monkeypatch, ["--machine", "2", "--instances", "abilene"])
    monkeypatch.setattr(mod, "missing_initial", lambda *a, **k: [("sndlib", "abilene", 0.4, 5, tmp_path / "x.json")])
    monkeypatch.setattr(mod, "plan", lambda *a, **k: None)
    with pytest.raises(SystemExit, match="--prepare-initial"):
        main()


def test_cli_unknown_variant_is_an_error(monkeypatch, capsys):
    _, main = _main(monkeypatch, ["--variants", "rho0.5_lam1_k10", "--dry-run"])
    with pytest.raises(SystemExit):
        main()
    assert "unknown variant" in capsys.readouterr().err
