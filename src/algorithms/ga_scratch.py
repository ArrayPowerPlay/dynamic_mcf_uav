"""Genetic algorithm from scratch (B3): the direct rival of the warm-started WIR-GA.

Chromosome: integer vector g of length K; g[k] = i < n_k selects candidate path i of demand k (shared
candidate set, core/candidates.py), g[k] >= n_k drops the demand. Fitness comes from the single shared
`evaluate`, every call counted by EvalCounter so budgets are comparable. Individuals are compared with
Deb's feasibility rule: a feasible solution (evaluate's `feasible`: no invalid path, no overload; drops are
allowed) beats an infeasible one, otherwise the lower `objective` wins. Without it the GA prefers a small
overload to a drop, because both penalties are equal per unit. Operators: tournament selection, uniform
crossover, per-gene mutation drawing a cheap-biased candidate (or a drop), elitism. Chromosomes already
evaluated are looked up in a cache and do not consume the budget. The initial population is random
cheap-biased individuals plus, if `seed_greedy`, the greedy solution (B1); no information from the old
solution is used. Implemented with NumPy (DEAP is not a dependency).

Stops at `max_evals` fitness calls, `time_limit` seconds (candidate generation excluded, D24), or when a whole
generation brings no unseen chromosome. Randomness: make_rng(seed, 4) (stream 4 = algorithms).

Config: configs/ga.yaml.
"""
from __future__ import annotations

import hashlib
import math
import time

import numpy as np

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution
from ..core.utils import EvalCounter, load_config, make_rng
from .base import SolveResult, TracePoint, require_full
from .greedy import greedy_route

ALGO_STREAM = 4


def _random_genes(rng: np.random.Generator, shape: tuple[int, int], counts: np.ndarray,
                  cheap_bias: float, drop_prob: float) -> np.ndarray:
    """Cheap-biased random genes: geometric index into the candidate list, or a drop with `drop_prob`."""
    idx = np.minimum(rng.geometric(cheap_bias, size=shape) - 1, np.maximum(counts - 1, 0))
    idx = np.where(counts == 0, 0, idx)  # no candidate: gene 0 >= n_k = 0 means drop
    if drop_prob > 0:
        idx = np.where(rng.random(shape) < drop_prob, counts, idx)
    return idx.astype(np.int64)


def _decode(genes: np.ndarray, cands: CandidateSet, counts: np.ndarray) -> Solution:
    """Chromosome -> Solution."""
    return Solution(tuple(ps[g] if g < n else None
                          for ps, g, n in zip(cands.paths, genes.tolist(), counts.tolist())))


def _encode(sol: Solution, cands: CandidateSet, counts: np.ndarray) -> np.ndarray:
    """Solution (paths from the candidate set, or None) -> chromosome."""
    return np.array([cands.paths[k].index(p) if p is not None else counts[k]
                     for k, p in enumerate(sol.paths)], dtype=np.int64)


def _ranks(infeasible: np.ndarray, obj: np.ndarray) -> np.ndarray:
    """Rank of each individual under Deb's rule (0 = best): feasible first, then lower objective."""
    order = np.lexsort((obj, infeasible))
    rank = np.empty(len(order), dtype=np.int64)
    rank[order] = np.arange(len(order))
    return rank


