"""Tests for the shared candidate path set (src/core/candidates.py)."""
from src.core.candidates import build_candidates
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square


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


def test_add_old_paths_matches_build_candidates():
    from src.core.candidates import add_old_paths
    net = square()
    dem = [Demand("a", 0, 2, 1.0), Demand("b", 1, 3, 1.0)]
    old = Solution(((4,), (1, 2)))
    yen = build_candidates(net, dem, k_paths=1, inject_old_path=False)
    a = add_old_paths(net, dem, yen, old)
    b = build_candidates(net, dem, k_paths=1, old_solution=old)
    assert a.paths == b.paths and a.n_injected == b.n_injected
    assert all(list(x) == list(y) for x, y in zip(a.unit_cost, b.unit_cost))
    assert add_old_paths(net, dem, yen, None) is yen


def test_subset_build_gives_the_same_paths_as_a_full_build():
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    old = Solution(tuple(c[-1] if c else None for c in build_candidates(net, dem, k_paths=12).paths))
    full = build_candidates(net, dem, k_paths=5, old_solution=old)  # old paths are 12th-cheapest: injected
    sub = [3, 17, 40, 41, 100]
    part = build_candidates(net, dem, k_paths=5, old_solution=old, subset=sub)
    assert part.subset == frozenset(sub) and part.covers(sub) and not part.covers([0])
    for k in range(len(dem)):
        if k in sub:
            assert part.paths[k] == full.paths[k] and list(part.unit_cost[k]) == list(full.unit_cost[k])
        else:
            assert part.paths[k] == ()
    yen = build_candidates(net, dem, k_paths=5, inject_old_path=False)
    assert part.n_injected == sum(1 for k in sub if old.paths[k] is not None and old.paths[k] not in yen.paths[k])
    assert full.covers(range(len(dem))) and full.subset is None


def test_unreachable_demand_has_no_candidates():
    net = apply_event(square(), Event("link_failure", edges=(0, 3, 4)))  # node 0 isolated
    c = build_candidates(net, [Demand("a", 0, 2, 1.0)], k_paths=3)
    assert c.paths == ((),) and c.counts().tolist() == [0]
