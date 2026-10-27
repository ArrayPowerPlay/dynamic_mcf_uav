"""Shared candidate path set (decision D2): every path-based algorithm chooses from the same set.

For each demand: up to `k_paths` cheapest simple paths (Yen, on the currently usable network), plus the
old solution's path when it is still a valid path and not already listed (so the old solution is always
representable and churn is measured on the same footing). Capacity is ignored here. The set depends only
on (network, demands, old_solution), never on the algorithm.

Config: configs/candidates.yaml.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from .evaluate import is_valid_path
from .network import Demand, Network, Path, Solution
from .paths import candidate_paths, path_unit_cost
from .utils import load_config


@dataclass(frozen=True)
class CandidateSet:
    """Candidate paths per demand. `paths[k][i]` is path i of demand k, `unit_cost[k][i]` its cost per unit."""

    paths: tuple[tuple[Path, ...], ...]
    unit_cost: tuple[np.ndarray, ...]
    build_time: float  # seconds spent building the set (counted in every algorithm's runtime)
    n_injected: int  # old paths appended because Yen did not list them

    def counts(self) -> np.ndarray:
        """Number of candidates per demand."""
        return np.array([len(p) for p in self.paths], dtype=np.int64)


def build_candidates(network: Network, demands: list[Demand], k_paths: int | None = None,
                     old_solution: Solution | None = None, inject_old_path: bool | None = None) -> CandidateSet:
    """Build the shared candidate set; arguments left as None are read from configs/candidates.yaml."""
    cfg = load_config("configs/candidates.yaml")
    k = cfg["k_paths"] if k_paths is None else k_paths
    inject = cfg["inject_old_path"] if inject_old_path is None else inject_old_path
    t0 = time.perf_counter()
    lists = [list(p) for p in candidate_paths(network, demands, k)]
    n_injected = 0
    if inject and old_solution is not None:
        usable = network.usable_mask()
        for i, (d, old) in enumerate(zip(demands, old_solution.paths)):
            if old is not None and old not in lists[i] and is_valid_path(network, usable, d, old):
                lists[i].append(old)
                n_injected += 1
    unit = tuple(np.array([path_unit_cost(network, p) for p in ps], dtype=float) for ps in lists)
    return CandidateSet(tuple(tuple(ps) for ps in lists), unit, time.perf_counter() - t0, n_injected)
