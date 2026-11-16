"""WIR-GA: Warm-start, Impact-focused, Repair genetic algorithm (proposed method, docs/ALGORITHM_PROPOSAL.md).

Same chromosome, fitness (shared `evaluate`, cached, counted), Deb's rule, selection, crossover and elitism
as B3 (the loop is ga_core.run_ga). Three components, each switchable for the ablation:
  R  repair: the anchor S_rep is the B2 solution (keep valid old paths, evict from overloaded edges, greedy
     patch), evaluated first, so the result is never worse than B2. Every individual is repaired before
     evaluation (evict, flows whose gene just changed first; then greedy patch) and the repaired genes are
     written back (Lamarckian). `repair_mode: off` leaves Deb's rule alone, as B3.
  I  impact-focused mutation: tiers T1 (broken, evicted or unrouted demands), T2 (others whose anchor path
     crosses a hot edge: on a candidate of a T1 demand with utilisation >= hot_util, or overloaded before
     eviction), T3 (rest) get mutation weights w1, w2, 1. Gene k mutates with p_k = min(1, m w_k / sum w),
     m = mutation_genes, so the expected number of mutated genes stays m (as B3); only where changes.
     A mutated gene returns to its old path with `revert_prob` (only when lam > 0), else as B3.
  W  warm start: the initial population is anchor, memory (best individuals of the previous event, stored
     as paths and translated to the current candidate set; a path not in it becomes a drop and is repaired),
     perturbed copies of the anchor, the greedy solution and random immigrants, in that evaluation order.
With anchor none, warm_start false, impact_weight (1, 1), repair_mode off and revert_prob 0 the run equals
B3 bit for bit (same seed stream). No event information is used: everything is derived from `network`,
`old_solution`, the candidate set and the memory.

Config: configs/wir_ga.yaml (+ configs/ga.yaml, configs/repair.yaml, configs/greedy.yaml).
"""
from __future__ import annotations

import math
import time

import numpy as np

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Solution
from ..core.utils import load_config, make_rng
from .base import SolveResult, require_full
from .ga_core import (InitHook, MutateHook, RepairHook, b3_mutate, check_cfg, decode, path_index, random_genes,
                      ranks, run_ga)
from .ga_scratch import ALGO_STREAM, b3_init
from .greedy import greedy_route
from .repair import keep_old_detail, repair_individual, route_unrouted

ANCHORS = ("repair", "raw", "none")
REPAIR_MODES = ("always", "off")


def load_wir_config(overrides: dict | None = None) -> dict:
    """configs/ga.yaml merged with configs/wir_ga.yaml, then `overrides` (ablation, tuning)."""
    cfg = {**load_config("configs/ga.yaml"), **load_config("configs/wir_ga.yaml"), **(overrides or {})}
    if cfg["anchor"] not in ANCHORS:
        raise ValueError(f"anchor must be one of {ANCHORS}, got {cfg['anchor']!r}")
    if cfg["repair_mode"] not in REPAIR_MODES:
        raise ValueError(f"repair_mode must be one of {REPAIR_MODES}, got {cfg['repair_mode']!r}")
    return cfg


def _loads(network: Network, demands: list[Demand], paths) -> list[float]:
    """Edge loads of `paths` (capacity bookkeeping only; cost/overload are evaluate's job)."""
    load = [0.0] * network.n_edges
    for k, p in enumerate(paths):
        for e in p or ():
            load[e] += demands[k].value
    return load


def impact_tiers(network: Network, demands: list[Demand], old_solution: Solution | None, anchor: Solution,
                 cands: CandidateSet, broken: list[int], evicted: list[int], hot_util: float) -> tuple[np.ndarray, int]:
    """Tier of each demand (1, 2, 3) and the number of hot edges (see module docstring)."""
    n = len(demands)
    if old_solution is None:
        return np.ones(n, dtype=np.int64), 0  # first event: everything is affected
    t1 = set(broken) | set(evicted)
    t1 |= {k for k, p in enumerate(old_solution.paths) if p is None}
    t1 |= {k for k, p in enumerate(anchor.paths) if p is None}
    cap = network.capacity.tolist()
    load = _loads(network, demands, anchor.paths)
    wanted = {e for k in t1 for ps in cands.paths[k] for e in ps}
    hot = {e for e in wanted if cap[e] > 0 and load[e] >= hot_util * cap[e]}
    # congested edges: overloaded by the old paths that are still valid (seen through the evicted flows)
    bset = set(broken)
    pre = _loads(network, demands, [p if k not in bset else None for k, p in enumerate(old_solution.paths)])
    hot |= {e for k in evicted for e in old_solution.paths[k] if pre[e] > cap[e]}
    tier = np.full(n, 3, dtype=np.int64)
    for k, p in enumerate(anchor.paths):
        if k in t1:
            tier[k] = 1
        elif p is not None and any(e in hot for e in p):
            tier[k] = 2
    return tier, len(hot)


