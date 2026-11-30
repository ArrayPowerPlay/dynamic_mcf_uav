"""Main experiment runner: every algorithm follows its own chain through the events of a stored scenario.

For one scenario (dataset, instance, severity, seed) the instance is rebuilt from configs/uav.yaml (and
checked against the config snapshot saved in the scenario file), a starting solution is computed once per
instance on G_0 by the algorithm `initial_algorithm`, and then, for each event t:
- the Yen candidate set is updated incrementally (core/candidates.update_candidates, D21), once per event
  and shared by all algorithms (D2); its time is logged in `path_set_time`, NOT in `runtime` (D24);
- the LP paths (D37, `lp_paths` of configs/candidates.yaml or cfg) are solved again on every event (capacities
  changed, so even `congestion` changes them), added to that set once for everyone (add_lp_paths); their time is
  logged in `lp_path_time`, also outside `runtime`;
- a warm-start algorithm (`uses_old_solution`) gets that set with its own old paths added (add_old_paths);
  a from-scratch algorithm gets it without old paths (D32). Each solves, and its result becomes
  its old solution for event t+1 (decision "one chain per algorithm", PATH_REPRESENTATION.md section 7).
Every solve is scored by the one shared evaluate() with the scenario's penalties. The algorithm seed equals
the scenario seed index (DECISION_LOG section 25). Each scenario gets its own CSV in a new run folder (never overwritten),
plus a sidecar `<severity>_seed<N>_trace.csv` with the full anytime trace of every solve (TRACE_FIELDS), so any
time milestone (1 s, 5 s, full budget, ...) can be read afterwards instead of being fixed in advance.

Churn weight: lambda = lam_mult * cbar, recomputed from S_0 for every scenario by experiments/lam.compute_lambda
(DATA_LAYOUT.md B.7); both values are written to every row (`lam`, `cbar`).

Output layout (DATA_LAYOUT.md B.5): results/<experiment>/<run>/[<variant>/]<dataset>/<instance>/<severity>_seed<N>.csv,
<run> = <name>_<timestamp>, with run_meta.yaml (command, git commit, config snapshot) in the run folder. Only
tuning and sensitivity runs have a variant level (sensitivity: scripts/run_sensitivity.py, whose labels are checked against
the applied rho, lam_mult and k_paths by `check_variant_matches_settings`); every row carries `experiment`, `variant` and `variant_params`
(JSON of every swept parameter). Per-algorithm parameter overrides (used by tuning) come from
cfg["algorithm_configs"] = {name: {key: value}}, merged over the algorithm's own config file.

Resume (DATA_LAYOUT.md B.1b): every file is written to `<name>.tmp` and renamed when complete, the trace first
and the main CSV last, so a main CSV on disk means the scenario finished. `run_experiment(run_dir=..., resume=True)`
continues that run folder and skips the scenarios whose main CSV exists; the saved run_meta.yaml (experiment
config with overrides, snapshot of every configs/*.yaml) must equal the current one, otherwise it is refused.

Config: configs/experiments.yaml. CLI: scripts/run_experiment.py.
"""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from ..algorithms.base import get_algorithm
from ..core.candidates import (
    add_lp_paths,
    add_old_paths,
    build_candidates,
    lp_paths_enabled,
    update_candidates,
)
from ..core.evaluate import EvalParams, evaluate
from ..core.lp_paths import build_lp_paths
from ..core.network import Demand, Network, Solution
from ..core.utils import ROOT, load_config
from ..events.generator import replay
from ..events.store import load_scenario, scenario_path
from .initial import compute_initial, initial_path, load_initial, save_initial
from .instances import build_named_instance, parse_level
from .lam import compute_lambda

FIELDS = ["experiment", "variant", "variant_params", "dataset", "instance", "severity", "seed", "t", "event_kind",
          "algorithm", "objective", "lp_bound", "ratio", "cost", "overload", "n_dropped", "n_invalid", "churn",
          "lam", "cbar", "feasible", "runtime", "path_set_time", "lp_path_time", "t_feas", "t_1pct", "status", "n_evals", "n_flows",
          "n_nodes", "n_edges"]

