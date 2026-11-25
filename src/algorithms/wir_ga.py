"""WIR-GA: Warm-start, Impact-focused, Repair genetic algorithm (the proposed method, docs/methods/WIR_GA.md).

It is the shared GA of ga_base.py (same encoding, operators, parameters from configs/ga.yaml, repair of every
individual, budget = time_limit only) with three additions, each switchable for the ablation:
  R  repair: the anchor S_rep is the B2 solution (keep valid old paths, evict from overloaded edges, greedy
     patch), scored first, so the result is never worse than B2. Inside the loop the repair of a child evicts
     first the flows whose gene the child just changed (`prefer_changed`), so it does not undo what the
     parents did well; repaired genes replace the chromosome (Lamarckian, as in ga_base).
  I  impact-focused mutation: tiers T1 (broken, evicted or unrouted demands), T2 (others whose anchor path
     crosses a hot edge: on a candidate of a T1 demand with utilisation >= hot_util, or overloaded before
     eviction), T3 (rest) get mutation weights w1, w2, 1. Gene k mutates with p_k = min(1, m w_k / sum w),
     m = mutation_genes, so the expected number of mutated genes stays m (as B3); only where changes. A
     mutated gene returns to its old path with `revert_prob` (only when lam > 0).
  W  warm start: the initial population is the anchor, a memory (best individuals of the previous event of
     this instance's chain, stored as paths and translated to the current candidate set; a path that is not in
     it becomes a drop and is repaired), perturbed copies of the anchor, the greedy solution and random
     immigrants, in that evaluation order.
With anchor "none", warm_start false, impact_weight [1, 1], revert_prob 0 and prefer_changed false, WIR-GA is
B3 (same operators and random stream), except that it sees the old paths in its candidate set (D32). No event
information is used: everything comes from `network`, `old_solution`, the candidate set and the memory.

The memory lives on the instance: the runner keeps one instance per algorithm for the whole event chain of a
scenario (one chain per algorithm), and a call without `old_solution` (event 0) clears it.

Named variants (ablation, WIR_GA.md s.8) are the `variants` table of configs/wir_ga.yaml: `variant_names()`,
`variant_overrides(name)`, `variant_config(name)` and `wir_variant(name, seed)`; the name goes to the CSV column `variant`.

Config: configs/ga.yaml (shared GA parameters) merged with configs/wir_ga.yaml (this file's parameters);
fit_tol from configs/greedy.yaml and evict_rule from configs/repair.yaml, as B2 and the shared GA.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from ..core.candidates import CandidateSet
from ..core.evaluate import path_validity
from ..core.network import Demand, Network, Path, Solution
from ..core.utils import ROOT, load_config
from .base import register
from .ga_base import GeneticAlgorithm, cost_order, decode, encode, random_genes
from .greedy import greedy_route
from .repair import evict_overloaded, route_unrouted

ANCHORS = ("repair", "none")
VARIANTS_KEY = "variants"  # table in configs/wir_ga.yaml; not an algorithm parameter
FULL = "full"  # the variant with no override


def path_index(cands: CandidateSet) -> list[dict[Path, int]]:
    """For each demand, a dict path -> index in its candidate list (to translate stored paths to genes)."""
    return [{p: i for i, p in enumerate(ps)} for ps in cands.paths]


def edge_loads(network: Network, demands: list[Demand], paths: list) -> list[float]:
    """Load per edge of `paths` (capacity bookkeeping for the tiers; cost and objective are evaluate's job)."""
    load = [0.0] * network.n_edges
    for k, p in enumerate(paths):
        for e in p or ():
            load[e] += demands[k].value
    return load


def impact_tiers(network: Network, demands: list[Demand], old_solution: Solution | None, anchor: Solution,
                 cands: CandidateSet, broken: list[int], evicted: list[int], valid_old: list,
                 hot_util: float) -> tuple[np.ndarray, int]:
    """Tier (1, 2 or 3) of every demand and the number of hot edges.

    T1 = broken or evicted demands, plus demands left without a path (dropped before, or unplaceable now).
    Hot edges = edges on a candidate path of a T1 demand that the anchor fills to `hot_util` or more, plus the
    edges of an evicted flow's old path that the still-valid old paths overloaded. T2 = non-T1 demands whose
    anchor path crosses a hot edge. Without an old solution (event 0) everything is T1.
    """
    n = len(demands)
    if old_solution is None:
        return np.ones(n, dtype=np.int64), 0
    t1 = set(broken) | set(evicted)
    t1 |= {k for k, p in enumerate(old_solution.paths) if p is None}
    t1 |= {k for k, p in enumerate(anchor.paths) if p is None}
    cap = network.capacity.tolist()
    load = edge_loads(network, demands, anchor.paths)
    wanted = {e for k in t1 for ps in cands.paths[k] for e in ps}
    hot = {e for e in wanted if cap[e] > 0 and load[e] >= hot_util * cap[e]}
    pre = edge_loads(network, demands, valid_old)  # before eviction: where the old paths overload
    hot |= {e for k in evicted for e in old_solution.paths[k] if pre[e] > cap[e]}
    tier = np.full(n, 3, dtype=np.int64)
    for k, p in enumerate(anchor.paths):
        if k in t1:
            tier[k] = 1
        elif p is not None and any(e in hot for e in p):
            tier[k] = 2
    return tier, len(hot)


def gene_weights(tier: np.ndarray, weights: tuple[float, float]) -> np.ndarray:
    """Mutation weight of each demand: w1 for T1, w2 for T2, 1 for T3."""
    return np.where(tier == 1, float(weights[0]), np.where(tier == 2, float(weights[1]), 1.0))


def translate_memory(memory: list[Solution], idx: list[dict[Path, int]], counts: np.ndarray) -> np.ndarray:
    """Memory solutions (paths) -> chromosomes on the current candidate set; unknown paths become drops."""
    rows = [[idx[k].get(p, counts[k]) if p is not None else counts[k] for k, p in enumerate(s.paths)]
            for s in memory]
    return np.array(rows, dtype=np.int64).reshape(len(memory), len(counts))


def _variant_table() -> dict[str, dict[str, Any]]:
    """The `variants` table of configs/wir_ga.yaml: name -> partial override, in file order."""
    return load_config(ROOT / "configs" / "wir_ga.yaml")[VARIANTS_KEY]


def variant_names() -> list[str]:
    """Names of the ablation variants (valid values of the CSV column `variant`), the full method first."""
    return list(_variant_table())


def variant_overrides(name: str) -> dict[str, Any]:
    """The parameters variant `name` changes with respect to the full WIR-GA (also its `variant_params`)."""
    table = _variant_table()
    if name not in table:
        raise KeyError(f"unknown WIR-GA variant {name!r}; known: {list(table)}")
    return dict(table[name] or {})


def variant_config(name: str) -> dict[str, Any]:
    """Full config of variant `name`: the defaults with its overrides applied (a fresh dict)."""
    return {**WIRGA.default_config(), **variant_overrides(name)}


def wir_variant(name: str, seed: int = 0) -> "WIRGA":
    """A WIR-GA built as variant `name`; `.variant` holds the label."""
    algo = WIRGA(seed, variant_config(name))
    algo.variant = name
    return algo


@register("wir_ga")
class WIRGA(GeneticAlgorithm):
    """The proposed method: B3's GA with a repaired anchor, impact-focused mutation and a warm population."""

    uses_old_solution = True  # warm start: its candidate set also holds the old paths (D32)

    @classmethod
    def default_config(cls) -> dict[str, Any]:
        """Shared GA parameters (configs/ga.yaml) merged with the WIR-GA parameters (configs/wir_ga.yaml)."""
        own = {k: v for k, v in load_config(ROOT / "configs" / "wir_ga.yaml").items() if k != VARIANTS_KEY}
        return {**super().default_config(), **own}

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """Check the WIR-GA parameters; start with an empty memory."""
        super().__init__(seed, config)
        c = self.config
        if c["anchor"] not in ANCHORS:
            raise ValueError(f"anchor must be one of {ANCHORS}, got {c['anchor']!r}")
        if len(c["impact_weight"]) != 2 or min(c["impact_weight"]) <= 0:
            raise ValueError("impact_weight must be two positive weights [w1, w2]")
        for key in ("memory_frac", "immigrant_frac", "revert_prob"):
            if not 0 <= c[key] <= 1:
                raise ValueError(f"{key} must be in [0, 1]")
        if c["perturb_max"] < 1 or not 0 < c["hot_util"] <= 1:
            raise ValueError("perturb_max must be >= 1 and hot_util in (0, 1]")
        self.prefer_changed = bool(c["prefer_changed"])
        self.variant = FULL  # label for the CSV column `variant`; wir_variant() sets it
        self._memory: list[Solution] = []
        self._rates: np.ndarray | None = None
        self._revert = 0.0
        self._old_idx = np.empty(0, dtype=np.int64)

    def initial_population(self, network: Network, demands: list[Demand], old_solution: Solution | None,
                           candidates: CandidateSet, counts: np.ndarray) -> np.ndarray:
        """Anchor, memory, perturbed anchors, greedy and immigrants (in this evaluation order); set the I state."""
        c, rng = self.config, self.rng
        n, pop_size = len(demands), c["pop_size"]
        idx = path_index(candidates)
        order = cost_order(candidates)

        # [R] anchor: the B2 solution, and which demands the event touched
        if old_solution is None:
            valid_old: list = [None] * n
            broken: list[int] = []
        else:
            ok = path_validity(network, demands, old_solution.paths)
            valid_old = [p if v else None for p, v in zip(old_solution.paths, ok)]
            broken = [k for k, (p, v) in enumerate(zip(old_solution.paths, ok)) if p is not None and not v]
        kept = list(valid_old)
        evicted = evict_overloaded(network, demands, kept, self.evict_rule)
        s_rep = route_unrouted(network, demands, kept, candidates, self.fit_tol)
        anchor = encode(s_rep, candidates, counts)
        use_anchor = c["anchor"] == "repair"

        # [I] tiers -> per-gene mutation rates; reverting only matters when churn costs something
        tier, n_hot = impact_tiers(network, demands, old_solution, s_rep, candidates, broken, evicted, valid_old,
                                   c["hot_util"])
        w = gene_weights(tier, tuple(c["impact_weight"]))
        off = tuple(c["impact_weight"]) == (1, 1)
        self._rates = None if off else np.minimum(1.0, c["mutation_genes"] * w / w.sum())
        self._revert = float(c["revert_prob"]) if self.params.lam > 0 and old_solution is not None else 0.0
        self._old_idx = np.array([idx[k].get(q, counts[k]) if q is not None else counts[k]
                                  for k, q in enumerate(old_solution.paths)] if old_solution is not None
                                 else counts, dtype=np.int64)

        # [W] population
        greedy = encode(greedy_route(network, demands, candidates, self.fit_tol), candidates, counts)[None, :]
        if old_solution is None:
            self._memory = []  # event 0: a new chain starts
        n_mem = math.floor(c["memory_frac"] * pop_size) if c["warm_start"] else 0
        mem_rows = translate_memory(self._memory[:n_mem], idx, counts)
        self.meta.update({"n_broken": len(broken), "n_evicted": len(evicted), "n_t1": int((tier == 1).sum()),
                          "n_t2": int((tier == 2).sum()), "n_hot": n_hot, "n_memory_in": len(mem_rows),
                          "n_dropped_rep": sum(q is None for q in s_rep.paths)})
        if not c["warm_start"]:  # ablation -W: B3's population, with the anchor as its first individual
            return np.vstack([anchor[None, :], greedy]) if use_anchor else greedy

        groups: list[np.ndarray] = [anchor[None, :]] if use_anchor else []
        groups.append(mem_rows)
        n_imm = math.floor(c["immigrant_frac"] * pop_size)
        n_used = sum(len(g) for g in groups) + 1  # +1: the greedy individual
        n_imm = max(0, min(n_imm, pop_size - n_used))
        n_pert = max(0, pop_size - n_used - n_imm)
        if n_pert:
            fresh = self.fresh_genes((n_pert, n), counts, order)
            pert = np.repeat(anchor[None, :], n_pert, axis=0)
            prob = w / w.sum()
            for i in range(n_pert):
                j = min(n, 1 + i % c["perturb_max"])
                ks = rng.choice(n, size=j, replace=False, p=prob)
                pert[i, ks] = fresh[i, ks]
            groups.append(pert)
        groups.append(greedy)
        if n_imm:
            groups.append(random_genes(rng, (n_imm, n), counts, c["cheap_bias"], 0.0, order))
        return np.vstack(groups)[:pop_size]

    def mutation_rates(self, n_dem: int) -> np.ndarray:
        """I: per-gene probabilities by tier; B3's uniform rate when the weights are [1, 1]."""
        return super().mutation_rates(n_dem) if self._rates is None else self._rates

    def fresh_genes(self, shape: tuple[int, int], counts: np.ndarray, order: np.ndarray) -> np.ndarray:
        """B3's fresh values, but with probability `revert_prob` a gene goes back to its old path."""
        fresh = super().fresh_genes(shape, counts, order)
        if self._revert > 0:
            back = (self.rng.random(shape) < self._revert) & (self._old_idx < counts)
            fresh = np.where(back, self._old_idx, fresh)
        return fresh

    def finish_population(self, pop: np.ndarray, obj: np.ndarray, candidates: CandidateSet,
                          counts: np.ndarray) -> None:
        """W: keep the best distinct scored individuals (as paths) for the next event of this chain."""
        n_mem = math.floor(self.config["memory_frac"] * self.config["pop_size"])
        self._memory, seen = [], set()
        for i in np.argsort(obj, kind="stable"):
            if not np.isfinite(obj[i]) or len(self._memory) >= n_mem:
                break
            key = pop[i].tobytes()
            if key not in seen:
                seen.add(key)
                self._memory.append(decode(pop[i], candidates, counts))
