"""Collect the numbers behind the report's data section and case study.

Two subcommands, both writing NEW files only (nothing is overwritten):
  instances  one CSV row per network instance (split, nodes, links, flows) -> results/report/
  case       replay one scenario event and save metrics, anytime traces, the routes of the flows that
             B2 drops, and the free capacity left for them -> results/case_study/

Usage:
  uv run python scripts/make_report_data.py instances
  uv run python scripts/make_report_data.py case --tag run1
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.split import split_of  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.experiments.case_study import _path_names, replay_until_event  # noqa: E402
from src.experiments.instances import build_named_instance, list_instances  # noqa: E402


def collect_instances() -> Path:
    """Build every instance at G_0 and write its size and split to a CSV."""
    uav_cfg = load_config("configs/uav.yaml")
    out = ROOT / "results" / "report" / f"instances_{datetime.now():%Y%m%d_%H%M%S}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "instance", "split", "nodes", "links", "flows"])
        for dataset in ("sndlib", "topology_zoo"):
            for name in list_instances(dataset):
                net, dem = build_named_instance(dataset, name, uav_cfg, 0)
                w.writerow([dataset, name, split_of(dataset, name), len(net.node_names), net.n_edges, len(dem)])
    return out


def collect_case(args: argparse.Namespace) -> Path:
    """Replay the chosen event and save everything the case-study text and figures quote."""
    case = replay_until_event(args.dataset, args.instance, args.severity, args.seed, args.t,
                              rho=0.4, lam_mult=1.0, k_paths=10, time_limit=args.time_limit)
    net, prev, dem = case.net_curr, case.net_prev, case.demands
    cut = set(case.event.edges)
    dropped_b2 = [k for k, p in enumerate(case.snapshots["repair"].result.solution.paths) if p is None]

    algorithms = {}
    for name, s in case.snapshots.items():
        old, new = s.old_solution.paths, s.result.solution.paths
        broken = [k for k, p in enumerate(old) if p is not None and cut & set(p)]
        loads = [0.0] * net.n_edges
        for k, p in enumerate(new):
            for e in p or ():
                loads[e] += dem[k].value
        algorithms[name] = {
            "objective": s.eval_result.objective, "cost": s.eval_result.cost, "gap_pct": s.gap_pct,
            "n_dropped": s.eval_result.n_dropped, "churn": s.eval_result.churn, "broken": len(broken),
            "t_feas": s.t_feas, "runtime": s.result.runtime,
            "trace": [[pt.t, pt.objective] for pt in s.result.trace if pt.feasible and pt.n_dropped == 0],
            "flows": {str(k): {"old": _path_names(prev, old[k]), "new": _path_names(net, new[k])} for k in dropped_b2},
            "free": {f"{net.node_names[int(net.edge_u[e])]}|{net.node_names[int(net.edge_v[e])]}":
                     float(net.capacity[e]) - loads[e] for e in range(net.n_edges) if net.edge_alive[e]},
        }

    payload = {
        "instance": args.instance, "severity": args.severity, "seed": args.seed, "t": args.t,
        "lp_bound": case.lp_bound, "drop_penalty": case.params.drop_penalty, "lam": case.params.lam,
        "n_flows": len(dem), "n_nodes": len(net.node_names), "n_edges_before": int(prev.edge_alive.sum()),
        "nodes": {n: [float(x), float(y)] for n, (x, y) in zip(net.node_names, case.lonlat)},
        "edges": [[net.node_names[int(prev.edge_u[e])], net.node_names[int(prev.edge_v[e])],
                   float(prev.capacity[e]), float(net.capacity[e]), float(prev.cost[e]),
                   bool(prev.edge_alive[e]), e in cut] for e in range(prev.n_edges)],
        "dropped_by_b2": {str(k): [net.node_names[dem[k].src], net.node_names[dem[k].dst], dem[k].value]
                          for k in dropped_b2},
        "algorithms": algorithms,
    }
    stem = f"{args.instance}_{args.severity}_seed{args.seed}_t{args.t}_{args.tag}"
    out = ROOT / "results" / "case_study" / f"{stem}_{datetime.now():%Y%m%d_%H%M%S}.json"
    with out.open("x", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    return out


def main() -> None:
    """Parse the subcommand and print the path of the file written."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("instances")
    c = sub.add_parser("case")
    c.add_argument("--dataset", default="sndlib")
    c.add_argument("--instance", default="nobel-eu")
    c.add_argument("--severity", default="medium")
    c.add_argument("--seed", type=int, default=8)
    c.add_argument("--t", type=int, default=8)
    c.add_argument("--time-limit", type=float, default=30.0)
    c.add_argument("--tag", default="run1")
    args = ap.parse_args()
    print("wrote", collect_instances() if args.cmd == "instances" else collect_case(args))


if __name__ == "__main__":
    main()
