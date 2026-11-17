"""Tests for the LP part of the candidate set (src/core/lp_paths.py, candidates.add_lp_paths; decision D37)."""
import numpy as np
import pytest
from scipy.optimize import linprog

from src.core.candidates import add_lp_paths, build_candidates, update_candidates
from src.core.evaluate import EvalParams, default_params
from src.core.loaders.sndlib import load_sndlib
from src.core.lp import LpFlows, solve_lp_bound, solve_lp_flows
from src.core.lp_paths import build_lp_paths, decompose_flows, lp_path_decomposition
from src.core.network import Demand
from src.core.paths import candidate_paths, path_unit_cost
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square

P = EvalParams(0.0, 100.0, 100.0)


def abilene(rho: float = 0.4):
    cfg = {**load_config("configs/uav.yaml"), "rho": rho}
    return build_instance(load_sndlib(ABILENE), UavConfig.from_dict(cfg), 0)


def test_decomposition_gives_the_lp_loads_costs_and_deliveries():
    net, dem = square(), [Demand("a", 0, 2, 22.0), Demand("b", 1, 3, 4.0)]
    lp, flows = solve_lp_bound(net, dem, P), solve_lp_flows(net, dem, P)
    per_pair = decompose_flows(flows)
    load, cost = np.zeros(net.n_edges), 0.0
    for (s, t), per_path in per_pair.items():
        assert sum(per_path.values()) == pytest.approx(flows.delivered[(s, t)], abs=1e-6)
        for path, delta in per_path.items():
            for e in path:
                load[e] += delta * flows.scale
            cost += delta * flows.scale * path_unit_cost(net, path)
    assert load == pytest.approx(lp.edge_load, abs=1e-5)
    assert cost == pytest.approx(lp.cost, rel=1e-6)


def test_lp_part_adds_the_detour_that_yen_with_k1_misses():
    net, dem = square(), [Demand("a", 0, 2, 22.0)]  # 10 + 10 + 2 over the diagonal (cost 3)
    yen = build_candidates(net, dem, k_paths=1, inject_old_path=False, lp_paths=False)
    assert set(yen.paths[0]) == {(0, 1), (3, 2)}  # both cost-2 paths tie, the diagonal is not listed
    plus = build_candidates(net, dem, k_paths=1, inject_old_path=False, lp_paths=True, params=P)
    assert plus.paths[0][:2] == yen.paths[0] and plus.paths[0][2:] == ((4,),)
    assert plus.n_lp == 1 and plus.lp_time > 0 and plus.build_time >= plus.lp_time
    assert list(plus.unit_cost[0]) == sorted(plus.unit_cost[0])


def test_zero_cost_cycle_is_removed_and_paths_are_simple():
    """Hand-made flows: 0 -> 2 carries 3 units over edge 4 plus a 2-cycle 0->1->0 of 5 units on edge 0."""
    net = square()
    eid, mu = np.arange(5), 5
    tail = np.concatenate([net.edge_u, net.edge_v])
    head = np.concatenate([net.edge_v, net.edge_u])
    f = np.zeros((1, 2 * mu))
    f[0, 4] = 3.0  # arc 4: edge 4 from 0 to 2
    f[0, [0, mu + 0]] = 5.0  # arc 0: edge 0 from 0 to 1, arc mu + 0: back from 1 to 0 (the walk meets it first)
    flows = LpFlows((0,), eid, tail, head, f, {(0, 2): 3.0}, 1.0)
    per_path = decompose_flows(flows)[(0, 2)]
    assert per_path == {(4,): pytest.approx(3.0)}  # the cycle is dropped, not turned into a path
    for path in per_path:
        nodes = [0]
        for e in path:
            nodes.append(int(net.edge_v[e] if net.edge_u[e] == nodes[-1] else net.edge_u[e]))
        assert len(set(nodes)) == len(nodes) and nodes[-1] == 2


def test_decomposition_is_deterministic_and_sorted_by_cost():
    net, dem = abilene(0.8)
    params = default_params(net, dem)
    a, b = build_lp_paths(net, dem, params), build_lp_paths(net, dem, params)
    assert a.paths == b.paths
    for paths in a.paths.values():
        costs = [path_unit_cost(net, p) for p in paths]
        assert costs == sorted(costs)


def test_lp_paths_false_is_the_plain_yen_set_bit_for_bit():
    net, dem = abilene(0.8)
    c = build_candidates(net, dem, k_paths=5, inject_old_path=False, lp_paths=False)
    ref = candidate_paths(net, dem, 5, include_ties=True)
    assert c.paths == tuple(tuple(p) for p in ref) and c.n_lp == 0 and c.lp_time == 0.0


