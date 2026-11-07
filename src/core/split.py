"""Which split a network belongs to (tuning / test / excluded), read from configs/network_split.yaml (D10).

Used by the scenario store so scenario files live under data/scenarios/<split>/..., and by the
experiment runner to pick instances. Rule: listed under `tuning` -> tuning; listed under `excluded`
(e.g. brain, scalability only) -> excluded; every other network -> test.
"""
from __future__ import annotations

from .utils import load_config

SPLITS = ("tuning", "test", "excluded")


def split_of(dataset: str, instance: str, split_file: str = "configs/network_split.yaml") -> str:
    """Return 'tuning', 'test' or 'excluded' for one instance. Raises ValueError if it is in both lists."""
    cfg = load_config(split_file)
    in_tuning = instance in (cfg.get("tuning") or {}).get(dataset, [])
    in_excluded = instance in (cfg.get("excluded") or {}).get(dataset, [])
    if in_tuning and in_excluded:
        raise ValueError(f"{dataset}/{instance} is listed in both tuning and excluded")
    return "tuning" if in_tuning else "excluded" if in_excluded else "test"
