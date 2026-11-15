"""Tests for GA tuning helpers: grid, variant names and mean-rank scoring (src/experiments/tuning.py)."""
import csv
import math

import pytest

from src.experiments.run import FIELDS
from src.experiments.tuning import (_average_ranks, distance_to_current, grid_variants, mean_ranks, rank_table,
                                    variant_name)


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
