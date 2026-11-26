"""Run the sensitivity experiment (rho, lam_mult, k_paths, one factor at a time) on the sensitivity networks (I25).

Writes results/sensitivity/<name>_<timestamp>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv, one folder per
variant (rho0.4_lam1_k10, rho0.6_lam1_k10, ..., 8 variants, configs/sensitivity.yaml), for the algorithms and the
seeds of that config. Each variant applies its own rho, lam_mult and k_paths before it is labelled (EVAL_METHODS.md 6).

Usage:
  python scripts/run_sensitivity.py --dry-run                       # variants, networks, S_0 files missing, time budget
  python scripts/run_sensitivity.py --prepare-initial --workers 7   # build the missing S_0 files only, then stop
  python scripts/run_sensitivity.py --workers 7 --name sens         # all 11 networks, seeds 0-9
  python scripts/run_sensitivity.py --machine m --workers 7 --name sens   # team run: machine m (1..5) takes 2 seeds
  python scripts/run_sensitivity.py --resume results/sensitivity/<run> ...   # repeat the first command's options
Trial first: --instances abilene --n-seeds 1 --time-limit 3 (8 variants, 1 network, 1 seed).

S_0 depends on rho and k_paths, so k_paths 5 and 20 (and rho 0.6, 0.8) need their own S_0 files in data/initial/.
Missing ones are built first (in parallel), except with --machine: build them once with --prepare-initial and
share the files (git), so every machine starts from the same S_0. Jobs (variant x network, all seeds) run in
parallel processes, one CPU thread each (D38). A failed job does not stop the others; the exit code is 1 if any failed,
and --resume then runs only the missing scenarios.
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
from src.events.store import load_scenario, scenario_path
from src.experiments.instances import split_instance_names
from src.experiments.machines import machine_seeds
from src.experiments.run import new_run_dir, write_run_meta
from src.experiments.sensitivity import (
    check_resume,
    missing_initial,
    prepare_initial,
    run_variant,
    sensitivity_variants,
)

DATASETS = ("sndlib", "topology_zoo")


def plan(instances: dict, variants: list, seeds: list[int], scfg: dict, time_limit: float, workers: int) -> None:
    """Print the variants, the networks and the time budget if every solve used the full time limit."""
    ev_cfg = load_config("configs/events.yaml")
    n_events = sum(len(load_scenario(scenario_path(ev_cfg, ds, inst, scfg["severity"], s, p["rho"])).events)
                   for _, p in variants for ds, names in instances.items() for inst in names for s in seeds)
    print(f"{len(variants)} variants: {', '.join(n for n, _ in variants)}")
    for ds, names in instances.items():
        print(f"{ds}: {len(names)} networks: {', '.join(names)}")
    algos = scfg["algorithms"]
    hours = n_events * len(algos) * time_limit / 3600
    print(f"seeds {seeds[0]}-{seeds[-1]} ({len(seeds)}), severity {scfg['severity']}, algorithms {', '.join(algos)}, "
          f"{n_events} (variant, network, seed, event) cases, time limit {time_limit:g} s")
    print(f"time budget: at most {hours:.1f} CPU hours = {hours / workers:.1f} h with {workers} workers if perfectly "
          "balanced (the GAs use the whole limit; B2, B4 and B5 stop sooner). Not included: S_0, candidate paths "
          "(Yen + LP after every event), I/O, uneven jobs")


def job(run_dir: Path, dataset: str, instance: str, name: str, params: dict, seeds: list[int], scfg: dict,
        overrides: dict, resume: bool) -> str:
    """One (variant, network) job of the pool; returns its summary line."""
    return run_variant(run_dir, dataset, instance, name, params, seeds, scfg, overrides, resume)


def build_initial(todo: list, exp_cfg: dict, workers: int) -> None:
    """Build every missing S_0 file, `workers` at a time (each file is its own job, so no two write the same one)."""
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(prepare_initial, ds, inst, rho, k, exp_cfg) for ds, inst, rho, k, _ in todo]
        for i, fut in enumerate(as_completed(futures), 1):
            print(f"[{i}/{len(todo)}] {fut.result()}", flush=True)


def main() -> None:
    """Parse arguments; plan, build S_0, then run (or resume) the sensitivity grid."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the plan and the missing S_0 files, run nothing")
    ap.add_argument("--prepare-initial", action="store_true", help="build the missing S_0 files, then stop")
    ap.add_argument("--instances", nargs="*", help="restrict to these sensitivity networks (trial runs)")
    ap.add_argument("--variants", nargs="*", help="restrict to these variant names (trial runs)")
    ap.add_argument("--machine", type=int, metavar="M",
                    help="team machine 1..n_machines: its own seed block (configs/machines.yaml), not with --n-seeds")
    ap.add_argument("--n-seeds", type=int, help="number of seeds (default: n_seeds of configs/sensitivity.yaml)")
    ap.add_argument("--first-seed", type=int, help="first seed (default: first_seed of the config)")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (one CPU thread each)")
    ap.add_argument("--name", default="sensitivity", help="prefix of the run folder name")
    ap.add_argument("--resume", metavar="RUN_DIR", type=Path, help="continue this run folder, skipping finished scenarios")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    ap.add_argument("--algorithms", nargs="*", help="override the algorithm list (trial runs)")
    args = ap.parse_args()

    scfg = load_config("configs/sensitivity.yaml")
    if args.algorithms:
        scfg["algorithms"] = args.algorithms
    variants = sensitivity_variants(scfg)
    if args.variants:
        unknown = set(args.variants) - {n for n, _ in variants}
        if unknown:
            ap.error(f"unknown variant(s) {sorted(unknown)}; known: {', '.join(n for n, _ in variants)}")
        variants = [(n, p) for n, p in variants if n in args.variants]
    instances = {ds: [n for n in split_instance_names(ds, "sensitivity") if not args.instances or n in args.instances]
                 for ds in DATASETS}
    instances = {ds: names for ds, names in instances.items() if names}
    if not instances:
        ap.error("no sensitivity network matches --instances")
    if args.machine is not None:
        if args.n_seeds is not None or args.first_seed is not None:
            ap.error("--machine chooses the seed block itself: do not combine it with --n-seeds or --first-seed")
        try:
            seeds = list(machine_seeds(args.machine, "sensitivity"))
        except ValueError as e:
            ap.error(str(e))
    else:
        first = scfg["first_seed"] if args.first_seed is None else args.first_seed
        seeds = list(range(first, first + (scfg["n_seeds"] if args.n_seeds is None else args.n_seeds)))
    if args.resume and not args.resume.is_dir():
        ap.error(f"--resume: {args.resume} is not a folder")

    overrides = {"time_limit": args.time_limit} if args.time_limit else {}
    base = scfg["base"]
    exp_cfg = {**load_config("configs/experiments.yaml"), "algorithms": scfg["algorithms"],
               "lam_mult": float(base["lam_mult"]), **overrides}
    plan(instances, variants, seeds, scfg, exp_cfg["time_limit"], args.workers)
    todo = missing_initial(instances, variants, exp_cfg)
    print(f"S_0 files missing: {len(todo)}" + (f" (e.g. {todo[0][4]})" if todo else ""))
    if args.dry_run:
        return
    if todo and args.machine is not None and not args.prepare_initial:
        sys.exit("S_0 files are missing: build them once with --prepare-initial and share them (git) before a "
                 "--machine run, or each machine would start from its own S_0")
    if todo:
        build_initial(todo, exp_cfg, args.workers)
    if args.prepare_initial:
        return

    if args.resume:
        run_dir = args.resume
        check_resume(run_dir, scfg, exp_cfg)
    else:
        run_dir = new_run_dir("sensitivity", args.name, exp_cfg["results_dir"])
        write_run_meta(run_dir, "sensitivity", exp_cfg, {"sensitivity_config": scfg, "networks": instances,
                                                         "variants": [n for n, _ in variants], "seeds": seeds})
    jobs = [(run_dir, ds, inst, n, p, seeds, scfg, overrides, bool(args.resume))
            for n, p in variants for ds, names in instances.items() for inst in names]
    print(f"run folder {run_dir}: {len(jobs)} jobs", flush=True)
    failed = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(job, *j): j for j in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            j = futures[fut]
            try:
                print(f"[{i}/{len(jobs)}] done {fut.result()}", flush=True)
            except Exception as e:  # noqa: BLE001  # one failed job must not stop the others
                failed.append(f"{j[3]} {j[1]}/{j[2]}: {type(e).__name__}: {e}")
                print(f"[{i}/{len(jobs)}] FAILED {failed[-1]}", flush=True)
    print("wrote", run_dir)
    if failed:
        print(f"{len(failed)} job(s) failed; fix the cause and continue with --resume {run_dir}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
