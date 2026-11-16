"""Shared GA engine of B3 (ga_scratch.py) and WIR-GA (wir_ga.py).

Holds everything both GAs have in common: chromosome encoding, cached fitness through the single shared
`evaluate` (every unseen chromosome costs one EvalCounter call), Deb's rule, tournament selection, uniform
crossover, elitism, the anytime trace and the stopping rules. What differs is passed in as hooks:
  init(rng)                -> (P, K) initial chromosomes, in evaluation order (the budget may run out mid-way);
  mutate(rng, child)       -> mutated children (B3: per-gene rate mutation_genes / K, cheap-biased value);
  repair(genes, changed)   -> repaired chromosome, written back before evaluation (Lamarckian); None = off.
                              `changed` marks genes that differ from the first parent (None in the initial
                              population).
With the B3 hooks the random draws happen in exactly the order of the original B3 code, so B3 results
are unchanged bit for bit (tests/test_wir_ga.py checks it against WIR-GA with every component off).

Stops at the eval budget, the time limit, when a whole generation brings no unseen chromosome
("converged"), or after `stall_gens` generations without improving the best (optional, "stalled").
"""
from __future__ import annotations

import hashlib
import math
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Path, Solution
from ..core.utils import EvalCounter
from .base import TracePoint

InitHook = Callable[[np.random.Generator], np.ndarray]
MutateHook = Callable[[np.random.Generator, np.ndarray], np.ndarray]
RepairHook = Callable[[np.ndarray, "np.ndarray | None"], np.ndarray]


def random_genes(rng: np.random.Generator, shape: tuple[int, int], counts: np.ndarray,
                 cheap_bias: float, drop_prob: float) -> np.ndarray:
    """Cheap-biased random genes: geometric index into the candidate list, or a drop with `drop_prob`."""
    idx = np.minimum(rng.geometric(cheap_bias, size=shape) - 1, np.maximum(counts - 1, 0))
    idx = np.where(counts == 0, 0, idx)  # no candidate: gene 0 >= n_k = 0 means drop
    if drop_prob > 0:
        idx = np.where(rng.random(shape) < drop_prob, counts, idx)
    return idx.astype(np.int64)


def decode(genes: np.ndarray, cands: CandidateSet, counts: np.ndarray) -> Solution:
    """Chromosome -> Solution."""
    return Solution(tuple(ps[g] if g < n else None
                          for ps, g, n in zip(cands.paths, genes.tolist(), counts.tolist())))


def encode(sol: Solution, cands: CandidateSet, counts: np.ndarray) -> np.ndarray:
    """Solution (paths from the candidate set, or None) -> chromosome."""
    return np.array([cands.paths[k].index(p) if p is not None else counts[k]
                     for k, p in enumerate(sol.paths)], dtype=np.int64)


def path_index(cands: CandidateSet) -> list[dict[Path, int]]:
    """Per demand: path -> its index in the candidate list (fast encode, memory translation)."""
    return [{p: i for i, p in enumerate(ps)} for ps in cands.paths]


def ranks(infeasible: np.ndarray, obj: np.ndarray) -> np.ndarray:
    """Rank of each individual under Deb's rule (0 = best): feasible first, then lower objective."""
    order = np.lexsort((obj, infeasible))
    rank = np.empty(len(order), dtype=np.int64)
    rank[order] = np.arange(len(order))
    return rank


def check_cfg(cfg: dict, budget: int | None, t_lim: float) -> None:
    """Reject settings under which the GA cannot make progress or never stops."""
    if cfg["pop_size"] <= cfg["n_elite"]:
        raise ValueError("pop_size must exceed n_elite (otherwise no child is ever produced)")
    if budget is None and math.isinf(t_lim):
        raise ValueError("set max_evals or time_limit: with neither the GA never stops")


def b3_mutate(cfg: dict, counts: np.ndarray) -> MutateHook:
    """B3 mutation: each gene with rate min(1, mutation_genes / K) gets a fresh cheap-biased value or a drop."""
    pm = min(1.0, cfg["mutation_genes"] / len(counts))

    def mutate(rng: np.random.Generator, child: np.ndarray) -> np.ndarray:
        mut = rng.random(child.shape) < pm
        fresh = random_genes(rng, child.shape, counts, cfg["cheap_bias"], cfg["mutation_drop_prob"])
        return np.where(mut, fresh, child)

    return mutate


