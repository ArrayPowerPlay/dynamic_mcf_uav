"""V16: sanity check of the Yen + LP candidate set (D37, PATH_REPRESENTATION.md section 9).

For each (network, seed) of a stored scenario it replays every event and measures, per event:
- sets.csv: how many LP paths are added per demand, the time of Yen (incremental update) against the LP solve and
  its decomposition, and (T2, unless --skip-t2) the optimum of the path-based LP on Yen and on Yen + LP against the
  arc LP bound stored in the scenario (on Yen + LP they must agree);
- algos.csv (only with --algorithms): the same algorithms on the Yen set and on the Yen + LP set under one time
  budget, starting from the stored Yen S_0 as the old solution, so that one can see whether GA gets slower
  (n_evals, objective, dropped flows) or MILP times out on the larger set. Only the first --algo-events events.

Usage:
    python scripts/check_lp_paths.py --rho 0.8 --dataset sndlib --instances abilene nobel-eu germany50 --seeds 0 1 \
        --severity heavy --algorithms greedy repair milp ga_scratch wir_ga --time-limit 5
    python scripts/check_lp_paths.py --rho 0.4 --instances ta2 --seeds 0 --skip-t2     # timing on a large network

Raw results go to results/lp_paths_check/<timestamp>/ (never overwritten). Nothing here is part of the main runs.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.algorithms.base import get_algorithm  # noqa: E402
from src.core.candidates import add_lp_paths, add_old_paths, build_candidates, update_candidates  # noqa: E402
from src.core.evaluate import EvalParams, evaluate  # noqa: E402
from src.core.lp import solve_lp_flows  # noqa: E402
from src.core.lp_paths import build_lp_paths, path_lp_objective  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.events.generator import replay  # noqa: E402
from src.events.store import load_scenario, scenario_path  # noqa: E402
from src.experiments.initial import initial_path, load_initial  # noqa: E402
from src.experiments.run import build_scenario_instance  # noqa: E402


def write_csv(path: Path, rows: list[dict]) -> None:
    """Write `rows` (same keys) as a CSV; an existing file is never overwritten."""
    if not rows:
        return
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    """Replay the chosen scenarios and write sets.csv (and algos.csv)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", default="sndlib")
    ap.add_argument("--rho", type=float, default=0.8)
    ap.add_argument("--instances", nargs="+", required=True)
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--severity", default="heavy")
    ap.add_argument("--skip-t2", action="store_true", help="skip the path-LP check (slow on big networks)")
    ap.add_argument("--algorithms", nargs="*", default=[], help="registered algorithms to compare on both sets")
    ap.add_argument("--time-limit", type=float, default=5.0)
    ap.add_argument("--algo-events", type=int, default=3, help="compare algorithms on the first N events")
    args = ap.parse_args()

    cand_cfg = load_config("configs/candidates.yaml")
    k = int(cand_cfg["k_paths"])
    ev_cfg = load_config("configs/events.yaml")
    uav_cfg = {**load_config("configs/uav.yaml"), "rho": args.rho}
    out = ROOT / "results" / "lp_paths_check" / f"{time.strftime('%Y%m%d_%H%M%S')}_{args.dataset}_rho{args.rho}_{'-'.join(args.instances)}"
    out.mkdir(parents=True)
    sets_rows: list[dict] = []
    algo_rows: list[dict] = []

    for inst in args.instances:
        for seed in args.seeds:
            sc = load_scenario(scenario_path(ev_cfg, args.dataset, inst, args.severity, seed, args.rho))
            net0, dem = build_scenario_instance(args.dataset, inst, uav_cfg, sc.meta["instance_seed"])
            params = EvalParams(0.0, sc.drop_penalty, sc.overload_penalty)
            s0 = None
            if args.algorithms:  # old solution for the algorithms: the stored plain-Yen S_0
                s0, _ = load_initial(initial_path(args.dataset, inst, args.rho, k_paths=k, lp_paths=False),
                                     expected_demands=len(dem))
            yen = build_candidates(net0, dem, k_paths=k, inject_old_path=False, lp_paths=False)
            prev, olds = net0, {}
            for t, net_t in enumerate(replay(net0, sc.events), 1):
                yen = update_candidates(yen, prev, net_t, dem, k_paths=k)
                t0 = time.perf_counter()
                flows = solve_lp_flows(net_t, dem, params)
                t_solve = time.perf_counter() - t0
                t0 = time.perf_counter()
                lp = build_lp_paths(net_t, dem, params, cand_cfg["lp_min_flow"])  # solves again: the timing below is the total
                t_total = time.perf_counter() - t0
                plus = add_lp_paths(net_t, dem, yen, lp)
                added = np.array([len(p) for p in plus.paths]) - yen.counts()
                row = {"dataset": args.dataset, "instance": inst, "rho": args.rho, "severity": args.severity,
                       "seed": seed, "t": t, "n_flows": len(dem), "yen_update_s": yen.build_time,
                       "lp_solve_s": t_solve, "lp_total_s": t_total, "lp_decompose_s": max(t_total - t_solve, 0.0),
                       "lp_pairs": len(lp.paths), "lp_paths_total": sum(len(p) for p in lp.paths.values()),
                       "added_total": int(added.sum()), "added_mean": float(added.mean()), "added_max": int(added.max()),
                       "demands_with_added": float((added > 0).mean()), "yen_mean_len": float(yen.counts().mean()),
                       "plus_mean_len": float(plus.counts().mean()), "lp_bound": sc.lp_bounds[t]}
                if not args.skip_t2:
                    row["path_lp_yen"] = path_lp_objective(net_t, dem, yen, params)
                    row["path_lp_plus"] = path_lp_objective(net_t, dem, plus, params)
                    row["t2_rel_err"] = abs(row["path_lp_plus"] - sc.lp_bounds[t]) / max(abs(sc.lp_bounds[t]), 1.0)
                    row["yen_rel_gap"] = (row["path_lp_yen"] - sc.lp_bounds[t]) / max(abs(sc.lp_bounds[t]), 1.0)
                sets_rows.append(row)
                print({k_: (round(v, 4) if isinstance(v, float) else v) for k_, v in row.items()
                       if k_ in ("instance", "seed", "t", "yen_update_s", "lp_solve_s", "lp_decompose_s",
                                 "added_mean", "added_max", "demands_with_added", "t2_rel_err", "yen_rel_gap")},
                      flush=True)
                if t <= args.algo_events:
                    for variant, base in (("yen", yen), ("yen_lp", plus)):
                        for name in args.algorithms:
                            alg = get_algorithm(name, seed=seed)
                            old = olds.get((name, variant), s0)
                            cands = add_old_paths(net_t, dem, base, old) if alg.uses_old_solution else base
                            res = alg.solve(net_t, dem, old, args.time_limit, params, cands)
                            e = evaluate(net_t, dem, res.solution, old, params)
                            olds[(name, variant)] = res.solution
                            algo_rows.append({"instance": inst, "seed": seed, "t": t, "variant": variant,
                                              "algorithm": name, "n_candidates": int(cands.counts().sum()),
                                              "objective": e.objective, "lp_bound": sc.lp_bounds[t],
                                              "ratio": e.objective / sc.lp_bounds[t] if sc.lp_bounds[t] > 0 else float("nan"),
                                              "n_dropped": e.n_dropped, "overload": e.overload, "feasible": e.feasible,
                                              "runtime": res.runtime, "n_evals": res.n_evals, "status": res.status})
                            print("   ", {k_: (round(v, 4) if isinstance(v, float) else v)
                                          for k_, v in algo_rows[-1].items() if k_ in
                                          ("variant", "algorithm", "objective", "ratio", "n_dropped", "n_evals", "runtime")},
                                  flush=True)
                prev = net_t
    write_csv(out / "sets.csv", sets_rows)
    write_csv(out / "algos.csv", algo_rows)
    print(f"written to {out}")


if __name__ == "__main__":
    main()