TRACE_FIELDS = ["experiment", "variant", "dataset", "instance", "severity", "seed", "t", "algorithm", "time",
                "objective", "feasible", "n_dropped"]  # one row per best-so-far improvement; `time` = seconds since _solve started

EXPERIMENTS = ("main", "tuning", "sensitivity", "scalability", "static", "ablation")  # DATA_LAYOUT.md B.5; static: I30; ablation: I32
WITH_VARIANT = ("tuning", "sensitivity", "ablation")  # experiments that have a <variant> folder level
VARIANT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*")  # one folder name: no '/', no '..'
CODE_PATHS = ("src", "scripts", "configs", "tests", "pyproject.toml", "uv.lock")  # untracked files here -> dirty

GAP_1PCT = 1.01  # t_1pct: first full-feasible solution with objective <= 1.01 * lp_bound


def first_time(trace, ok) -> float | None:
    """Time of the first trace point satisfying `ok(point)`, or None if there is none (reported as NR)."""
    return next((p.t for p in trace if ok(p)), None)

def effective_settings(cfg: dict) -> dict[str, float | int]:
    """The sensitivity parameters run_scenario really applies for `cfg`: rho, lam_mult, k_paths.

    Single source for run_scenario and for the check that a sensitivity label matches what ran.
    """
    rho = float(cfg["rho"]) if "rho" in cfg else float(load_config("configs/uav.yaml")["rho"])
    k_paths = int(cfg.get("k_paths") or load_config("configs/candidates.yaml")["k_paths"])
    return {"rho": rho, "lam_mult": float(cfg["lam_mult"]), "k_paths": k_paths}


def check_variant_matches_settings(cfg: dict, variant_params: dict) -> None:
    """Sensitivity: every swept value in `variant_params` must equal the setting the run applies (else the label lies)."""
    eff = effective_settings(cfg)
    unknown = set(variant_params) - set(eff)
    if unknown:
        raise ValueError(f"sensitivity variant_params may only name {sorted(eff)}, got {sorted(unknown)}")
    wrong = {k: (v, eff[k]) for k, v in variant_params.items() if abs(float(v) - eff[k]) > 1e-9}
    if wrong:
        raise ValueError("sensitivity variant label does not match the applied settings "
                         f"(label, applied): {wrong}")


def check_ablation_matches(cfg: dict, variant: str) -> None:
    """Ablation: only WIR-GA runs, with exactly the overrides of `variant` (configs/wir_ga.yaml `variants`)."""
    from ..algorithms.wir_ga import (
        variant_overrides,  # local import: run.py does not otherwise need WIR-GA
    )
    if list(cfg["algorithms"]) != ["wir_ga"]:
        raise ValueError(f"ablation runs WIR-GA only, got algorithms {cfg['algorithms']}")
    applied = (cfg.get("algorithm_configs") or {}).get("wir_ga") or {}
    if applied != variant_overrides(variant):
        raise ValueError(f"ablation variant {variant!r} does not match the applied WIR-GA overrides {applied}")


def check_level_initial(dataset: str, instances: Iterable[str], cfg: dict) -> None:
    """Scalability levels need their stored S_0 (built once, shared); refuse before a run folder is created."""
    eff, use_lp = effective_settings(cfg), lp_paths_enabled(cfg.get("lp_paths"))
    missing = [str(p) for inst in instances if parse_level(inst)
               for p in [initial_path(dataset, inst, eff["rho"], k_paths=int(eff["k_paths"]),
                                      initial_dir=cfg.get("initial_dir"), lp_paths=use_lp)] if not p.exists()]
    if missing:
        raise FileNotFoundError(f"S_0 of scalability level not found: {', '.join(missing)}; build it once with "
                                "scripts/make_initial_solutions.py --scalability and share the file "
                                "(every machine needs the same S_0)")


