"""evaluate() must stay bit-identical to the straightforward per-demand reference version.

The reference below is the pre-optimisation evaluate (kept only here, for this check).
"""
import numpy as np

from src.core.candidates import build_candidates
from src.core.evaluate import EvalResult, default_params, evaluate
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Solution
from src.core.paths import path_nodes, path_unit_cost
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config, make_rng
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE


def _reference(network, demands, solution, old_solution, params) -> EvalResult:
    usable = network.usable_mask()

    def valid(d, path):
        if not path or not all(usable[e] for e in path):
            return False
        try:
            nodes = path_nodes(network, path, d.src)
        except ValueError:
            return False
        return nodes[-1] == d.dst and len(set(nodes)) == len(nodes)

    load = np.zeros(network.n_edges)
    cost = dropped_vol = 0.0
    n_dropped = n_invalid = 0
    for d, p in zip(demands, solution.paths):
        if p is None:
            n_dropped += 1
            dropped_vol += d.value
        elif valid(d, p):
            np.add.at(load, list(p), d.value)
            cost += d.value * path_unit_cost(network, p)
        else:
            n_invalid += 1
            dropped_vol += d.value
    overload = float(np.maximum(load - network.capacity, 0.0).sum())
    churn = 0 if old_solution is None else sum(a != b for a, b in zip(solution.paths, old_solution.paths))
    objective = (cost + params.drop_penalty * dropped_vol + params.lam * churn
                 + params.overload_penalty * overload)
    return EvalResult(cost, overload, n_dropped, n_invalid, int(churn), n_invalid == 0 and overload == 0.0,
                      objective)


def test_evaluate_bit_identical_to_reference():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    params = default_params(net, dem, lam=3.0)
    cands = build_candidates(net, dem, k_paths=5)
    dead = apply_event(net, Event("link_failure", edges=(0, 5)))  # some paths become invalid
    rng = make_rng(0, 99)
    old = None
    for i in range(40):
        paths = []
        for ps in cands.paths:
            r = rng.random()
            if r < 0.05 or not ps:
                paths.append(None)
            elif r < 0.08:
                paths.append(tuple(rng.permutation(ps[0])))  # usually not contiguous
            elif r < 0.10:
                paths.append(ps[0] + ps[0][:1])  # repeats an edge: not simple
            else:
                paths.append(ps[int(rng.integers(len(ps)))])
        sol = Solution(tuple(paths))
        for n in (net, dead):
            assert evaluate(n, dem, sol, old, params) == _reference(n, dem, sol, old, params)
        old = sol
