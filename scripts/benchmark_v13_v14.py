"""Benchmark V13/V14: seconds per event of MILP, B2 and B3 on 3 networks, alone vs 7 simultaneous processes, plus RAM.

Usage:
  python scripts/benchmark_v13_v14.py                      # full run (about 40 minutes), results/benchmarks/v13_v14_<time>/
  python scripts/benchmark_v13_v14.py --smoke              # tiny trial of this script (smoke_<time>/), not a result
  python scripts/benchmark_v13_v14.py --name alone2 --modes alone --skip-ram                       # second alone run
  python scripts/benchmark_v13_v14.py --name milp1000 --algorithms milp --time-limit 1000 --skip-ram  # MILP, long budget

Everything comes from configs/benchmark.yaml and the usual configs (experiments, uav, candidates, events, milp); the
options above only override it for this run (configs/experiments.yaml, the real runs' 30 s, is never changed).
Per network: one "alone" run (1 process), then `workers` copies of the same scenario started together, unless
--modes says otherwise. The copies of a network are skipped if workers x (peak RAM of its alone run) would exceed
`ram_safety_fraction` of the machine RAM. Then V14b: peak RAM of every algorithm on the large network, one fresh
process each. Output folder: events.csv (one row per event and copy, with a `note` column), summary.csv, report.md,
run_meta.yaml. Folders are new, nothing is overwritten. Compare runs with scripts/compare_benchmark_runs.py.
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one thread per process (D38),
    os.environ[_var] = "1"  # forced, set before numpy loads; inherited by the worker processes
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.candidates import lp_paths_enabled  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.experiments.bench_report import (ROW_FIELDS, SUMMARY_FIELDS, find_budget_bound, group_notes,  # noqa: E402
                                           render_report, row_note, time_breakdown, write_csv)
from src.experiments.bench_timing import machine_info, run_copies, run_ram_probes  # noqa: E402
from src.experiments.run import git_commit, write_run_meta  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Command line: overrides of configs/benchmark.yaml for this run only."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--smoke", action="store_true", help="tiny trial of the script (smoke_ folder, not a result)")
    ap.add_argument("--name", help="prefix of the result folder (default v13_v14)")
    ap.add_argument("--time-limit", type=float, help="seconds per solve() call (default: configs/experiments.yaml)")
    ap.add_argument("--algorithms", nargs="*", help="override the algorithm list")
    ap.add_argument("--instances", nargs="*", help="only these networks of configs/benchmark.yaml")
    ap.add_argument("--modes", nargs="*", choices=["alone", "loaded"], default=["alone", "loaded"],
                    help="which modes to run (default both)")
    ap.add_argument("--skip-ram", action="store_true", help="no separate V14b RAM probes")
    return ap.parse_args()


def main() -> None:
    """Run the benchmark (or its smoke trial) and write the result folder."""
    args = parse_args()
    bench, exp_cfg = load_config("configs/benchmark.yaml"), load_config("configs/experiments.yaml")
    ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
    cand_cfg, milp_cfg = load_config("configs/candidates.yaml"), load_config("configs/milp.yaml")
    networks, workers = bench["networks"], int(bench["workers"])
    algorithms = list(args.algorithms or bench["algorithms"])
    time_override, ram_inst = args.time_limit, bench["ram"]["instance"]
    if args.instances:
        networks = [n for n in networks if n["instance"] in args.instances]
    if args.smoke:
        sm = bench["smoke"]
        networks = [n for n in networks if n["instance"] in sm["instances"]]
        workers, time_override, ram_inst = int(sm["workers"]), float(sm["time_limit"]), sm["ram_instance"]
    if not networks:
        sys.exit("no network selected")
    time_limit = time_override or float(exp_cfg["time_limit"])
    warm = {"dataset": networks[0]["dataset"], "instance": networks[0]["instance"],
            "time_limit": float(bench["warmup_time_limit"])}  # first network of the selection

    stamp = time.strftime("%Y%m%d_%H%M%S")
    run_name = f"{'smoke' if args.smoke else (args.name or 'v13_v14')}_{stamp}"
    run_dir = ROOT / exp_cfg["results_dir"] / "benchmarks" / run_name
    run_dir.mkdir(parents=True, exist_ok=False)
    effective = {**bench, "networks": networks, "algorithms": algorithms, "workers": workers, "modes": args.modes,
                 "time_limit_override": time_override, "skip_ram": args.skip_ram}
    write_run_meta(run_dir, "benchmark", {**exp_cfg, **({"time_limit": time_override} if time_override else {})},
                   extra={"benchmark_config": effective, "smoke": args.smoke})
    machine = machine_info()
    total_gib = machine.get("RAM tổng (GiB)")
    print(f"{run_name}: networks {[n['instance'] for n in networks]}, algorithms {algorithms}, "
          f"time_limit {time_limit} s, modes {args.modes}, {workers} copies", flush=True)

    t_start = time.perf_counter()
    results: list[dict] = []
    skipped: list[str] = []
    for net in networks:
        spec = {"dataset": net["dataset"], "instance": net["instance"], "severity": bench["severity"],
                "seed": int(bench["seed"]), "algorithms": algorithms, "time_limit": time_override, "warmup": warm,
                "barrier_timeout": float(bench["barrier_timeout"])}
        alone_peak = None
        for mode in args.modes:  # "alone" first (default order): it also creates a missing S_0 and gives the RAM guard
            n = 1 if mode == "alone" else workers
            if mode == "loaded" and alone_peak and total_gib and workers * alone_peak / 1024 > float(
                    bench["ram_safety_fraction"]) * total_gib:
                msg = (f"{net['instance']}, {workers} bản sao: {workers} × {alone_peak:.0f} MiB (đỉnh RAM của lần alone) "
                       f"vượt {float(bench['ram_safety_fraction']):.0%} của {total_gib} GiB RAM máy")
                skipped.append(msg)
                print(f"  {net['instance']:<10} loaded SKIPPED: {msg}", flush=True)
                continue
            t0 = time.perf_counter()
            res_list = run_copies(spec, n)
            for res in res_list:
                res["mode"] = mode
                for r in res["rows"]:
                    r.update(mode=mode, copy=res["copy"], size_category=net["size"])
            if mode == "alone":
                alone_peak = max((r["peak_rss_mib"] or 0.0) for r in res_list)
            results.extend(res_list)
            print(f"  {net['instance']:<10} {mode:<6} {n} process(es): {time.perf_counter() - t0:7.1f} s"
                  f"  (peak RAM {max((r['peak_rss_mib'] or 0.0) for r in res_list):.0f} MiB)", flush=True)

    ram_rows = []
    if not args.skip_ram:
        ram_spec = {"dataset": bench["ram"]["dataset"], "instance": ram_inst, "severity": bench["severity"],
                    "seed": int(bench["seed"]), "time_limit": time_override, "barrier_timeout": 0.0}
        for rr in run_ram_probes(ram_spec, algorithms):
            too_small = rr["n_flows"] < int(bench["ram"]["min_flows"]) and not args.smoke
            rr["note"] = (f"K = {rr['n_flows']} < {bench['ram']['min_flows']}: chưa đúng yêu cầu V14(b)"
                          if too_small else "")
            ram_rows.append(rr)
            print(f"  RAM {rr['algorithm']:<10} {ram_inst}: {rr['peak_rss_mib']} MiB", flush=True)

    rows = [r for res in results for r in res["rows"]]
    budget_bound = find_budget_bound(rows, time_limit)
    for r in rows:
        r["note"] = row_note(r, time_limit, budget_bound)
    summary = group_notes(rows, time_limit, int(ev_cfg["n_events"]), budget_bound)
    write_csv(run_dir / "events.csv", ROW_FIELDS, rows)
    write_csv(run_dir / "summary.csv", SUMMARY_FIELDS, summary)
    params = {"rho": uav_cfg["rho"], "severity": bench["severity"], "seed": bench["seed"],
              "k_paths": cand_cfg["k_paths"], "lp_paths": lp_paths_enabled(None), "time_limit (s)": time_limit,
              "lam_mult": exp_cfg["lam_mult"], "HiGHS threads": milp_cfg["threads"],
              "thuật toán": ", ".join(algorithms), "chế độ chạy": ", ".join(args.modes),
              "số bản sao song song": workers,
              "lượt khởi động (ngân sách, mạng)": f"{warm['time_limit']} s, {warm['instance']}",
              "git commit": git_commit(), "lệnh": " ".join(sys.argv)}
    render_report(run_dir / "report.md", run_name=run_name, params=params, machine=machine, rows=rows,
                  summary=summary, breakdown=time_breakdown(results), ram_rows=ram_rows, time_limit=time_limit,
                  budget_bound=budget_bound, algorithms=algorithms, instances=[n["instance"] for n in networks],
                  workers=workers, wall_total=time.perf_counter() - t_start, skipped=skipped)
    print(f"Done: {run_dir}", flush=True)


if __name__ == "__main__":
    mp.freeze_support()
    main()
