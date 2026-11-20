"""Seed split over the team's machines: machine m runs its own block of scenario seeds, never overlapping another's.

The block depends only on the machine number and the experiment (configs/machines.yaml), not on the network or the
algorithm, so every machine runs the same seeds for all of them and the CSVs of all machines merge into the full set.
"""
from __future__ import annotations

from ..core.utils import load_config


def machine_seeds(machine: int, experiment: str, cfg: dict | None = None) -> range:
    """Scenario seeds of `machine` (1..n_machines) for `experiment`: (m-1)*k .. m*k-1, k = seeds_per_machine[experiment].

    `cfg` defaults to configs/machines.yaml. Raises ValueError for a machine outside 1..n_machines or an experiment
    that has no entry in `seeds_per_machine`.
    """
    cfg = cfg if cfg is not None else load_config("configs/machines.yaml")
    n_machines = int(cfg["n_machines"])
    if isinstance(machine, bool) or not isinstance(machine, int) or not 1 <= machine <= n_machines:
        raise ValueError(f"machine must be an integer in 1..{n_machines}, got {machine!r}")
    per_machine = cfg["seeds_per_machine"]
    if experiment not in per_machine:
        raise ValueError(f"no seed split for experiment {experiment!r} in configs/machines.yaml "
                         f"(known: {sorted(per_machine)})")
    k = int(per_machine[experiment])
    return range((machine - 1) * k, machine * k)