def build_scenario_instance(dataset: str, instance: str, uav_cfg: dict, instance_seed: int
                            ) -> tuple[Network, list[Demand]]:
    """Rebuild the G_0 network and demands of `instance` (a network or a scalability level) as make_scenarios.py did."""
    return build_named_instance(dataset, instance, uav_cfg, instance_seed)


def run_scenario(dataset: str, instance: str, severity: str, seed: int, cfg: dict, ev_cfg: dict,
                 initial: dict[str, Solution], cache: dict, trace_rows: list[dict] | None = None) -> list[dict]:
    """Run all configured algorithms on one stored scenario; return one row per (event, algorithm).

    `cache` holds the rebuilt (network, demands) per instance; `initial` the starting solution per instance.
    If `trace_rows` is given, one TRACE_FIELDS row per anytime trace point of every solve is appended to it.
    """
    uav_cfg = load_config("configs/uav.yaml")
    if "rho" in cfg:  # sensitivity runs: another load level (reads scenarios of that rho)
        uav_cfg["rho"] = cfg["rho"]
    if "lam" in cfg:
        raise ValueError("config key 'lam' was replaced by 'lam_mult' (lambda = lam_mult * cbar, DATA_LAYOUT B.7)")
    eff = effective_settings(cfg)
    sc = load_scenario(scenario_path(ev_cfg, dataset, instance, severity, seed, uav_cfg["rho"]))
    if sc.meta.get("uav_config") != uav_cfg or sc.meta.get("events_config") != ev_cfg:
        raise ValueError(f"scenario {instance} {severity} seed{seed} was made with other configs: regenerate")
    if instance not in cache:
        cache[instance] = build_scenario_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
    net0, dem = cache[instance]
    params0 = EvalParams(0.0, sc.drop_penalty, sc.overload_penalty)  # S_0 has no old solution: no churn term
    # one k for S_0 and for the candidate sets of every event (a k_paths sensitivity run must change both)
    cand_cfg = load_config("configs/candidates.yaml")
    k_paths = int(eff["k_paths"])
    use_lp = lp_paths_enabled(cfg.get("lp_paths"))  # D37; cfg["lp_paths"] = False gives the plain-Yen variant
    if instance not in initial:
        rho = float(uav_cfg["rho"])
        s0_path = initial_path(dataset, instance, rho, k_paths=k_paths, initial_dir=cfg.get("initial_dir"),
                               lp_paths=use_lp)
        if s0_path.exists():
            sol, _ = load_initial(s0_path, expected_demands=len(dem), expected_rho=rho, expected_k_paths=k_paths,
                                  expected_lp_paths=use_lp)
            initial[instance] = sol
        elif parse_level(instance):
            raise FileNotFoundError(  # shared, built once with a wide MILP limit and a B1 fallback
                f"S_0 of scalability level {instance} not found: {s0_path}; build it once with "
                "scripts/make_initial_solutions.py --scalability and share the file (every machine needs the same S_0)")
        else:
            init_algo = cfg.get("initial_algorithm", "milp")
            time_limit = cfg.get("initial_time_limit", 60.0)
            sol, meta = compute_initial(
                net0, dem,
                initial_algo=init_algo,
                time_limit=time_limit,
                params=params0,
                k_paths=k_paths,
                seed=sc.meta["instance_seed"],
                dataset=dataset,
                instance=instance,
                rho=rho,
                lp_paths=use_lp,
            )
            save_initial(sol, s0_path, meta)
            initial[instance] = sol
    lam, cbar = compute_lambda(net0, dem, initial[instance], eff["lam_mult"])  # one place, from S_0 (B.7)
    params = EvalParams(lam, sc.drop_penalty, sc.overload_penalty)
    solvers = {a: get_algorithm(a, seed=seed, config=algorithm_config(a, cfg))  # algorithm seed = scenario seed
               for a in cfg["algorithms"]}
    tag = {"experiment": cfg.get("experiment", "main"), "variant": cfg.get("variant") or "",
           "variant_params": json.dumps(cfg["variant_params"], sort_keys=True) if cfg.get("variant_params") else ""}
    olds = {a: initial[instance] for a in solvers}
    yen = build_candidates(net0, dem, k_paths=k_paths, inject_old_path=False, lp_paths=False)  # Yen only; t = 0 state, not timed
    prev, rows = net0, []
    for t, (net_t, ev) in enumerate(zip(replay(net0, sc.events), sc.events), 1):
        yen = update_candidates(yen, prev, net_t, dem, k_paths=k_paths)
        base = add_lp_paths(net_t, dem, yen, build_lp_paths(net_t, dem, params, cand_cfg["lp_min_flow"])) if use_lp else yen
        for algo, alg in solvers.items():
            cands = add_old_paths(net_t, dem, base, olds[algo]) if alg.uses_old_solution else base
            res = alg.solve(net_t, dem, olds[algo], cfg["time_limit"], params, cands)
            e = evaluate(net_t, dem, res.solution, olds[algo], params)
            lb = sc.lp_bounds[t]
            def full(pt) -> bool:
                """True if a trace point is feasible and drops no flow."""
                return pt.feasible and pt.n_dropped == 0
            rows.append({**tag, "dataset": dataset, "instance": instance, "severity": severity, "seed": seed, "t": t,
                         "event_kind": ev.kind, "algorithm": algo, "objective": e.objective, "lp_bound": lb,
                         "ratio": e.objective / lb if lb > 0 else float("nan"), "cost": e.cost,
                         "overload": e.overload, "n_dropped": e.n_dropped, "n_invalid": e.n_invalid,
                         "churn": e.churn, "lam": lam, "cbar": cbar,
                         "feasible": e.feasible, "runtime": res.runtime, "path_set_time": yen.build_time,
                         "lp_path_time": base.lp_time,
                         "t_feas": first_time(res.trace, full),
                         "t_1pct": first_time(res.trace, lambda pt, lb=lb: full(pt) and pt.objective <= GAP_1PCT * lb),
                         "status": res.status, "n_evals": res.n_evals, "n_flows": len(dem),
                         "n_nodes": int(net_t.node_alive.sum()), "n_edges": int(net_t.usable_mask().sum())})
            if trace_rows is not None:
                trace_rows.extend({"experiment": tag["experiment"], "variant": tag["variant"], "dataset": dataset, "instance": instance, "severity": severity, "seed": seed,
                                   "t": t, "algorithm": algo, "time": pt.t, "objective": pt.objective,
                                   "feasible": pt.feasible, "n_dropped": pt.n_dropped} for pt in res.trace)
            olds[algo] = res.solution
        prev = net_t
    return rows


