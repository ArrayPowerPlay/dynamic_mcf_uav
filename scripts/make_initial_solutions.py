"""Generate and store initial solutions S_0 on G_0 (data/initial/rho<rho>[_lp]/<dataset>/<instance>.json).

Usage:
    python scripts/make_initial_solutions.py --dataset sndlib --instances abilene
    python scripts/make_initial_solutions.py --dataset sndlib --rho 0.4
    python scripts/make_initial_solutions.py --dataset all --rho 0.4
    python scripts/make_initial_solutions.py --dataset all --rho all
    python scripts/make_initial_solutions.py --dataset all --rho all --shard 0/8   # run 8 of these in parallel (0/8 ... 7/8)

Existing files are skipped by default (use --force to overwrite). S_0 is chosen from the Yen + LP candidate set
(D37, folder rho<rho>_lp) when `lp_paths` is true in configs/candidates.yaml; --yen-only gives the old plain-Yen
set (folder rho<rho>).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.candidates import lp_paths_enabled  # noqa: E402
from src.core.evaluate import default_params  # noqa: E402
from src.core.split import split_of  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.experiments.initial import compute_initial, initial_path, save_initial  # noqa: E402
from src.experiments.instances import list_instances  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", default="all", choices=["sndlib", "topology_zoo", "all"],
                    help="which dataset to process (default: all)")
    ap.add_argument("--rho", default="0.4",
                    help="rho load level: '0.4', '0.6', '0.8', or 'all' (default: 0.4)")
    ap.add_argument("--split", default="all", choices=["tuning", "sensitivity", "test", "excluded", "all"],
                    help="filter instances by split (default: all)")
    ap.add_argument("--instances", nargs="*", help="specific instance names (default: all matching split)")
    ap.add_argument("--algorithm", help="initial algorithm (default: initial_algorithm in configs/experiments.yaml)")
    ap.add_argument("--time-limit", type=float,
                    help="time limit in seconds (default: initial_time_limit in configs/experiments.yaml)")
    ap.add_argument("--k-paths", type=int, default=10, help="number of candidate paths (default: 10)")
    ap.add_argument("--instance-seed", type=int, default=0, help="seed passed to build_instance (default: 0)")
    ap.add_argument("--shard", default="0/1", help="I/N: process only every N-th task starting at I (parallel runs)")
    ap.add_argument("--yen-only", action="store_true", help="plain Yen candidate set, no LP paths (old folder rho<rho>)")
    ap.add_argument("--raw-dir", type=Path, help="topology_zoo raw repetita directory (optional)")
    ap.add_argument("--force", action="store_true", help="overwrite existing initial solution files")
    return ap.parse_args()


def main() -> None:
    """Run generation of initial solutions."""
    args = parse_args()
    exp_cfg = load_config("configs/experiments.yaml")
    ev_cfg = load_config("configs/events.yaml")
    uav_base_cfg = load_config("configs/uav.yaml")

    initial_algo = args.algorithm or exp_cfg.get("initial_algorithm", "milp")
    time_limit = args.time_limit if args.time_limit is not None else float(exp_cfg.get("initial_time_limit", 60.0))
    k_paths = args.k_paths
    instance_seed = args.instance_seed
    penalty_factor = float(ev_cfg.get("penalty_factor", 10.0))
    lp_paths = lp_paths_enabled(False if args.yen_only else None)

    datasets = ["sndlib", "topology_zoo"] if args.dataset == "all" else [args.dataset]
    rho_list = [0.4, 0.6, 0.8] if args.rho == "all" else [float(args.rho)]

    tasks: list[tuple[float, str, str]] = []
    for rho in rho_list:
        for ds in datasets:
            try:
                available = list_instances(ds, args.raw_dir)
            except FileNotFoundError as e:
                print(f"Warning: {e}, skipping dataset {ds}")
                continue

            inst_names = list(available)
            if args.instances:
                missing = set(args.instances) - set(inst_names)
                if missing and args.dataset != "all":
                    sys.exit(f"unknown instances for {ds}: {sorted(missing)}")
                inst_names = [n for n in inst_names if n in args.instances]
            elif args.split != "all":
                inst_names = [n for n in inst_names if split_of(ds, n) == args.split]
            elif rho in (0.6, 0.8):
                # By default, rho 0.6 and 0.8 only cover the sensitivity split
                inst_names = [n for n in inst_names if split_of(ds, n) == "sensitivity"]

            for name in inst_names:
                tasks.append((rho, ds, name))

    shard, n_shards = (int(x) for x in args.shard.split("/"))
    if not 0 <= shard < n_shards:
        sys.exit(f"--shard {args.shard}: need 0 <= I < N")
    tasks = tasks[shard::n_shards]
    if not tasks:
        print("No instances to process.")
        return

    print(f"Found {len(tasks)} instance tasks to process with algorithm '{initial_algo}' (time_limit={time_limit}s, lp_paths={lp_paths})...")
    skipped, done = 0, 0
    t_start = time.time()

    for idx, (rho, ds, name) in enumerate(tasks, 1):
        target_path = initial_path(ds, name, rho, k_paths=k_paths, lp_paths=lp_paths)
        if target_path.exists() and not args.force:
            skipped += 1
            continue

        uav_cfg = dict(uav_base_cfg)
        uav_cfg["rho"] = rho
        raw_loader = list_instances(ds, args.raw_dir)[name]
        raw = raw_loader()
        net, dem = build_instance(raw, UavConfig.from_dict(uav_cfg), instance_seed)
        params = default_params(net, dem, factor=penalty_factor)

        t0 = time.time()
        sol, meta = compute_initial(
            net, dem, initial_algo=initial_algo, time_limit=time_limit,
            params=params, k_paths=k_paths, seed=instance_seed,
            dataset=ds, instance=name, rho=rho, lp_paths=lp_paths
        )
        save_initial(sol, target_path, meta)
        done += 1
        dur = time.time() - t0
        print(f"[{idx}/{len(tasks)}] {ds}/{name} (rho={rho}): {len(dem)} demands, "
              f"obj={meta['objective']:.2f}, feas={meta['feasible']}, drop={meta['n_dropped']}, "
              f"status={meta.get('status', 'done')}, took {dur:.2f}s", flush=True)

    print(f"Finished: {done} computed, {skipped} skipped in {time.time() - t_start:.1f}s.", flush=True)


if __name__ == "__main__":
    main()