def gene_probs(tier: np.ndarray, weights: tuple[float, float], m: float) -> tuple[np.ndarray, np.ndarray]:
    """(per-gene weights, per-gene mutation probabilities p_k = min(1, m w_k / sum w))."""
    w = np.where(tier == 1, float(weights[0]), np.where(tier == 2, float(weights[1]), 1.0))
    return w, np.minimum(1.0, m * w / w.sum())


def impact_mutate(cfg: dict, counts: np.ndarray, p: np.ndarray, revert: float,
                  old_idx: np.ndarray, has_old: np.ndarray) -> MutateHook:
    """I mutation: gene k with probability p[k]; value = old path (revert), else cheap-biased or drop (B3)."""

    def mutate(rng: np.random.Generator, child: np.ndarray) -> np.ndarray:
        mut = rng.random(child.shape) < p
        fresh = random_genes(rng, child.shape, counts, cfg["cheap_bias"], cfg["mutation_drop_prob"])
        if revert > 0:
            fresh = np.where((rng.random(child.shape) < revert) & has_old, old_idx, fresh)
        return np.where(mut, fresh, child)

    return mutate


def translate_memory(memory: list[Solution], idx: list[dict], counts: np.ndarray) -> np.ndarray:
    """Memory solutions (paths) -> chromosomes on the current candidate set; unknown paths become drops."""
    rows = [[idx[k].get(p, counts[k]) if p is not None else counts[k] for k, p in enumerate(s.paths)]
            for s in memory]
    return np.array(rows, dtype=np.int64).reshape(len(memory), len(counts))