def algorithm_config(name: str, cfg: dict) -> dict[str, Any] | None:
    """Parameters for algorithm `name`: its own config file with cfg["algorithm_configs"][name] merged on top.

    None (the algorithm reads its config file itself) when no override is given.
    """
    override = (cfg.get("algorithm_configs") or {}).get(name)
    if not override:
        return None
    base = get_algorithm(name).config  # the algorithm's own defaults (its config file)
    unknown = set(override) - set(base)
    if unknown:
        raise KeyError(f"unknown parameter(s) {sorted(unknown)} for algorithm '{name}'")
    return {**base, **override}


def new_run_dir(experiment: str, name: str, results_dir: str | Path | None = None) -> Path:
    """Create results/<experiment>/<name>_<timestamp>/ (never an existing folder)."""
    if experiment not in EXPERIMENTS:
        raise ValueError(f"experiment must be one of {EXPERIMENTS}, got {experiment!r}")
    base = ROOT / (results_dir or load_config("configs/experiments.yaml")["results_dir"])
    run_dir = base / experiment / f"{name}_{time.strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def git_commit() -> str:
    """Current git commit, '-dirty' if a tracked file changed or a code path has untracked files ('' outside git).

    Untracked files elsewhere (results/, figures/, data/) do not count: they are outputs, not code.
    """
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()
    try:
        commit = git("rev-parse", "HEAD")
        dirty = git("status", "--porcelain", "--untracked-files=no") or git("status", "--porcelain", "--", *CODE_PATHS)
        return commit + ("-dirty" if commit and dirty else "")
    except OSError:
        return ""


