"""Tests for the experiment runner (src/experiments/run.py) on a tiny generated scenario."""
from dataclasses import replace

from src.core.evaluate import default_params
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.run import FIELDS, build_scenario_instance, run_scenario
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
    rows = run_scenario("sndlib", "abilene", "medium", 0, cfg, ev_cfg, {}, {})
    assert len(rows) == len(sc.events) and set(rows[0]) == set(FIELDS)
    assert {r["algorithm"] for r in rows} == {"_test_cheapest"}
    assert all(r["path_set_time"] > 0 and r["n_evals"] == 1 for r in rows)
    assert all(r["forced_churn"] + r["voluntary_churn"] == r["churn"] and r["n_flows"] == len(dem) for r in rows)
    assert all(r["t_feas"] is None or r["t_feas"] >= 0 for r in rows)
