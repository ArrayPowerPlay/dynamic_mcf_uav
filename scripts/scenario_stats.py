"""Count realised events per scenario file (data/scenarios/rho<rho>/<split>/<dataset>/<instance>/<severity>_seed<k>.json).

Usage: python scripts/scenario_stats.py [--scenario-dir data/scenarios/rho0.4] [--out results/scenario_stats.csv]

Prints one row per (dataset, severity): files, share with the full n_events, mean and minimum number of
realised events. With --out, also writes one row per (dataset, instance, severity) to a CSV; an existing
CSV is never overwritten. Documented in docs/events/EVENTS_GENERATION.md section 7.2.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def count_events(scenario_dir: Path) -> dict[tuple[str, str, str], list[int]]:
    """Map (dataset, instance, severity) -> realised event count of every seed's scenario file."""
    counts: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for f in sorted(scenario_dir.glob("*/*/*/*_seed*.json")):
        severity = f.stem.split("_seed")[0]
        counts[(f.parent.parent.name, f.parent.name, severity)].append(len(json.loads(f.read_text())["events"]))
    return counts


def main() -> None:
    """Print the per-dataset summary and optionally write the per-instance CSV."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenario-dir", type=Path, default=ROOT / "data/scenarios/rho0.4", help="one rho folder")
    ap.add_argument("--n-events", type=int, default=10, help="events a complete scenario has (configs/events.yaml)")
    ap.add_argument("--out", type=Path, help="optional per-instance CSV (never overwritten)")
    args = ap.parse_args()

    counts = count_events(args.scenario_dir)
    if not counts:
        sys.exit(f"no scenario files under {args.scenario_dir}")

    pooled: dict[tuple[str, str], list[int]] = defaultdict(list)
    for (ds, _, sev), v in counts.items():
        pooled[(ds, sev)].extend(v)
    print("dataset        severity  files  full  mean  min")
    for (ds, sev), v in sorted(pooled.items()):
        full = sum(x >= args.n_events for x in v)
        print(f"{ds:<14} {sev:<8} {len(v):>6} {full:>5} {statistics.mean(v):>5.2f} {min(v):>4}")

    if args.out:
        if args.out.exists():
            sys.exit(f"{args.out} exists; not overwriting")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["dataset", "instance", "severity", "n_files", "mean_events", "min_events"])
            for (ds, inst, sev), v in sorted(counts.items()):
                w.writerow([ds, inst, sev, len(v), f"{statistics.mean(v):.2f}", min(v)])


if __name__ == "__main__":
    main()
