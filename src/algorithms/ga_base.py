"""Shared genetic algorithm loop for B3 (GA from scratch) and WIR-GA (warm-started GA).

Both GAs use the same encoding, operators, parameters and budget; they differ in the initial population
(BASELINE.md section 5.6) and, by D32, in the candidate set (only WIR-GA also gets the old paths). This module
holds everything they share; a subclass implements `initial_population` and registers itself.

Encoding: a chromosome is an integer vector g of length K. g[k] = i < n_k picks candidate path i of demand k
(shared candidate set); g[k] = n_k drops demand k. Every chromosome is therefore one whole path (or a drop) per
demand, so the unsplittable constraint always holds; only capacity can be broken. Random genes are drawn by
cost rank (cheapest first), not by list position, because an injected old path sits at the end of its list
whatever its cost.

Repair (decoder): before scoring, a chromosome is made capacity-feasible with B2's own steps: evict flows from
overloaded edges (repair.evict_overloaded, `evict_rule` of configs/repair.yaml), then route every unrouted
demand on the cheapest candidate with room left (greedy.greedy_route). The repaired genes replace the
chromosome (Lamarckian). Every scored solution thus has no overload, so ranking by `objective` (the order the
anytime trace and the contract tests use) also puts feasible solutions first, and the GA never returns an
overloaded routing (bug R1, DECISION_LOG section 7).

Fitness: the `objective` of the shared evaluate(), obtained through `self.score` (lower is better). Chromosomes
already seen are cached (keyed before repair) and not scored again.

Loop: tournament selection, uniform crossover, per-gene mutation to a cheap-biased candidate (or a drop),
elitism. Stops when the time limit is reached (status "time_limit"), when the best objective has not improved
for `stall_generations` generations ("stalled"), or when a generation brings no unseen chromosome
("no_new_offspring"). Grace rule: the first chromosome of the initial population is always built and scored,
even if that alone takes longer than `time_limit` (one answer is always returned, as with MILP's greedy
fallback); nothing else runs after the deadline. The early stops make small networks finish early; a run cut by the time limit depends on
machine speed, so it is reproducible only up to the number of generations reached. Randomness: self.rng only.

Config: configs/ga.yaml (shared by every subclass); fit_tol from configs/greedy.yaml, evict_rule from
configs/repair.yaml (one source each, as in B2).
"""
from __future__ import annotations

import hashlib
import math
import time
from abc import abstractmethod
from collections.abc import Collection
from typing import Any

import numpy as np

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Solution
from ..core.utils import ROOT, load_config
from .base import Algorithm
from .greedy import Greedy, greedy_route
from .repair import Repair, evict_overloaded


def random_genes(rng: np.random.Generator, shape: tuple[int, ...], counts: np.ndarray, cheap_bias: float,
                 drop_prob: float = 0.0, order: np.ndarray | None = None) -> np.ndarray:
    """Cheap-biased random genes: a geometric cost rank per demand, or a drop with `drop_prob`.

    `order[k, r]` is the list index of the r-th cheapest candidate of demand k (see `cost_order`); without it
    the rank is used as the index (lists already sorted cheapest first).
    """
    rank = np.minimum(rng.geometric(cheap_bias, size=shape) - 1, np.maximum(counts - 1, 0))
    idx = rank if order is None else np.take_along_axis(np.broadcast_to(order, (*shape[:-1], *order.shape)),
                                                        rank[..., None], axis=-1)[..., 0]
    idx = np.where(counts == 0, 0, idx)  # no candidate: gene 0 = n_k = 0 means drop
    if drop_prob > 0:
        idx = np.where(rng.random(shape) < drop_prob, counts, idx)
    return idx.astype(np.int64)


def cost_order(cands: CandidateSet) -> np.ndarray:
    """(K, max n_k) array: row k lists demand k's candidate indices from cheapest to dearest (padded with 0)."""
    width = max((len(u) for u in cands.unit_cost), default=0)
    order = np.zeros((len(cands.unit_cost), max(width, 1)), dtype=np.int64)
    for k, u in enumerate(cands.unit_cost):
        order[k, :len(u)] = np.argsort(u, kind="stable")
    return order


def decode(genes: np.ndarray, cands: CandidateSet, counts: np.ndarray) -> Solution:
    """Chromosome -> Solution (gene >= n_k means the demand is dropped)."""
    return Solution(tuple(ps[g] if g < n else None
                          for ps, g, n in zip(cands.paths, genes.tolist(), counts.tolist())))