def test_list_stays_in_non_decreasing_cost_after_the_yen_part():
    net, dem = abilene(0.8)
    c = build_candidates(net, dem, k_paths=3, inject_old_path=False, lp_paths=True, params=default_params(net, dem))
    assert c.n_lp > 0  # a tight network does need detours
    for costs in c.unit_cost:
        assert list(costs) == sorted(costs)


def _path_lp_objective(net, dem, cset, params) -> float:
    """Splittable LP restricted to the candidate paths (per (src, dst) pair, with the same drop/overload valves)."""
    vol: dict = {}
    for k, d in enumerate(dem):
        vol.setdefault((d.src, d.dst), []).append(k)
    pairs = list(vol)
    cols, owner = [], []
    for pi, p in enumerate(pairs):
        for path in cset.paths[vol[p][0]]:
            cols.append(path)
            owner.append(pi)
    nvar = len(cols) + len(pairs) + net.n_edges
    c = np.concatenate([[d for d in (path_unit_cost(net, x) for x in cols)], np.full(len(pairs), params.drop_penalty),
                        np.full(net.n_edges, params.overload_penalty)])
    total = [sum(dem[k].value for k in vol[p]) for p in pairs]
    a_eq = np.zeros((len(pairs), nvar))
    for j, pi in enumerate(owner):
        a_eq[pi, j] = 1
    for pi in range(len(pairs)):
        a_eq[pi, len(cols) + pi] = 1
    a_ub = np.zeros((net.n_edges, nvar))
    for j, path in enumerate(cols):
        for e in path:
            a_ub[e, j] = 1
    a_ub[np.arange(net.n_edges), len(cols) + len(pairs) + np.arange(net.n_edges)] = -1
    res = linprog(c, A_ub=a_ub, b_ub=np.where(net.usable_mask(), net.capacity, 0.0), A_eq=a_eq, b_eq=total,
                  bounds=[(0, None)] * nvar, method="highs")
    assert res.status == 0
    return float(res.fun)


@pytest.mark.parametrize("rho", [0.4, 0.8])
def test_lp_over_the_new_set_equals_the_lower_bound_but_not_over_yen(rho):
    """T2: the LP solution is representable, so the path-LP on Yen + LP paths equals the arc LP."""
    net, dem = abilene(rho)
    net = apply_event(net, Event("link_failure", edges=(0, 5)))  # a damaged network also tests the valves
    params = default_params(net, dem)
    bound = solve_lp_bound(net, dem, params).objective
    plus = build_candidates(net, dem, k_paths=2, inject_old_path=False, lp_paths=True, params=params)
    yen = build_candidates(net, dem, k_paths=2, inject_old_path=False, lp_paths=False)
    assert _path_lp_objective(net, dem, plus, params) == pytest.approx(bound, rel=1e-6)
    assert _path_lp_objective(net, dem, yen, params) >= bound * (1 - 1e-9)


def test_subset_gets_the_same_lp_paths_as_the_full_build():
    net, dem = abilene(0.8)
    params = default_params(net, dem)
    full = build_candidates(net, dem, k_paths=3, lp_paths=True, params=params)
    part = build_candidates(net, dem, k_paths=3, lp_paths=True, params=params, subset=[1, 5])
    for k in range(len(dem)):
        assert part.paths[k] == (full.paths[k] if k in (1, 5) else ())


def test_runner_order_update_then_lp_equals_build_with_lp():
    """The runner updates the Yen part incrementally and adds LP paths afterwards: same set as a full build."""
    net, dem = abilene(0.8)
    params = default_params(net, dem)
    yen = build_candidates(net, dem, k_paths=3, inject_old_path=False, lp_paths=False)
    new = apply_event(net, Event("congestion", edges=(2, 4), factors=(0.5, 0.5)))
    yen = update_candidates(yen, net, new, dem, k_paths=3)
    via_runner = add_lp_paths(new, dem, yen, build_lp_paths(new, dem, params))
    full = build_candidates(new, dem, k_paths=3, inject_old_path=False, lp_paths=True, params=params)
    for a, b in zip(via_runner.paths, full.paths):
        assert set(a) == set(b)
    assert via_runner.n_lp == full.n_lp


def test_old_path_comes_last_and_is_not_duplicated_when_the_lp_lists_it():
    from src.core.network import Solution
    net, dem = square(), [Demand("a", 0, 2, 22.0)]
    old = Solution(((4,),))  # the diagonal: the LP lists it, so injecting adds nothing
    c = build_candidates(net, dem, k_paths=1, old_solution=old, lp_paths=True, params=P)
    assert c.paths[0].count((4,)) == 1 and c.n_injected == 0
    old2 = Solution(((3, 1, 0, 4),))  # not a path: never injected
    assert build_candidates(net, dem, k_paths=1, old_solution=old2, lp_paths=True, params=P).n_injected == 0
