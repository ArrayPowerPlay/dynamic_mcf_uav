"""Figures of the statistics script (matplotlib, Agg backend): written to figures/<experiment>/<run>/.

- block_<metric>.png: box plot of Y[b, a] per algorithm (one point per network);
- diff_<metric>.png: histogram of d_b = Y[proposed] - Y[baseline] per baseline, to check the symmetry Wilcoxon
  assumes (STATISTICAL_TESTING_PLAN.md 4.2);
- sens_<param>_<metric>.png: metric against the level of one swept parameter (others at the base level), mean over
  networks with its bootstrap CI (EVAL_METHODS.md section 6).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LABELS = {"gap": "Mean Gap (%)", "churn_rate": "Churn rate (%)", "t_feas_cap": "T_feas capped (s)",
          "ffr": "FFR (%)"}


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def block_boxplot(path: Path, y: np.ndarray, algorithms: list[str], metric: str) -> Path:
    """Box plot of the per-network values of each algorithm, raw points on top."""
    fig, ax = plt.subplots(figsize=(1.2 * len(algorithms) + 2, 4))
    ax.boxplot([y[:, i] for i in range(len(algorithms))], tick_labels=algorithms, showfliers=False)
    for i in range(len(algorithms)):
        ax.plot(np.full(len(y), i + 1) + np.linspace(-0.15, 0.15, len(y)), y[:, i], ".", alpha=0.4, ms=3)
    ax.set_ylabel(LABELS.get(metric, metric))
    ax.set_title(f"{LABELS.get(metric, metric)} per network ({len(y)} networks)")
    return _save(fig, path)


def diff_histograms(path: Path, y: np.ndarray, algorithms: list[str], proposed: str, baselines: list[str],
                    metric: str) -> Path:
    """One histogram of d_b per baseline (d < 0: proposed better)."""
    fig, axes = plt.subplots(1, len(baselines), figsize=(3 * len(baselines), 3), squeeze=False)
    pi = algorithms.index(proposed)
    for ax, b in zip(axes[0], baselines):
        d = y[:, pi] - y[:, algorithms.index(b)]
        ax.hist(d, bins=min(20, max(5, len(d) // 3)))
        ax.axvline(0, color="k", lw=0.8)
        ax.set_title(f"{proposed} - {b}", fontsize=9)
        ax.set_xlabel(LABELS.get(metric, metric), fontsize=8)
    return _save(fig, path)


def sensitivity_plots(fig_dir: Path, rows: list[dict[str, Any]], base_variant: str, metrics: list[str]
                      ) -> list[Path]:
    """One figure per (swept parameter, metric): levels on x, one line per algorithm with CI error bars.

    A variant belongs to parameter p when it differs from the base variant in p only (OFAT).
    """
    params = {r["variant"]: json.loads(r["variant_params"]) if r["variant_params"] else {} for r in rows}
    base = params.get(base_variant, {})
    out = []
    for p in sorted(base):
        variants = [v for v, ps in params.items() if all(ps.get(q) == base[q] for q in base if q != p) and p in ps]
        if len(variants) < 2:
            continue
        for m in metrics:
            fig, ax = plt.subplots(figsize=(5, 3.5))
            for a in sorted({r["algorithm"] for r in rows}):
                pts = sorted((params[r["variant"]][p], r[m], r[f"{m}_ci_lo"], r[f"{m}_ci_hi"])
                             for r in rows if r["algorithm"] == a and r["variant"] in variants)
                x, mean, lo, hi = (np.array(c, dtype=float) for c in zip(*pts))
                ax.errorbar(x, mean, yerr=[mean - lo, hi - mean], marker="o", capsize=3, label=a)
            ax.set_xlabel(p)
            ax.set_ylabel(LABELS.get(m, m))
            ax.legend(fontsize=7)
            out.append(_save(fig, fig_dir / f"sens_{p}_{m}.png"))
    return out


def scalability_plots(fig_dir: Path, level_rows: list[dict[str, Any]], path_rows: list[dict[str, Any]],
                      labels: dict[str, str], stamp: str) -> list[Path]:
    """Three figures against K (log-log or semi-log): median T_feas and FFR per algorithm, path set time per event kind.

    The T_feas figure draws the dashed line T ~ K (linear growth) from the first point of the first algorithm, as a
    reading guide. Algorithms with no reached event at a level have no point there.
    """
    out = []
    algs = list(dict.fromkeys(r["algorithm"] for r in level_rows))
    fig, ax = plt.subplots(figsize=(5, 3.5))
    for a in algs:
        pts = [(r["K"], r["median_t_feas"]) for r in level_rows if r["algorithm"] == a and np.isfinite(r["median_t_feas"])]
        if pts:
            ax.plot(*zip(*pts), marker="o", label=labels.get(a, a))
    ref = next((p for a in algs for p in [[(r["K"], r["median_t_feas"]) for r in level_rows if r["algorithm"] == a
                                           and np.isfinite(r["median_t_feas"]) and r["median_t_feas"] > 0]] if p), None)
    if ref:
        ks = sorted({r["K"] for r in level_rows})
        ax.plot(ks, [ref[0][1] * k / ref[0][0] for k in ks], "k--", lw=0.8, label="T ~ K")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("K (flows)")
    ax.set_ylabel("median T_feas (s)")
    ax.legend(fontsize=7)
    out.append(_save(fig, fig_dir / f"scal_t_feas_{stamp}.png"))
    fig, ax = plt.subplots(figsize=(5, 3.5))
    for a in algs:
        pts = [(r["K"], r["ffr"]) for r in level_rows if r["algorithm"] == a]
        ax.plot(*zip(*pts), marker="o", label=labels.get(a, a))
    ax.set_xscale("log")
    ax.set_xlabel("K (flows)")
    ax.set_ylabel("FFR (%)")
    ax.set_ylim(-5, 105)
    ax.legend(fontsize=7)
    out.append(_save(fig, fig_dir / f"scal_ffr_{stamp}.png"))
    fig, ax = plt.subplots(figsize=(5, 3.5))
    for kind in dict.fromkeys(r["event_kind"] for r in path_rows):
        pts = [(r["K"], r["median_path_set_time"]) for r in path_rows if r["event_kind"] == kind and r["median_path_set_time"] > 0]
        if pts:
            ax.plot(*zip(*pts), marker="o", label=kind)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("K (flows)")
    ax.set_ylabel("median path_set_time (s)")
    ax.legend(fontsize=7)
    out.append(_save(fig, fig_dir / f"scal_path_set_{stamp}.png"))
    return out