def _check_cfg(cfg: dict, budget: int | None, t_lim: float) -> None:
    """Reject settings under which the GA cannot make progress or never stops."""
    if cfg["pop_size"] <= cfg["n_elite"]:
        raise ValueError("pop_size must exceed n_elite (otherwise no child is ever produced)")
    if budget is None and math.isinf(t_lim):
        raise ValueError("set max_evals or time_limit: with neither the GA never stops")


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
) -> SolveResult:
    """Run the GA from scratch. `max_evals=-1` reads the budget from configs/ga.yaml (None = unlimited).

    `params` is required: pass the scenario's penalties (fixed on G_0), not ones recomputed on the current
    network. `old_solution` only enters the candidate set and the churn term of the objective (lam in params).
    """
    if params is None:
        raise ValueError("params is required (use the scenario's penalties)")
    t0 = time.perf_counter()
    cfg = load_config("configs/ga.yaml")
    t_lim = cfg["time_limit"] if time_limit is None else time_limit
    t_lim = math.inf if t_lim is None else float(t_lim)
    budget = cfg["max_evals"] if max_evals == -1 else max_evals
    _check_cfg(cfg, budget, t_lim)
    rng = make_rng(seed, ALGO_STREAM)
    n_dem = len(demands)
    if n_dem == 0:
        return SolveResult(Solution(()), time.perf_counter() - t0, "done")

    require_full(candidates, len(demands))
    cands = candidates if candidates is not None else build_candidates(network, demands, k_paths, old_solution)
    skip = cands.build_time if candidates is None else 0.0  # D24: set build time is not algorithm time
    counts = cands.counts()
    counter = EvalCounter(evaluate, budget)
    cache: dict[bytes, tuple[bool, float]] = {}  # chromosome digest -> (infeasible, objective)
    trace: list[TracePoint] = []
    best: dict = {"key": (True, math.inf), "hits": 0}

    def elapsed() -> float:
        return time.perf_counter() - t0 - skip

    def out_of_budget() -> bool:
        return counter.exhausted or elapsed() >= t_lim

    def fitness(genes: np.ndarray) -> tuple[bool, float, bool]:
        """(infeasible, objective, was_new); unseen chromosomes cost one evaluate call."""
        h = hashlib.blake2b(genes.tobytes(), digest_size=16).digest()
        if h in cache:
            best["hits"] += 1
            return (*cache[h], False)
        r = counter(network, demands, _decode(genes, cands, counts), old_solution, params)
        key = (not r.feasible, r.objective)
        cache[h] = key
        if key < best["key"]:
            best["key"], best["genes"] = key, genes.copy()
            trace.append(TracePoint(elapsed(), r.objective, r.feasible, r.n_dropped))
        return (*key, True)

    # ---- initial population (evaluated until the budget runs out) ----
    P = cfg["pop_size"]
    pop = _random_genes(rng, (P, n_dem), counts, cfg["cheap_bias"], 0.0)
    if cfg["seed_greedy"]:
        pop[0] = _encode(greedy_route(network, demands, cands, load_config("configs/greedy.yaml")["fit_tol"]),
                         cands, counts)
    infeas, obj = np.ones(P, dtype=bool), np.full(P, np.inf)  # unevaluated = worst
    for i in range(P):
        if out_of_budget() and i > 0:
            break
        infeas[i], obj[i], _ = fitness(pop[i])

    # ---- generations ----
    n_elite, n_child = cfg["n_elite"], P - cfg["n_elite"]
    pm = min(1.0, cfg["mutation_genes"] / n_dem)
    status = None
    while not out_of_budget():
        rank = _ranks(infeas, obj)
        elite = np.argsort(rank)[:n_elite]
        # tournament selection of 2 parents per child (lower rank wins)
        rivals = rng.integers(0, P, size=(2, n_child, cfg["tournament"]))
        winners = np.take_along_axis(rivals, np.argmin(rank[rivals], axis=2)[..., None], axis=2)[..., 0]
        pa, pb = pop[winners[0]], pop[winners[1]]
        # uniform crossover (with probability crossover_prob), then mutation
        mix = rng.random((n_child, n_dem)) < 0.5
        cross = rng.random(n_child) < cfg["crossover_prob"]
        child = np.where(mix & cross[:, None], pb, pa)
        mut = rng.random((n_child, n_dem)) < pm
        fresh = _random_genes(rng, (n_child, n_dem), counts, cfg["cheap_bias"], cfg["mutation_drop_prob"])
        child = np.where(mut, fresh, child)
        c_inf, c_obj = np.ones(n_child, dtype=bool), np.full(n_child, np.inf)
        n_new = 0
        for i in range(n_child):
            if out_of_budget():
                break
            c_inf[i], c_obj[i], new = fitness(child[i])
            n_new += new
        pop = np.vstack([pop[elite], child])
        infeas, obj = np.concatenate([infeas[elite], c_inf]), np.concatenate([obj[elite], c_obj])
        if n_new == 0 and not out_of_budget():
            status = "converged"  # every child was already seen: the search space is exhausted around here
            break

    if status is None:
        status = "max_evals" if counter.exhausted else "time_limit"
    sol = _decode(best["genes"], cands, counts)
    return SolveResult(sol, elapsed(), status, tuple(trace), counter.calls,
                       {"n_candidates": int(counts.sum()), "cand_time": cands.build_time, "seed": seed,
                        "cache_hits": best["hits"]})
