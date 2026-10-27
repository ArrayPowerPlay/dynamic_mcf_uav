"""Tests for the shared candidate path set (src/core/candidates.py)."""
from src.core.candidates import build_candidates
from src.core.network import Demand, Solution
from src.events.generator import Event, apply_event
from tests.test_core import square


def test_candidates_cost_sorted_and_costs_match():
    net = square()
    c = build_candidates(net, [Demand("a", 0, 2, 1.0)], k_paths=3)
    assert len(c.paths[0]) == 3 and list(c.unit_cost[0]) == sorted(c.unit_cost[0])
    assert c.unit_cost[0][0] == 2.0 and c.n_injected == 0


def test_old_path_injected_when_valid_and_missing():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    old = Solution(((3, 2),))  # 0-3-2, cost 2; with k_paths=1 Yen lists only one of the two cost-2 paths
    base = build_candidates(net, dem, k_paths=1)
    c = build_candidates(net, dem, k_paths=1, old_solution=old)
    assert old.paths[0] in c.paths[0]
    assert c.n_injected == (0 if old.paths[0] in base.paths[0] else 1)
    assert len(c.paths[0]) == len(base.paths[0]) + c.n_injected


def test_old_path_not_injected_when_dead_or_disabled():
    net = apply_event(square(), Event("link_failure", edges=(0,)))  # edge 0 = (0,1) dies
    dem = [Demand("a", 0, 2, 1.0)]
    old = Solution(((0, 1),))
    assert build_candidates(net, dem, k_paths=1, old_solution=old).n_injected == 0
    assert build_candidates(square(), dem, k_paths=1, old_solution=Solution(((4,),)),
                            inject_old_path=False).n_injected == 0


def test_unreachable_demand_has_no_candidates():
    net = apply_event(square(), Event("link_failure", edges=(0, 3, 4)))  # node 0 isolated
    c = build_candidates(net, [Demand("a", 0, 2, 1.0)], k_paths=3)
    assert c.paths == ((),) and c.counts().tolist() == [0]