def write_run_meta(run_dir: Path, experiment: str, cfg: dict, extra: dict | None = None) -> Path:
    """Write run_meta.yaml once per run: command, git commit, lam_mult and a snapshot of every config file."""
    meta = {"experiment": experiment, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "command": " ".join(sys.argv), "git_commit": git_commit(), "lam_mult": cfg.get("lam_mult"),
            "experiments_config": cfg,
            "configs": {p.name: load_config(p) for p in sorted((ROOT / "configs").glob("*.yaml"))},
            **(extra or {})}
    path = run_dir / "run_meta.yaml"
    with path.open("x") as f:
        yaml.safe_dump(meta, f, sort_keys=False, allow_unicode=True)
    return path


def _write_atomic(path: Path, write) -> None:
    """Write `path` through `<path>.tmp` and rename it, so `path` exists only when it is complete."""
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:  # "w": overwrites a stale .tmp of an interrupted run
        write(f)
    os.replace(tmp, path)


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """Write `rows` as a CSV with header `fields`, atomically; an existing file is never overwritten."""
    if path.exists():
        raise FileExistsError(f"{path} already exists (results are never overwritten)")

    def write(f) -> None:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    _write_atomic(path, write)


def resume_meta(run_dir: Path, experiment: str, cfg: dict) -> dict:
    """Load `run_dir`/run_meta.yaml for a resume; refuse if it is missing or its settings differ from now.

    Compared: the experiment, `experiments_config` (cfg with command-line overrides; `results_dir` ignored) and the
    snapshot of every configs/*.yaml. Rows made under two setups must never share one run folder. A different
    git commit or uncommitted changes only print a warning.
    """
    meta_path = run_dir / "run_meta.yaml"
    if not meta_path.is_file():
        raise FileNotFoundError(f"cannot resume {run_dir}: no run_meta.yaml (not a run folder)")
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    if meta["experiment"] != experiment:
        raise ValueError(f"{run_dir} is a '{meta['experiment']}' run, not '{experiment}'")
    if experiment in WITH_VARIANT:
        raise ValueError("resuming a tuning or sensitivity run is not supported (variants share one run folder)")
    old = {k: v for k, v in meta["experiments_config"].items() if k != "results_dir"}
    new = {k: v for k, v in cfg.items() if k != "results_dir"}
    diff = [f"experiments_config.{k}" for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]
    now = {p.name: load_config(p) for p in sorted((ROOT / "configs").glob("*.yaml"))}
    diff += [f"configs/{k}" for k in sorted(meta["configs"].keys() | now.keys()) if meta["configs"].get(k) != now.get(k)]
    if diff:
        raise ValueError(f"cannot resume {run_dir}: settings differ from run_meta.yaml ({', '.join(diff)}); "
                         "pass the same overrides as the first run, or start a new run")
    commit = git_commit()
    if commit != meta.get("git_commit"):
        print(f"warning: git commit changed since the first run ({meta.get('git_commit')} -> {commit})", flush=True)
    return meta


def check_variant(experiment: str, variant: str | None, variant_params: dict | None) -> None:
    """Tuning and sensitivity runs need a variant (one safe folder name) and its swept parameters; others take none."""
    if experiment not in EXPERIMENTS:
        raise ValueError(f"experiment must be one of {EXPERIMENTS}, got {experiment!r}")
    if experiment not in WITH_VARIANT:
        if variant or variant_params:
            raise ValueError(f"experiment '{experiment}' takes no variant")
        return
    if not variant:
        raise ValueError(f"experiment '{experiment}' needs variant")
    if not VARIANT_NAME.fullmatch(variant):
        raise ValueError(f"variant must be one folder name (letters, digits, . _ + -), got {variant!r}")
    if not variant_params:
        raise ValueError(f"experiment '{experiment}' needs variant_params (every swept value of the variant)")


