"""Storage and management of starting solutions S_0 on G_0 (data/initial/).

S_0 is computed once per (rho, network) on G_0 before any event happens, saved to disk,
and reloaded by every algorithm and runner so all algorithms start from the exact same solution
(DATA_LAYOUT.md section B.6, DECISION_LOG section 32).

S_0 is chosen from the candidate set, so it depends on the set: files made on the Yen ∪ LP set (D37) live
in `rho<rho>_lp`, files made on the plain Yen set in `rho<rho>` (the older ones). `lp_paths=None` means
the `lp_paths` flag of configs/candidates.yaml.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ..algorithms.base import get_algorithm
from ..core.candidates import build_candidates, lp_paths_enabled
from ..core.evaluate import EvalParams, default_params, evaluate
from ..core.network import Demand, Network, Solution
from ..core.utils import ROOT
from .instances import build_named_instance


def initial_folder(rho: float, k_paths: int = 10, lp_paths: bool | None = None) -> str:
    """Return the folder name under data/initial, e.g. 'rho0.4', 'rho0.4_k5', 'rho0.4_lp' or 'rho0.4_k5_lp'."""
    base = f"rho{rho}" if k_paths == 10 else f"rho{rho}_k{k_paths}"
    return f"{base}_lp" if lp_paths_enabled(lp_paths) else base


def initial_path(dataset: str, instance: str, rho: float, k_paths: int = 10,
                 root: Path | None = None, initial_dir: Path | str | None = None,
                 lp_paths: bool | None = None) -> Path:
    """Return path: <root>/data/initial/rho<rho>[_k<k>][_lp]/<dataset>/<instance>.json.

    If `initial_dir` is provided, returns <initial_dir>/rho<rho>[_k<k>][_lp]/<dataset>/<instance>.json.
    """
    if initial_dir is not None:
        base_dir = Path(initial_dir) / initial_folder(rho, k_paths, lp_paths) / dataset
    else:
        base_dir = (root or ROOT) / "data" / "initial" / initial_folder(rho, k_paths, lp_paths) / dataset
    return base_dir / f"{instance}.json"


def save_initial(solution: Solution, path: Path, meta: dict[str, Any]) -> None:
    """Save an initial solution and its metadata atomically to `path` (never corrupts)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    paths_data = [list(p) if p is not None else None for p in solution.paths]
    data = {
        "paths": paths_data,
        "meta": meta,
    }
    tmp_path = path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp_path, path)