def encode(sol: Solution, cands: CandidateSet, counts: np.ndarray) -> np.ndarray:
    """Solution whose paths all come from `cands` (or are None) -> chromosome."""
    return np.array([cands.paths[k].index(p) if p is not None else counts[k] for k, p in enumerate(sol.paths)],
                    dtype=np.int64)


def repair_solution(network: Network, demands: list[Demand], sol: Solution, cands: CandidateSet,
                    fit_tol: float, evict_rule: str, prefer: Collection[int] | None = None) -> Solution:
    """Capacity-feasible version of `sol`: evict flows from overloaded edges, then greedily route unrouted demands.

    Paths that fit are kept; every new path comes from `cands`. The result never overloads an edge. With
    `prefer`, those demands are evicted first (see repair.evict_overloaded).
    """
    kept = list(sol.paths)
    evict_overloaded(network, demands, kept, evict_rule, prefer)
    return greedy_route(network, demands, cands, fit_tol, base=Solution(tuple(kept)))


class GeneticAlgorithm(Algorithm):
    """GA loop shared by B3 and WIR-GA; a subclass provides the initial population and may adjust the variation.

    Inside `initial_population` a subclass may read `self.deadline` (absolute perf_counter time) to stop early
    and `self.params` (the scenario's EvalParams). Optional hooks, all with the B3 behaviour by default:
    `mutation_rates` (per-gene mutation probability), `fresh_genes` (values given to mutated genes) and
    `finish_population` (sees the last population, e.g. to keep a memory for the next event). With
    `self.prefer_changed` the repair evicts first the flows whose gene the child just changed.
    """

    @classmethod
    def default_config(cls) -> dict[str, Any]:
        """Parameters from configs/ga.yaml, shared by all GA variants (HYPERPARAMETERS.md section 5.3)."""
        return load_config(ROOT / "configs" / "ga.yaml")

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """Store seed and parameters, read the repair settings once, and reject unusable settings."""
        super().__init__(seed, config)
        c = self.config
        if c["pop_size"] <= c["n_elite"]:
            raise ValueError("pop_size must exceed n_elite (otherwise no child is ever produced)")
        if not 0 < c["cheap_bias"] <= 1:
            raise ValueError("cheap_bias must be in (0, 1]")
        self.fit_tol: float = Greedy.default_config()["fit_tol"]  # read here, not inside the timed _solve
        self.evict_rule: str = Repair.default_config()["evict_rule"]
        self.prefer_changed = False  # repair evicts changed genes first (a subclass may switch it on)
        self.deadline = math.inf
        self.params: EvalParams | None = None

    @abstractmethod
    def initial_population(self, network: Network, demands: list[Demand], old_solution: Solution | None,
                           candidates: CandidateSet, counts: np.ndarray) -> np.ndarray:
        """Return the first chromosomes, shape (n, K) with 1 <= n <= pop_size, most promising first.

        Missing rows (n < pop_size) are filled with cheap-biased random chromosomes while time is left.
        """

    def mutation_rates(self, n_dem: int) -> np.ndarray:
        """Per-gene mutation probability (length K); default: `mutation_genes / K` for every gene."""
        return np.full(n_dem, min(1.0, self.config["mutation_genes"] / n_dem))

    def fresh_genes(self, shape: tuple[int, int], counts: np.ndarray, order: np.ndarray) -> np.ndarray:
        """Values given to mutated genes; default: cheap-biased by cost rank, or a drop (`mutation_drop_prob`)."""
        c = self.config
        return random_genes(self.rng, shape, counts, c["cheap_bias"], c["mutation_drop_prob"], order)

    def finish_population(self, pop: np.ndarray, obj: np.ndarray, candidates: CandidateSet,
                          counts: np.ndarray) -> None:
        """Called once before `_solve` returns with the last population and its objectives (inf = unscored)."""

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Evolve until the time limit, stagnation or no new offspring; return the best chromosome scored."""
        c = self.config
        self.deadline = math.inf if time_limit is None else time.perf_counter() + time_limit
        self.params = params
        stall_limit = c["stall_generations"]
        if math.isinf(self.deadline) and stall_limit is None:
            raise ValueError("set time_limit or stall_generations: with neither the GA never stops")
        counts = candidates.counts()
        n_dem, pop_size = len(demands), c["pop_size"]
        if n_dem == 0:
            sol = Solution(())
            self.score(sol)
            return sol
        order = cost_order(candidates)

        cache: dict[bytes, tuple[np.ndarray, float]] = {}  # digest of genes before repair -> (repaired, objective)
        best_obj, best_genes = math.inf, None

        def out_of_time() -> bool:
            return time.perf_counter() >= self.deadline

        def fitness(genes: np.ndarray, changed: np.ndarray | None = None) -> tuple[np.ndarray, float, bool]:
            """(repaired genes, objective, was_new); only an unseen chromosome is repaired and scored.

            `changed` marks the genes a child changed with respect to its first parent (evicted first if
            `prefer_changed`).
            """
            nonlocal best_obj, best_genes
            key = hashlib.blake2b(genes.tobytes(), digest_size=16).digest()
            if key in cache:
                return (*cache[key], False)
            prefer = set(np.flatnonzero(changed).tolist()) if self.prefer_changed and changed is not None else None
            sol = repair_solution(network, demands, decode(genes, candidates, counts), candidates, self.fit_tol,
                                  self.evict_rule, prefer)
            fixed = encode(sol, candidates, counts)
            obj = self.score(sol).objective
            cache[key] = (fixed, obj)
            if obj < best_obj:
                best_obj, best_genes = obj, fixed
            return fixed, obj, True

        # initial population: the subclass's rows, topped up with random ones while time is left
        first = np.asarray(self.initial_population(network, demands, old_solution, candidates, counts),
                           dtype=np.int64).reshape(-1, n_dem)[:pop_size]
        n_rand = 0 if out_of_time() else pop_size - len(first)
        pop = np.vstack([first, random_genes(self.rng, (n_rand, n_dem), counts, c["cheap_bias"], order=order)])
        obj = np.full(len(pop), math.inf)  # unscored = worst
        for i in range(len(pop)):
            if i > 0 and out_of_time():  # the first (most promising) row is always scored: one answer is needed
                break
            pop[i], obj[i], _ = fitness(pop[i])
        n_gen = 0
        self.status = "time_limit"
        if len(pop) < pop_size:  # out of time before the population was complete: no generation can run
            self.meta.update({"generations": n_gen, "cache_size": len(cache)})
            self.finish_population(pop, obj, candidates, counts)
            return decode(best_genes, candidates, counts)

        n_elite, n_child = c["n_elite"], pop_size - c["n_elite"]
        p_mut = self.mutation_rates(n_dem)
        stall = 0
        while not out_of_time():
            elite = np.argsort(obj, kind="stable")[:n_elite]
            # tournament selection: two parents per child, the lower objective wins
            rivals = self.rng.integers(0, pop_size, size=(2, n_child, c["tournament"]))
            winners = np.take_along_axis(rivals, np.argmin(obj[rivals], axis=2)[..., None], axis=2)[..., 0]
            pa, pb = pop[winners[0]], pop[winners[1]]
            # uniform crossover (with probability crossover_prob, otherwise the child copies parent a)
            mix = self.rng.random((n_child, n_dem)) < 0.5
            cross = self.rng.random(n_child) < c["crossover_prob"]
            child = np.where(mix & cross[:, None], pb, pa)
            # mutation: each gene with probability p_mut gets a fresh cheap-biased value (or a drop)
            mut = self.rng.random((n_child, n_dem)) < p_mut
            fresh = self.fresh_genes((n_child, n_dem), counts, order)
            child = np.where(mut, fresh, child)
            before = best_obj
            c_obj, n_new = np.full(n_child, math.inf), 0
            for i in range(n_child):
                if out_of_time():
                    break
                child[i], c_obj[i], new = fitness(child[i], child[i] != pa[i])
                n_new += new
            pop = np.vstack([pop[elite], child])
            obj = np.concatenate([obj[elite], c_obj])
            n_gen += 1
            stall = 0 if best_obj < before else stall + 1
            if out_of_time():
                break
            if n_new == 0:
                self.status = "no_new_offspring"  # every child was seen before: nothing new was sampled
                break
            if stall_limit is not None and stall >= stall_limit:
                self.status = "stalled"
                break

        self.meta.update({"generations": n_gen, "cache_size": len(cache)})
        self.finish_population(pop, obj, candidates, counts)
        return decode(best_genes, candidates, counts)