def solve(
    network: Network,
    demands: list[Demand],
    old_solution: Solution | None = None,
    time_limit: float | None = None,
    params: EvalParams | None = None,
    k_paths: int | None = None,
    seed: int = 0,
    max_evals: int | None = -1,
    candidates: CandidateSet | None = None,
    memory: list[Solution] | None = None,
    overrides: dict | None = None,
) -> SolveResult:
    """Run WIR-GA. Budget arguments as B3 (`max_evals=-1` reads configs/ga.yaml).

    `memory` is meta["memory"] of this algorithm's previous solve() in the same event chain (None at event
    0). `overrides` replaces config keys (ablation and tuning). `params` is required (scenario penalties).
    """
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    t0 = time.perf_counter()
    cfg = load_wir_config(overrides)
    t_lim = cfg["time_limit"] if time_limit is None else time_limit
    t_lim = math.inf if t_lim is None else float(t_lim)
    budget = cfg["max_evals"] if max_evals == -1 else max_evals
    check_cfg(cfg, budget, t_lim)
    rng = make_rng(seed, ALGO_STREAM)
    n_dem = len(demands)
    if n_dem == 0:
        return SolveResult(Solution(()), time.perf_counter() - t0, "done", meta={"memory": []})

    require_full(candidates, n_dem)
    cands = candidates if candidates is not None else build_candidates(network, demands, k_paths, old_solution)
    prior = candidates.build_time if candidates is not None else 0.0  # prebuilt set: charge its build time
    counts = cands.counts()
    idx = path_index(cands)
    fit_tol = load_config("configs/greedy.yaml")["fit_tol"]
    rule = load_config("configs/repair.yaml")["evict_rule"]

    def enc(sol: Solution) -> np.ndarray:
        return np.array([idx[k][p] if p is not None else counts[k] for k, p in enumerate(sol.paths)],
                        dtype=np.int64)

    # ---- [R] initial repair: B2 solution and the affected demands ----
    kept, broken, evicted = keep_old_detail(network, demands, old_solution, rule)
    s_rep = route_unrouted(network, demands, kept, cands, fit_tol)
    rep_genes = enc(s_rep)
    if cfg["anchor"] == "raw" and old_solution is not None:  # ablation -R0: old paths as is, broken -> drop
        bset = set(broken)
        anchor = np.array([idx[k][p] if p is not None and k not in bset else counts[k]
                           for k, p in enumerate(old_solution.paths)], dtype=np.int64)
    else:
        anchor = rep_genes
    use_anchor = cfg["anchor"] != "none"

    # ---- [I] tiers and per-gene mutation probabilities ----
    tier, n_hot = impact_tiers(network, demands, old_solution, s_rep, cands, broken, evicted, cfg["hot_util"])
    w, p = gene_probs(tier, tuple(cfg["impact_weight"]), cfg["mutation_genes"])
    revert = float(cfg["revert_prob"]) if params.lam > 0 and old_solution is not None else 0.0
    old_idx = counts.copy()
    if old_solution is not None:
        old_idx = np.array([idx[k].get(q, counts[k]) if q is not None else counts[k]
                            for k, q in enumerate(old_solution.paths)], dtype=np.int64)
    has_old = old_idx < counts
    if tuple(cfg["impact_weight"]) == (1, 1) and revert == 0:
        mutate = b3_mutate(cfg, counts)  # I off: exactly B3's operator
    else:
        mutate = impact_mutate(cfg, counts, p, revert, old_idx, has_old)

    # ---- [W] initial population ----
    P = cfg["pop_size"]
    mem_rows = translate_memory(memory, idx, counts) if memory else np.empty((0, n_dem), dtype=np.int64)
    n_mem_slots = int(math.floor(cfg["memory_frac"] * P))

    def warm_init(r: np.random.Generator) -> np.ndarray:
        groups: list[np.ndarray] = []
        if use_anchor:
            groups.append(anchor[None, :])
        mem = mem_rows[:n_mem_slots]
        groups.append(mem)
        n_greedy = 1 if cfg["seed_greedy"] else 0
        n_imm = int(math.floor(cfg["immigrant_frac"] * P))
        n_used = sum(len(g) for g in groups)
        n_imm = max(0, min(n_imm, P - n_used - n_greedy))
        n_pert = max(0, P - n_used - n_greedy - n_imm)
        if n_pert:
            fresh = mutate_values(r, n_pert)
            pert = np.repeat(anchor[None, :], n_pert, axis=0)
            prob = w / w.sum()
            for i in range(n_pert):
                j = min(n_dem, 1 + i % cfg["perturb_max"])
                ks = r.choice(n_dem, size=j, replace=False, p=prob)
                pert[i, ks] = fresh[i, ks]
            groups.append(pert)
        if n_greedy:
            groups.append(enc(greedy_route(network, demands, cands, fit_tol))[None, :])
        if n_imm:
            groups.append(random_genes(r, (n_imm, n_dem), counts, cfg["cheap_bias"], 0.0))
        return np.vstack(groups)[:P]

    def mutate_values(r: np.random.Generator, n: int) -> np.ndarray:
        """New gene values for perturbations: same value distribution as the I mutation."""
        fresh = random_genes(r, (n, n_dem), counts, cfg["cheap_bias"], cfg["mutation_drop_prob"])
        if revert > 0:
            fresh = np.where((r.random((n, n_dem)) < revert) & has_old, old_idx, fresh)
        return fresh

    if cfg["warm_start"]:
        init: InitHook = warm_init
    else:
        base_init = b3_init(network, demands, cands, cfg)

        def init(r: np.random.Generator) -> np.ndarray:
            pop = base_init(r)
            return np.vstack([anchor[None, :], pop[:-1]]) if use_anchor else pop

    # ---- [R] in-loop repair ----
    repair: RepairHook | None = None
    if cfg["repair_mode"] == "always":
        anchor_bytes = anchor.tobytes() if cfg["anchor"] == "repair" else None

        def repair(genes: np.ndarray, changed: np.ndarray | None) -> np.ndarray:
            if anchor_bytes is not None and genes.tobytes() == anchor_bytes:
                return genes  # S_rep is already repaired
            paths = list(decode(genes, cands, counts).paths)
            prefer = None if changed is None else set(np.flatnonzero(changed).tolist())
            return enc(repair_individual(network, demands, paths, cands, fit_tol, rule, prefer))

    out = run_ga(network, demands, old_solution, params, cands, cfg, rng, budget, t_lim, t0, prior,
                 init, mutate, repair, cfg["stall_gens"])
    sol = decode(out.best_genes, cands, counts)

    # ---- memory for the next event: best distinct evaluated individuals, as paths ----
    new_memory: list[Solution] = []
    if n_mem_slots > 0:
        seen: set[bytes] = set()
        for i in np.argsort(ranks(out.infeasible, out.objective)):
            if not np.isfinite(out.objective[i]) or len(new_memory) >= n_mem_slots:
                break
            b = out.pop[i].tobytes()
            if b not in seen:
                seen.add(b)
                new_memory.append(decode(out.pop[i], cands, counts))

    meta = {"n_candidates": int(counts.sum()), "cand_time": cands.build_time, "seed": seed,
            "cache_hits": out.cache_hits, "generations": out.generations, "memory": new_memory,
            "n_memory_in": int(min(len(mem_rows), n_mem_slots)) if cfg["warm_start"] else 0,
            "n_broken": len(broken), "n_evicted": len(evicted),
            "n_dropped_rep": sum(q is None for q in s_rep.paths),
            "n_t1": int((tier == 1).sum()), "n_t2": int((tier == 2).sum()), "n_hot": n_hot}
    return SolveResult(sol, time.perf_counter() - t0 + prior, out.status, tuple(out.trace), out.n_evals, meta)
