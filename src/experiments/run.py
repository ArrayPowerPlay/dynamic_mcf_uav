"""Main experiment runner: every algorithm follows its own chain through the events of a stored scenario.

For one scenario (dataset, instance, severity, seed) the instance is rebuilt from configs/uav.yaml (and
checked against the config snapshot saved in the scenario file), a starting solution is computed once per
instance on G_0 by the algorithm `initial_algorithm`, and then, for each event t:
- the Yen candidate set is updated incrementally (core/candidates.update_candidates, D21), once per event
  and shared by all algorithms (D2); its time is logged in `path_set_time`, NOT in `runtime` (D24);
- a warm-start algorithm (`uses_old_solution`) gets that set with its own old paths added (add_old_paths);
  a from-scratch algorithm gets the plain Yen set (D32). Each solves, and its result becomes
  its old solution for event t+1 (decision "one chain per algorithm", PATH_REPRESENTATION.md section 7).
Every solve is scored by the one shared evaluate() with the scenario's penalties. The algorithm seed equals
the scenario seed index (DECISION_LOG section 25). Each scenario gets its own CSV in a new run folder (never overwritten),
plus a sidecar `<severity>_seed<N>_trace.csv` with the full anytime trace of every solve (TRACE_FIELDS), so any
time milestone (1 s, 5 s, full budget, ...) can be read afterwards instead of being fixed in advance.

Resume (DATA_LAYOUT.md B.5): every file is written to `<name>.tmp` and renamed when complete, the trace
first and the main CSV last, so a main CSV on disk means the scenario finished. `run_experiment(resume=dir)`
reuses that run folder and skips scenarios whose main CSV exists. The folder's `run_meta.yaml` (command, git
commit, config snapshots) must match the current configs, otherwise resuming is refused.

Config: configs/experiments.yaml. CLI: scripts/run_experiment.py.
"""
from __future__ import annotations

import csv
import os
import subprocess
import time
from collections.abc import Iterable
from pathlib import Path

import yaml

from ..algorithms.base import get_algorithm
from ..core.candidates import CandidateSet, add_old_paths, build_candidates, update_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.uav import UavConfig, build_instance
from ..core.utils import ROOT, load_config
from ..events.generator import replay
from ..events.store import load_scenario, scenario_path
from .instances import list_instances

FIELDS = ["dataset", "instance", "severity", "seed", "t", "event_kind", "algorithm", "objective", "lp_bound",
          "ratio", "cost", "overload", "n_dropped", "n_invalid", "churn",
          "feasible", "runtime", "path_set_time", "t_feas", "t_1pct", "status", "n_evals", "n_flows", "n_nodes",
          "n_edges"]

TRACE_FIELDS = ["dataset", "instance", "severity", "seed", "t", "algorithm", "time", "objective", "feasible",
                "n_dropped"]  # one row per best-so-far improvement; `time` = seconds since _solve started

GAP_1PCT = 1.01  # t_1pct: first full-feasible solution with objective <= 1.01 * lp_bound


def first_time(trace, ok) -> float | None:
    """Time of the first trace point satisfying `ok(point)`, or None if there is none (reported as NR)."""
    return next((p.t for p in trace if ok(p)), None)

def build_scenario_instance(dataset: str, instance: str, uav_cfg: dict, instance_seed: int
                            ) -> tuple[Network, list[Demand]]:
    """Rebuild the G_0 network and demands of `instance` exactly as make_scenarios.py did."""
    raw = list_instances(dataset)[instance]()
    return build_instance(raw, UavConfig.from_dict(uav_cfg), instance_seed)


