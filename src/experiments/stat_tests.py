"""Statistical tests of docs/evaluation/STATISTICAL_TESTING_PLAN.md on a block table Y[b, a] (lower is better).

- Friedman with a permutation p-value (labels shuffled within each block), chi-square p reported alongside (4.1);
- Wilcoxon signed-rank, Pratt zero handling, permutation p over sign flips: exact when the number of non-zero
  differences is small, Monte Carlo otherwise (4.2);
- sign test (4.3), Holm adjustment (4.4), rank-biserial correlation and bootstrap CI of the median difference (4.5).
Every random step takes a numpy Generator, so a fixed seed reproduces the p-values.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np
from scipy import stats

CHUNK = 4096  # permutations per vectorised batch


def friedman_statistic(ranks: np.ndarray) -> float:
    """Friedman chi-square with the tie correction (as scipy.stats.friedmanchisquare) from within-block ranks."""
    n, k = ranks.shape
    chi2 = 12.0 / (n * k * (k + 1)) * float((ranks.sum(axis=0) ** 2).sum()) - 3.0 * n * (k + 1)
    ties = sum(float((c ** 3 - c).sum()) for c in (np.unique(r, return_counts=True)[1] for r in ranks))
    corr = 1.0 - ties / (n * k * (k * k - 1))
    return chi2 / corr if corr > 0 else 0.0


def friedman_perm(y: np.ndarray, n_perm: int, rng: np.random.Generator) -> dict[str, Any]:
    """Friedman test on Y (blocks x algorithms): statistic, permutation p, chi-square p, mean rank per algorithm.

    Permuting labels within a block keeps that block's tie pattern, so the tie correction is the same for every
    permutation and the statistic is a monotone function of the sum of squared rank sums; that sum is compared.
    Every algorithm equal in every block: p = 1 by convention.
    """
    n, k = y.shape
    if n < 2 or k < 2:
        raise ValueError(f"Friedman needs at least 2 blocks and 2 algorithms, got {n} x {k}")
    ranks = stats.rankdata(y, axis=1)
    mean_ranks = ranks.mean(axis=0)
    if all(len(set(row)) == 1 for row in y):
        return {"n_blocks": n, "k": k, "statistic": 0.0, "p_perm": 1.0, "p_chi2": 1.0, "n_perm": n_perm,
                "mean_ranks": mean_ranks}
    observed = float((ranks.sum(axis=0) ** 2).sum())
    hits, done = 0, 0
    while done < n_perm:
        b = min(CHUNK, n_perm - done)
        order = np.argsort(rng.random((b, n, k)), axis=2)
        sums = np.take_along_axis(np.broadcast_to(ranks, (b, n, k)), order, axis=2).sum(axis=1)
        hits += int(((sums ** 2).sum(axis=1) >= observed - 1e-9).sum())
        done += b
    stat = friedman_statistic(ranks)
    return {"n_blocks": n, "k": k, "statistic": stat, "p_perm": (1 + hits) / (n_perm + 1),
            "p_chi2": float(stats.chi2.sf(stat, k - 1)), "n_perm": n_perm, "mean_ranks": mean_ranks}


def wilcoxon_perm(d: np.ndarray, tol: float, n_perm: int, rng: np.random.Generator, exact_max: int = 20
                  ) -> dict[str, Any]:
    """Two-sided Wilcoxon signed-rank test of d (= Y[proposed] - Y[baseline]; d < 0 means proposed is better).

    |d| <= tol counts as a tie (0). Pratt: zeros take part in ranking, then their ranks are left out of W+ and W-.
    Null: the signs of the non-zero d are exchangeable, so p = share of sign flips with |W+ - W-| at least the
    observed one; every flip is enumerated when at most `exact_max` d are non-zero, else n_perm random flips
    (p = (1 + hits) / (n_perm + 1)). All d zero: p = 1, r = 0.
    """
    d = np.asarray(d, dtype=float)
    dt = np.where(np.abs(d) <= tol, 0.0, d)
    nz = dt != 0
    wins, losses = int((dt < 0).sum()), int((dt > 0).sum())
    base = {"n": len(d), "wins": wins, "ties": len(d) - wins - losses, "losses": losses,
            "median_d": float(np.median(d)) if len(d) else math.nan}
    if not nz.any():
        return {**base, "w_plus": 0.0, "w_minus": 0.0, "p": 1.0, "method": "all_zero", "rank_biserial": 0.0}
    ranks = stats.rankdata(np.abs(dt))[nz]
    signs = np.sign(dt[nz])
    w_plus, w_minus = float(ranks[signs > 0].sum()), float(ranks[signs < 0].sum())
    observed = abs(w_plus - w_minus) - 1e-9
    m = int(nz.sum())
    if m <= exact_max:
        hits, total = 0, 2 ** m
        for start in range(0, total, 1 << 16):
            idx = np.arange(start, min(start + (1 << 16), total))
            flips = 2.0 * ((idx[:, None] >> np.arange(m)) & 1) - 1.0  # every +-1 vector, one per integer
            hits += int((np.abs(flips @ ranks) >= observed).sum())
        p, method = hits / total, "exact"
    else:
        hits, done = 0, 0
        while done < n_perm:
            b = min(CHUNK, n_perm - done)
            flips = rng.choice((-1.0, 1.0), size=(b, m))
            hits += int((np.abs(flips @ ranks) >= observed).sum())
            done += b
        p, method = (1 + hits) / (n_perm + 1), "monte_carlo"
    return {**base, "w_plus": w_plus, "w_minus": w_minus, "p": float(p), "method": method,
            "rank_biserial": (w_plus - w_minus) / (w_plus + w_minus)}


def sign_test(wins: int, losses: int) -> float:
    """Two-sided exact sign test (ties dropped); 1 when there is no non-tied block."""
    n = wins + losses
    return float(stats.binomtest(wins, n, 0.5).pvalue) if n else 1.0


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order (one family = the whole list)."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adj, running = [0.0] * m, 0.0
    for j, i in enumerate(order):
        running = max(running, (m - j) * pvalues[i])
        adj[i] = min(1.0, running)
    return adj


def bootstrap_ci(values: np.ndarray, n_boot: int, rng: np.random.Generator, stat: Callable = np.median,
                 level: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap CI of stat(values), resampling the values (blocks) with replacement."""
    v = np.asarray(values, dtype=float)
    if len(v) == 0:
        return math.nan, math.nan
    out = np.empty(n_boot)
    for s in range(0, n_boot, CHUNK):
        b = min(CHUNK, n_boot - s)
        out[s:s + b] = stat(v[rng.integers(0, len(v), size=(b, len(v)))], axis=1)
    a = (1 - level) / 2
    return float(np.quantile(out, a)), float(np.quantile(out, 1 - a))


