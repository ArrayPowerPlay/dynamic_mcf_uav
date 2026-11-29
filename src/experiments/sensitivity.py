"""Sensitivity experiment, one factor at a time (EVAL_METHODS.md section 6, I25).

Variants: the base point plus every other value of each swept parameter (rho, lam_mult, k_paths), all else at base.
A variant is named after the full setting, `rho0.6_lam1_k10` (`lam` = multiple of cbar, not lambda itself), and
carries it as `variant_params`. The name, the parameters written to the CSV and the overrides given to the runner
all come from the one params dict, and run_experiment checks that the label equals the settings it applied
(run.check_variant_matches_settings), so a label can never describe another run.

S_0 depends on rho and k_paths (data/initial/rho<rho>[_k<k>][_lp]/), so every (rho, k_paths) of the variants needs its
own S_0 per network (`missing_initial`, `prepare_initial`). It is built once and shared (the files are tracked in git):
two machines must not each solve their own MILP, or their algorithms would start from different solutions.

Resume: a sensitivity run folder holds many variants, so run.resume_meta does not apply; `check_resume` compares the
saved run_meta.yaml with the current setup and `run_variant(resume=True)` skips scenarios whose CSV exists.

CLI: scripts/run_sensitivity.py. Config: configs/sensitivity.yaml.
"""
from __future__ import annotations

import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from ..core.candidates import lp_paths_enabled
from ..core.utils import ROOT, load_config
from .initial import get_or_compute_initial, initial_path
from .run import _write_atomic, git_commit, run_experiment

PARAMS = ("rho", "lam_mult", "k_paths")  # order of the keys in the variant name and in variant_params


def _fmt(v: float) -> str:
    """0.4 -> '0.4', 1.0 -> '1', 0 -> '0' (a folder-name-safe text)."""
    return str(int(v)) if float(v).is_integer() else str(float(v))


def variant_name(params: dict[str, float | int]) -> str:
    """Folder name listing every swept value: {'rho': 0.6, 'lam_mult': 1.0, 'k_paths': 10} -> 'rho0.6_lam1_k10'."""
    return f"rho{_fmt(params['rho'])}_lam{_fmt(params['lam_mult'])}_k{_fmt(params['k_paths'])}"


def _normalised(params: dict[str, Any]) -> dict[str, float | int]:
    """Params in PARAMS order with fixed types (rho, lam_mult float; k_paths int)."""
    return {"rho": float(params["rho"]), "lam_mult": float(params["lam_mult"]), "k_paths": int(params["k_paths"])}


def sensitivity_variants(scfg: dict) -> list[tuple[str, dict[str, float | int]]]:
    """(name, params) of every variant, one factor at a time: the base first, then each other swept value.

    Order: base, rho values, lam_mult values, k_paths values (the order of `scfg["sweeps"]`, listed order).
    Raises ValueError if the sweeps do not cover exactly rho, lam_mult and k_paths, or one lacks its base value.
    """
    base, sweeps = _normalised(scfg["base"]), scfg["sweeps"]
    if set(sweeps) != set(PARAMS) or set(scfg["base"]) != set(PARAMS):
        raise ValueError(f"base and sweeps must name exactly {list(PARAMS)}")
    out = [(variant_name(base), base)]
    for key in PARAMS:
        values = [_normalised({**base, key: v})[key] for v in sweeps[key]]
        if base[key] not in values:
            raise ValueError(f"sweeps.{key} must contain the base value {base[key]}")
        out += [(variant_name(p := {**base, key: v}), p) for v in values if v != base[key]]
    if len({n for n, _ in out}) != len(out):
        raise ValueError("two variants share a name (repeated sweep value)")
    return out


def variant_overrides(params: dict[str, float | int]) -> dict[str, float | int]:
    """Keys of configs/experiments.yaml that make the runner apply `params` (the same names as the params)."""
    return _normalised(params)


def initial_files(instances: dict[str, list[str]], variants: Iterable[tuple[str, dict]], exp_cfg: dict
                  ) -> list[tuple[str, str, float, int, Path]]:
    """(dataset, instance, rho, k_paths, S_0 file) for every network and every (rho, k_paths) the variants use."""
    use_lp = lp_paths_enabled(exp_cfg.get("lp_paths"))
    combos = sorted({(p["rho"], p["k_paths"]) for _, p in variants})
    return [(ds, inst, rho, k, initial_path(ds, inst, rho, k_paths=k, initial_dir=exp_cfg.get("initial_dir"),
                                            lp_paths=use_lp))
            for ds, names in instances.items() for inst in names for rho, k in combos]


