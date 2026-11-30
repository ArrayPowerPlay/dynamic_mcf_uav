"""Tests for the seed split over the team's machines (src/experiments/machines.py) and run_experiment.py --machine."""
import importlib.util
import sys
from pathlib import Path

import pytest

from src.core.utils import load_config
from src.experiments.machines import machine_seeds

ROOT = Path(__file__).resolve().parents[1]


def test_main_seeds_match_run_notes_table():
    """RUN_NOTES.md section 1: machine 1 runs 0-3, 2 runs 4-7, 3 runs 8-11, 4 runs 12-15, 5 runs 16-19."""
    got = {m: list(machine_seeds(m, "main")) for m in range(1, 6)}
    assert got == {1: [0, 1, 2, 3], 2: [4, 5, 6, 7], 3: [8, 9, 10, 11], 4: [12, 13, 14, 15], 5: [16, 17, 18, 19]}


def test_scalability_seeds_match_run_notes_table():
    assert [list(machine_seeds(m, "scalability")) for m in range(1, 6)] == [[0], [1], [2], [3], [4]]


@pytest.mark.parametrize("experiment", ["main", "scalability"])
def test_blocks_are_disjoint_and_cover_every_seed_once(experiment):
    """No seed is run twice and none is missed, so the five CSV sets merge into the full seed range."""
    cfg = load_config("configs/machines.yaml")
    seeds = [s for m in range(1, cfg["n_machines"] + 1) for s in machine_seeds(m, experiment)]
    assert len(seeds) == len(set(seeds)) == cfg["n_machines"] * cfg["seeds_per_machine"][experiment]
    assert sorted(seeds) == list(range(len(seeds)))


def test_main_gives_the_20_seeds_of_the_project():
    seeds = {s for m in range(1, 6) for s in machine_seeds(m, "main")}
    assert seeds == set(range(20))


def test_split_follows_the_given_config_not_fixed_numbers():
    cfg = {"n_machines": 3, "seeds_per_machine": {"main": 2}}
    assert [list(machine_seeds(m, "main", cfg)) for m in (1, 2, 3)] == [[0, 1], [2, 3], [4, 5]]


@pytest.mark.parametrize("machine", [0, 6, -1, 2.0, "2", None, True])
def test_bad_machine_is_rejected(machine):
    with pytest.raises(ValueError, match="machine"):
        machine_seeds(machine, "main")


def test_unknown_experiment_is_rejected():
    with pytest.raises(ValueError, match="no seed split"):
        machine_seeds(1, "tuning")


# --- command line of scripts/run_experiment.py -------------------------------------------------------------------

def _script():
    """Load scripts/run_experiment.py as a module (it is not a package)."""
    spec = importlib.util.spec_from_file_location("run_experiment_script", ROOT / "scripts" / "run_experiment.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(monkeypatch, argv):
    """Run main() with `argv`; run_experiment is replaced by a recorder. Returns the recorded call."""
    mod, calls = _script(), []
    monkeypatch.setattr(mod, "run_experiment", lambda *a, **k: calls.append((a, k)) or Path("fake_run"))
    monkeypatch.setattr(sys, "argv", ["run_experiment.py", *argv])
    mod.main()
    return calls[0]


def test_machine_selects_its_block(monkeypatch):
    args, _ = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", "2"])
    assert list(args[3]) == [4, 5, 6, 7]


def test_machine_follows_the_experiment(monkeypatch):
    args, _kwargs = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", "3",
                                       "--experiment", "scalability"])
    assert list(args[3]) == [2] and args[6] == "scalability"


def test_seeds_are_the_same_for_every_network_and_algorithm(monkeypatch):
    """The block depends on the machine only: other networks, severities and algorithms leave it unchanged."""
    a, _ = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", "5"])
    b, _ = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "polska", "france", "--severities", "heavy",
                              "--algorithms", "greedy", "repair", "--machine", "5"])
    c, _ = _run(monkeypatch, ["--dataset", "topology_zoo", "--instances", "x", "--machine", "5"])
    assert list(a[3]) == list(b[3]) == list(c[3]) == [16, 17, 18, 19]


def test_machine_with_resume_keeps_the_same_block(monkeypatch, tmp_path):
    """Resuming a machine's run recomputes the same seeds, so finished scenarios are skipped, not redone."""
    args, kwargs = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", "4",
                                      "--resume", str(tmp_path)])
    assert list(args[3]) == [12, 13, 14, 15] and kwargs["resume"] is True


@pytest.mark.parametrize("extra", [["--n-seeds", "4"], ["--first-seed", "0"], ["--n-seeds", "4", "--first-seed", "4"]])
def test_machine_cannot_be_combined_with_manual_seeds(monkeypatch, capsys, extra):
    with pytest.raises(SystemExit):
        _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", "1", *extra])
    assert "--machine" in capsys.readouterr().err


@pytest.mark.parametrize("machine", ["0", "6"])
def test_machine_out_of_range_is_an_error(monkeypatch, capsys, machine):
    with pytest.raises(SystemExit):
        _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--machine", machine])
    assert "machine must be an integer in 1..5" in capsys.readouterr().err


def test_seeds_still_required_without_machine(monkeypatch, capsys):
    with pytest.raises(SystemExit):
        _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene"])
    assert "--machine or --n-seeds" in capsys.readouterr().err


def test_manual_seed_range_is_unchanged(monkeypatch):
    """The old interface keeps working for trial runs: --n-seeds 3 --first-seed 5 -> 5, 6, 7; default start is 0."""
    args, _ = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--n-seeds", "3", "--first-seed", "5"])
    assert list(args[3]) == [5, 6, 7]
    args, _ = _run(monkeypatch, ["--dataset", "sndlib", "--instances", "abilene", "--n-seeds", "2"])
    assert list(args[3]) == [0, 1]
