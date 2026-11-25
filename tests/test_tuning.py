"""Tests for GA tuning helpers: grid, variant names and mean-rank scoring (src/experiments/tuning.py)."""
import csv
import math

import pytest

from src.experiments.run import FIELDS
from src.experiments.tuning import (
    _average_ranks,
    distance_to_current,
    grid_variants,
    load_tuning_meta,
    mean_ranks,
    rank_table,
    variant_name,
)


def test_variant_names_list_every_swept_value():
    assert variant_name({"pop_size": 50, "mutation_genes": 2.0, "cheap_bias": 0.5}) == "pop50_mut2_bias0.5"
    grid = grid_variants({"pop_size": [20, 50], "mutation_genes": [1.0, 4.0]})
    assert [n for n, _ in grid] == ["pop20_mut1", "pop20_mut4", "pop50_mut1", "pop50_mut4"]
    assert grid[1][1] == {"pop_size": 20, "mutation_genes": 4.0}


def test_average_ranks_share_ties():
    assert _average_ranks([3.0, 1.0, 3.0, 2.0]) == [3.5, 1.0, 3.5, 2.0]


def test_mean_ranks_skip_incomplete_scenarios():
    """Ranks, not raw gaps: a huge gap on one scenario counts as much as a tiny one elsewhere."""
    gaps = {("a",): {"x": 1.0, "y": 2.0}, ("b",): {"x": 900.0, "y": 100.0}, ("c",): {"x": 0.0, "y": 0.0},
            ("d",): {"x": 5.0}}  # y missing on d: d is skipped
    ranks, used, skipped = mean_ranks(gaps, ["x", "y"])
    assert (used, skipped) == (3, 1)
    assert ranks == {"x": pytest.approx((1 + 2 + 1.5) / 3), "y": pytest.approx((2 + 1 + 1.5) / 3)}


def test_distance_to_current_breaks_ties():
    cur = {"pop_size": 50, "mutation_genes": 2.0}
    assert distance_to_current(cur, cur) == 0.0
    assert distance_to_current({"pop_size": 100, "mutation_genes": 2.0}, cur) == pytest.approx(math.log(2))


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def test_rank_table_reads_run_folder(tmp_path):
    """Two variants, two scenarios; per scenario the mean gap over events decides the rank."""
    grid = {"pop_size": [20, 50]}
    ratios = {"pop20": {0: [1.10, 1.30], 1: [1.0, 1.0]}, "pop50": {0: [1.05, 1.05], 1: [1.0, 1.0]}}
    for v, by_seed in ratios.items():
        for seed, rs in by_seed.items():
            rows = [{"dataset": "sndlib", "instance": "polska", "severity": "medium", "seed": seed, "t": t,
                     "algorithm": "ga_scratch", "ratio": r} for t, r in enumerate(rs, 1)]
            rows.append({**rows[0], "algorithm": "greedy", "ratio": 9.0})  # other algorithms are ignored
            _write(tmp_path / v / "sndlib" / "polska" / f"medium_seed{seed}.csv", rows)
    table = rank_table(tmp_path, grid, "ga_scratch", {"pop_size": 50})
    assert [r["variant"] for r in table] == ["pop50", "pop20"]  # seed 0: pop50 better; seed 1: tie
    assert table[0]["mean_rank"] == pytest.approx(1.25) and table[1]["mean_rank"] == pytest.approx(1.75)
    assert table[1]["mean_gap_pct"] == pytest.approx((20.0 + 0.0) / 2) and table[0]["n_scenarios"] == 2


def test_rank_table_skips_short_scenarios_and_refuses_empty_runs(tmp_path):
    """A scenario counts only if every variant has a row per event; no complete scenario is an error."""
    grid = {"pop_size": [20, 50]}
    base = {"dataset": "sndlib", "instance": "polska", "severity": "medium", "algorithm": "ga_scratch"}
    by_variant = {"pop20": {0: [1.1, 1.2], 1: [1.0], 3: [1.0]}, "pop50": {0: [1.2, 1.2], 1: [1.0, 1.0], 3: [1.1]}}
    for v, by_seed in by_variant.items():
        for seed, rs in by_seed.items():
            _write(tmp_path / v / "sndlib" / "polska" / f"medium_seed{seed}.csv",
                   [{**base, "seed": seed, "t": t, "ratio": r} for t, r in enumerate(rs, 1)])
    expected = {("sndlib", "polska", "medium", s): 2 for s in range(4)}
    table = rank_table(tmp_path, grid, "ga_scratch", {"pop_size": 50}, expected)
    # seed 0 complete; seed 1 short for pop20; seed 2 never ran; seed 3 short for both (same count, still cut)
    assert table[0]["variant"] == "pop20" and table[0]["n_scenarios"] == 1
    assert table[0]["n_incomplete"] == 2 and table[0]["n_missing"] == 1
    with pytest.raises(ValueError, match="nothing to rank"):
        rank_table(tmp_path / "empty", grid, "ga_scratch", {"pop_size": 50})


