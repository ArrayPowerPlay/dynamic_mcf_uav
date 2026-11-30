"""Static Phase 1 table (I30, DECISION_LOG.md section 66): the problem at t = 0 on every test network, from scratch.

For one network the G_0 instance is rebuilt as make_scenarios.py did (instance_seed of a stored scenario), one
candidate set (Yen, plus the LP paths of D37 when `lp_paths` is on in configs/candidates.yaml) is built on G_0 and
shared by every algorithm, and each configured algorithm solves once per algorithm seed with the `time_limit` of
configs/static.yaml. There is no event and no old solution (old_solution = None), so churn is 0 and lambda is 0.
Every solve is scored by the one shared evaluate() with the scenario's penalties.

Lower bound: `lp_bounds[0]` of the network's scenario files (the splittable LP on G_0 from core/lp.py, the same
number Phase 2's Gap uses). All scenario files of a network must agree on it; otherwise the run stops.

Output: results/static/<name>_<timestamp>/<dataset>/<instance>.csv (STATIC_FIELDS, one row per algorithm and seed)
plus <instance>_trace.csv (anytime trace, TRACE_FIELDS of run.py). A main CSV is written last (atomic), so its
presence marks the network as finished and --resume skips it. Config: configs/static.yaml. CLI: scripts/run_static.py.
"""
from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

from ..algorithms.base import get_algorithm
from ..core.candidates import build_candidates, lp_paths_enabled
from ..core.evaluate import EvalParams, evaluate
from ..core.utils import load_config
from ..events.store import load_scenario, scenario_path
from .instances import build_named_instance
from .run import GAP_1PCT, TRACE_FIELDS, _write_csv, first_time

STATIC_FIELDS = ["experiment", "dataset", "instance", "algorithm", "seed", "objective", "lp_bound", "ratio", "cost",
                 "overload", "n_dropped", "n_invalid", "churn", "lam", "feasible", "runtime", "path_set_time",
                 "t_feas", "t_1pct", "status", "n_evals", "n_flows", "n_nodes", "n_edges"]
LP_TOL = 1e-9  # relative tolerance when comparing lp_bounds[0] across the scenario files of one network


def check_algorithms(cfg: dict) -> None:
    """Every algorithm must solve from scratch (no old solution at t = 0) and have a seed count of at least 1."""
    for a in cfg["algorithms"]:
        alg = get_algorithm(a)
        if alg.uses_old_solution:
            raise ValueError(f"algorithm '{a}' needs an old solution; the static table has none (t = 0)")
        if int(cfg["n_seeds"].get(a, 1)) < 1:
            raise ValueError(f"n_seeds of '{a}' must be at least 1")


def algorithm_seeds(cfg: dict, algorithm: str) -> list[int]:
    """Algorithm seeds 0 .. n_seeds[algorithm] - 1 (1 seed when the algorithm is not listed)."""
    return list(range(int(cfg["n_seeds"].get(algorithm, 1))))


def static_lp_bound(dataset: str, instance: str, rho: float, ev_cfg: dict) -> float:
    """lp_bounds[0] shared by every scenario file of the network; raises if two files disagree or none exists."""
    folder = scenario_path(ev_cfg, dataset, instance, "x", 0, rho).parent
    files = sorted(folder.glob("*_seed*.json"))
    if not files:
        raise FileNotFoundError(f"no scenario file for {dataset}/{instance} in {folder}")
    bounds = {f.name: float(load_scenario(f).lp_bounds[0]) for f in files}
    ref = next(iter(bounds.values()))
    bad = {n: b for n, b in bounds.items() if not math.isclose(b, ref, rel_tol=LP_TOL, abs_tol=LP_TOL)}
    if bad:
        raise ValueError(f"{dataset}/{instance}: lp_bounds[0] differs between scenario files ({ref} vs {bad})")
    return ref


