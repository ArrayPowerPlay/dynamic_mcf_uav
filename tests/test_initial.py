"""Tests for initial solution management and storage (src/experiments/initial.py)."""
import hashlib
import json
from pathlib import Path

import pytest

from src.core.evaluate import default_params, evaluate
from src.core.network import Demand, Solution
from src.experiments.initial import (
    compute_initial,
    get_or_compute_initial,
    initial_folder,
    initial_path,
    load_initial,
    save_initial,
)
from tests.test_core import square


def test_initial_path_layout(tmp_path):
    p1 = initial_path("sndlib", "abilene", 0.4, k_paths=10, root=tmp_path, lp_paths=False)
    assert p1 == tmp_path / "data" / "initial" / "rho0.4" / "sndlib" / "abilene.json"

    p2 = initial_path("topology_zoo", "Arnes#2", 0.6, k_paths=5, root=tmp_path, lp_paths=False)
    assert p2 == tmp_path / "data" / "initial" / "rho0.6_k5" / "topology_zoo" / "Arnes#2.json"

    # D37: S_0 made on the Yen + LP set has its own folder; the config default (lp_paths: true) picks it
    p3 = initial_path("sndlib", "abilene", 0.4, root=tmp_path, lp_paths=True)
    assert p3 == tmp_path / "data" / "initial" / "rho0.4_lp" / "sndlib" / "abilene.json"
    assert initial_path("sndlib", "abilene", 0.4, root=tmp_path) == p3
    assert initial_folder(0.6, 5, True) == "rho0.6_k5_lp"


def test_load_initial_checks_lp_paths_and_treats_old_files_as_plain_yen(tmp_path):
    p = tmp_path / "s0.json"
    save_initial(Solution(((0,),)), p, {"rho": 0.4, "k_paths": 10})  # old file: no lp_paths key
    load_initial(p, expected_lp_paths=False)
    with pytest.raises(ValueError, match="lp_paths"):
        load_initial(p, expected_lp_paths=True)
    save_initial(Solution(((0,),)), p, {"rho": 0.4, "k_paths": 10, "lp_paths": True})
    load_initial(p, expected_lp_paths=True)
    with pytest.raises(ValueError, match="lp_paths"):
        load_initial(p, expected_lp_paths=False)


def test_save_and_load_initial_roundtrip(tmp_path):
    sol = Solution(((0, 1), None, (3, 2)))
    meta = {
        "dataset": "test",
        "instance": "test_inst",
        "rho": 0.4,
        "k_paths": 10,
        "algorithm": "milp",
        "objective": 123.45,
    }
    file_path = tmp_path / "data" / "initial" / "rho0.4" / "test" / "test_inst.json"
    save_initial(sol, file_path, meta)

    loaded_sol, loaded_meta = load_initial(file_path, expected_demands=3, expected_rho=0.4)
    assert loaded_sol.paths == sol.paths
    assert loaded_meta["algorithm"] == "milp"
    assert loaded_meta["rho"] == 0.4
    assert loaded_meta["objective"] == pytest.approx(123.45)


def test_save_initial_deterministic_byte_for_byte(tmp_path):
    """Running save twice with same content produces identical files with same SHA256."""
    sol = Solution(((0, 1), None, (3, 2)))
    meta = {
        "dataset": "test",
        "instance": "test_inst",
        "rho": 0.4,
        "k_paths": 10,
        "algorithm": "milp",
        "objective": 123.45,
    }
    p1 = tmp_path / "f1.json"
    p2 = tmp_path / "f2.json"
    save_initial(sol, p1, meta)
    save_initial(sol, p2, meta)

    h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
    h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
    assert h1 == h2
    assert p1.read_bytes() == p2.read_bytes()


def test_load_initial_validation_errors(tmp_path):
    sol = Solution(((0, 1), None))
    meta = {"rho": 0.4, "k_paths": 10}
    p = tmp_path / "bad.json"
    save_initial(sol, p, meta)

    with pytest.raises(ValueError, match="expected 5 demands"):
        load_initial(p, expected_demands=5)

    with pytest.raises(ValueError, match="expected rho=0.8"):
        load_initial(p, expected_rho=0.8)

    with pytest.raises(ValueError, match="expected k_paths=5"):
        load_initial(p, expected_k_paths=5)


def test_get_or_compute_initial(tmp_path):
    uav_cfg = {"rho": 0.4, "uav_speed": 15.0}
    ev_cfg = {"penalty_factor": 10.0}
    sol1, meta1 = get_or_compute_initial(
        "sndlib", "abilene", uav_cfg, ev_cfg, initial_algo="_test_cheapest",
        time_limit=5.0, initial_dir=tmp_path
    )
    p = tmp_path / "rho0.4_lp" / "sndlib" / "abilene.json"
    assert p.exists() and meta1["lp_paths"] is True
    assert len(sol1.paths) > 0

    # Call again, should load from file directly without error
    sol2, meta2 = get_or_compute_initial(
        "sndlib", "abilene", uav_cfg, ev_cfg, initial_algo="_test_cheapest",
        time_limit=5.0, initial_dir=tmp_path
    )
    assert sol2.paths == sol1.paths
    assert meta2["algorithm"] == "_test_cheapest"


def test_compute_initial_on_square_network():
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    sol, meta = compute_initial(net, dem, initial_algo="milp", time_limit=10.0,
                                dataset="test", instance="square", rho=0.4)
    assert len(sol.paths) == 2
    assert meta["feasible"] is True
    assert meta["algorithm"] == "milp"
    assert meta["n_dropped"] == 0