def load_initial(path: Path, expected_demands: int | None = None,
                 expected_rho: float | None = None,
                 expected_k_paths: int | None = None,
                 expected_lp_paths: bool | None = None) -> tuple[Solution, dict[str, Any]]:
    """Load an initial solution from `path` and validate its metadata (a file without `lp_paths` is a plain-Yen one)."""
    if not path.exists():
        raise FileNotFoundError(f"initial solution file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    paths = tuple(tuple(p) if p is not None else None for p in data["paths"])
    meta = data.get("meta", {})
    if expected_demands is not None and len(paths) != expected_demands:
        raise ValueError(
            f"{path}: expected {expected_demands} demands, but file has {len(paths)}"
        )
    if expected_rho is not None and "rho" in meta and abs(float(meta["rho"]) - float(expected_rho)) > 1e-6:
        raise ValueError(
            f"{path}: expected rho={expected_rho}, but file has rho={meta['rho']}"
        )
    if expected_k_paths is not None and "k_paths" in meta and int(meta["k_paths"]) != int(expected_k_paths):
        raise ValueError(
            f"{path}: expected k_paths={expected_k_paths}, but file has k_paths={meta['k_paths']}"
        )
    if expected_lp_paths is not None and bool(meta.get("lp_paths", False)) != bool(expected_lp_paths):
        raise ValueError(
            f"{path}: expected lp_paths={expected_lp_paths}, but file has lp_paths={meta.get('lp_paths', False)}"
        )
    return Solution(paths), meta


def compute_initial(network: Network, demands: list[Demand], initial_algo: str = "milp",
                    time_limit: float | None = 60.0, params: EvalParams | None = None,
                    k_paths: int = 10, seed: int = 0, dataset: str = "",
                    instance: str = "", rho: float = 0.4,
                    lp_paths: bool | None = None,
                    fallback_algo: str | None = None) -> tuple[Solution, dict[str, Any]]:
    """Compute the starting solution S_0 on G_0 using `initial_algo`, choosing from the Yen (∪ LP) set.

    With `fallback_algo` (scalability levels, EVAL_METHODS.md section 5): if `initial_algo` gives no feasible
    solution within `time_limit` (an invalid path or an overloaded edge; a solution that is feasible but still drops
    a flow is kept), S_0 is the fallback's solution on the same candidate set
    (no time limit: B1 is one greedy pass). The meta then names the fallback in `algorithm` and records what
    the first algorithm reached (`fallback_from`, `first_*`), so a report can say which level used which.
    """
    if params is None:
        params = default_params(network, demands)
    lp_paths = lp_paths_enabled(lp_paths)
    cset = build_candidates(network, demands, k_paths=k_paths, old_solution=None, lp_paths=lp_paths, params=params)
    algo = get_algorithm(initial_algo, seed=seed)
    res = algo.solve(network, demands, None, time_limit, params, cset)
    ev = evaluate(network, demands, res.solution, None, params)
    first: dict[str, Any] = {}
    if fallback_algo and not ev.feasible:
        first = {"fallback_from": initial_algo, "first_status": res.status, "first_objective": float(ev.objective),
                 "first_feasible": bool(ev.feasible), "first_n_dropped": int(ev.n_dropped)}
        initial_algo = fallback_algo
        res = get_algorithm(fallback_algo, seed=seed).solve(network, demands, None, None, params, cset)
        ev = evaluate(network, demands, res.solution, None, params)
    meta = {
        **first,
        "dataset": dataset,
        "instance": instance,
        "rho": float(rho),
        "k_paths": int(k_paths),
        "lp_paths": lp_paths,
        "algorithm": initial_algo,
        "time_limit": float(time_limit) if time_limit is not None else None,
        "instance_seed": int(seed),
        "objective": float(ev.objective),
        "cost": float(ev.cost),
        "overload": float(ev.overload),
        "n_dropped": int(ev.n_dropped),
        "feasible": bool(ev.feasible),
        "status": res.status,
    }
    return res.solution, meta


def get_or_compute_initial(
    dataset: str,
    instance: str,
    uav_cfg: dict[str, Any],
    ev_cfg: dict[str, Any] | None = None,
    initial_algo: str = "milp",
    time_limit: float | None = 60.0,
    k_paths: int = 10,
    instance_seed: int = 0,
    force: bool = False,
    root: Path | None = None,
    initial_dir: Path | str | None = None,
    lp_paths: bool | None = None,
) -> tuple[Solution, dict[str, Any]]:
    """Get the S_0 solution from disk if available, otherwise compute and save it."""
    rho = float(uav_cfg.get("rho", 0.4))
    lp_paths = lp_paths_enabled(lp_paths)
    path = initial_path(dataset, instance, rho, k_paths=k_paths, root=root, initial_dir=initial_dir,
                        lp_paths=lp_paths)
    if path.exists() and not force:
        return load_initial(path, expected_rho=rho, expected_k_paths=k_paths, expected_lp_paths=lp_paths)

    net, dem = build_named_instance(dataset, instance, uav_cfg, instance_seed)
    penalty_factor = ev_cfg.get("penalty_factor", 10.0) if ev_cfg else 10.0
    params = default_params(net, dem, factor=penalty_factor)
    sol, meta = compute_initial(
        net, dem, initial_algo=initial_algo, time_limit=time_limit,
        params=params, k_paths=k_paths, seed=instance_seed,
        dataset=dataset, instance=instance, rho=rho, lp_paths=lp_paths
    )
    save_initial(sol, path, meta)
    return sol, meta

