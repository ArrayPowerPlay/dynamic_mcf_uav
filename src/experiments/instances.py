"""Find and build the benchmark instances (SNDlib files, Topology Zoo networks from SELECTION.json).

Shared by scripts/make_scenarios.py and the experiment runner so both build the same instance.

Scalability levels (D23) are instances named `<network>@K<k>`, e.g. `brain@K1000`: the network with a nested random
subset of k flows (UavConfig.num_demands). They are not listed by `list_instances` (so "all instances" never
includes them); `build_named_instance` builds any name, level or not, and `scalability_names` lists the levels
of configs/scalability.yaml.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from ..core.loaders.base import RawNetwork
from ..core.loaders.repetita import load_repetita
from ..core.loaders.sndlib import load_sndlib
from ..core.network import Demand, Network
from ..core.split import LISTED_SPLITS, SPLITS, split_of
from ..core.uav import UavConfig, build_instance
from ..core.utils import ROOT, load_config

LEVEL_NAME = re.compile(r"(?P<network>.+)@K(?P<k>[1-9][0-9]*)")


def list_instances(dataset: str, raw_dir: Path | None = None) -> dict[str, Callable[[], RawNetwork]]:
    """Map instance name -> loader for the dataset (topology_zoo: the networks in SELECTION.json)."""
    if dataset == "sndlib":
        return {f.stem: (lambda f=f: load_sndlib(f)) for f in sorted((ROOT / "data/raw/sndlib").glob("*.txt"))}
    raw_dir = raw_dir or ROOT / "data/raw/repetita"
    sel_file = raw_dir / "SELECTION.json"
    if not sel_file.exists():
        raise FileNotFoundError(f"{sel_file} not found: run scripts/select_repetita.py first")
    out: dict[str, Callable[[], RawNetwork]] = {}
    for s in json.loads(sel_file.read_text())["selected"]:
        g, d = raw_dir / f"{s['network']}.graph", raw_dir / f"{s['network']}.{s['matrix']:04d}.demands"
        out[f"{s['network']}#{s['matrix']}"] = lambda g=g, d=d: load_repetita(g, d)
    return out


def split_instance_names(dataset: str, split: str, split_file: str = "configs/network_split.yaml") -> list[str]:
    """Instance names of one split (D10, D31): 'tuning', 'sensitivity', 'test' or 'excluded' (e.g. brain, scalability only).

    Raises ValueError if the split file names an instance that does not exist or lists one twice.
    """
    if split not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}, got {split!r}")
    cfg = load_config(split_file)
    available = list(list_instances(dataset))
    listed = {n for sp in LISTED_SPLITS for n in (cfg.get(sp) or {}).get(dataset, [])}
    if listed - set(available):
        raise ValueError(f"{split_file} names unknown {dataset} instances: {sorted(listed - set(available))}")
    return [n for n in available if split_of(dataset, n, split_file) == split]


def scalability_names(cfg: dict | None = None) -> list[str]:
    """Instance names of the scalability levels, e.g. ['brain@K1000', ..., 'brain@K14311'] (configs/scalability.yaml)."""
    cfg = cfg if cfg is not None else load_config("configs/scalability.yaml")
    return [f"{cfg['network']}@K{k}" for k in cfg["levels"]]


def parse_level(instance: str) -> tuple[str, int] | None:
    """('brain', 1000) for 'brain@K1000'; None for an ordinary network name."""
    m = LEVEL_NAME.fullmatch(instance)
    return (m["network"], int(m["k"])) if m else None


def build_named_instance(dataset: str, instance: str, uav_cfg: dict, instance_seed: int,
                         raw_dir: Path | None = None) -> tuple[Network, list[Demand]]:
    """Build the G_0 network and demands of `instance`, a network name or a scalability level `<network>@K<k>`.

    A level keeps k flows: a nested random subset chosen with `instance_seed` (UavConfig.num_demands), taken
    before the demands are calibrated to rho, so every level has the load level rho. The network is named
    after the level, so its files (scenarios, S_0) have their own names. A k not below the number of flows
    of the network keeps them all.
    """
    level = parse_level(instance)
    network, cfg = (level[0], {**uav_cfg, "num_demands": level[1]}) if level else (instance, uav_cfg)
    net, dem = build_instance(list_instances(dataset, raw_dir)[network](), UavConfig.from_dict(cfg), instance_seed)
    return (replace(net, name=instance) if level else net), dem
