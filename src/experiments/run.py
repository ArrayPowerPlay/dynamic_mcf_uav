"""Main experiment runner: every algorithm follows its own chain through the events of a stored scenario.

For one scenario (dataset, instance, severity, seed) the instance is rebuilt from configs/uav.yaml (and
checked against the config snapshot saved in the scenario file), a starting solution is computed once per
instance by the MILP on G_0, and then, for each event t:
- the Yen candidate set is updated incrementally (core/candidates.update_candidates, D21), once per event
  and shared by all algorithms (D2); its time is logged in `path_set_time`, NOT in `runtime` (D24);
- each algorithm gets the set with its own old path injected (add_old_paths), solves, and its result becomes
  its old solution for event t+1 (decision "one chain per algorithm", PATH_REPRESENTATION.md section 7).
Every solve is scored by the one shared evaluate() with the scenario's penalties. The algorithm seed equals
the scenario seed index (DECISION_LOG section 25). Rows go to a CSV that is never overwritten.

Config: configs/experiments.yaml. CLI: scripts/run_experiment.py.
"""
from __future__ import annotations

import csv
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from ..algorithms import greedy, ga_scratch, milp, milp_old, repair
from ..core.candidates import CandidateSet, add_old_paths, build_candidates, update_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.uav import UavConfig, build_instance
from ..core.utils import ROOT, load_config
from ..events.generator import replay
from ..events.store import load_scenario, scenario_path
from .instances import list_instances

FIELDS = ["dataset", "instance", "severity", "seed", "t", "event_kind", "algorithm", "objective", "lp_bound",
          "ratio", "cost", "overload", "n_dropped", "churn", "feasible", "runtime", "path_set_time", "status",
          "n_evals"]

Solver = Callable[[Network, list[Demand], Solution, EvalParams, CandidateSet, int, float], "object"]


def _solvers() -> dict[str, Solver]:
    """Name -> function(net, demands, old, params, candidates, seed, time_limit) returning a SolveResult."""
    return {
        "greedy": lambda n, d, o, p, c, s, T: greedy.solve(n, d, o, T, p, candidates=c),
        "repair": lambda n, d, o, p, c, s, T: repair.solve(n, d, o, T, p, candidates=c),
        "milp": lambda n, d, o, p, c, s, T: milp.solve(n, d, o, T, p, candidates=c),
        "milp_old_fix": lambda n, d, o, p, c, s, T: milp_old.solve(n, d, o, T, p, candidates=c, mode="fix"),
        "milp_old_churn": lambda n, d, o, p, c, s, T: milp_old.solve(n, d, o, T, p, candidates=c, mode="churn"),
        "ga_scratch": lambda n, d, o, p, c, s, T: ga_scratch.solve(n, d, o, T, p, seed=s, candidates=c),
    }


def build_scenario_instance(dataset: str, instance: str, uav_cfg: dict, instance_seed: int
                            ) -> tuple[Network, list[Demand]]:
    """Rebuild the G_0 network and demands of `instance` exactly as make_scenarios.py did."""
    raw = list_instances(dataset)[instance]()
    return build_instance(raw, UavConfig.from_dict(uav_cfg), instance_seed)


def run_scenario(dataset: str, instance: str, severity: str, seed: int, cfg: dict, ev_cfg: dict,
                 initial: dict[str, Solution], cache: dict) -> list[dict]:
    """Run all configured algorithms on one stored scenario; return one row per (event, algorithm).

    `cache` holds the rebuilt (network, demands) per instance; `initial` the starting solution per instance.
    """
    sc = load_scenario(scenario_path(ev_cfg, dataset, instance, severity, seed))
    uav_cfg = load_config("configs/uav.yaml")
    if sc.meta.get("uav_config") != uav_cfg or sc.meta.get("events_config") != ev_cfg:
        raise ValueError(f"scenario {instance} {severity} seed{seed} was made with other configs: regenerate")
    if instance not in cache:
        net0, dem = build_scenario_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
        params0 = EvalParams(cfg["lam"], sc.drop_penalty, sc.overload_penalty)
        cache[instance] = (net0, dem)
        initial[instance] = milp.solve(net0, dem, params=params0, time_limit=cfg["initial_time_limit"]).solution
    net0, dem = cache[instance]
    params = EvalParams(cfg["lam"], sc.drop_penalty, sc.overload_penalty)
    solvers = {a: _solvers()[a] for a in cfg["algorithms"]}
    olds = {a: initial[instance] for a in solvers}
    yen = build_candidates(net0, dem, inject_old_path=False)  # not timed: the chain's t = 0 state
    prev, rows = net0, []
    for t, (net_t, ev) in enumerate(zip(replay(net0, sc.events), sc.events), 1):
        yen = update_candidates(yen, prev, net_t, dem)
        for algo, solve_fn in solvers.items():
            cands = add_old_paths(net_t, dem, yen, olds[algo])
            res = solve_fn(net_t, dem, olds[algo], params, cands, seed, cfg["time_limit"])
            e = evaluate(net_t, dem, res.solution, olds[algo], params)
            lb = sc.lp_bounds[t]
            rows.append({"dataset": dataset, "instance": instance, "severity": severity, "seed": seed, "t": t,
                         "event_kind": ev.kind, "algorithm": algo, "objective": e.objective, "lp_bound": lb,
                         "ratio": e.objective / lb if lb > 0 else float("nan"), "cost": e.cost,
                         "overload": e.overload, "n_dropped": e.n_dropped, "churn": e.churn,
                         "feasible": e.feasible, "runtime": res.runtime, "path_set_time": yen.build_time,
                         "status": res.status, "n_evals": res.n_evals})
            olds[algo] = res.solution
        prev = net_t
    return rows


def run_experiment(dataset: str, instances: Iterable[str], severities: Iterable[str], seeds: Iterable[int],
                   name: str = "main", overrides: dict | None = None) -> Path:
    """Run the grid and write results/<name>_<timestamp>.csv (opened with "x": never overwrites).

    `overrides` replaces keys of configs/experiments.yaml (used for small trial runs).
    """
    cfg, ev_cfg = load_config("configs/experiments.yaml"), load_config("configs/events.yaml")
    cfg.update(overrides or {})
    out_dir = ROOT / cfg["results_dir"]
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{name}_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    initial: dict[str, Solution] = {}
    cache: dict = {}
    seeds = list(seeds)
    with out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for inst in instances:
            for sev in severities:
                for s in seeds:
                    rows = run_scenario(dataset, inst, sev, s, cfg, ev_cfg, initial, cache)
                    w.writerows(rows)
                    f.flush()  # keep finished scenarios if a later one fails
                    print(f"{inst} {sev} seed{s}: {len(rows)} rows", flush=True)
    return out