@dataclass
class GAOutcome:
    """Result of run_ga: best chromosome, final population with its scores, and bookkeeping."""

    best_genes: np.ndarray
    pop: np.ndarray
    infeasible: np.ndarray
    objective: np.ndarray
    trace: list[TracePoint]
    status: str
    n_evals: int
    cache_hits: int
    generations: int


def run_ga(network: Network, demands: list[Demand], old_solution: Solution | None, params: EvalParams,
           cands: CandidateSet, cfg: dict, rng: np.random.Generator, budget: int | None, t_lim: float,
           t0: float, prior: float, init: InitHook, mutate: MutateHook, repair: RepairHook | None = None,
           stall_gens: int | None = None) -> GAOutcome:
    """Run the GA loop (see module docstring). Time is perf_counter() - t0 + prior, compared with t_lim."""
    counts = cands.counts()
    n_dem = len(demands)
    counter = EvalCounter(evaluate, budget)
    cache: dict[bytes, tuple[bool, float]] = {}  # chromosome digest -> (infeasible, objective)
    trace: list[TracePoint] = []
    best: dict = {"key": (True, math.inf), "hits": 0}

    def elapsed() -> float:
        return time.perf_counter() - t0 + prior

    def out_of_budget() -> bool:
        return counter.exhausted or elapsed() >= t_lim

    def fitness(genes: np.ndarray) -> tuple[bool, float, bool]:
        """(infeasible, objective, was_new); unseen chromosomes cost one evaluate call."""
        h = hashlib.blake2b(genes.tobytes(), digest_size=16).digest()
        if h in cache:
            best["hits"] += 1
            return (*cache[h], False)
        r = counter(network, demands, decode(genes, cands, counts), old_solution, params)
        key = (not r.feasible, r.objective)
        cache[h] = key
        if key < best["key"]:
            best["key"], best["genes"] = key, genes.copy()
            trace.append(TracePoint(elapsed(), r.objective, r.feasible, r.n_dropped))
        return (*key, True)

    # ---- initial population (evaluated until the budget runs out) ----
    P = cfg["pop_size"]
    pop = init(rng)
    infeas, obj = np.ones(P, dtype=bool), np.full(P, np.inf)  # unevaluated = worst
    for i in range(P):
        if out_of_budget() and i > 0:
            break
        if repair is not None:
            pop[i] = repair(pop[i], None)
        infeas[i], obj[i], _ = fitness(pop[i])

    # ---- generations ----
    n_elite, n_child = cfg["n_elite"], P - cfg["n_elite"]
    status = None
    gen = stall = 0
    while not out_of_budget():
        best_before = best["key"]
        rank = ranks(infeas, obj)
        elite = np.argsort(rank)[:n_elite]
        # tournament selection of 2 parents per child (lower rank wins)
        rivals = rng.integers(0, P, size=(2, n_child, cfg["tournament"]))
        winners = np.take_along_axis(rivals, np.argmin(rank[rivals], axis=2)[..., None], axis=2)[..., 0]
        pa, pb = pop[winners[0]], pop[winners[1]]
        # uniform crossover (with probability crossover_prob), then mutation
        mix = rng.random((n_child, n_dem)) < 0.5
        cross = rng.random(n_child) < cfg["crossover_prob"]
        child = np.where(mix & cross[:, None], pb, pa)
        child = mutate(rng, child)
        c_inf, c_obj = np.ones(n_child, dtype=bool), np.full(n_child, np.inf)
        n_new = 0
        for i in range(n_child):
            if out_of_budget():
                break
            if repair is not None:
                child[i] = repair(child[i], child[i] != pa[i])
            c_inf[i], c_obj[i], new = fitness(child[i])
            n_new += new
        pop = np.vstack([pop[elite], child])
        infeas, obj = np.concatenate([infeas[elite], c_inf]), np.concatenate([obj[elite], c_obj])
        gen += 1
        if n_new == 0 and not out_of_budget():
            status = "converged"  # every child was already seen: the search space is exhausted around here
            break
        stall = stall + 1 if best["key"] == best_before else 0
        if stall_gens is not None and stall >= stall_gens and not out_of_budget():
            status = "stalled"
            break

    if status is None:
        status = "max_evals" if counter.exhausted else "time_limit"
    return GAOutcome(best["genes"], pop, infeas, obj, trace, status, counter.calls, best["hits"], gen)