def test_load_tuning_meta_uses_the_run_snapshot(tmp_path):
    """Re-scoring reads the grid and ga.yaml saved with the run, and event counts from the scenario files."""
    import yaml

    from src.core.utils import load_config
    from src.events.store import load_scenario, scenario_path
    tcfg = {"algorithm": "ga_scratch", "grid": {"pop_size": [7, 9]}, "severity": "medium", "n_seeds": 2,
            "first_seed": 0, "lam_mult": 1.0}
    ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
    meta = {"tuning_config": tcfg, "networks": {"sndlib": ["polska"]},
            "configs": {"ga.yaml": {"pop_size": 9}, "events.yaml": ev_cfg, "uav.yaml": uav_cfg}}
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta))
    got_t, got_ga, expected = load_tuning_meta(tmp_path)
    assert got_t == tcfg and got_ga == {"pop_size": 9}
    n = len(load_scenario(scenario_path(ev_cfg, "sndlib", "polska", "medium", 0, uav_cfg["rho"])).events)
    assert set(expected) == {("sndlib", "polska", "medium", 0), ("sndlib", "polska", "medium", 1)}
    assert expected[("sndlib", "polska", "medium", 0)] == n > 0


def test_distance_to_current_handles_names_and_bools():
    """B5's order is a name: 0 if it matches the current value, 1 if not; bools count the same way."""
    cur = {"order": "largest", "make_room": True}
    assert distance_to_current(cur, cur) == 0.0
    assert distance_to_current({"order": "random", "make_room": True}, cur) == 1.0
    assert distance_to_current({"order": "random", "make_room": False}, cur) == 2.0


def test_load_tuning_meta_reads_the_tuned_algorithms_config(tmp_path):
    """With algorithm_config (B5 grid) the tie-break values come from that file's snapshot (over ga.yaml)."""
    import yaml

    from src.core.utils import load_config
    tcfg = {"algorithm": "repair_ls", "algorithm_config": "repair_ls.yaml", "grid": {"order": ["largest", "random"]},
            "severity": "medium", "n_seeds": 1, "first_seed": 0, "lam_mult": 1.0}
    meta = {"tuning_config": tcfg, "networks": {"sndlib": ["polska"]},
            "configs": {"ga.yaml": {"pop_size": 9}, "repair_ls.yaml": {"order": "largest"},
                        "events.yaml": load_config("configs/events.yaml"), "uav.yaml": load_config("configs/uav.yaml")}}
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta))
    _, got, _ = load_tuning_meta(tmp_path)
    assert got == {"pop_size": 9, "order": "largest"}
    assert [n for n, _ in grid_variants(tcfg["grid"])] == ["orderlargest", "orderrandom"]


# ---- WIR-GA grid: impact_weight (a list) x memory_frac (can be 0), configs/tuning_wir_ga.yaml

WIR_GRID = {"impact_weight": [[1, 1], [4, 2], [16, 4]], "memory_frac": [0.0, 0.3, 0.6]}


def test_wir_grid_variant_names_are_folder_names():
    from src.experiments.run import VARIANT_NAME
    grid = grid_variants(WIR_GRID)
    names = [n for n, _ in grid]
    assert len(names) == 9 and len(set(names)) == 9 and all(VARIANT_NAME.fullmatch(n) for n in names)
    assert names[0] == "iw1-1_mem0" and names[-1] == "iw16-4_mem0.6"
    assert grid[4][1] == {"impact_weight": [4, 2], "memory_frac": 0.3}


def test_distance_to_current_handles_lists_and_zeros():
    cur = {"impact_weight": [16, 4], "memory_frac": 0.3}
    assert distance_to_current(cur, cur) == 0.0
    d_mem0 = distance_to_current({"impact_weight": [16, 4], "memory_frac": 0.0}, cur)
    assert math.isfinite(d_mem0) and d_mem0 > 0  # log(0) must not blow up
    near = distance_to_current({"impact_weight": [4, 2], "memory_frac": 0.3}, cur)
    far = distance_to_current({"impact_weight": [1, 1], "memory_frac": 0.3}, cur)
    assert 0 < near < far


def test_load_tuning_meta_merges_the_algorithm_config(tmp_path):
    """For WIR-GA the `current` values are ga.yaml plus the snapshot of wir_ga.yaml (its own parameters win)."""
    import yaml

    from src.core.utils import load_config
    tcfg = {"algorithm": "wir_ga", "grid": WIR_GRID, "severity": "medium", "n_seeds": 1, "first_seed": 0,
            "lam_mult": 1.0}
    ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
    meta = {"tuning_config": tcfg, "networks": {"sndlib": ["polska"]},
            "configs": {"ga.yaml": {"pop_size": 9, "memory_frac": -1}, "wir_ga.yaml": {"memory_frac": 0.3},
                        "events.yaml": ev_cfg, "uav.yaml": uav_cfg}}
    (tmp_path / "run_meta.yaml").write_text(yaml.safe_dump(meta))
    _, current, _ = load_tuning_meta(tmp_path)
    assert current == {"pop_size": 9, "memory_frac": 0.3}


def test_rank_table_with_list_valued_grid(tmp_path):
    grid = {"impact_weight": [[1, 1], [16, 4]]}
    for v, ratio in {"iw1-1": 1.2, "iw16-4": 1.1}.items():
        rows = [{"dataset": "sndlib", "instance": "polska", "severity": "medium", "seed": 0, "t": 1,
                 "algorithm": "wir_ga", "ratio": ratio}]
        _write(tmp_path / v / "sndlib" / "polska" / "medium_seed0.csv", rows)
    table = rank_table(tmp_path, grid, "wir_ga", {"impact_weight": [16, 4]})
    assert table[0]["variant"] == "iw16-4" and table[0]["impact_weight"] == [16, 4]
