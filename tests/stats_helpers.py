"""Shared fixtures of the statistics tests: a CSV row with neutral defaults and a fake run folder."""
from __future__ import annotations

import csv
from pathlib import Path

import yaml

from src.experiments.run import FIELDS

CFG = {"alpha": 0.05, "n_perm": 1999, "n_boot": 500, "tie_tol": 1e-9, "exact_max": 20, "seed": 0}


def _row(**kw) -> dict:
    """One CSV row with neutral defaults: feasible, nothing dropped, objective = cost = 110, lp = 100."""
    r = {f: "" for f in FIELDS}
    r.update(experiment="main", dataset="sndlib", instance="abilene", severity="medium", seed=0, t=1,
             event_kind="congestion", algorithm="a", objective=110.0, lp_bound=100.0, ratio=1.1, cost=110.0,
             overload=0.0, n_dropped=0, n_invalid=0, churn=0, lam=0.0, cbar=1.0, feasible=True, runtime=1.0,
             t_feas=0.5, t_1pct="", status="done", n_evals=1, n_flows=10, n_nodes=5, n_edges=6)
    r.update(kw)
    return r


def _write_run(exp_dir: Path, name: str, rows: list[dict], time_limit: float = 30.0, git_commit: str = "") -> Path:
    """A fake run folder: run_meta.yaml plus one CSV per scenario, laid out like the runner (DATA_LAYOUT B.5)."""
    run = exp_dir / name
    run.mkdir(parents=True)
    (run / "run_meta.yaml").write_text(yaml.safe_dump({"git_commit": git_commit,
                                                       "experiments_config": {"time_limit": time_limit}}))
    by_file: dict[Path, list[dict]] = {}
    for r in rows:
        sub = run / r.get("variant", "") if r.get("variant") else run
        by_file.setdefault(sub / r["dataset"] / r["instance"] / f"{r['severity']}_seed{r['seed']}.csv", []).append(r)
    for path, rs in by_file.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rs)
        (path.parent / path.name.replace(".csv", "_trace.csv")).write_text("ignored\n")
    return run


