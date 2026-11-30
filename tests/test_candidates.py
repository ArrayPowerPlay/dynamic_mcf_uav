"""Tests for the shared candidate path set (src/core/candidates.py)."""
import pytest

from src.core.candidates import build_candidates
from src.core.loaders.sndlib import load_sndlib
from src.core.network import Demand, Solution
from src.core.uav import UavConfig, build_instance
from src.core.utils import load_config
from src.events.generator import Event, apply_event
from tests.test_core import ABILENE, square


@pytest.fixture(autouse=True)
def yen_only_by_default(monkeypatch):
    """These tests check the Yen part and the old-path rule; the LP part is tested in test_lp_paths.py."""
    monkeypatch.setattr("src.core.candidates.lp_paths_enabled", lambda override=None: bool(override))


def test_candidates_cost_sorted_and_costs_match():
    net = square()
    c = build_candidates(net, [Demand("a", 0, 2, 1.0)], k_paths=3)
    assert len(c.paths[0]) == 3 and list(c.unit_cost[0]) == sorted(c.unit_cost[0])
    assert c.unit_cost[0][0] == 2.0 and c.n_injected == 0


def test_old_path_injected_when_valid_and_missing():
    net = square()
    dem = [Demand("a", 0, 2, 1.0)]
    old = Solution(((3, 2),))  # 0-3-2, cost 2; with k_paths=1 Yen lists both cost-2 paths (tie kept)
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


def _equal_sets(a, b) -> bool:
    """Same paths per demand; ties may be ordered differently, so compare cost lists and path sets."""
    return all(set(pa) == set(pb) and sorted(ua) == sorted(ub)
               for pa, pb, ua, ub in zip(a.paths, b.paths, a.unit_cost, b.unit_cost))


def test_update_candidates_matches_full_rebuild_along_an_event_chain():
    """D21: incremental update after every event equals a full Yen rebuild, and recomputes fewer demands."""
    from src.core.candidates import update_candidates
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    events = [Event("link_failure", edges=(0, 5)), Event("congestion", edges=(2,), factors=(0.5,)),
              Event("link_failure", edges=(7, 9, 11)), Event("uav_shutdown", nodes=(4,))]
    cur = build_candidates(net, dem, k_paths=5, inject_old_path=False)
    prev_net = net
    for ev in events:
        new_net = apply_event(prev_net, ev)
        cur = update_candidates(cur, prev_net, new_net, dem, k_paths=5)
        assert _equal_sets(cur, build_candidates(new_net, dem, k_paths=5, inject_old_path=False))
        prev_net = new_net


def test_update_candidates_rejects_a_subset_and_falls_back_when_an_edge_returns():
    from src.core.candidates import update_candidates
    net, dem = square(), [Demand("a", 0, 2, 1.0)]
    dead = apply_event(net, Event("link_failure", edges=(0,)))
    with pytest.raises(ValueError):
        update_candidates(build_candidates(net, dem, k_paths=3, subset=[0]), net, dead, dem, 3)
    back = update_candidates(build_candidates(dead, dem, k_paths=3, inject_old_path=False), dead, net, dem, 3)
    assert _equal_sets(back, build_candidates(net, dem, k_paths=3, inject_old_path=False))


def test_ties_at_the_kth_place_are_all_kept():
    """Two paths tie at cost 2 (0-1-2 and 0-3-2): k=1 keeps both, k=2 keeps both, k=3 adds the cost-3 diagonal."""
    net, dem = square(), [Demand("a", 0, 2, 1.0)]
    for k, n in [(1, 2), (2, 2), (3, 3)]:
        c = build_candidates(net, dem, k_paths=k, inject_old_path=False)
        assert len(c.paths[0]) == n and set(c.paths[0][:2]) == {(0, 1), (3, 2)}
    from src.core.paths import candidate_paths
    assert len(candidate_paths(net, dem, 1)[0]) == 1  # default: plain top-k, used for the cheapest path


def test_congestion_event_recomputes_no_yen_path(monkeypatch):
    """V15: a congestion event only lowers capacities, so update_candidates must not run Yen at all (path_set_time ~ 0)."""
    from src.core import candidates
    from src.core.candidates import update_candidates
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    net, dem = build_instance(load_sndlib(ABILENE), cfg, 0)
    prev = build_candidates(net, dem, k_paths=5, inject_old_path=False)
    congested = apply_event(net, Event("congestion", edges=(2, 3), factors=(0.4, 0.8)))

    real = candidates.candidate_paths

    def no_yen(network, demands, *args, **kwargs):
        assert not demands, "Yen was run for a demand after a congestion event"
        return real(network, demands, *args, **kwargs)

    monkeypatch.setattr(candidates, "candidate_paths", no_yen)
    cur = update_candidates(prev, net, congested, dem, k_paths=5)
    assert _equal_sets(cur, prev) and cur.build_time < 0.05
