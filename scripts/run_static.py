"""Run the static Phase 1 table (I30): the t = 0 problem on every test network, from scratch (configs/static.yaml).

Writes results/static/<name>_<timestamp>/<dataset>/<instance>.csv, one row per (algorithm, algorithm seed):
B1 (greedy), MILP and B3 (ga_scratch, 5 seeds) with the 30 s budget of Phase 2; the lower bound is lp_bounds[0] of
the network's scenario files. Design: DECISION_LOG.md section 66. Run every network on one machine (machine 5).

Usage:
  python scripts/run_static.py --dry-run                         # networks, solves and time budget
  python scripts/run_static.py --workers 7 --name static         # all 68 test networks
  python scripts/run_static.py --resume results/static/<run> --workers 7   # continue an interrupted run
Trial first: --instances abilene --time-limit 3 (abilene is not a test network but has scenario files).

Jobs (one network each, all algorithms and seeds) run in parallel processes, one CPU thread each. A failed job
does not stop the others; the exit code is 1 if any failed, and --resume then runs only the missing networks.
"""
from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one thread per process (D38),
    os.environ[_var] = "1"  # forced, set before numpy loads; inherited by worker processes
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.utils import load_config
from src.experiments.instances import list_instances, split_instance_names
from src.experiments.run import new_run_dir, resume_meta, write_run_meta
from src.experiments.static import algorithm_seeds, check_algorithms, run_static_network


def main() -> None:
    """Parse arguments; print the plan, then run (or resume) every network."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    ap.add_argument("--instances", nargs="*", help="only these networks (trial runs; any network with scenarios)")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (one CPU thread each)")
    ap.add_argument("--name", default="static", help="prefix of the run folder name")
    ap.add_argument("--resume", metavar="RUN_DIR", type=Path, help="continue this run folder, skipping finished networks")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    ap.add_argument("--algorithms", nargs="*", help="override the algorithm list (trial runs)")
    args = ap.parse_args()

    cfg = load_config("configs/static.yaml")
    if args.time_limit:
        cfg["time_limit"] = args.time_limit
    if args.algorithms:
        cfg["algorithms"] = args.algorithms
    check_algorithms(cfg)
    if args.instances:
        known = {ds: set(list_instances(ds)) for ds in cfg["datasets"]}
        unknown = [n for n in args.instances if not any(n in names for names in known.values())]
        if unknown:
            ap.error(f"unknown network(s): {unknown}")
        jobs = [(ds, n) for ds in cfg["datasets"] for n in args.instances if n in known[ds]]
    else:
        jobs = [(ds, n) for ds in cfg["datasets"] for n in split_instance_names(ds, cfg["split"])]
    if args.resume and not args.resume.is_dir():
        ap.error(f"--resume: {args.resume} is not a folder")

    solves = {a: len(algorithm_seeds(cfg, a)) for a in cfg["algorithms"]}
    hours = len(jobs) * sum(solves.values()) * float(cfg["time_limit"]) / 3600
    print(f"{len(jobs)} networks; solves per network: {solves}; time limit {cfg['time_limit']:g} s")
    print(f"time budget: at most {hours:.1f} CPU hours = {hours / args.workers:.1f} h with {args.workers} workers "
          "(B3 uses the whole limit, B1 and MILP stop sooner). Not included: instance build, candidate paths, I/O")
    if args.dry_run:
        return

    if args.resume:
        run_dir = args.resume
        resume_meta(run_dir, "static", cfg)
    else:
        run_dir = new_run_dir("static", args.name, cfg["results_dir"])
        write_run_meta(run_dir, "static", cfg, {"networks": [f"{ds}/{n}" for ds, n in jobs]})
    print(f"run folder {run_dir}: {len(jobs)} jobs", flush=True)
    failed = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run_static_network, run_dir, ds, n, cfg, bool(args.resume)): (ds, n) for ds, n in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            ds, n = futures[fut]
            try:
                print(f"[{i}/{len(jobs)}] {fut.result()}", flush=True)
            except Exception as e:  # noqa: BLE001  # one failed network must not stop the others
                failed.append(f"{ds}/{n}: {type(e).__name__}: {e}")
                print(f"[{i}/{len(jobs)}] FAILED {failed[-1]}", flush=True)
    print("wrote", run_dir)
    if failed:
        print(f"{len(failed)} job(s) failed; fix the cause and continue with --resume {run_dir}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
