"""WIR-GA ablation (TASKS I32, WIR_GA.md section 8): WIR-GA alone, once per named variant, on the sensitivity networks.

A variant is a row of the `variants` table of configs/wir_ga.yaml (`full` = the method as configured, `b3_like` = all
mechanisms off). Its name is the folder and the CSV column `variant`; its overrides are passed to the runner as
`algorithm_configs: {wir_ga: overrides}` and written to `variant_params`. run_experiment checks that the overrides it
applies are exactly the variant's (run.check_ablation_matches), so a label can never describe another run.

S_0 is the main one (rho 0.4, k_paths 10, data/initial/rho0.4_lp/): nothing but WIR-GA's own parameters changes.
Output: results/ablation/<run>/<variant>/<dataset>/<instance>/<severity>_seed<N>.csv. Resume as for the sensitivity
runner (sensitivity.check_resume with experiment "ablation").

CLI: scripts/run_ablation.py. Config: configs/ablation.yaml.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ..algorithms.wir_ga import variant_names, variant_overrides
from ..core.candidates import lp_paths_enabled
from ..core.utils import load_config
from .initial import initial_path
from .instances import split_instance_names
from .run import run_experiment

ALGORITHM = "wir_ga"


def ablation_variants(acfg: dict) -> list[tuple[str, dict[str, Any]]]:
    """(name, overrides) of every variant listed in `acfg["variants"]`, in that order.

    Raises KeyError for a name that configs/wir_ga.yaml does not define, ValueError for a repeated name.
    """
    names = list(acfg["variants"])
    if len(set(names)) != len(names):
        raise ValueError("a variant is listed twice in the ablation config")
    known = set(variant_names())
    unknown = [n for n in names if n not in known]
    if unknown:
        raise KeyError(f"unknown WIR-GA variant(s) {unknown}; known: {variant_names()}")
    return [(n, variant_overrides(n)) for n in names]


def variant_params(name: str, overrides: dict[str, Any]) -> dict[str, Any]:
    """CSV `variant_params`: the variant's name plus what it changes (never empty, also for `full`)."""
    return {"wir_ga_variant": name, **overrides}


def missing_initial(instances: dict[str, list[str]], exp_cfg: dict) -> list[Path]:
    """S_0 files (rho of configs/uav.yaml, k_paths of configs/candidates.yaml) the networks need but lack."""
    rho = float(load_config("configs/uav.yaml")["rho"])
    k = int(load_config("configs/candidates.yaml")["k_paths"])
    use_lp = lp_paths_enabled(exp_cfg.get("lp_paths"))
    paths = [initial_path(ds, inst, rho, k_paths=k, initial_dir=exp_cfg.get("initial_dir"), lp_paths=use_lp)
             for ds, names in instances.items() for inst in names]
    return [p for p in paths if not p.exists()]


def ablation_instances(acfg: dict, datasets: Iterable[str] = ("sndlib", "topology_zoo")) -> dict[str, list[str]]:
    """{dataset: networks} of `acfg["split"]`, keeping those with at least `min_flows` demands (default: all).

    K is read from the S_0 file of each network, so the choice does not depend on any ablation result.
    """
    names = {ds: split_instance_names(ds, acfg["split"]) for ds in datasets}
    min_flows = int(acfg.get("min_flows", 0))
    if min_flows:
        rho = float(load_config("configs/uav.yaml")["rho"])
        k = int(load_config("configs/candidates.yaml")["k_paths"])
        use_lp = lp_paths_enabled(load_config("configs/experiments.yaml").get("lp_paths"))
        names = {ds: [n for n in insts if n_flows(initial_path(ds, n, rho, k_paths=k, lp_paths=use_lp)) >= min_flows]
                 for ds, insts in names.items()}
    return {ds: insts for ds, insts in names.items() if insts}


def n_flows(path: Path) -> int:
    """Number of demands of the network whose S_0 file is `path`."""
    return len(json.loads(path.read_text(encoding="utf-8"))["paths"])


def run_variant(run_dir: Path, dataset: str, instance: str, name: str, overrides: dict[str, Any],
                seeds: Iterable[int], acfg: dict, shared: dict, resume: bool = False) -> str:
    """Run WIR-GA variant `name` on one network (all `seeds`) into the shared run folder; return a summary line.

    `shared` = settings common to all variants (time_limit, ...). With `resume`, scenarios whose CSV exists are skipped
    (a CSV is renamed into place last, so it is complete); without it an existing CSV is an error.
    """
    ov = {**shared, "algorithms": [ALGORITHM], "lam_mult": float(acfg["lam_mult"]),
          "algorithm_configs": {ALGORITHM: dict(overrides)}}
    severity, seeds = acfg["severity"], list(seeds)
    todo = [s for s in seeds
            if not (resume and (run_dir / name / dataset / instance / f"{severity}_seed{s}.csv").exists())]
    if todo:
        run_experiment(dataset, [instance], [severity], todo, overrides=ov, experiment="ablation",
                       variant=name, variant_params=variant_params(name, overrides), run_dir=run_dir)
    return f"{name} {dataset}/{instance}: {len(todo)} of {len(seeds)} seeds run"
