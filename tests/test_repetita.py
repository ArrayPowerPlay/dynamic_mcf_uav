"""Tests for the REPETITA loader and the network selection (synthetic files, no network access)."""
from pathlib import Path

import pytest

from src.core.loaders.base import RawLink, RawNetwork
from src.core.loaders.repetita import EmptyNetworkError, all_pairs_flow_count, load_repetita, matrix_id
from src.core.loaders.repetita_select import (NetworkInfo, choose, colocated_share, family, jaccard,
                                              link_signature, pick_matrix, replace_colocated, screen,
                                              size_bin)
from src.core.uav import UavConfig, build_instance
from src.core.utils import make_rng

# 6 nodes: a triangle 0-1-2, node 3 at (0, 0) (placeholder), and a separate pair 4-5.
# Link 0-1 is doubled (two parallel links); 0-3 touches the placeholder; 2-4 is missing so 4-5 is a piece.
GRAPH = """NODES 6
label x y
0_A 10.0 50.0
1_B 11.0 50.0
2_C 10.5 51.0
3_Z 0.0 0.0
4_D 20.0 40.0
5_E 21.0 40.0

EDGES 14
label src dest weight bw delay
e0 0 1 1 100 1
e1 1 0 1 100 1
e2 0 1 1 300 1
e3 1 0 1 300 1
e4 1 2 1 50 1
e5 2 1 1 50 1
e6 0 2 1 80 1
e7 2 0 1 80 1
e8 0 3 1 999 1
e9 3 0 1 999 1
e10 4 5 1 70 1
e11 5 4 1 70 1
e12 2 3 1 999 1
e13 3 2 1 999 1
"""
DEMANDS = """DEMANDS 6
label src dest bw
d0 0 1 5
d1 1 2 6
d2 0 3 7
d3 0 4 8
d4 4 5 9
d5 2 2 4
"""


@pytest.fixture
def files(tmp_path: Path) -> tuple[Path, Path]:
    """Write the synthetic graph and matrix 3 to disk."""
    g, d = tmp_path / "Toy.graph", tmp_path / "Toy.0003.demands"
    g.write_text(GRAPH)
    d.write_text(DEMANDS)
    return g, d


def test_drops_origin_nodes_and_merges_directions(files):
    raw = load_repetita(files[0])
    assert set(raw.nodes) == {"0_A", "1_B", "2_C", "4_D", "5_E"}  # 3_Z at (0, 0) is gone
    caps = sorted((l.src, l.dst, l.capacity) for l in raw.links)
    # 0-1 doubled (100 and 300 kept as two links), 1-2, 0-2, 4-5; nothing touches 3_Z
    assert caps == [("0_A", "1_B", 100.0), ("0_A", "1_B", 300.0), ("0_A", "2_C", 80.0),
                    ("1_B", "2_C", 50.0), ("4_D", "5_E", 70.0)]
    assert raw.demands == [] and raw.name == "Toy"


def test_demands_cleaning_and_instance_name(files):
    raw = load_repetita(*files)
    # kept: d0 (0->1), d1 (1->2), d4 (4->5); dropped: d2 (endpoint removed), d3 (two pieces), d5 (src == dst)
    assert [d.id for d in raw.demands] == ["d0", "d1", "d4"]
    assert raw.name == "Toy#3"
    assert matrix_id(files[1]) == 3


def test_smaller_capacity_when_directions_differ(tmp_path):
    g = tmp_path / "Asym.graph"
    g.write_text("NODES 2\nlabel x y\n0_A 1 1\n1_B 2 2\n\nEDGES 2\nlabel src dest weight bw delay\n"
                 "e0 0 1 1 100 1\ne1 1 0 1 40 1\n")
    assert [l.capacity for l in load_repetita(g).links] == [40.0]


def test_empty_network_raises(tmp_path):
    g = tmp_path / "Empty.graph"
    g.write_text("NODES 2\nlabel x y\n0_A 0 0\n1_B 0.0 0.0\n\nEDGES 2\nlabel src dest weight bw delay\n"
                 "e0 0 1 1 10 1\ne1 1 0 1 10 1\n")
    with pytest.raises(EmptyNetworkError):
        load_repetita(g)


def test_flow_count_matches_full_matrix(files):
    # pieces {0,1,2} and {4,5}: 3*2 + 2*1 flows
    assert all_pairs_flow_count(load_repetita(files[0])) == 8


def test_builds_a_uav_instance(files):
    cfg = UavConfig(rho=0.4)
    net, dem = build_instance(load_repetita(*files), cfg, 0)
    assert net.name == "Toy#3" and len(dem) == 3
    assert net.coords.min() >= 0 and net.coords.max() <= cfg.area_km + 1e-9


# ---- selection ------------------------------------------------------------------------------