def run_experiment(dataset: str, instances: Iterable[str], severities: Iterable[str], seeds: Iterable[int],
                   name: str = "main", overrides: dict | None = None, experiment: str = "main",
                   variant: str | None = None, variant_params: dict | None = None,
                   run_dir: Path | None = None, resume: bool = False) -> Path:
    """Run the grid; write one CSV (+ trace CSV) per scenario under the layout of DATA_LAYOUT.md B.5.

    Without `run_dir` a new folder results/<experiment>/<name>_<timestamp>/ is created with run_meta.yaml;
    pass `run_dir` to add another variant or dataset to an existing run (e.g. tuning). Files are opened in
    atomically (temp name, then rename) and never over an existing file; finished scenarios stay on disk if a
    later one fails. With `resume=True` (needs `run_dir`) the run continues in that folder: scenarios whose
    main CSV exists are skipped, the settings must match run_meta.yaml (`resume_meta`) and the resume is appended
    to its `resumed` list. `overrides` replaces keys of configs/experiments.yaml. Returns the run folder.
    """
    check_variant(experiment, variant, variant_params)
    cfg, ev_cfg = load_config("configs/experiments.yaml"), load_config("configs/events.yaml")
    cfg.update(overrides or {})
    cfg.update(experiment=experiment, variant=variant, variant_params=variant_params)
    if experiment == "sensitivity":
        check_variant_matches_settings(cfg, variant_params)  # before any work: the label must be what runs
    if experiment == "ablation":
        check_ablation_matches(cfg, variant)
    instances = list(instances)
    check_level_initial(dataset, instances, cfg)
    if resume and run_dir is None:
        raise ValueError("resume needs the run folder to continue (run_dir)")
    if resume:
        meta = resume_meta(run_dir, experiment, cfg)
        stamp = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "command": " ".join(sys.argv), "git_commit": git_commit()}
        meta.setdefault("resumed", []).append(stamp)
        _write_atomic(run_dir / "run_meta.yaml",
                      lambda f: yaml.safe_dump(meta, f, sort_keys=False, allow_unicode=True))
    elif run_dir is None:
        run_dir = new_run_dir(experiment, name, cfg["results_dir"])
        write_run_meta(run_dir, experiment, cfg)
    else:
        with (run_dir / "run_meta.yaml").open() as f:
            run_experiment_name = yaml.safe_load(f)["experiment"]
        if run_experiment_name != experiment:
            raise ValueError(f"{run_dir} is a '{run_experiment_name}' run, not '{experiment}'")
    out_root = run_dir / variant if variant else run_dir
    initial: dict[str, Solution] = {}
    cache: dict = {}
    seeds = list(seeds)
    for inst in instances:
        for sev in severities:
            for s in seeds:
                out = out_root / dataset / inst / f"{sev}_seed{s}.csv"
                if out.exists():  # a main CSV is renamed last, so it is complete
                    if not resume:
                        raise FileExistsError(f"{out} already exists; use --resume to continue an interrupted run")
                    print(f"{inst} {sev} seed{s}: done, skipped", flush=True)
                    continue
                trace_rows: list[dict] = []
                rows = run_scenario(dataset, inst, sev, s, cfg, ev_cfg, initial, cache, trace_rows)
                out.parent.mkdir(parents=True, exist_ok=True)
                _write_csv(out.with_name(f"{out.stem}_trace.csv"), TRACE_FIELDS, trace_rows)
                _write_csv(out, FIELDS, rows)  # last: its presence marks the scenario as finished
                print(f"{variant + ' ' if variant else ''}{inst} {sev} seed{s}: {len(rows)} rows", flush=True)
    return run_dir
