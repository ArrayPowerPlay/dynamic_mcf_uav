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

Stops at `max_evals` fitness calls, `time_limit` seconds (candidate generation included), or when a whole
generation brings no unseen chromosome. Randomness: make_rng(seed, 4) (stream 4 = algorithms).

The GA loop itself lives in ga_core.py (shared with WIR-GA); this module only supplies the B3 hooks.

Config: configs/ga.yaml.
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
from .ga_core import InitHook, b3_mutate, check_cfg, decode, encode, random_genes, run_ga
from .greedy import greedy_route

ALGO_STREAM = 4
_check_cfg = check_cfg  # kept for existing imports


def b3_init(network: Network, demands: list[Demand], cands: CandidateSet, cfg: dict) -> InitHook:
    """B3 initial population: random cheap-biased individuals, row 0 = greedy (B1) if `seed_greedy`."""
    counts = cands.counts()

    def init(rng: np.random.Generator) -> np.ndarray:
        pop = random_genes(rng, (cfg["pop_size"], len(demands)), counts, cfg["cheap_bias"], 0.0)
        if cfg["seed_greedy"]:
            fit_tol = load_config("configs/greedy.yaml")["fit_tol"]
            pop[0] = encode(greedy_route(network, demands, cands, fit_tol), cands, counts)
        return pop

    return init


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
    check_cfg(cfg, budget, t_lim)
    rng = make_rng(seed, ALGO_STREAM)
    if len(demands) == 0:
        return SolveResult(Solution(()), time.perf_counter() - t0, "done")

    require_full(candidates, len(demands))
    cands = candidates if candidates is not None else build_candidates(network, demands, k_paths, old_solution)
    prior = candidates.build_time if candidates is not None else 0.0  # prebuilt set: charge its build time
    counts = cands.counts()
    out = run_ga(network, demands, old_solution, params, cands, cfg, rng, budget, t_lim, t0, prior,
                 b3_init(network, demands, cands, cfg), b3_mutate(cfg, counts))
    sol = decode(out.best_genes, cands, counts)
    return SolveResult(sol, time.perf_counter() - t0 + prior, out.status, tuple(out.trace), out.n_evals,
                       {"n_candidates": int(counts.sum()), "cand_time": cands.build_time, "seed": seed,
                        "cache_hits": out.cache_hits})