def missing_initial(instances: dict[str, list[str]], variants: Iterable[tuple[str, dict]], exp_cfg: dict
                    ) -> list[tuple[str, str, float, int, Path]]:
    """The entries of `initial_files` whose S_0 file does not exist yet."""
    return [f for f in initial_files(instances, variants, exp_cfg) if not f[4].exists()]


def prepare_initial(dataset: str, instance: str, rho: float, k_paths: int, exp_cfg: dict) -> str:
    """Compute (or load) S_0 for one network at (rho, k_paths); return a one-line summary for the log."""
    uav_cfg = {**load_config("configs/uav.yaml"), "rho": rho}
    _, meta = get_or_compute_initial(dataset, instance, uav_cfg, load_config("configs/events.yaml"),
                                     exp_cfg["initial_algorithm"], exp_cfg["initial_time_limit"],
                                     k_paths=k_paths, initial_dir=exp_cfg.get("initial_dir"),
                                     lp_paths=exp_cfg.get("lp_paths"))
    return (f"S_0 {dataset}/{instance} rho={rho} k={k_paths}: obj={meta['objective']:.2f} "
            f"feasible={meta['feasible']} dropped={meta['n_dropped']} status={meta.get('status', '')}")


def run_variant(run_dir: Path, dataset: str, instance: str, name: str, params: dict[str, float | int],
                seeds: Iterable[int], scfg: dict, overrides: dict, resume: bool = False) -> str:
    """Run one variant on one network (all `seeds`) into the shared run folder; return a one-line summary.

    `overrides` = settings shared by all variants (time_limit, ...). With `resume`, scenarios whose CSV exists are
    skipped (a CSV is renamed into place last, so it is complete); without it an existing CSV is an error.
    """
    ov = {**overrides, "algorithms": list(scfg["algorithms"]), **variant_overrides(params)}
    severity, seeds = scfg["severity"], list(seeds)
    todo = [s for s in seeds
            if not (resume and (run_dir / name / dataset / instance / f"{severity}_seed{s}.csv").exists())]
    if todo:
        run_experiment(dataset, [instance], [severity], todo, overrides=ov, experiment="sensitivity",
                       variant=name, variant_params=_normalised(params), run_dir=run_dir)
    return f"{name} {dataset}/{instance}: {len(todo)} of {len(seeds)} seeds run"


def check_resume(run_dir: Path, scfg: dict, exp_cfg: dict, experiment: str = "sensitivity",
                 config_key: str = "sensitivity_config") -> None:
    """Refuse to resume `run_dir` unless its run_meta.yaml matches today's setup; then log the resume in it.

    Compared: experiment, the experiment's own config (`config_key`; ablation.py reuses this), experiments config (`results_dir` ignored) and the snapshot of every
    configs/*.yaml. Rows made under two setups must not share a folder. A new git commit only prints a warning.
    """
    meta_path = run_dir / "run_meta.yaml"
    if not meta_path.is_file():
        raise FileNotFoundError(f"cannot resume {run_dir}: no run_meta.yaml (not a run folder)")
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    if meta["experiment"] != experiment:
        raise ValueError(f"{run_dir} is a '{meta['experiment']}' run, not '{experiment}'")
    def drop(c: dict) -> dict:
        """`c` without results_dir (the folder may be reached by another path on another day)."""
        return {k: v for k, v in c.items() if k != "results_dir"}
    now = {p.name: load_config(p) for p in sorted((ROOT / "configs").glob("*.yaml"))}
    diff = [name for name, a, b in ((config_key, meta.get(config_key), scfg),
                                    ("experiments_config", drop(meta["experiments_config"]), drop(exp_cfg)))
            if a != b]
    diff += [f"configs/{k}" for k in sorted(meta["configs"].keys() | now.keys())
             if meta["configs"].get(k) != now.get(k)]
    if diff:
        raise ValueError(f"cannot resume {run_dir}: settings differ from run_meta.yaml ({', '.join(diff)}); "
                         "pass the same overrides as the first run, or start a new run")
    commit = git_commit()
    if commit != meta.get("git_commit"):
        print(f"warning: git commit changed since the first run ({meta.get('git_commit')} -> {commit})", flush=True)
    meta.setdefault("resumed", []).append({"time": time.strftime("%Y-%m-%d %H:%M:%S"),
                                           "command": " ".join(sys.argv), "git_commit": commit})
    _write_atomic(meta_path, lambda f: yaml.safe_dump(meta, f, sort_keys=False, allow_unicode=True))
