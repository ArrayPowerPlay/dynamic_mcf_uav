"""Compare the eviction rules of the repair-only baseline B2 on generated event scenarios (read-only).

Usage: python scripts/compare_evict_rules.py [--instances abilene polska geant nobel-eu france germany50]
       [--n-seeds 5] [--seeds-override germany50=3] [--severities light medium heavy]

For every (instance, severity, seed) the instance (configs/uav.yaml) is solved once by the MILP to get the
starting solution; then each rule of src/algorithms/repair.EVICT_RULES follows its own trajectory through
the events (its repaired solution becomes the old solution of the next event). Yen lists are computed once
per event and each trajectory's old paths are injected (core/candidates.add_old_paths), so all rules choose
from the shared candidate set. Raw rows go to results/evict_rules_<timestamp>.csv (never overwritten); a
summary with a paired Wilcoxon test against 'largest' (per-scenario mean objective / LP bound) is printed.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.algorithms import milp, repair  # noqa: E402
from src.algorithms.repair import EVICT_RULES  # noqa: E402
from src.core.candidates import add_old_paths, build_candidates  # noqa: E402
from src.core.evaluate import default_params, evaluate  # noqa: E402
from src.core.loaders.sndlib import load_sndlib  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.events.generator import generate_scenario, replay  # noqa: E402

FIELDS = ["net", "sev", "seed", "t", "kind", "rule", "ratio", "dropped", "churn", "evicted", "feasible"]


def run(instances: list[str], n_seeds: dict[str, int], severities: list[str]) -> list[dict]:
    """One row per (instance, severity, seed, event, rule)."""
    ev_cfg = load_config("configs/events.yaml")
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    rows = []
    for name in instances:
        net, dem = build_instance(load_sndlib(ROOT / f"data/raw/sndlib/{name}.txt"), cfg, 0)
        p = default_params(net, dem)
        old0 = milp.solve(net, dem, params=p, time_limit=60).solution
        for sev in severities:
            for seed in range(n_seeds[name]):
                sc = generate_scenario(net, dem, sev, seed, ev_cfg, dataset="sndlib", params=p)
                olds = {r: old0 for r in EVICT_RULES}
                for t, (n_t, lb) in enumerate(zip(replay(net, sc.events), sc.lp_bounds[1:]), 1):
                    yen = build_candidates(n_t, dem, inject_old_path=False)
                    for rule in EVICT_RULES:
                        cs = add_old_paths(n_t, dem, yen, olds[rule])
                        r = repair.solve(n_t, dem, olds[rule], params=p, candidates=cs, evict_rule=rule)
                        e = evaluate(n_t, dem, r.solution, olds[rule], p)
                        rows.append({"net": name, "sev": sev, "seed": seed, "t": t, "kind": sc.events[t - 1].kind,
                                     "rule": rule, "ratio": e.objective / lb, "dropped": e.n_dropped,
                                     "churn": e.churn, "evicted": r.meta["n_evicted"], "feasible": e.feasible})
                        olds[rule] = r.solution
                print(f"{name} {sev} seed{seed}: {len(sc.events)} events", flush=True)
    return rows


def summarise(rows: list[dict]) -> None:
    """Per-scenario mean objective / LB bound per rule, paired against 'largest'."""
    scen: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        scen[(r["net"], r["sev"], r["seed"])][r["rule"]].append((r["ratio"], r["dropped"], r["churn"]))
    base = np.array([np.mean([x[0] for x in d["largest"]]) for d in scen.values()])
    print(f"{len(scen)} scenarios; rule: mean obj/LB, median, dropped, churn, better/worse/tie vs largest, p")
    for rule in EVICT_RULES:
        x = np.array([np.mean([v[0] for v in d[rule]]) for d in scen.values()])
        drop = sum(v[1] for d in scen.values() for v in d[rule])
        churn = sum(v[2] for d in scen.values() for v in d[rule])
        diff = x - base
        b, w = int((diff < -1e-12).sum()), int((diff > 1e-12).sum())
        p = wilcoxon(x, base).pvalue if b + w > 0 else float("nan")
        print(f"  {rule:22s} {x.mean():.4f} {np.median(x):.4f} {drop:6d} {churn:6d} {b}/{w}/{len(x) - b - w} p={p:.3g}")


def main() -> None:
    """Parse arguments, run, write the CSV and print the summary."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--instances", nargs="*",
                    default=["abilene", "polska", "geant", "nobel-eu", "france", "germany50"])
    ap.add_argument("--n-seeds", type=int, default=5)
    ap.add_argument("--seeds-override", nargs="*", default=["germany50=3"], help="instance=n_seeds")
    ap.add_argument("--severities", nargs="*", default=["light", "medium", "heavy"])
    args = ap.parse_args()
    n_seeds = {name: args.n_seeds for name in args.instances}
    n_seeds.update({k: int(v) for k, v in (s.split("=") for s in args.seeds_override)})
    rows = run(args.instances, n_seeds, args.severities)
    out = ROOT / "results" / f"evict_rules_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("x", newline="") as f:  # "x": never overwrite
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("wrote", out)
    summarise(rows)


if __name__ == "__main__":
    main()
