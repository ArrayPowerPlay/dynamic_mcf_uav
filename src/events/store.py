"""Read and write scenario files (one JSON file per dataset / instance / severity / seed).

Layout: <scenario_dir>/rho<rho>/<split>/<dataset>/<instance>/<severity>_seed<k>.json, e.g. rho0.4/tuning/sndlib/polska/medium_seed0.json;
split = tuning|sensitivity|test|excluded (D10, D31),
with scenario_dir taken from configs/events.yaml. Files are written once and never overwritten. Algorithms only read them.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..core.split import split_of
from ..core.utils import ROOT
from .generator import Event, Scenario

FORMAT_VERSION = 1


def rho_dir(rho: float) -> str:
    """Folder name of a load level, e.g. 0.4 -> "rho0.4"."""
    return f"rho{rho:g}"


def scenario_path(cfg: dict, dataset: str, instance: str, severity: str, seed: int, rho: float) -> Path:
    """Where the scenario for (rho, dataset, instance, severity, seed) is stored; the split comes from network_split.yaml."""
    base = Path(cfg["scenario_dir"])
    base = base if base.is_absolute() else ROOT / base
    return base / rho_dir(rho) / split_of(dataset, instance) / dataset / instance / f"{severity}_seed{seed}.json"


def _event_to_dict(e: Event) -> dict:
    """JSON-friendly view of an Event."""
    return {"kind": e.kind, "drawn_kind": e.drawn_kind, "edges": list(e.edges), "nodes": list(e.nodes),
            "factors": list(e.factors), "loads": list(e.loads)}


def _event_from_dict(d: dict) -> Event:
    """Inverse of _event_to_dict."""
    return Event(d["kind"], tuple(d["edges"]), tuple(d["nodes"]), tuple(d["factors"]),
                 d["drawn_kind"], tuple(d["loads"]))


def save_scenario(scenario: Scenario, path: Path) -> None:
    """Write `scenario` to `path`; raises FileExistsError instead of overwriting."""
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"version": FORMAT_VERSION, "dataset": scenario.dataset, "instance": scenario.instance,
           "severity": scenario.severity, "seed": scenario.seed,
           "drop_penalty": scenario.drop_penalty, "overload_penalty": scenario.overload_penalty,
           "lp_bounds": list(scenario.lp_bounds), "events": [_event_to_dict(e) for e in scenario.events],
           "meta": scenario.meta}
    path.write_text(json.dumps(doc, indent=1))


def load_scenario(path: Path) -> Scenario:
    """Read a scenario file written by save_scenario."""
    doc = json.loads(Path(path).read_text())
    if doc["version"] != FORMAT_VERSION:
        raise ValueError(f"unsupported scenario format {doc['version']} in {path}")
    return Scenario(doc["dataset"], doc["instance"], doc["severity"], doc["seed"],
                    tuple(_event_from_dict(e) for e in doc["events"]), tuple(doc["lp_bounds"]),
                    doc["drop_penalty"], doc["overload_penalty"], doc["meta"])
