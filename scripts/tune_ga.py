"""Tune an algorithm on the tuning networks and rank the grid points by mean rank (HYPERPARAMETERS.md 5.2, I12, D11).

The grid and the algorithm come from a tuning config: configs/tuning.yaml (GA, default) or another one given with
--config, e.g. configs/tuning_wir_ga.yaml (WIR-GA) or configs/tuning_repair_ls.yaml (B5).

Usage:
  python scripts/tune_ga.py --dry-run                       # plan and GA time budget, runs nothing
  python scripts/tune_ga.py --workers 7 [--name tune_ga]    # run the grid of configs/tuning.yaml, then score it
  python scripts/tune_ga.py --score results/tuning/<run>    # score an existing tuning run again
  python scripts/tune_ga.py --config configs/tuning_repair_ls.yaml --workers 7 --name tune_b5   # B5 grid
  python scripts/tune_ga.py --config configs/tuning_wir_ga.yaml --name tune_wir_ga --workers 7   # WIR-GA grid
Trial first: --instances polska --n-seeds 1 --time-limit 5.

Every grid point is a variant of one run: results/tuning/<run>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv.
Jobs (one per variant x network) run in parallel processes, one CPU thread each (D38). S_0 of every network is
built before the jobs start, so parallel jobs never write the same S_0 file. The ranking is printed and saved to
<run>/summary/; the chosen values are NOT written to the algorithm's config file (configs/ga.yaml, or the
algorithm's own file such as configs/wir_ga.yaml or configs/repair_ls.yaml) automatically (do it by hand,
then record the choice in DECISION_LOG.md).
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one thread per process (D38),
    os.environ[_var] = "1"  # forced (not setdefault), set before numpy loads; inherited by worker processes
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.utils import load_config
from src.events.store import load_scenario, scenario_path
from src.experiments.initial import get_or_compute_initial
from src.experiments.instances import split_instance_names
from src.experiments.run import (
    new_run_dir,
    run_experiment,
    write_run_meta,
)
from src.experiments.tuning import (
    grid_variants,
    load_tuning_meta,
    rank_table,
)

DATASETS = ("sndlib", "topology_zoo")


def job(run_dir: Path, dataset: str, instance: str, variant: str, params: dict, tcfg: dict, overrides: dict) -> str:
    """Run one variant on one network (all seeds) into the shared run folder."""
    seeds = range(tcfg["first_seed"], tcfg["first_seed"] + tcfg["n_seeds"])
    ov = {**overrides, "algorithm_configs": {tcfg["algorithm"]: params}}
    run_experiment(dataset, [instance], [tcfg["severity"]], seeds, overrides=ov, experiment="tuning",
                   variant=variant, variant_params=params, run_dir=run_dir)
    return f"{variant} {dataset}/{instance}"


def plan(instances: dict[str, list[str]], tcfg: dict, time_limit: float, workers: int) -> None:
    """Print the grid, the networks and the time budget if every solve used the full time limit."""
    ev_cfg, rho = load_config("configs/events.yaml"), load_config("configs/uav.yaml")["rho"]
    n_events = sum(len(load_scenario(scenario_path(ev_cfg, ds, inst, tcfg["severity"], s, rho)).events)
                   for ds, names in instances.items() for inst in names
                   for s in range(tcfg["first_seed"], tcfg["first_seed"] + tcfg["n_seeds"]))
    variants = grid_variants(tcfg["grid"])
    hours = len(variants) * n_events * time_limit / 3600
    print(f"grid: {len(variants)} configurations: {', '.join(n for n, _ in variants)}")
    for ds, names in instances.items():
        print(f"{ds}: {len(names)} networks: {', '.join(names)}")
    print(f"{tcfg['n_seeds']} seeds, severity {tcfg['severity']}, {n_events} events per configuration, "
          f"time limit {time_limit:g} s")
    print(f"time budget: {hours:.1f} CPU hours = {hours / workers:.1f} h with {workers} workers if perfectly "
          "balanced. The GA uses the whole time limit (D47); B5 stops at a local optimum, far sooner. "
          "Not included: building S_0 and candidate paths (Yen + LP after every event), I/O, uneven jobs")


def score(run_dir: Path) -> list[dict]:
    """Rank the variants of `run_dir` with the configs saved in its run_meta.yaml; print and save to <run>/summary/."""
    tcfg, algo_cfg, expected = load_tuning_meta(run_dir)
    rows = rank_table(run_dir, tcfg["grid"], tcfg["algorithm"], algo_cfg, expected)
    out = run_dir / "summary" / f"tuning_ranks_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{'variant':<16}{'mean rank':>10}{'mean gap %':>12}")
    for r in rows:
        print(f"{r['variant']:<16}{r['mean_rank']:>10.3f}{r['mean_gap_pct']:>12.3f}")
    r0 = rows[0]
    print(f"{r0['n_scenarios']} of {len(expected)} scenarios ranked; {r0['n_incomplete']} incomplete "
          f"(a variant missing or without a row for every event), {r0['n_missing']} with no CSV at all")
    target = tcfg.get("algorithm_config") or "the algorithm config (configs/ga.yaml or configs/<algorithm>.yaml)"
    print("best:", r0["variant"], {k: r0[k] for k in tcfg["grid"]}, f"-> copy into {target} by hand")
    print("wrote", out)
    return rows


def main() -> None:
    """Parse arguments; plan, run or score the tuning grid."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the plan and the time budget, run nothing")
    ap.add_argument("--score", type=Path, help="only score this existing tuning run folder (with its saved configs)")
    ap.add_argument("--config", default="configs/tuning.yaml",
                    help="tuning config: algorithm, grid, seeds (default GA; e.g. tuning_wir_ga.yaml, "
                         "tuning_repair_ls.yaml)")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (one CPU thread each)")
    ap.add_argument("--name", default="tune_ga", help="prefix of the run folder name")
    ap.add_argument("--instances", nargs="*", help="restrict to these tuning networks (trial runs)")
    ap.add_argument("--n-seeds", type=int, help="override n_seeds of the tuning config (trial runs)")
    ap.add_argument("--time-limit", type=float, help="override time_limit (trial runs)")
    args = ap.parse_args()

    if args.score:
        score(args.score)
        return
    tcfg = load_config(args.config)
    if args.n_seeds is not None:
        tcfg["n_seeds"] = args.n_seeds
    instances = {ds: [n for n in split_instance_names(ds, "tuning") if not args.instances or n in args.instances]
                 for ds in DATASETS}
    instances = {ds: names for ds, names in instances.items() if names}
    if not instances:
        ap.error("no tuning network matches --instances")
    time_limit = args.time_limit or load_config("configs/experiments.yaml")["time_limit"]
    plan(instances, tcfg, time_limit, args.workers)
    if args.dry_run:
        return

    overrides = {"algorithms": [tcfg["algorithm"]], "lam_mult": tcfg["lam_mult"]}
    if args.time_limit:
        overrides["time_limit"] = args.time_limit
    exp_cfg = {**load_config("configs/experiments.yaml"), **overrides}
    uav_cfg, ev_cfg = load_config("configs/uav.yaml"), load_config("configs/events.yaml")
    for ds, names in instances.items():  # S_0 once per network before any job (no two processes write one file)
        for inst in names:
            get_or_compute_initial(ds, inst, uav_cfg, ev_cfg, exp_cfg["initial_algorithm"],
                                   exp_cfg["initial_time_limit"])
    run_dir = new_run_dir("tuning", args.name, exp_cfg["results_dir"])
    write_run_meta(run_dir, "tuning", exp_cfg, {"tuning_config": tcfg, "networks": instances})
    jobs = [(run_dir, ds, inst, v, p, tcfg, overrides)
            for v, p in grid_variants(tcfg["grid"]) for ds, names in instances.items() for inst in names]
    print(f"run folder {run_dir}: {len(jobs)} jobs", flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(job, *j) for j in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            print(f"[{i}/{len(jobs)}] done {fut.result()}", flush=True)
    score(run_dir)


if __name__ == "__main__":
    main()
