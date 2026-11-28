"""Phase 1 static table (I30 part b, issue #34): read results/static/*/, check coverage, per-network and group tables.

Input: the CSVs of scripts/run_static.py (src/experiments/static.py), results/static/<run>/<dataset>/<instance>.csv,
one row per (algorithm, algorithm seed); *_trace.csv and summary/ are skipped. Unit = (dataset, instance, algorithm,
seed); a unit in several runs keeps the earliest run (as aggregate.py) and is reported as `duplicate`.

Per row: gap = 100 * (objective / lp_bound - 1) (t = 0: no old solution, churn 0, so the full objective is the cost
plus the drop / overload penalties, as Phase 2 Gap); ffr = 100 if no invalid path, no overload and no dropped flow.
Per network and algorithm: mean over the algorithm seeds (B3: 5 seeds, also their SD; LP, MILP, B1: one row).
Groups: dataset x size class by number of flows K (small K < 200, medium K < 1000, large otherwise: the classes of
configs/network_split.yaml), plus "all". A group line averages the network values (each network counts once) and
gives the median Gap too, because a few networks with a dropped flow have a Gap of hundreds of percent.
Descriptive only, no test (DECISION_LOG.md section 66).
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np

from .aggregate import OVERLOAD_TOL, find_runs, scenario_csvs

UNIT = ("dataset", "instance", "algorithm", "seed")
DATASET_LABEL = {"sndlib": "SNDlib", "topology_zoo": "Topology Zoo"}
SIZE_ORDER = ("small", "medium", "large")


def load_static(static_dir: Path, runs: Iterable[str] | None = None) -> tuple[list[dict[str, Any]], list[dict]]:
    """Rows of every static run (earliest run kept per unit) and the `duplicate` problems."""
    kept: dict[tuple, dict[str, Any]] = {}
    files: dict[tuple, list[str]] = defaultdict(list)
    for run_dir in find_runs(static_dir, runs):
        for path in scenario_csvs(run_dir):
            with path.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    r["run"] = run_dir.name
                    u = (r["dataset"], r["instance"], r["algorithm"], int(r["seed"]))
                    files[u].append(str(path))
                    kept.setdefault(u, r)
    problems = [{"problem": "duplicate", **dict(zip(UNIT, u)), "detail": " | ".join(fs)}
                for u, fs in files.items() if len(fs) > 1]
    return list(kept.values()), problems


def check_static_coverage(rows: list[dict[str, Any]], networks: dict[str, list[str]], n_seeds: dict[str, int]
                          ) -> list[dict[str, Any]]:
    """missing (expected unit without a row) and extra (row outside the expected networks, algorithms or seeds)."""
    have = {(r["dataset"], r["instance"], r["algorithm"], int(r["seed"])) for r in rows}
    expected = {(ds, inst, alg, s) for ds, insts in networks.items() for inst in insts
                for alg, n in n_seeds.items() for s in range(int(n))}
    out = [{"problem": "missing", **dict(zip(UNIT, u)), "detail": ""} for u in sorted(expected - have)]
    out += [{"problem": "extra", **dict(zip(UNIT, u)), "detail": "not in the expected set"} for u in sorted(have - expected)]
    return out


def row_metrics(r: dict[str, Any]) -> dict[str, float]:
    """gap (%), ffr (0/100), runtime and dropped flows of one static row."""
    lp = float(r["lp_bound"])
    full = (int(r["n_invalid"]) == 0 and float(r["overload"]) <= OVERLOAD_TOL and int(r["n_dropped"]) == 0)
    return {"gap": 100.0 * (float(r["objective"]) / lp - 1.0) if lp > 0 else math.nan,
            "ffr": 100.0 if full else 0.0, "runtime": float(r["runtime"]), "n_dropped": float(r["n_dropped"])}


def size_class(n_flows: int, bounds: dict[str, float]) -> str:
    """small / medium / large by the number of flows K (bounds: upper limits of small and medium)."""
    if n_flows < bounds["small"]:
        return "small"
    return "medium" if n_flows < bounds["medium"] else "large"


def network_table(rows: list[dict[str, Any]], algorithms: list[str], bounds: dict[str, float]
                  ) -> list[dict[str, Any]]:
    """One line per network: K, size class, LP bound, and per algorithm the mean (SD over seeds) of each metric."""
    by_net: dict[tuple, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["algorithm"] in algorithms:
            by_net[(r["dataset"], r["instance"])][r["algorithm"]].append(r)
    out = []
    for (ds, inst), algs in sorted(by_net.items()):
        any_row = next(iter(next(iter(algs.values()))))
        k = int(any_row["n_flows"])
        line: dict[str, Any] = {"dataset": ds, "instance": inst, "n_flows": k, "size": size_class(k, bounds),
                                "n_nodes": int(any_row["n_nodes"]), "n_edges": int(any_row["n_edges"]),
                                "lp_bound": float(any_row["lp_bound"])}
        for a in algorithms:
            ms = [row_metrics(r) for r in algs.get(a, [])]
            line[f"{a}_n"] = len(ms)
            for m in ("gap", "ffr", "runtime", "n_dropped"):
                vals = [x[m] for x in ms]
                line[f"{a}_{m}"] = float(np.mean(vals)) if vals else math.nan
            gaps = [x["gap"] for x in ms]
            line[f"{a}_gap_sd"] = float(np.std(gaps, ddof=1)) if len(gaps) > 1 else math.nan
        out.append(line)
    return out


def group_table(nets: list[dict[str, Any]], algorithms: list[str]) -> list[dict[str, Any]]:
    """Per dataset x size class, per dataset, and "all": number of networks, and per algorithm the mean and median
    Gap, mean FFR, mean runtime over the networks (each network once) and the networks with a dropped flow."""
    keys: list[tuple[str, str]] = []
    for ds in sorted({n["dataset"] for n in nets}):
        keys += [(ds, s) for s in SIZE_ORDER if any(n["dataset"] == ds and n["size"] == s for n in nets)]
        keys.append((ds, "all"))
    keys.append(("all", "all"))
    out = []
    for ds, size in keys:
        sel = [n for n in nets if (ds == "all" or n["dataset"] == ds) and (size == "all" or n["size"] == size)]
        line: dict[str, Any] = {"dataset": ds, "size": size, "n_networks": len(sel)}
        for a in algorithms:
            gaps = [n[f"{a}_gap"] for n in sel if not math.isnan(n[f"{a}_gap"])]
            line[f"{a}_mean_gap"] = float(np.mean(gaps)) if gaps else math.nan
            line[f"{a}_median_gap"] = float(np.median(gaps)) if gaps else math.nan
            line[f"{a}_ffr"] = float(np.nanmean([n[f"{a}_ffr"] for n in sel])) if sel else math.nan
            line[f"{a}_runtime"] = float(np.nanmean([n[f"{a}_runtime"] for n in sel])) if sel else math.nan
            line[f"{a}_nets_with_drop"] = sum(1 for n in sel if n[f"{a}_n_dropped"] > 0)
        out.append(line)
    return out


def _num(x: float, nd: int = 2) -> str:
    """LaTeX number with a decimal comma and a thin space for thousands; '--' for nan."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    s = f"{abs(x):,.{nd}f}".replace(",", "\\,").replace(".", "{,}")
    neg = x < 0 and round(abs(x), nd) > 0            # no "-0,00" from float noise (objective a hair under LP)
    return f"${'-' if neg else ''}{s}$"


