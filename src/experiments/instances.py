"""Find and build the benchmark instances (SNDlib files, Topology Zoo networks from SELECTION.json).

Shared by scripts/make_scenarios.py and the experiment runner so both build the same instance.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from ..core.loaders.base import RawNetwork
from ..core.loaders.repetita import load_repetita
from ..core.loaders.sndlib import load_sndlib
from ..core.utils import ROOT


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