def run_scenario(dataset: str, instance: str, severity: str, seed: int, cfg: dict, ev_cfg: dict,
                 initial: dict[str, Solution], cache: dict, trace_rows: list[dict] | None = None) -> list[dict]:
    """Run all configured algorithms on one stored scenario; return one row per (event, algorithm).

    `cache` holds the rebuilt (network, demands) per instance; `initial` the starting solution per instance.
    If `trace_rows` is given, one TRACE_FIELDS row per anytime trace point of every solve is appended to it.
    """
    uav_cfg = load_config("configs/uav.yaml")
    if "rho" in cfg:  # sensitivity runs: another load level (reads scenarios of that rho)
        uav_cfg["rho"] = cfg["rho"]
    sc = load_scenario(scenario_path(ev_cfg, dataset, instance, severity, seed, uav_cfg["rho"]))
    if sc.meta.get("uav_config") != uav_cfg or sc.meta.get("events_config") != ev_cfg:
        raise ValueError(f"scenario {instance} {severity} seed{seed} was made with other configs: regenerate")
    if instance not in cache:
        net0, dem = build_scenario_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
        params0 = EvalParams(cfg["lam"], sc.drop_penalty, sc.overload_penalty)
        cache[instance] = (net0, dem)
        init_algo = get_algorithm(cfg["initial_algorithm"], seed=sc.meta["instance_seed"])
        initial[instance] = init_algo.solve(net0, dem, None, cfg["initial_time_limit"], params0).solution
    net0, dem = cache[instance]
    params = EvalParams(cfg["lam"], sc.drop_penalty, sc.overload_penalty)
    solvers = {a: get_algorithm(a, seed=seed) for a in cfg["algorithms"]}  # algorithm seed = scenario seed
    olds = {a: initial[instance] for a in solvers}
    yen = build_candidates(net0, dem, inject_old_path=False)  # not timed: the chain's t = 0 state
    prev, rows = net0, []
    for t, (net_t, ev) in enumerate(zip(replay(net0, sc.events), sc.events), 1):
        yen = update_candidates(yen, prev, net_t, dem)
        for algo, alg in solvers.items():
            cands = add_old_paths(net_t, dem, yen, olds[algo]) if alg.uses_old_solution else yen
            res = alg.solve(net_t, dem, olds[algo], cfg["time_limit"], params, cands)
            e = evaluate(net_t, dem, res.solution, olds[algo], params)
            lb = sc.lp_bounds[t]
            full = lambda pt: pt.feasible and pt.n_dropped == 0  # noqa: E731  (full feasibility, EVAL_METHODS s.4)
            rows.append({"dataset": dataset, "instance": instance, "severity": severity, "seed": seed, "t": t,
                         "event_kind": ev.kind, "algorithm": algo, "objective": e.objective, "lp_bound": lb,
                         "ratio": e.objective / lb if lb > 0 else float("nan"), "cost": e.cost,
                         "overload": e.overload, "n_dropped": e.n_dropped, "n_invalid": e.n_invalid,
                         "churn": e.churn,
                         "feasible": e.feasible, "runtime": res.runtime, "path_set_time": yen.build_time,
                         "t_feas": first_time(res.trace, full),
                         "t_1pct": first_time(res.trace, lambda pt: full(pt) and pt.objective <= GAP_1PCT * lb),
                         "status": res.status, "n_evals": res.n_evals, "n_flows": len(dem),
                         "n_nodes": int(net_t.node_alive.sum()), "n_edges": int(net_t.usable_mask().sum())})
            if trace_rows is not None:
                trace_rows.extend({"dataset": dataset, "instance": instance, "severity": severity, "seed": seed,
                                   "t": t, "algorithm": algo, "time": pt.t, "objective": pt.objective,
                                   "feasible": pt.feasible, "n_dropped": pt.n_dropped} for pt in res.trace)
            olds[algo] = res.solution
        prev = net_t
    return rows


def _git_state() -> dict:
    """Current git commit and whether the working tree has uncommitted changes (None if git is unavailable)."""
    def git(*args: str) -> str | None:
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    status = git("status", "--porcelain")
    return {"git_commit": git("rev-parse", "HEAD"), "git_dirty": None if status is None else bool(status)}


def _write_atomic(path: Path, write) -> None:
    """Write `path` through `<path>.tmp` and rename it, so `path` exists only when complete."""
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:  # "w": overwrites a stale .tmp of an interrupted run
        write(f)
    os.replace(tmp, path)


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """Write `rows` as a CSV with header `fields`, atomically."""
    def write(f) -> None:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    _write_atomic(path, write)


