"""Tests for the scalability levels `<network>@K<k>` (instances.py, S_0 fallback, runner defaults; task 17, D23).

Levels are built on abilene (132 flows) so the tests are fast; brain is only needed by scripts/make_scenarios.py.
"""
import csv
import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from src.algorithms.base import Algorithm, register
from src.core.evaluate import default_params
from src.core.network import Solution
from src.core.split import split_of
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.initial import compute_initial, initial_path, save_initial
from src.experiments.instances import (
    build_named_instance,
    parse_level,
    scalability_names,
)
from src.experiments.run import FIELDS, run_experiment
from tests.dummy_algo import _Cheapest  # noqa: F401  (registers "_test_cheapest")

ROOT = Path(__file__).resolve().parents[1]
UAV = load_config("configs/uav.yaml")


@register("_test_dropper")
class _Dropper(Algorithm):
    """Test algorithm: drops every flow (feasible by `evaluate`, but never a full S_0)."""

    def _solve(self, network, demands, old_solution, time_limit, params, candidates):
        sol = Solution(tuple(None for _ in demands))
        self.score(sol)
        return sol


@register("_test_invalid")
class _Invalid(Algorithm):
    """Test algorithm: gives every flow the one-edge path (0,), which is not a src->dst path (infeasible)."""

    def _solve(self, network, demands, old_solution, time_limit, params, candidates):
        sol = Solution(tuple((0,) for _ in demands))
        self.score(sol)
        return sol


def test_config_lists_the_five_brain_levels():
    assert scalability_names() == ["brain@K1000", "brain@K2000", "brain@K4000", "brain@K8000", "brain@K14311"]
    assert parse_level("brain@K1000") == ("brain", 1000)
    assert parse_level("Arnes#2") is None and parse_level("brain@K0") is None and parse_level("brain@Kx") is None


def test_levels_are_excluded_like_their_network_and_not_listed():
    from src.experiments.instances import list_instances
    assert all(split_of("sndlib", n) == "excluded" for n in scalability_names())
    assert split_of("sndlib", "abilene@K50") == split_of("sndlib", "abilene")
    assert not [n for n in list_instances("sndlib") if "@K" in n]  # "all instances" never includes a level


def test_level_keeps_k_flows_nested_and_is_named_after_itself():
    small, big = (build_named_instance("sndlib", f"abilene@K{k}", UAV, 0) for k in (40, 90))
    full = build_named_instance("sndlib", "abilene", UAV, 0)
    assert (small[0].name, len(small[1]), len(big[1]), len(full[1])) == ("abilene@K40", 40, 90, 132)
    ids = [{d.id for d in dem} for dem in (small[1], big[1], full[1])]
    assert ids[0] < ids[1] < ids[2]  # nested: the 40 flows are among the 90, which are among all 132
    again = build_named_instance("sndlib", "abilene@K40", UAV, 0)[1]
    assert [d.id for d in again] == [d.id for d in small[1]]  # same seed, same flows
    other = build_named_instance("sndlib", "abilene@K40", UAV, 1)[1]
    assert {d.id for d in other} != ids[0]  # another seed, another subset
    assert len(build_named_instance("sndlib", "abilene@K500", UAV, 0)[1]) == 132  # k above the flow count: all of them


def test_every_level_is_calibrated_to_rho():
    """Each level carries its own flows at load level rho (fullest link rho under the best splittable routing)."""
    from src.core.uav import min_max_utilization
    for k in (40, 90):
        net, dem = build_named_instance("sndlib", f"abilene@K{k}", UAV, 0)
        assert min_max_utilization(net, dem) == pytest.approx(UAV["rho"], rel=1e-6)


