"""Run an experiment on stored scenarios; write results/<experiment>/<name>_<timestamp>/[<variant>/]<dataset>/<instance>/<severity>_seed<N>.csv.

Usage: python scripts/run_experiment.py --dataset sndlib --instances abilene --severities light medium heavy
       --n-seeds 20 [--first-seed 0] [--name main]
       (or --split tuning|sensitivity|test instead of --instances, see configs/network_split.yaml)
       [--experiment main|scalability] [--lam-mult M]
       Scalability: --experiment scalability --dataset sndlib [--instances brain@K1000 ...]; the default instances are
       the levels of configs/scalability.yaml (brain@K1000 ... brain@K14311), the default severity is its `medium` and the
       default algorithms are its `algorithms` (the 6 of EVAL_METHODS.md section 5, no B1) unless --algorithms is given.
       Team runs: --machine m (1..5) instead of --n-seeds/--first-seed. Machine m takes its own block of seeds for the
       chosen --experiment (configs/machines.yaml; main: 4 seeds each, 0-3 ... 16-19), the same for every network and
       algorithm, so the five machines never overlap and their CSVs merge into the full 20 seeds.
       Resume an interrupted run: repeat the same command (without --name) plus --resume results/<experiment>/<name>_<timestamp>;
       scenarios whose CSV exists are skipped, and the settings (with the same overrides) must match the folder's run_meta.yaml.
       Tuning runs use scripts/tune_ga.py (each grid point is a variant, DATA_LAYOUT.md B.5); sensitivity runs
       (rho, lam_mult, k_paths) use scripts/run_sensitivity.py, which applies every swept value. This script does not
       take a variant: a variant label that does not match the effective settings would be wrong.

Scenarios must exist (scripts/make_scenarios.py). Algorithms and budgets: configs/experiments.yaml.
Try a small run first (one instance, 1-2 seeds, small time_limit) before the full grid.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.utils import load_config
from src.experiments.instances import (
    list_instances,
    scalability_names,
    split_instance_names,
)
from src.experiments.machines import machine_seeds
from src.experiments.run import run_experiment


def main() -> None:
    """Parse arguments and run the grid."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", required=True, choices=["sndlib", "topology_zoo"])
    ap.add_argument("--instances", nargs="*", help="default: all instances of the dataset")
    ap.add_argument("--split", choices=["tuning", "sensitivity", "test"], help="use the tuning, sensitivity or test networks of configs/network_split.yaml (D10, D31)")
    ap.add_argument("--severities", nargs="*", help="default: all severities of configs/events.yaml")
    ap.add_argument("--n-seeds", type=int, help="number of seeds (not with --machine)")
    ap.add_argument("--first-seed", type=int, help="first seed, default 0 (not with --machine)")
    ap.add_argument("--machine", type=int, metavar="M",
                    help="team machine 1..n_machines: run that machine's own seed block (configs/machines.yaml)")
    ap.add_argument("--name", help="prefix of the run folder name (default: main)")
    ap.add_argument("--resume", metavar="RUN_DIR", help="continue this existing run folder, skipping finished scenarios")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    ap.add_argument("--algorithms", nargs="*", help="override the algorithm list (trial runs)")
    ap.add_argument("--initial-algorithm", help="override initial_algorithm (builds the starting solution on G_0)")
    ap.add_argument("--experiment", default="main", choices=["main", "scalability"],
                    help="tuning: scripts/tune_ga.py; sensitivity: scripts/run_sensitivity.py")
    ap.add_argument("--lam-mult", type=float, help="override lam_mult (lambda = lam_mult * cbar of S_0)")
    args = ap.parse_args()
    overrides = {k: v for k, v in (("time_limit", args.time_limit), ("algorithms", args.algorithms),
                                   ("initial_algorithm", args.initial_algorithm), ("lam_mult", args.lam_mult))
                 if v is not None}
    if args.experiment == "scalability" and "algorithms" not in overrides:
        overrides["algorithms"] = load_config("configs/scalability.yaml")["algorithms"]
    if args.instances and args.split:
        ap.error("--instances and --split are mutually exclusive")
    if args.resume and args.name:
        ap.error("--name and --resume are mutually exclusive (resume keeps the folder's name)")
    if args.resume and not Path(args.resume).is_dir():
        ap.error(f"--resume: {args.resume} is not a folder")
    scal = load_config("configs/scalability.yaml") if args.experiment == "scalability" else None
    if scal and args.dataset != scal["dataset"]:
        ap.error(f"the scalability experiment runs on {scal['dataset']} (configs/scalability.yaml)")
    if args.split:
        instances = split_instance_names(args.dataset, args.split)
    elif args.instances:
        instances = args.instances
    else:
        instances = scalability_names(scal) if scal else list(list_instances(args.dataset))
    severities = args.severities or ([scal["severity"]] if scal else list(load_config("configs/events.yaml")["severities"]))
    if args.machine is not None:
        if args.n_seeds is not None or args.first_seed is not None:
            ap.error("--machine chooses the seed block itself: do not combine it with --n-seeds or --first-seed")
        try:
            seeds = machine_seeds(args.machine, args.experiment)
        except ValueError as e:
            ap.error(str(e))
        print(f"machine {args.machine}: {args.experiment} seeds {seeds.start}-{seeds.stop - 1}", flush=True)
    else:
        if args.n_seeds is None:
            ap.error("one of --machine or --n-seeds is required")
        first = args.first_seed or 0
        seeds = range(first, first + args.n_seeds)
    print("wrote", run_experiment(args.dataset, instances, severities, seeds, args.name or "main", overrides,
                                  args.experiment, run_dir=Path(args.resume) if args.resume else None,
                                  resume=bool(args.resume)))


if __name__ == "__main__":
    main()
