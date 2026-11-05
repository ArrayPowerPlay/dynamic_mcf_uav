"""Choose which REPETITA networks and traffic matrices enter the experiments (pure logic, no file I/O).

Implements steps 3-4 of docs/datasets/DATA_PREPARATION.md section 4:
- drop networks with no flow or more than `max_flows` flows;
- drop near-duplicate snapshots of one network (e.g. `Garr200902` vs `Garr201001`), judged by the
  Jaccard overlap of their links (links compared by endpoint coordinates, since node names change);
- split the rest by flow count into size bins and draw a fixed number of networks per bin;
- draw one traffic matrix per chosen network;
- replace drawn networks whose links are mostly co-located (see `colocated_share`) by a second draw
  from the same size bin, leaving every other drawn network untouched.
All randomness comes from the generator passed in, so the same seed gives the same selection.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from ..uav import _project_km
from .base import RawNetwork

# trailing snapshot tag of a network name: optional month, then a 4-6 digit year/date
_SNAPSHOT = re.compile(r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\d{4,6}$")


@dataclass(frozen=True)
class NetworkInfo:
    """What the selection needs to know about one cleaned network."""

    name: str
    flows: int  # flows left after cleaning (one full matrix)
    links: frozenset  # links as frozenset({(lon, lat), (lon, lat)}) pairs, rounded
    colocated: float = 0.0  # share of links shorter than the co-location tolerance (see colocated_share)


def family(name: str) -> str:
    """Name of the network without its snapshot tag (`Garr200902` -> `Garr`, `Abilene` -> `Abilene`)."""
    return _SNAPSHOT.sub("", name) or name


def link_signature(raw: RawNetwork) -> frozenset:
    """Links of a network identified by the rounded coordinates of their two ends."""
    def at(n: str) -> tuple[float, float]:
        lon, lat = raw.nodes[n]  # type: ignore[misc]
        return round(lon, 3), round(lat, 3)

    return frozenset(frozenset((at(l.src), at(l.dst))) for l in raw.links)


def colocated_share(raw: RawNetwork, area_km: float, tol_km: float) -> float:
    """Share of distinct links whose two UAVs end up closer than `tol_km` after projection to the area box.

    Such links cost almost nothing under cost ~ dist^2. They come from coordinates that are only
    exact to city level (several sites of one city share one point), not from UAVs really on top of
    each other (docs/datasets/DATA_PREPARATION.md section 3, R4-a). Returns 0 for a network without links.
    """
    names = list(raw.nodes)
    index = {n: i for i, n in enumerate(names)}
    pairs = {tuple(sorted((index[l.src], index[l.dst]))) for l in raw.links if l.src != l.dst}
    if not pairs:
        return 0.0
    xy = _project_km(np.array([raw.nodes[n] for n in names], dtype=float), area_km)
    a, b = np.array(sorted(pairs)).T
    return float(np.mean(np.linalg.norm(xy[a] - xy[b], axis=1) < tol_km))


def jaccard(a: frozenset, b: frozenset) -> float:
    """|a ∩ b| / |a ∪ b| (0 if both are empty)."""
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def screen(infos: list[NetworkInfo], max_flows: int, dedupe: bool, threshold: float,
           rng: np.random.Generator) -> tuple[list[NetworkInfo], dict[str, str]]:
    """Apply the exclusion rules; return (kept networks, {excluded name: reason}).

    Snapshots of one family are visited in random order and a snapshot is dropped if its links
    overlap by at least `threshold` with one already kept.
    """
    excluded: dict[str, str] = {}
    usable: list[NetworkInfo] = []
    for info in sorted(infos, key=lambda i: i.name):
        if info.flows == 0:
            excluded[info.name] = "no_flows"
        elif info.flows > max_flows:
            excluded[info.name] = "too_many_flows"
        else:
            usable.append(info)
    if not dedupe:
        return usable, excluded
    groups: dict[str, list[NetworkInfo]] = {}
    for info in usable:
        groups.setdefault(family(info.name), []).append(info)
    kept: list[NetworkInfo] = []
    for fam in sorted(groups):
        members = groups[fam]
        kept_here: list[NetworkInfo] = []
        for i in rng.permutation(len(members)):
            cand = members[i]
            twin = next((k for k in kept_here if jaccard(cand.links, k.links) >= threshold), None)
            if twin is None:
                kept_here.append(cand)
            else:
                excluded[cand.name] = f"duplicate_of:{twin.name}"
        kept += kept_here
    return sorted(kept, key=lambda i: i.name), excluded


def size_bin(flows: int, edges: list[int]) -> int:
    """Index of the size bin of a network: bin 0 has flows < edges[0], bin 1 < edges[1], ..."""
    return sum(flows >= e for e in edges)


def choose(kept: list[NetworkInfo], bin_edges: list[int], per_bin: list[int],
           rng: np.random.Generator) -> dict[str, list[NetworkInfo]]:
    """Draw `per_bin[b]` networks without replacement from each size bin b (all of them if fewer exist).

    Returns {bin index (as str): chosen networks sorted by name}; `per_bin` needs len(bin_edges) + 1 entries.
    """
    if len(per_bin) != len(bin_edges) + 1:
        raise ValueError("per_bin needs one count per size bin")
    bins: dict[int, list[NetworkInfo]] = {b: [] for b in range(len(per_bin))}
    for info in kept:
        bins[size_bin(info.flows, bin_edges)].append(info)
    chosen: dict[str, list[NetworkInfo]] = {}
    for b, members in bins.items():
        take = min(per_bin[b], len(members))
        idx = rng.choice(len(members), take, replace=False) if take else []
        chosen[str(b)] = sorted((members[i] for i in idx), key=lambda i: i.name)
    return chosen


def replace_colocated(chosen: dict[str, list[NetworkInfo]], kept: list[NetworkInfo], bin_edges: list[int],
                      max_share: float, rng: np.random.Generator
                      ) -> tuple[dict[str, list[NetworkInfo]], dict[str, str]]:
    """Swap every drawn network with `colocated >= max_share` for an unused one of the same size bin.

    Replacements are drawn from the networks of `kept` that were not drawn and are below `max_share`;
    all other drawn networks stay as they are. If a bin has too few candidates, it just ends up with
    fewer networks. Returns (new chosen, {dropped name: replacement name}); a dropped network with
    no replacement maps to "".
    """
    taken = {i.name for members in chosen.values() for i in members}
    out: dict[str, list[NetworkInfo]] = {}
    replaced: dict[str, str] = {}
    for b, members in chosen.items():
        keep = [i for i in members if i.colocated < max_share]
        bad = [i for i in members if i.colocated >= max_share]
        pool = [i for i in kept if size_bin(i.flows, bin_edges) == int(b)
                and i.name not in taken and i.colocated < max_share]
        take = min(len(bad), len(pool))
        pick = [pool[j] for j in rng.choice(len(pool), take, replace=False)] if take else []
        for old, new in zip(bad, pick):
            replaced[old.name] = new.name
        for old in bad[take:]:
            replaced[old.name] = ""
        out[b] = sorted(keep + pick, key=lambda i: i.name)
    return out, replaced


def pick_matrix(available: list[int], rng: np.random.Generator) -> int:
    """Draw one traffic matrix number from those available for a network."""
    return int(available[int(rng.integers(len(available)))])
