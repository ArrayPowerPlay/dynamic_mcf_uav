"""Generate and store event scenarios (data/scenarios/<dataset>/<instance>/<severity>_seed<k>.json).

Usage: python scripts/make_scenarios.py --dataset sndlib --n-seeds 20 [--instances abilene geant]
       [--severities light medium heavy] [--first-seed 0] [--instance-seed 0]

Existing files are skipped (never overwritten). The LP of the unchanged network is solved once per
instance and shared by all seeds and severities.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Callable
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.evaluate import default_params  # noqa: E402
from src.core.loaders.base import RawNetwork  # noqa: E402
from src.core.loaders.repetita import load_repetita  # noqa: E402
from src.core.loaders.sndlib import load_sndlib  # noqa: E402
from src.core.lp import solve_lp_bound  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.events.generator import generate_scenario  # noqa: E402
from src.events.store import save_scenario, scenario_path  # noqa: E402


def list_instances(dataset: str, raw_dir: Path | None = None) -> dict[str, Callable[[], RawNetwork]]:
    """Map instance name -> loader for the dataset (topology_zoo: the networks in SELECTION.json)."""
    if dataset == "sndlib":
        return {f.stem: (lambda f=f: load_sndlib(f)) for f in sorted((ROOT / "data/raw/sndlib").glob("*.txt"))}
    raw_dir = raw_dir or ROOT / "data/raw/repetita"
    sel_file = raw_dir / "SELECTION.json"
    if not sel_file.exists():
        sys.exit(f"{sel_file} not found: run scripts/select_repetita.py first")
    out: dict[str, Callable[[], RawNetwork]] = {}
    for s in json.loads(sel_file.read_text())["selected"]:
        g, d = raw_dir / f"{s['network']}.graph", raw_dir / f"{s['network']}.{s['matrix']:04d}.demands"
        out[f"{s['network']}#{s['matrix']}"] = lambda g=g, d=d: load_repetita(g, d)
    return out


def main() -> None:
    """Parse arguments and write the missing scenario files."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", required=True, choices=["sndlib", "topology_zoo"])
    ap.add_argument("--n-seeds", type=int, required=True, help="seeds first-seed .. first-seed+n-1")
    ap.add_argument("--first-seed", type=int, default=0)
    ap.add_argument("--instances", nargs="*", help="instance names (default: all of the dataset)")
    ap.add_argument("--severities", nargs="*", help="default: all severities of configs/events.yaml")
    ap.add_argument("--raw-dir", type=Path, help="topology_zoo only: folder with SELECTION.json (default data/raw/repetita)")
    ap.add_argument("--instance-seed", type=int, default=0, help="seed passed to build_instance")
    args = ap.parse_args()

    uav_cfg = load_config("configs/uav.yaml")
    ev_cfg = load_config("configs/events.yaml")
    instances = list_instances(args.dataset, args.raw_dir)
    if args.instances:
        missing = set(args.instances) - set(instances)
        if missing:
            sys.exit(f"unknown instances: {sorted(missing)}")
        instances = {k: v for k, v in instances.items() if k in args.instances}
    severities = args.severities or list(ev_cfg["severities"])
    seeds = range(args.first_seed, args.first_seed + args.n_seeds)
    meta = {"events_config": ev_cfg, "uav_config": uav_cfg, "instance_seed": args.instance_seed}

    for load in instances.values():
        net, dem = build_instance(load(), UavConfig.from_dict(uav_cfg), args.instance_seed)
        params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
        todo = [(sev, s) for sev in severities for s in seeds
                if not scenario_path(ev_cfg, args.dataset, net.name, sev, s).exists()]
        if not todo:
            print(f"{net.name}: nothing to do")
            continue
        t0 = time.time()
        root_lp = solve_lp_bound(net, dem, params)
        for sev, s in todo:
            sc = generate_scenario(net, dem, sev, s, ev_cfg, dataset=args.dataset, params=params, root_lp=root_lp)
            save_scenario(replace(sc, meta=meta), scenario_path(ev_cfg, args.dataset, net.name, sev, s))
        print(f"{net.name}: wrote {len(todo)} files in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
