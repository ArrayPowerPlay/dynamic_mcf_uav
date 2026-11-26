"""Generate and store event scenarios (data/scenarios/rho<rho>/<split>/<dataset>/<instance>/<severity>_seed<k>.json).

Usage: python scripts/make_scenarios.py --dataset sndlib --n-seeds 20 [--instances abilene geant]
       [--severities light medium heavy] [--first-seed 0] [--instance-seed 0] [--rho 0.6]
       python scripts/make_scenarios.py --scalability [--n-seeds 5]   # brain@K1000 ... brain@K14311 (configs/scalability.yaml)

Existing files are skipped (never overwritten). The LP of the unchanged network is solved once per
instance and shared by all seeds and severities.
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.evaluate import default_params
from src.core.lp import solve_lp_bound
from src.core.utils import load_config
from src.events.generator import generate_scenario
from src.events.store import save_scenario, scenario_path
from src.experiments.instances import (
    build_named_instance,
    list_instances,
    scalability_names,
)


def main() -> None:
    """Parse arguments and write the missing scenario files."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", choices=["sndlib", "topology_zoo"], help="required unless --scalability")
    ap.add_argument("--scalability", action="store_true",
                    help="the scalability levels <network>@K<k> of configs/scalability.yaml (medium, its seeds and instance seed)")
    ap.add_argument("--n-seeds", type=int, help="seeds first-seed .. first-seed+n-1 (required unless --scalability)")
    ap.add_argument("--first-seed", type=int, default=0)
    ap.add_argument("--instances", nargs="*", help="instance names (default: all of the dataset)")
    ap.add_argument("--severities", nargs="*", help="default: all severities of configs/events.yaml")
    ap.add_argument("--raw-dir", type=Path, help="topology_zoo only: folder with SELECTION.json (default data/raw/repetita)")
    ap.add_argument("--instance-seed", type=int, help="seed passed to build_instance (default 0; --scalability: instance_seed of its config)")
    ap.add_argument("--rho", type=float, help="load level (default: rho of configs/uav.yaml); files go to the rho<rho> folder")
    args = ap.parse_args()
    scal = load_config("configs/scalability.yaml") if args.scalability else None
    if scal:
        if args.instances or args.dataset not in (None, scal["dataset"]):
            ap.error("--scalability takes its dataset and levels from configs/scalability.yaml")
        args.dataset = scal["dataset"]
        args.n_seeds = scal["n_seeds"] if args.n_seeds is None else args.n_seeds
        args.severities = args.severities or [scal["severity"]]
        if args.instance_seed is None:
            args.instance_seed = scal["instance_seed"]
    elif args.dataset is None or args.n_seeds is None:
        ap.error("--dataset and --n-seeds are required (or use --scalability)")
    args.instance_seed = args.instance_seed or 0

    uav_cfg = load_config("configs/uav.yaml")
    if args.rho is not None:
        uav_cfg["rho"] = args.rho
    ev_cfg = load_config("configs/events.yaml")
    try:
        names = scalability_names(scal) if scal else list(list_instances(args.dataset, args.raw_dir))
    except FileNotFoundError as e:
        sys.exit(str(e))
    if args.instances:
        missing = set(args.instances) - set(names)
        if missing:
            sys.exit(f"unknown instances: {sorted(missing)}")
        names = [n for n in names if n in args.instances]
    severities = args.severities or list(ev_cfg["severities"])
    seeds = range(args.first_seed, args.first_seed + args.n_seeds)
    meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": args.instance_seed}

    for name in names:
        net, dem = build_named_instance(args.dataset, name, uav_cfg, args.instance_seed, args.raw_dir)
        params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
        todo = [(sev, s) for sev in severities for s in seeds
                if not scenario_path(ev_cfg, args.dataset, net.name, sev, s, uav_cfg["rho"]).exists()]
        if not todo:
            print(f"{net.name}: nothing to do")
            continue
        t0 = time.time()
        root_lp = solve_lp_bound(net, dem, params)
        for sev, s in todo:
            sc = generate_scenario(net, dem, sev, s, ev_cfg, dataset=args.dataset, params=params, root_lp=root_lp)
            save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, args.dataset, net.name, sev, s, uav_cfg["rho"]))
        print(f"{net.name}: wrote {len(todo)} files in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
