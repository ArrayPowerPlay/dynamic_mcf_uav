"""I29 SOTA audit: compare full-graph edge-based MILP vs path-based MILP/B4 on Pi+, and summarize existing runs.

Compares on identical (G_t, old_solution) states across 5 small/medium sensitivity networks:
1. From-scratch (lam = 0): `milp` (on Pi+) vs `edge_milp` (full graph);
2. Churn-aware (lam = lam_mult * cbar, using B4's chain S_{t-1}): `milp_old` (B4 on Pi+) vs `edge_milp` (full graph).

Also summarizes optimality rates and Gap from existing CSVs in `results/main/`, `results/sensitivity/`,
and `results/scalability/` (if present on disk).

Usage:
  uv run python scripts/audit_sota_milp.py
  uv run python scripts/audit_sota_milp.py --instances abilene sun --rhos 0.4 --seed 8
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import os
import statistics
import sys
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.algorithms.base import get_algorithm
from src.core.candidates import add_lp_paths, add_old_paths, build_candidates, lp_paths_enabled, update_candidates
from src.core.evaluate import EvalParams, evaluate
from src.core.lp_paths import build_lp_paths
from src.core.utils import load_config
from src.events.generator import replay
from src.events.store import load_scenario, scenario_path
from src.experiments.edge_milp import solve_edge_milp
from src.experiments.initial import initial_path, load_initial
from src.experiments.instances import build_named_instance
from src.experiments.lam import compute_lambda

DEFAULT_INSTANCES = [
    ("topology_zoo", "Telecomserbia#0"),
    ("sndlib", "abilene"),
    ("sndlib", "sun"),
    ("topology_zoo", "HiberniaNireland#1"),
    ("sndlib", "nobel-eu"),
]


def _gap_no_churn(obj: float, churn: int, lam: float, lb: float) -> float:
    return 100.0 * ((obj - lam * churn) / lb - 1.0) if lb > 0 else float("nan")


def audit_five_networks(
    instances: list[tuple[str, str]],
    rhos: list[float],
    seed: int,
    severity: str,
    lam_mult: float,
    time_limit: float,
) -> list[dict]:
    """Compare Pi+ path-based MILP/B4 vs full-graph edge-based MILP on identical (G_t, old_solution) states."""
    ev_cfg = load_config("configs/events.yaml")
    cand_cfg = load_config("configs/candidates.yaml")
    k_paths = int(cand_cfg["k_paths"])
    use_lp = lp_paths_enabled()
    rows: list[dict] = []

    for rho in rhos:
        uav_cfg = {**load_config("configs/uav.yaml"), "rho": float(rho)}
        for ds, inst in instances:
            sc = load_scenario(scenario_path(ev_cfg, ds, inst, severity, seed, rho))
            net0, dem = build_named_instance(ds, inst, uav_cfg, sc.meta["instance_seed"])
            s0, _ = load_initial(initial_path(ds, inst, rho, k_paths=k_paths, lp_paths=use_lp),
                                 expected_demands=len(dem), expected_rho=rho,
                                 expected_k_paths=k_paths, expected_lp_paths=use_lp)
            lam, _ = compute_lambda(net0, dem, s0, lam_mult)
            params_churn = EvalParams(lam, sc.drop_penalty, sc.overload_penalty)
            params_zero = EvalParams(0.0, sc.drop_penalty, sc.overload_penalty)

            milp_scratch = get_algorithm("milp", seed=seed)
            milp_b4 = get_algorithm("milp_old", seed=seed)
            old_b4 = s0
            yen = build_candidates(net0, dem, k_paths=k_paths, inject_old_path=False, lp_paths=False)
            prev = net0

            for t, (net_t, ev) in enumerate(zip(replay(net0, sc.events), sc.events), 1):
                yen = update_candidates(yen, prev, net_t, dem, k_paths=k_paths)
                base = add_lp_paths(net_t, dem, yen, build_lp_paths(net_t, dem, params_churn, cand_cfg["lp_min_flow"])) if use_lp else yen
                cands_b4 = add_old_paths(net_t, dem, base, old_b4)
                lb = sc.lp_bounds[t]

                # 1) From-scratch: path-based MILP (Pi+) vs full-graph edge MILP (lam=0)
                r_path0 = milp_scratch.solve(net_t, dem, None, time_limit, params_zero, base)
                e_path0 = evaluate(net_t, dem, r_path0.solution, None, params_zero)
                r_edge0 = solve_edge_milp(net_t, dem, None, params_zero, time_limit=time_limit)

                # 2) Churn-aware: B4 (Pi+) vs full-graph edge MILP (with old_b4 and lam)
                r_b4 = milp_b4.solve(net_t, dem, old_b4, time_limit, params_churn, cands_b4)
                e_b4 = evaluate(net_t, dem, r_b4.solution, old_b4, params_churn)
                r_edge_b4 = solve_edge_milp(net_t, dem, old_b4, params_churn, time_limit=time_limit)

                rows.append({
                    "dataset": ds, "instance": inst, "rho": rho, "seed": seed, "t": t, "event_kind": ev.kind,
                    "n_nodes": int(net_t.node_alive.sum()), "n_edges": int(net_t.usable_mask().sum()), "n_flows": len(dem),
                    "lp_bound": lb,
                    "milp_pi_obj": e_path0.objective, "milp_pi_drop": e_path0.n_dropped,
                    "milp_pi_status": r_path0.status, "milp_pi_rt": r_path0.runtime,
                    "edge0_obj": r_edge0.eval_result.objective, "edge0_drop": r_edge0.eval_result.n_dropped,
                    "edge0_status": r_edge0.status, "edge0_rt": r_edge0.runtime,
                    "edge0_better_pct": 100.0 * (e_path0.objective - r_edge0.eval_result.objective) / e_path0.objective if e_path0.objective > 0 else 0.0,
                    "b4_pi_obj": e_b4.objective, "b4_pi_gap": _gap_no_churn(e_b4.objective, e_b4.churn, lam, lb),
                    "b4_pi_drop": e_b4.n_dropped, "b4_pi_churn": e_b4.churn,
                    "b4_pi_status": r_b4.status, "b4_pi_rt": r_b4.runtime,
                    "edge_b4_obj": r_edge_b4.eval_result.objective,
                    "edge_b4_gap": _gap_no_churn(r_edge_b4.eval_result.objective, r_edge_b4.eval_result.churn, lam, lb),
                    "edge_b4_drop": r_edge_b4.eval_result.n_dropped, "edge_b4_churn": r_edge_b4.eval_result.churn,
                    "edge_b4_status": r_edge_b4.status, "edge_b4_rt": r_edge_b4.runtime,
                    "edge_b4_better_pct": 100.0 * (e_b4.objective - r_edge_b4.eval_result.objective) / e_b4.objective if e_b4.objective > 0 else 0.0,
                })
                old_b4 = r_b4.solution
                prev = net_t
    return rows


def summarize_existing_runs() -> dict:
    """Summarize MILP/B4 optimality and Gap on existing 2026-11-28 CSVs on disk."""
    summary: dict = {}
    main_files = [f for f in glob.glob(str(ROOT / "results/main/main_m5_milp_*/*/*/*.csv")) if not f.endswith("_trace.csv")]
    if main_files:
        by_algo = collections.defaultdict(list)
        for f in main_files:
            with open(f, encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    by_algo[r["algorithm"]].append(r)
        summary["main_m5_milp"] = {}
        for algo, rs in sorted(by_algo.items()):
            opt = sum(r["status"] == "optimal" for r in rs)
            no_drop = [_gap_no_churn(float(r["objective"]), int(r["churn"]), float(r["lam"]), float(r["lp_bound"]))
                       for r in rs if int(r["n_dropped"]) == 0]
            summary["main_m5_milp"][algo] = {
                "n_events": len(rs),
                "optimal": opt,
                "optimal_pct": 100.0 * opt / len(rs),
                "dropped_events": sum(int(r["n_dropped"]) > 0 for r in rs),
                "no_drop_median_gap": statistics.median(no_drop) if no_drop else None,
                "no_drop_mean_gap": statistics.mean(no_drop) if no_drop else None,
                "no_drop_p90_gap": sorted(no_drop)[int(0.9 * len(no_drop))] if no_drop else None,
            }

    sens_k = {}
    for var in ("rho0.4_lam1_k5", "rho0.4_lam1_k10", "rho0.4_lam1_k20"):
        files = [f for f in glob.glob(str(ROOT / f"results/sensitivity/sens_20261128_025053/{var}/*/*/*.csv")) if not f.endswith("_trace.csv")]
        if not files:
            continue
        b4_rows = []
        for f in files:
            with open(f, encoding="utf-8") as fh:
                b4_rows.extend(r for r in csv.DictReader(fh) if r["algorithm"] == "milp_old")
        if b4_rows:
            no_drop = [_gap_no_churn(float(r["objective"]), int(r["churn"]), float(r["lam"]), float(r["lp_bound"]))
                       for r in b4_rows if int(r["n_dropped"]) == 0]
            sens_k[var] = {
                "n_events": len(b4_rows),
                "optimal": sum(r["status"] == "optimal" for r in b4_rows),
                "dropped_events": sum(int(r["n_dropped"]) > 0 for r in b4_rows),
                "no_drop_mean_gap": statistics.mean(no_drop) if no_drop else None,
            }
    if sens_k:
        summary["sensitivity_k_paths_b4"] = sens_k
    return summary


def main() -> None:
    """Run the 5-network Pi+ vs full-graph edge-MILP audit and write CSV + JSON summary."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--instances", nargs="*", help="override instance names (subset of default 5)")
    ap.add_argument("--rhos", nargs="+", type=float, default=[0.4, 0.8])
    ap.add_argument("--seed", type=int, default=8)
    ap.add_argument("--severity", default="medium")
    ap.add_argument("--lam-mult", type=float, default=1.0)
    ap.add_argument("--time-limit", type=float, default=60.0)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results" / "sota_audit")
    args = ap.parse_args()

    insts = DEFAULT_INSTANCES
    if args.instances:
        by_name = {name: (ds, name) for ds, name in DEFAULT_INSTANCES}
        insts = [by_name[n] for n in args.instances]

    rows = audit_five_networks(insts, args.rhos, args.seed, args.severity, args.lam_mult, args.time_limit)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.out_dir / "edge_vs_pi_plus.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    existing = summarize_existing_runs()
    n_tot = len(rows)
    b4_strictly_beaten = [r for r in rows if r["edge_b4_obj"] < r["b4_pi_obj"] - 1e-6 * max(1.0, abs(r["b4_pi_obj"]))]
    m0_strictly_beaten = [r for r in rows if r["edge0_obj"] < r["milp_pi_obj"] - 1e-6 * max(1.0, abs(r["milp_pi_obj"]))]
    report = {
        "n_events": n_tot,
        "from_scratch_edge_strictly_better": len(m0_strictly_beaten),
        "b4_edge_strictly_better": len(b4_strictly_beaten),
        "from_scratch_edge_optimal": sum(r["edge0_status"] == "optimal" for r in rows),
        "b4_edge_optimal": sum(r["edge_b4_status"] == "optimal" for r in rows),
        "max_edge0_better_pct": max((r["edge0_better_pct"] for r in rows), default=0.0),
        "max_edge_b4_better_pct": max((r["edge_b4_better_pct"] for r in rows), default=0.0),
        "existing_runs": existing,
    }
    json_path = args.out_dir / "summary.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("wrote", csv_path)
    print("wrote", json_path)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