def _check_resume(meta: dict, cfg: dict, ev_cfg: dict, run_dir: Path) -> None:
    """Refuse to resume `run_dir` if its configs differ from the current ones (rows would mix two setups)."""
    old_cfg = {k: v for k, v in meta.get("experiments_config", {}).items() if k != "results_dir"}
    new_cfg = {k: v for k, v in cfg.items() if k != "results_dir"}
    diff = sorted(k for k in old_cfg.keys() | new_cfg.keys() if old_cfg.get(k) != new_cfg.get(k))
    if meta.get("events_config") != ev_cfg:
        diff.append("events_config")
    if diff:
        raise ValueError(f"cannot resume {run_dir}: settings differ from run_meta.yaml ({', '.join(diff)}); "
                         "pass the same overrides as the first run or start a new run")


def run_experiment(dataset: str, instances: Iterable[str], severities: Iterable[str], seeds: Iterable[int],
                   name: str = "main", overrides: dict | None = None, resume: str | Path | None = None,
                   command: str | None = None) -> Path:
    """Run the grid; write results/<name>_<timestamp>/<dataset>/<instance>/<severity>_seed<N>.csv, one file per scenario.

    Without `resume` the run folder is new (created with exist_ok=False), so nothing is overwritten, and
    `run_meta.yaml` records `command`, the git state and the config snapshots. With `resume` (an existing
    run folder) the grid continues there: scenarios whose main CSV exists are skipped, the configs must match
    run_meta.yaml, and the resume is appended to its `resumed` list. Finished scenarios stay on disk if a
    later one fails. `overrides` replaces keys of configs/experiments.yaml.
    """
    cfg, ev_cfg = load_config("configs/experiments.yaml"), load_config("configs/events.yaml")
    cfg.update(overrides or {})
    stamp = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "command": command, **_git_state()}
    if resume is None:
        run_dir = Path(cfg["results_dir"])
        run_dir = (run_dir if run_dir.is_absolute() else ROOT / run_dir) / f"{name}_{time.strftime('%Y%m%d_%H%M%S')}"
        run_dir.mkdir(parents=True, exist_ok=False)
        meta = {**stamp, "experiments_config": cfg, "events_config": ev_cfg, "resumed": []}
    else:
        run_dir = Path(resume)
        meta_path = run_dir / "run_meta.yaml"
        if not meta_path.is_file():
            raise FileNotFoundError(f"cannot resume {run_dir}: no run_meta.yaml (not a run folder, or made "
                                    "before --resume existed)")
        meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
        _check_resume(meta, cfg, ev_cfg, run_dir)
        if stamp["git_commit"] != meta.get("git_commit"):
            print(f"warning: git commit changed since the first run ({meta.get('git_commit')} -> "
                  f"{stamp['git_commit']})", flush=True)
        if stamp["git_dirty"]:
            print("warning: uncommitted changes in the working tree", flush=True)
        meta.setdefault("resumed", []).append(stamp)
    _write_atomic(run_dir / "run_meta.yaml", lambda f: yaml.safe_dump(meta, f, sort_keys=False, allow_unicode=True))
    initial: dict[str, Solution] = {}
    cache: dict = {}
    seeds = list(seeds)
    for inst in instances:
        for sev in severities:
            for s in seeds:
                out = run_dir / dataset / inst / f"{sev}_seed{s}.csv"
                if out.exists():  # complete by construction (renamed last)
                    print(f"{inst} {sev} seed{s}: done, skipped", flush=True)
                    continue
                trace_rows: list[dict] = []
                rows = run_scenario(dataset, inst, sev, s, cfg, ev_cfg, initial, cache, trace_rows)
                out.parent.mkdir(parents=True, exist_ok=True)
                _write_csv(out.with_name(f"{out.stem}_trace.csv"), TRACE_FIELDS, trace_rows)
                _write_csv(out, FIELDS, rows)  # last: its presence marks the scenario as finished
                print(f"{inst} {sev} seed{s}: {len(rows)} rows", flush=True)
    return run_dir