def _info(name: str, flows: int, links: set) -> NetworkInfo:
    return NetworkInfo(name, flows, frozenset(links))


def test_family_and_jaccard():
    assert family("Garr200902") == "Garr" and family("KentmanApr2007") == "Kentman"
    assert family("Abilene") == "Abilene" and family("Arpanet19706") == "Arpanet"
    assert jaccard(frozenset({1, 2, 3}), frozenset({2, 3, 4})) == 0.5 and jaccard(frozenset(), frozenset()) == 0.0


def test_screen_rules():
    links_a = {frozenset({(0, 0), (1, 1)}), frozenset({(1, 1), (2, 2)}), frozenset({(2, 2), (3, 3)})}
    infos = [_info("Big", 5000, links_a), _info("Flat", 0, links_a),
             _info("Garr1999", 50, links_a), _info("Garr2001", 60, links_a),  # identical links -> one is a duplicate
             _info("Garr2005", 70, {frozenset({(8, 8), (9, 9)})}),  # different links -> kept
             _info("Solo", 40, links_a)]
    kept, excluded = screen(infos, 2000, True, 0.9, make_rng(0, 5))
    assert excluded["Big"] == "too_many_flows" and excluded["Flat"] == "no_flows"
    dup = [n for n, r in excluded.items() if r.startswith("duplicate_of")]
    assert len(dup) == 1 and dup[0] in {"Garr1999", "Garr2001"}
    assert {i.name for i in kept} == {"Garr1999", "Garr2001", "Garr2005", "Solo"} - set(dup)
    # same seed, same outcome; dedupe off keeps every usable snapshot
    assert screen(infos, 2000, True, 0.9, make_rng(0, 5)) == (kept, excluded)
    assert len(screen(infos, 2000, False, 0.9, make_rng(0, 5))[0]) == 4


def test_choose_per_bin_and_reproducible():
    kept = [_info(f"N{i:02d}", f, set()) for i, f in enumerate([10, 50, 150, 250, 500, 900, 1200, 1500, 1900])]
    assert [size_bin(f, [200, 1000]) for f in (199, 200, 999, 1000)] == [0, 1, 1, 2]
    a = choose(kept, [200, 1000], [2, 2, 5], make_rng(1, 5))
    b = choose(kept, [200, 1000], [2, 2, 5], make_rng(1, 5))
    assert a == b and [len(a[k]) for k in "012"] == [2, 2, 3]  # large bin has only 3 networks
    with pytest.raises(ValueError):
        choose(kept, [200, 1000], [2, 2], make_rng(1, 5))


def test_pick_matrix_in_available():
    rng = make_rng(0, 5)
    assert all(pick_matrix([0, 1, 2, 3, 4], rng) in range(5) for _ in range(20))


def test_link_signature_ignores_node_names():
    a = RawNetwork("a", {"x": (1.0, 2.0), "y": (3.0, 4.0)}, [RawLink("l", "x", "y", 1.0)])
    b = RawNetwork("b", {"p": (3.0, 4.0), "q": (1.0, 2.0)}, [RawLink("m", "p", "q", 9.0)])
    assert link_signature(a) == link_signature(b)


def test_colocated_share():
    # x, y share a point; y, z are far apart; the parallel link x-y counts once
    raw = RawNetwork("t", {"x": (10.0, 50.0), "y": (10.0, 50.0), "z": (11.0, 51.0)},
                     [RawLink("a", "x", "y", 1.0), RawLink("b", "y", "x", 1.0), RawLink("c", "y", "z", 1.0)])
    assert colocated_share(raw, 10.0, 0.03) == 0.5
    assert colocated_share(RawNetwork("e", {"x": (1.0, 2.0)}, []), 10.0, 0.03) == 0.0


def test_replace_colocated_only_touches_bad_networks():
    def info(name: str, flows: int, co: float) -> NetworkInfo:
        return NetworkInfo(name, flows, frozenset(), co)

    kept = [info("A", 10, 0.0), info("B", 20, 0.4), info("C", 30, 0.1), info("D", 40, 0.0),
            info("E", 50, 0.3), info("F", 300, 0.0), info("G", 400, 0.5)]
    chosen = {"0": [kept[0], kept[1]], "1": [kept[5], kept[6]], "2": []}
    new, replaced = replace_colocated(chosen, kept, [200, 1000], 0.25, make_rng(0, 7))
    assert [i.name for i in new["1"]] == ["F"] and replaced["G"] == ""  # no clean candidate left in bin 1
    assert "A" in {i.name for i in new["0"]} and replaced["B"] in {"C", "D"} and len(new["0"]) == 2
    assert all(i.colocated < 0.25 for members in new.values() for i in members)
    assert replace_colocated(chosen, kept, [200, 1000], 0.25, make_rng(0, 7)) == (new, replaced)
