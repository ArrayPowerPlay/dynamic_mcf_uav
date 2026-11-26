"""Tests of src/experiments/stat_tests.py: Friedman, Wilcoxon (Pratt, permutation), sign test, Holm, bootstrap."""
from __future__ import annotations

import numpy as np
import pytest
from scipy import stats

from src.experiments import stat_tests as st
from tests.stats_helpers import CFG


def test_friedman_statistic_matches_scipy_with_ties():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 4, size=(15, 4)).astype(float)
    ranks = stats.rankdata(y, axis=1)
    assert st.friedman_statistic(ranks) == pytest.approx(stats.friedmanchisquare(*y.T).statistic)


def test_friedman_perm_detects_effect_and_is_reproducible():
    rng = np.random.default_rng(2)
    y = rng.normal(size=(30, 4)) + np.array([0.0, 0.0, 0.0, 1.5])
    a = st.friedman_perm(y, 999, np.random.default_rng(0))
    b = st.friedman_perm(y, 999, np.random.default_rng(0))
    assert a["p_perm"] == b["p_perm"] == pytest.approx(1 / 1000)
    assert a["mean_ranks"][3] == max(a["mean_ranks"])
    null = st.friedman_perm(rng.normal(size=(30, 4)), 999, np.random.default_rng(0))
    assert null["p_perm"] > 0.01 and abs(null["p_perm"] - null["p_chi2"]) < 0.1
    assert st.friedman_perm(np.ones((5, 3)), 99, rng)["p_perm"] == 1.0


def test_wilcoxon_exact_matches_scipy_without_ties():
    d = np.array([-2.1, -0.4, 1.3, -3.7, -0.9, 0.6, -1.8, -2.6, 0.2, -1.1])
    w = st.wilcoxon_perm(d, 1e-9, 999, np.random.default_rng(0))
    assert w["method"] == "exact"
    assert w["p"] == pytest.approx(stats.wilcoxon(d, method="exact").pvalue)
    mc = st.wilcoxon_perm(d, 1e-9, 20000, np.random.default_rng(0), exact_max=0)
    assert mc["method"] == "monte_carlo" and mc["p"] == pytest.approx(w["p"], abs=0.01)


def test_wilcoxon_rank_biserial_example_and_zeros():
    w = st.wilcoxon_perm(np.array([-5.0, -3.0, -1.0, 2.0]), 1e-9, 99, np.random.default_rng(0))
    assert w["rank_biserial"] == pytest.approx(-0.6)                 # STATISTICAL_TESTING_PLAN.md 4.5 b
    assert (w["wins"], w["ties"], w["losses"]) == (3, 0, 1)
    z = st.wilcoxon_perm(np.array([0.0, 1e-12, -1e-12]), 1e-9, 99, np.random.default_rng(0))
    assert z["p"] == 1.0 and z["rank_biserial"] == 0.0 and z["ties"] == 3
    pratt = st.wilcoxon_perm(np.array([0.0, -1.0, -2.0, 3.0]), 1e-9, 99, np.random.default_rng(0))
    assert (pratt["w_minus"], pratt["w_plus"]) == (5.0, 4.0)        # zero takes rank 1, then is left out


def test_holm_matches_plan_example():
    adj = st.holm([0.03, 0.0004, 0.2, 0.012, 0.003])
    assert adj == pytest.approx([0.06, 0.002, 0.2, 0.036, 0.012])


def test_sign_test_and_bootstrap():
    assert st.sign_test(0, 0) == 1.0
    assert st.sign_test(10, 0) == pytest.approx(2 * 0.5 ** 10)
    v = np.arange(20.0)
    lo, hi = st.bootstrap_ci(v, 2000, np.random.default_rng(0))
    assert lo < np.median(v) < hi
    assert (lo, hi) == st.bootstrap_ci(v, 2000, np.random.default_rng(0))


def test_compare_to_baselines_gate_and_holm_family():
    rng = np.random.default_rng(3)
    y = np.column_stack([rng.normal(0, 1, 25), rng.normal(2, 1, 25), rng.normal(0, 1, 25)])
    fr, rows = st.compare_to_baselines(y, ["p", "b1", "b2"], "p", ["b1", "b2"], CFG, np.random.default_rng(0))
    assert fr["p_perm"] < 0.05 and all(r["friedman_gate"] for r in rows)
    b1 = next(r for r in rows if r["baseline"] == "b1")
    assert b1["significant"] and b1["median_d"] < 0 and b1["ci_hi"] < 0
    assert sorted(r["holm_p"] for r in rows) == pytest.approx(st.holm(sorted(r["p"] for r in rows)))
    _, flat = st.compare_to_baselines(np.ones((10, 3)), ["p", "b1", "b2"], "p", ["b1", "b2"], CFG,
                                      np.random.default_rng(0))
    assert not any(r["significant"] or r["friedman_gate"] for r in flat)
