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

Config: configs/experiments.yaml. CLI: scripts/run_experiment.py.
"""
from __future__ import annotations

import csv
import time
from collections.abc import Iterable
from pathlib import Path

from ..algorithms.base import get_algorithm
from ..core.candidates import CandidateSet, add_old_paths, build_candidates, update_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.uav import UavConfig, build_instance
from ..core.utils import ROOT, load_config
from ..events.generator import replay
from ..events.store import load_scenario, scenario_path
from .initial import compute_initial, initial_path, load_initial, save_initial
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
        cache[instance] = build_scenario_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
    net0, dem = cache[instance]
    params = EvalParams(cfg["lam"], sc.drop_penalty, sc.overload_penalty)
    if instance not in initial:
        rho = float(uav_cfg["rho"])
        k_paths = int(cfg.get("k_paths", 10))
        s0_path = initial_path(dataset, instance, rho, k_paths=k_paths, initial_dir=cfg.get("initial_dir"))
        if s0_path.exists():
            sol, _ = load_initial(s0_path, expected_demands=len(dem), expected_rho=rho, expected_k_paths=k_paths)
            initial[instance] = sol
        else:
            init_algo = cfg.get("initial_algorithm", "milp")
            time_limit = cfg.get("initial_time_limit", 60.0)
            sol, meta = compute_initial(
                net0, dem,
                initial_algo=init_algo,
                time_limit=time_limit,
                params=params,
                k_paths=k_paths,
                seed=sc.meta["instance_seed"],
                dataset=dataset,
                instance=instance,
                rho=rho,
            )
            save_initial(sol, s0_path, meta)
            initial[instance] = sol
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


def run_experiment(dataset: str, instances: Iterable[str], severities: Iterable[str], seeds: Iterable[int],
                   name: str = "main", overrides: dict | None = None) -> Path:
    """Run the grid; write results/<name>_<timestamp>/<dataset>/<instance>/<severity>_seed<N>.csv, one file per scenario.

    The run folder is new each time (created with exist_ok=False), so nothing is overwritten. Finished
    scenarios stay on disk if a later one fails. `overrides` replaces keys of configs/experiments.yaml.
    """
    cfg, ev_cfg = load_config("configs/experiments.yaml"), load_config("configs/events.yaml")
    cfg.update(overrides or {})
    run_dir = ROOT / cfg["results_dir"] / f"{name}_{time.strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=False)
    initial: dict[str, Solution] = {}
    cache: dict = {}
    seeds = list(seeds)
    for inst in instances:
        for sev in severities:
            for s in seeds:
                trace_rows: list[dict] = []
                rows = run_scenario(dataset, inst, sev, s, cfg, ev_cfg, initial, cache, trace_rows)
                out = run_dir / dataset / inst / f"{sev}_seed{s}.csv"
                out.parent.mkdir(parents=True, exist_ok=True)
                for path, fields, data in ((out, FIELDS, rows), (out.with_name(f"{out.stem}_trace.csv"),
                                                                 TRACE_FIELDS, trace_rows)):
                    with path.open("x", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=fields)
                        w.writeheader()
                        w.writerows(data)
                print(f"{inst} {sev} seed{s}: {len(rows)} rows", flush=True)
    return run_dir