def static_rows(dataset: str, instance: str, cfg: dict, ev_cfg: dict | None = None
                ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Solve the t = 0 problem of one network with every configured algorithm and seed.

    Returns (rows, trace_rows): one STATIC_FIELDS row per (algorithm, seed) and the anytime trace of every solve.
    """
    ev_cfg = ev_cfg or load_config("configs/events.yaml")
    uav_cfg = load_config("configs/uav.yaml")
    rho = float(uav_cfg["rho"])
    sc_cfg = cfg["scenario"]
    sc = load_scenario(scenario_path(ev_cfg, dataset, instance, sc_cfg["severity"], int(sc_cfg["seed"]), rho))
    if sc.meta.get("uav_config") != uav_cfg or sc.meta.get("events_config") != ev_cfg:
        raise ValueError(f"scenario files of {instance} were made with other configs: regenerate")
    lb = static_lp_bound(dataset, instance, rho, ev_cfg)
    net0, dem = build_named_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
    params = EvalParams(0.0, sc.drop_penalty, sc.overload_penalty)  # no old solution: no churn term
    cand_cfg = load_config("configs/candidates.yaml")
    cands = build_candidates(net0, dem, k_paths=int(cand_cfg["k_paths"]), old_solution=None, inject_old_path=False,
                             lp_paths=lp_paths_enabled(None), params=params)  # one set, every algorithm (D2, D37)
    rows: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    for algo in cfg["algorithms"]:
        for seed in algorithm_seeds(cfg, algo):
            res = get_algorithm(algo, seed=seed).solve(net0, dem, None, float(cfg["time_limit"]), params, cands)
            e = evaluate(net0, dem, res.solution, None, params)

            def full(pt) -> bool:
                """True if a trace point is feasible and drops no flow."""
                return pt.feasible and pt.n_dropped == 0
            rows.append({"experiment": "static", "dataset": dataset, "instance": instance, "algorithm": algo,
                         "seed": seed, "objective": e.objective, "lp_bound": lb,
                         "ratio": e.objective / lb if lb > 0 else float("nan"), "cost": e.cost,
                         "overload": e.overload, "n_dropped": e.n_dropped, "n_invalid": e.n_invalid,
                         "churn": e.churn, "lam": 0.0, "feasible": e.feasible, "runtime": res.runtime,
                         "path_set_time": cands.build_time, "t_feas": first_time(res.trace, full),
                         "t_1pct": first_time(res.trace, lambda pt: full(pt) and pt.objective <= GAP_1PCT * lb),
                         "status": res.status, "n_evals": res.n_evals, "n_flows": len(dem),
                         "n_nodes": int(net0.node_alive.sum()), "n_edges": int(net0.usable_mask().sum())})
            traces.extend({"experiment": "static", "variant": "", "dataset": dataset, "instance": instance,
                           "severity": "", "seed": seed, "t": 0, "algorithm": algo, "time": pt.t,
                           "objective": pt.objective, "feasible": pt.feasible, "n_dropped": pt.n_dropped}
                          for pt in res.trace)
    return rows, traces


def run_static_network(run_dir: Path, dataset: str, instance: str, cfg: dict, resume: bool = False) -> str:
    """Run one network into `run_dir`/<dataset>/<instance>.csv (+ trace); returns a summary line.

    An existing CSV is skipped with `resume`, otherwise refused (results are never overwritten).
    """
    out = run_dir / dataset / f"{instance}.csv"
    if out.exists():
        if not resume:
            raise FileExistsError(f"{out} already exists; use --resume to continue an interrupted run")
        return f"{dataset}/{instance}: done, skipped"
    t0 = time.perf_counter()
    rows, traces = static_rows(dataset, instance, cfg)
    out.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(out.with_name(f"{instance}_trace.csv"), TRACE_FIELDS, traces)
    _write_csv(out, STATIC_FIELDS, rows)  # last: its presence marks the network as finished
    return f"{dataset}/{instance}: {len(rows)} rows, {time.perf_counter() - t0:.0f} s"
