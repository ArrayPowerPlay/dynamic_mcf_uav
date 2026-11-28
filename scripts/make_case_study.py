"""Generate the I28 case study figures and summary JSON for a chosen scenario event.

Usage:
  uv run python scripts/make_case_study.py --instance nobel-eu --seed 8 --t 8
  uv run python scripts/make_case_study.py --instance sun --seed 8 --t 6 --time-limit 10
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.experiments.case_study import (
    export_summary,
    plot_case_study_map,
    plot_case_study_trace,
    replay_until_event,
    select_highlight_flows,
)


def main() -> None:
    """Parse CLI arguments, replay up to target event t, and write figures + summary JSON."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", default="sndlib")
    ap.add_argument("--instance", default="nobel-eu")
    ap.add_argument("--severity", default="medium")
    ap.add_argument("--seed", type=int, default=8)
    ap.add_argument("--t", type=int, default=8, help="1-based event index to visualize")
    ap.add_argument("--rho", type=float, default=0.4)
    ap.add_argument("--lam-mult", type=float, default=1.0)
    ap.add_argument("--k-paths", type=int, default=10)
    ap.add_argument("--time-limit", type=float, default=30.0)
    ap.add_argument("--fig-dir", type=Path, default=ROOT / "figures" / "case_study")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results" / "case_study")
    args = ap.parse_args()

    case = replay_until_event(
        args.dataset, args.instance, args.severity, args.seed, args.t,
        rho=args.rho, lam_mult=args.lam_mult, k_paths=args.k_paths, time_limit=args.time_limit,
    )
    highlight = select_highlight_flows(case)
    stem = f"{args.instance}_{args.severity}_seed{args.seed}_t{args.t}"
    map_path = plot_case_study_map(args.fig_dir / f"{stem}_map.png", case, highlight)
    trace_path = plot_case_study_trace(args.fig_dir / f"{stem}_trace.png", case)
    json_path = export_summary(args.out_dir / f"{stem}.json", case, highlight)
    print("wrote", map_path)
    print("wrote", trace_path)
    print("wrote", json_path)


if __name__ == "__main__":
    main()