def compare_to_baselines(y: np.ndarray, algorithms: list[str], proposed: str, baselines: list[str], cfg: dict,
                         rng: np.random.Generator) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Friedman over every algorithm of Y, then proposed vs each baseline: one Holm family for Wilcoxon, one for
    the sign test (STATISTICAL_TESTING_PLAN.md sections 3-4). cfg: alpha, n_perm, n_boot, tie_tol, exact_max.

    The pairwise rows are always computed; `friedman_gate` says whether the plan lets them be read (Friedman
    p_perm < alpha); when it is False, `significant` is left False for every pair.
    """
    fr = friedman_perm(y, int(cfg["n_perm"]), rng)
    gate = fr["p_perm"] < cfg["alpha"]
    pi = algorithms.index(proposed)
    rows = []
    for b in baselines:
        d = y[:, pi] - y[:, algorithms.index(b)]
        w = wilcoxon_perm(d, float(cfg["tie_tol"]), int(cfg["n_perm"]), rng, int(cfg["exact_max"]))
        lo, hi = bootstrap_ci(d, int(cfg["n_boot"]), rng)
        rows.append({"proposed": proposed, "baseline": b, **w, "sign_p": sign_test(w["wins"], w["losses"]),
                     "ci_lo": lo, "ci_hi": hi})
    for key, adj_key in (("p", "holm_p"), ("sign_p", "sign_holm_p")):
        for r, a in zip(rows, holm([r[key] for r in rows])):
            r[adj_key] = a
    for r in rows:
        r["friedman_gate"] = gate
        r["significant"] = bool(gate and r["holm_p"] < cfg["alpha"])
    return fr, rows