def latex_tables(groups: list[dict[str, Any]], nets: list[dict[str, Any]], algorithms: list[str],
                 labels: dict[str, str], gap_sd_for: str | None = None) -> str:
    """Two booktabs tables (group summary, per-network detail) as one LaTeX string, decimal comma."""
    size_vi = {"small": "nhỏ", "medium": "vừa", "large": "lớn", "all": "tất cả"}
    head = " & ".join(labels[a] for a in algorithms)
    lines = [
        "% Bảng tĩnh Pha 1 (I30), sinh bởi scripts/analyze_results.py --experiment static; không sửa tay.",
        "\\begin{table}[t]", "\\centering",
        "\\caption{Pha 1, bài toán tĩnh lúc $t=0$ trên $" + str(groups[-1]["n_networks"]) + "$ mạng test. "
        "Gap (\\%) so với cận dưới LP: trung bình theo mạng (trung vị trong ngoặc); FFR: \\% lời giải khả thi đầy đủ "
        "(không quá tải, không bỏ luồng); nhỏ/vừa/lớn: $K<200$, $K<1000$, $K\\ge1000$.}",
        "\\label{tab:static-summary}", "\\small", "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{@{}llr" + "r" * len(algorithms) + "r" * len(algorithms) + "@{}}", "\\toprule",
        f" & & & \\multicolumn{{{len(algorithms)}}}{{c}}{{Gap (\\%)}} & \\multicolumn{{{len(algorithms)}}}{{c}}{{FFR (\\%)}} \\\\",
        f"\\cmidrule(lr){{4-{3 + len(algorithms)}}}\\cmidrule(l){{{4 + len(algorithms)}-{3 + 2 * len(algorithms)}}}",
        f"Bộ dữ liệu & Cỡ & Số mạng & {head} & {head} \\\\", "\\midrule"]
    for g in groups:
        ds = "Tất cả" if g["dataset"] == "all" else DATASET_LABEL.get(g["dataset"], g["dataset"])
        gap = " & ".join(f"{_num(g[f'{a}_mean_gap'])} ({_num(g[f'{a}_median_gap'])})" for a in algorithms)
        ffr = " & ".join(_num(g[f"{a}_ffr"], 1) for a in algorithms)
        if g["size"] == "all" and g["dataset"] != "all":
            lines.append("\\addlinespace[2pt]")
        size = "--" if g["dataset"] == "all" else size_vi[g["size"]]
        lines.append(f"{ds} & {size} & ${g['n_networks']}$ & {gap} & {ffr} \\\\")
        if g["size"] == "all":
            lines.append("\\midrule" if g["dataset"] != "all" else "\\bottomrule")
    lines += ["\\end{tabular}", "\\end{table}", ""]
    sd_note = f" {labels[gap_sd_for]}: trung bình $\\pm$ độ lệch chuẩn qua các seed." if gap_sd_for else ""
    lines += ["\\begin{table}[p]", "\\centering",
              "\\caption{Pha 1, Gap (\\%) từng mạng test so với cận dưới LP." + sd_note + "}",
              "\\label{tab:static-detail}", "\\scriptsize",
              "\\begin{tabular}{@{}llrr" + "r" * len(algorithms) + "@{}}", "\\toprule",
              f"Bộ dữ liệu & Mạng & $K$ & Cận LP & {head} \\\\", "\\midrule"]
    prev = None
    for n in nets:
        if prev is not None and n["dataset"] != prev:
            lines.append("\\midrule")
        prev = n["dataset"]
        cells = []
        for a in algorithms:
            c = _num(n[f"{a}_gap"])
            if a == gap_sd_for and not math.isnan(n[f"{a}_gap_sd"]):
                c += " $\\pm$ " + _num(n[f"{a}_gap_sd"])
            cells.append(c)
        name = n["instance"].replace("#", "\\#").replace("_", "\\_")
        lines.append(f"{DATASET_LABEL.get(n['dataset'], n['dataset'])} & \\texttt{{{name}}} & ${n['n_flows']}$ & "
                     f"{_num(n['lp_bound'], 0)} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)
