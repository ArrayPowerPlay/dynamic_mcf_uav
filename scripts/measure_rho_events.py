"""Measure how the load level rho and the event severity interact (read-only; changes nothing).

Usage: python scripts/measure_rho_events.py [--instances abilene sun polska nobel-us]
       [--rhos 0.4 0.6 0.8] [--severities light medium heavy] [--n-seeds 5] [--first-seed 0]
       [--events-config configs/events.yaml]

For every (instance, rho, severity, seed) it builds the instance calibrated to rho, generates a
scenario with the CURRENT event generator and, after every event t = 0..T, solves the min-max
utilisation LP z*_t of the damaged network (smallest possible fullest-link load when everything is
carried, flows splittable). z*_t > 1 means volume must be dropped even with splitting.
Raw rows go to results/rho_events_<timestamp>.csv (never overwritten); a summary is printed.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.evaluate import default_params  # noqa: E402
from src.core.loaders.sndlib import load_sndlib  # noqa: E402
from src.core.lp import min_max_utilization, solve_lp_bound  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402
from src.events.generator import generate_scenario, replay  # noqa: E402

FIELDS = ["dataset", "instance", "rho", "severity", "seed", "n_events", "t", "kind", "z_star",
          "cap_left", "gamma"]


def measure_scenario(net, dem, sc, gamma: float) -> list[dict]:
    """One CSV row per time step t = 0..T of scenario `sc` (t = 0 is the unchanged network)."""
    nets = [net] + replay(net, sc.events)
    kinds = ["start"] + [e.kind for e in sc.events]
    cap0 = float(net.capacity[net.usable_mask()].sum())
    rows = []
    for t, (g, kind) in enumerate(zip(nets, kinds)):
        rows.append({"dataset": sc.dataset, "instance": sc.instance, "severity": sc.severity,
                     "seed": sc.seed, "n_events": len(sc.events), "t": t, "kind": kind,
                     "z_star": min_max_utilization(g, dem),
                     "cap_left": float(g.capacity[g.usable_mask()].sum()) / cap0, "gamma": gamma})
    return rows


def summarise(rows: list[dict]) -> None:
    """Print, per (rho, severity): events realised, final z*, share infeasible, first bad step."""
    print("\nrho  severity  scen  events mean/median/min  cap_left_T  z*_T median [min-max]  z*_T>1   first t with z*>1")
    for rho in sorted({r["rho"] for r in rows}):
        for sev in dict.fromkeys(r["severity"] for r in rows):
            sel = [r for r in rows if r["rho"] == rho and r["severity"] == sev]
            runs: dict[tuple, list[dict]] = {}
            for r in sel:
                runs.setdefault((r["instance"], r["seed"]), []).append(r)
            last = [v[-1] for v in runs.values()]
            z_t = np.array([r["z_star"] for r in last])
            first = [next((r["t"] for r in v if r["z_star"] > 1 + 1e-9), None) for v in runs.values()]
            bad = [f for f in first if f is not None]
            first_bad = f"{np.mean(bad):.1f}" if bad else "-"
            ev = np.array([r["n_events"] for r in last])
            print(f"{rho:<4} {sev:<8} {len(runs):>4}  {ev.mean():>8.1f} /{np.median(ev):>4.0f} /{ev.min():>3}"
                  f"  {np.mean([r['cap_left'] for r in last]):>9.2f}  "
                  f"{np.median(z_t):>8.2f} [{z_t.min():.2f}-{z_t.max():.2f}]"
                  f"  {len(bad) / len(first):>6.0%}   {first_bad}")


def main() -> None:
    """Parse arguments, run the grid, write the CSV and print the summary."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--instances", nargs="*", default=["abilene", "sun", "polska", "nobel-us"])
    ap.add_argument("--rhos", nargs="*", type=float, default=[0.4, 0.6, 0.8])
    ap.add_argument("--severities", nargs="*", help="default: all severities of configs/events.yaml")
    ap.add_argument("--events-config", default="configs/events.yaml",
                    help="events YAML to measure (use a copy to try parameters without editing the real one)")
    ap.add_argument("--n-seeds", type=int, default=5)
    ap.add_argument("--first-seed", type=int, default=0)
    args = ap.parse_args()

    uav_cfg = load_config("configs/uav.yaml")
    ev_cfg = load_config(args.events_config)
    severities = args.severities or list(ev_cfg["severities"])
    rows: list[dict] = []
    t0 = time.time()
    for name in args.instances:
        path = ROOT / "data/raw/sndlib" / f"{name}.txt"
        if not path.exists():
            sys.exit(f"unknown instance {name!r}")
        raw = load_sndlib(path)
        for rho in args.rhos:
            net, dem = build_instance(raw, UavConfig.from_dict({**uav_cfg, "rho": rho}), 0)
            params = default_params(net, dem, factor=ev_cfg["penalty_factor"])
            root_lp = solve_lp_bound(net, dem, params)
            gamma = max(d.value for d in dem) / float(np.median(net.capacity))
            for sev in severities:
                for seed in range(args.first_seed, args.first_seed + args.n_seeds):
                    sc = generate_scenario(net, dem, sev, seed, ev_cfg, dataset="sndlib",
                                           params=params, root_lp=root_lp)
                    rows += [{**r, "rho": rho} for r in measure_scenario(net, dem, sc, gamma)]
            print(f"{name} rho={rho}: done ({time.time() - t0:.0f}s)", flush=True)

    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"rho_events_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    with out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote {len(rows)} rows to {out.relative_to(ROOT)}")
    summarise(rows)


if __name__ == "__main__":
    main()
