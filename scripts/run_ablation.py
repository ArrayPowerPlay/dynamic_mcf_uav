"""Run the WIR-GA ablation (one variant of configs/wir_ga.yaml at a time) on the sensitivity networks (TASKS I32).

Writes results/ablation/<name>_<timestamp>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv, one folder per
variant (full, no_anchor, ..., b3_like; configs/ablation.yaml), WIR-GA only, severity medium, lambda = 1 x cbar.

Usage:
  python scripts/run_ablation.py --dry-run                        # variants, networks, seeds, time budget
  python scripts/run_ablation.py --machine m --workers 7 --name abl   # team run: machine m (1..5) takes 2 seeds
  python scripts/run_ablation.py --resume results/ablation/<run> ...  # repeat the first command's options
Trial first: --instances abilene --n-seeds 1 --time-limit 3.

S_0 is the main one (data/initial/rho0.4_lp/), shared through git; a missing file stops the run. Jobs (variant x
network, all seeds) run in parallel processes, one CPU thread each (D38). A failed job does not stop the others;
the exit code is 1 if any failed, and --resume then runs only the missing scenarios.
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
from src.experiments.ablation import ablation_instances, ablation_variants, missing_initial, run_variant
from src.experiments.machines import machine_seeds
from src.experiments.run import new_run_dir, write_run_meta
from src.experiments.sensitivity import check_resume


def plan(instances: dict, variants: list, seeds: list[int], acfg: dict, time_limit: float, workers: int) -> None:
    """Print the variants, the networks and the time budget if every solve used the full time limit."""
    ev_cfg, rho = load_config("configs/events.yaml"), load_config("configs/uav.yaml")["rho"]
    n_events = sum(len(load_scenario(scenario_path(ev_cfg, ds, inst, acfg["severity"], s, rho)).events)
                   for ds, names in instances.items() for inst in names for s in seeds)
    hours = len(variants) * n_events * time_limit / 3600
    print(f"{len(variants)} variants: {', '.join(n for n, _ in variants)}")
    for ds, names in instances.items():
        print(f"{ds}: {len(names)} networks: {', '.join(names)}")
    print(f"seeds {seeds[0]}-{seeds[-1]} ({len(seeds)}), severity {acfg['severity']}, WIR-GA only, "
          f"{n_events} (network, seed, event) cases per variant, time limit {time_limit:g} s")
    print(f"time budget: {hours:.1f} CPU hours = {hours / workers:.1f} h with {workers} workers if perfectly balanced "
          "(the GA uses the whole limit). Not included: candidate paths (Yen + LP after every event), I/O")


def job(run_dir: Path, dataset: str, instance: str, name: str, overrides: dict, seeds: list[int], acfg: dict,
        shared: dict, resume: bool) -> str:
    """One (variant, network) job of the pool; returns its summary line."""
    return run_variant(run_dir, dataset, instance, name, overrides, seeds, acfg, shared, resume)


def main() -> None:
    """Parse arguments; plan, then run (or resume) the ablation grid."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/ablation.yaml", help="ablation config (second run: configs/ablation_v2.yaml)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    ap.add_argument("--instances", nargs="*", help="restrict to these networks of the split (trial runs)")
    ap.add_argument("--variants", nargs="*", help="restrict to these variant names (trial runs)")
    ap.add_argument("--machine", type=int, metavar="M",
                    help="team machine 1..n_machines: its own seed block (configs/machines.yaml), not with --n-seeds")
    ap.add_argument("--n-seeds", type=int, help="number of seeds (default: n_seeds of configs/ablation.yaml)")
    ap.add_argument("--first-seed", type=int, help="first seed (default: first_seed of the config)")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (one CPU thread each)")
    ap.add_argument("--name", default="ablation", help="prefix of the run folder name")
    ap.add_argument("--resume", metavar="RUN_DIR", type=Path, help="continue this run folder, skipping finished scenarios")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    args = ap.parse_args()

    acfg = load_config(args.config)
    variants = ablation_variants(acfg)
    if args.variants:
        unknown = set(args.variants) - {n for n, _ in variants}
        if unknown:
            ap.error(f"unknown variant(s) {sorted(unknown)}; known: {', '.join(n for n, _ in variants)}")
        variants = [(n, o) for n, o in variants if n in args.variants]
    instances = {ds: [n for n in names if not args.instances or n in args.instances]
                 for ds, names in ablation_instances(acfg).items()}
    instances = {ds: names for ds, names in instances.items() if names}
    if not instances:
        ap.error(f"no {acfg['split']} network matches --instances")
    if args.machine is not None:
        if args.n_seeds is not None or args.first_seed is not None:
            ap.error("--machine chooses the seed block itself: do not combine it with --n-seeds or --first-seed")
        try:
            seeds = list(machine_seeds(args.machine, "ablation"))
        except ValueError as e:
            ap.error(str(e))
    else:
        first = acfg["first_seed"] if args.first_seed is None else args.first_seed
        seeds = list(range(first, first + (acfg["n_seeds"] if args.n_seeds is None else args.n_seeds)))
    if args.resume and not args.resume.is_dir():
        ap.error(f"--resume: {args.resume} is not a folder")

    shared = {"time_limit": args.time_limit} if args.time_limit else {}
    exp_cfg = {**load_config("configs/experiments.yaml"), "algorithms": ["wir_ga"],
               "lam_mult": float(acfg["lam_mult"]), **shared}
    plan(instances, variants, seeds, acfg, exp_cfg["time_limit"], args.workers)
    missing = missing_initial(instances, exp_cfg)
    if missing:
        sys.exit(f"S_0 files are missing (e.g. {missing[0]}): they are shared through git; pull main")
    if args.dry_run:
        return

    if args.resume:
        run_dir = args.resume
        check_resume(run_dir, acfg, exp_cfg, experiment="ablation", config_key="ablation_config")
    else:
        run_dir = new_run_dir("ablation", args.name, acfg.get("results_dir") or exp_cfg["results_dir"])
        write_run_meta(run_dir, "ablation", exp_cfg, {"ablation_config": acfg, "networks": instances,
                                                      "variants": [n for n, _ in variants], "seeds": seeds})
    jobs = [(run_dir, ds, inst, n, o, seeds, acfg, shared, bool(args.resume))
            for n, o in variants for ds, names in instances.items() for inst in names]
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
