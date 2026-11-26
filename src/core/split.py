"""Which split a network belongs to (tuning / sensitivity / test / excluded), read from configs/network_split.yaml (D10, D31).

Used by the scenario store so scenario files live under data/scenarios/<split>/..., and by the
experiment runner to pick instances. Rule: listed under `tuning`, `sensitivity` or `excluded` (e.g. brain,
scalability only) -> that split; every other network -> test. A network listed twice is an error.
"""
from __future__ import annotations

from .utils import load_config

SPLITS = ("tuning", "sensitivity", "test", "excluded")
LISTED_SPLITS = ("tuning", "sensitivity", "excluded")  # splits named explicitly in the yaml; the rest is test


def split_of(dataset: str, instance: str, split_file: str = "configs/network_split.yaml") -> str:
    """Return the split of one instance. Raises ValueError if it is listed in more than one split.

    A scalability level `<network>@K<k>` (instances.py) is split like its network: brain@K1000 is `excluded`.
    """
    instance = instance.partition("@K")[0]
    cfg = load_config(split_file)
    hits = [sp for sp in LISTED_SPLITS if instance in (cfg.get(sp) or {}).get(dataset, [])]
    if len(hits) > 1:
        raise ValueError(f"{dataset}/{instance} is listed in several splits: {hits}")
    return hits[0] if hits else "test"