def test_initial_solution_falls_back_only_when_the_first_one_is_infeasible(tmp_path):
    """B1 replaces S_0 only if the first solution has an invalid path or an overload; dropped flows alone keep it."""
    net, dem = build_named_instance("sndlib", "abilene@K40", UAV, 0)
    params = default_params(net, dem)
    sol, meta = compute_initial(net, dem, "_test_invalid", 5.0, params, instance="abilene@K40",
                                fallback_algo="greedy")
    assert meta["algorithm"] == "greedy" and meta["fallback_from"] == "_test_invalid"
    assert meta["first_feasible"] is False and meta["feasible"] and meta["n_dropped"] == 0
    assert all(p is not None for p in sol.paths)
    _, kept = compute_initial(net, dem, "greedy", 5.0, params, fallback_algo="greedy")
    assert "fallback_from" not in kept and kept["algorithm"] == "greedy"  # first one was already feasible
    _, dropped = compute_initial(net, dem, "_test_dropper", 5.0, params, fallback_algo="greedy")
    assert dropped["algorithm"] == "_test_dropper" and dropped["n_dropped"] == 40  # feasible but drops: kept
    assert dropped["feasible"] and "fallback_from" not in dropped
    _, none = compute_initial(net, dem, "_test_invalid", 5.0, params)  # no fallback asked: kept as is
    assert none["algorithm"] == "_test_invalid" and not none["feasible"] and "fallback_from" not in none


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_run_experiment_script_defaults_to_the_levels_and_medium(monkeypatch):
    """`--experiment scalability --machine m` runs the five levels at medium with that machine's seed."""
    mod, calls = _script("run_experiment"), []
    monkeypatch.setattr(mod, "run_experiment", lambda *a, **k: calls.append(a) or Path("fake"))
    monkeypatch.setattr(sys, "argv", ["run_experiment.py", "--dataset", "sndlib", "--experiment", "scalability",
                                      "--machine", "3"])
    mod.main()
    _, instances, severities, seeds = calls[0][:4]
    assert instances == scalability_names() and list(severities) == ["medium"] and list(seeds) == [2]
    assert calls[0][5]["algorithms"] == load_config("configs/scalability.yaml")["algorithms"]  # default: the 6, no B1
    assert "greedy" not in calls[0][5]["algorithms"]
    monkeypatch.setattr(sys, "argv", ["run_experiment.py", "--dataset", "topology_zoo", "--experiment",
                                      "scalability", "--machine", "1"])
    with pytest.raises(SystemExit):
        mod.main()


def test_scalability_run_writes_path_set_time_under_the_level_folder(tmp_path, monkeypatch):
    """results/scalability/<run>/sndlib/<level>/medium_seed0.csv, with path_set_time > 0 in every row."""
    ev_cfg = {**load_config("configs/events.yaml"), "n_events": 2, "scenario_dir": str(tmp_path / "scenarios")}
    net, dem = build_named_instance("sndlib", "abilene@K40", UAV, 0)
    sc = generate_scenario(net, dem, "medium", 0, ev_cfg, dataset="sndlib",
                           params=default_params(net, dem, factor=ev_cfg["penalty_factor"]))
    save_scenario(replace(sc, meta={"events_config": ev_cfg, "uav_config": UAV, "instance_seed": 0}),
                  scenario_path(ev_cfg, "sndlib", "abilene@K40", "medium", 0, UAV["rho"]))
    import src.experiments.run as run_mod
    real = run_mod.load_config
    monkeypatch.setattr(run_mod, "load_config", lambda p: ev_cfg if str(p).endswith("events.yaml") else real(p))
    overrides = {"algorithms": ["_test_cheapest"], "time_limit": 2.0, "results_dir": str(tmp_path / "results"),
                 "initial_dir": str(tmp_path / "initial")}
    with pytest.raises(FileNotFoundError, match="make_initial_solutions.py --scalability"):
        run_experiment("sndlib", ["abilene@K40"], ["medium"], [0], name="s", experiment="scalability",
                       overrides=overrides)  # a level's S_0 is built once and shared: never computed on the fly
    s0, meta = compute_initial(net, dem, "greedy", 5.0, instance="abilene@K40")
    save_initial(s0, initial_path("sndlib", "abilene@K40", UAV["rho"], initial_dir=tmp_path / "initial"), meta)
    run = run_experiment("sndlib", ["abilene@K40"], ["medium"], [0], name="s", experiment="scalability",
                         overrides=overrides)
    assert run.parent == tmp_path / "results" / "scalability"
    with open(run / "sndlib" / "abilene@K40" / "medium_seed0.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and set(rows[0]) == set(FIELDS) and all(r["experiment"] == "scalability" for r in rows)
    assert all(r["variant"] == "" and int(r["n_flows"]) == 40 for r in rows)
    assert all(float(r["path_set_time"]) > 0 for r in rows)
