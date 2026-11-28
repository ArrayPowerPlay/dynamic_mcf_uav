"""Tests for the full-graph edge-based MILP audit solver (src/experiments/edge_milp.py)."""
from __future__ import annotations

import numpy as np

from src.algorithms.base import get_algorithm
from src.core.candidates import build_candidates
from src.core.evaluate import EvalParams, evaluate
from src.core.lp import solve_lp_bound
from src.core.network import Demand, Network, Solution
from src.experiments.edge_milp import solve_edge_milp
from tests.test_core import square


def test_edge_milp_matches_or_beats_path_milp_on_square():
    """On a simple square graph, full-graph edge MILP matches path MILP and stays above LP bound."""
    net = square()
    dem = [Demand("a", 0, 2, 4.0), Demand("b", 1, 3, 3.0)]
    params = EvalParams(lam=0.0, drop_penalty=1e6, overload_penalty=1e6)
    lp_res = solve_lp_bound(net, dem, params)
    cands = build_candidates(net, dem, k_paths=5, params=params)
    path_res = get_algorithm("milp").solve(net, dem, None, 10.0, params, cands)
    path_eval = evaluate(net, dem, path_res.solution, params=params)
    edge_res = solve_edge_milp(net, dem, None, params, time_limit=10.0)
    assert edge_res.status == "optimal"
    assert edge_res.eval_result.feasible
    assert edge_res.eval_result.objective >= lp_res.objective - 1e-6
    assert edge_res.eval_result.objective <= path_eval.objective + 1e-6


def test_edge_milp_finds_detour_outside_small_yen():
    """When Yen k_paths=1 is blocked by a shared bottleneck, full-graph edge MILP finds the detour."""
    # Diamond with a cheap top path (0->1->3) of cap 5 and a costly bottom detour (0->2->3) of cap 5
    net = Network(
        "detour",
        ("n0", "n1", "n2", "n3"),
        np.array([0, 1, 0, 2]),
        np.array([1, 3, 2, 3]),
        np.array([5.0, 5.0, 5.0, 5.0]),
        np.array([1.0, 1.0, 10.0, 10.0]),
        np.ones(4, dtype=bool),
        np.ones(4, dtype=bool),
    )
    dem = [Demand("f0", 0, 3, 5.0), Demand("f1", 0, 3, 5.0)]
    params = EvalParams(lam=0.0, drop_penalty=1e6, overload_penalty=1e6)
    cands_k1 = build_candidates(net, dem, k_paths=1, lp_paths=False, params=params)
    path_res = get_algorithm("milp").solve(net, dem, None, 10.0, params, cands_k1)
    path_eval = evaluate(net, dem, path_res.solution, params=params)
    edge_res = solve_edge_milp(net, dem, None, params, time_limit=10.0)
    assert path_eval.n_dropped == 1
    assert edge_res.eval_result.n_dropped == 0
    assert edge_res.eval_result.feasible


def test_edge_milp_respects_churn_penalty():
    """With large lambda, edge MILP keeps the slightly costlier old path instead of switching."""
    net = square()  # edge 4=(0,2) cost 3 (flow cost 6); path (0,1) cost 1+1=2 (flow cost 4)
    dem = [Demand("a", 0, 2, 2.0)]
    old_sol = Solution(((4,),))
    params_high_lam = EvalParams(lam=10.0, drop_penalty=1e6, overload_penalty=1e6)
    edge_res = solve_edge_milp(net, dem, old_sol, params_high_lam, time_limit=10.0)
    assert edge_res.status == "optimal"
    assert edge_res.eval_result.churn == 0
    assert edge_res.solution.paths[0] == (4,)

    params_low_lam = EvalParams(lam=0.5, drop_penalty=1e6, overload_penalty=1e6)
    edge_res2 = solve_edge_milp(net, dem, old_sol, params_low_lam, time_limit=10.0)
    assert edge_res2.status == "optimal"
    assert edge_res2.eval_result.churn == 1
    assert edge_res2.solution.paths[0] == (0, 1)
