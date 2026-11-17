"""Run an experiment on stored scenarios; write results/<experiment>/<name>_<timestamp>/[<variant>/]<dataset>/<instance>/<severity>_seed<N>.csv.

Usage: python scripts/run_experiment.py --dataset sndlib --instances abilene --severities light medium heavy
       --n-seeds 20 [--first-seed 0] [--name main]
       (or --split tuning|sensitivity|test instead of --instances, see configs/network_split.yaml)
       [--experiment main|scalability] [--lam-mult M]
       Tuning runs use scripts/tune_ga.py (each grid point is a variant, DATA_LAYOUT.md B.5). Sensitivity runs
       (rho, lam_mult, k_paths) need a runner that applies every swept value; not written yet, so this script
       does not take a variant: a variant label that does not match the effective settings would be wrong.

Scenarios must exist (scripts/make_scenarios.py). Algorithms and budgets: configs/experiments.yaml.
Try a small run first (one instance, 1-2 seeds, small time_limit) before the full grid.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.utils import load_config  # noqa: E402
from src.experiments.instances import list_instances, split_instance_names  # noqa: E402
from src.experiments.run import run_experiment  # noqa: E402


def main() -> None:
    """Parse arguments and run the grid."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", required=True, choices=["sndlib", "topology_zoo"])
    ap.add_argument("--instances", nargs="*", help="default: all instances of the dataset")
    ap.add_argument("--split", choices=["tuning", "sensitivity", "test"], help="use the tuning, sensitivity or test networks of configs/network_split.yaml (D10, D31)")
    ap.add_argument("--severities", nargs="*", help="default: all severities of configs/events.yaml")
    ap.add_argument("--n-seeds", type=int, required=True)
    ap.add_argument("--first-seed", type=int, default=0)
    ap.add_argument("--name", default="main", help="prefix of the run folder name")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    ap.add_argument("--algorithms", nargs="*", help="override the algorithm list (trial runs)")
    ap.add_argument("--initial-algorithm", help="override initial_algorithm (builds the starting solution on G_0)")
    ap.add_argument("--experiment", default="main", choices=["main", "scalability"],
                    help="tuning: scripts/tune_ga.py; sensitivity: runner not written yet")
    ap.add_argument("--lam-mult", type=float, help="override lam_mult (lambda = lam_mult * cbar of S_0)")
    args = ap.parse_args()
    overrides = {k: v for k, v in (("time_limit", args.time_limit), ("algorithms", args.algorithms),
                                   ("initial_algorithm", args.initial_algorithm), ("lam_mult", args.lam_mult))
                 if v is not None}
    if args.instances and args.split:
        ap.error("--instances and --split are mutually exclusive")
    if args.split:
        instances = split_instance_names(args.dataset, args.split)
    else:
        instances = args.instances or list(list_instances(args.dataset))
    severities = args.severities or list(load_config("configs/events.yaml")["severities"])
    seeds = range(args.first_seed, args.first_seed + args.n_seeds)
    print("wrote", run_experiment(args.dataset, instances, severities, seeds, args.name, overrides,
                                  args.experiment))


if __name__ == "__main__":
    main()
