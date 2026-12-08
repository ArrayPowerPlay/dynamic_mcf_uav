"""Draw the figures used by the Part B (data) slides: a UAV map of one real network and the three event types.

Usage:
  uv run python scripts/make_slide_figures.py            # writes figures/slides/*.png
Existing files are never overwritten (a numeric suffix is added), per the project's no-overwrite rule.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.loaders.base import RawNetwork  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.experiments.instances import list_instances  # noqa: E402
from src.core.utils import load_config  # noqa: E402

RED, ORANGE, GREY, BLUE = "#C00000", "#ED7D31", "#8C8C8C", "#2F5597"
OUT = ROOT / "figures" / "slides"


def _save(fig: plt.Figure, name: str) -> Path:
    """Save `fig` under figures/slides without overwriting an existing file."""
    OUT.mkdir(parents=True, exist_ok=True)
    path, k = OUT / f"{name}.png", 1
    while path.exists():
        path, k = OUT / f"{name}_{k}.png", k + 1
    fig.savefig(path, dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)
    return path


def _positions(raw: RawNetwork, names: tuple[str, ...]) -> np.ndarray:
    """Local planar coordinates (km-like) of the nodes: equirectangular, only for drawing."""
    ll = np.array([raw.nodes[n] for n in names], dtype=float)
    ll[:, 0] *= np.cos(np.radians(ll[:, 1].mean()))
    return ll


def _draw(ax, pos, net, *, dead_edges=(), slow_edges=(), dead_node=None, labels=False) -> None:
    """Draw links (width ~ capacity) and UAVs; mark failed / congested links and a shut-down UAV."""
    cap = net.capacity / net.capacity.max()
    for e in range(net.n_edges):
        u, v = net.edge_u[e], net.edge_v[e]
        x, y = [pos[u, 0], pos[v, 0]], [pos[u, 1], pos[v, 1]]
        if e in dead_edges or u == dead_node or v == dead_node:
            ax.plot(x, y, "--", color=RED, lw=1.6, zorder=1)
        elif e in slow_edges:
            ax.plot(x, y, "-", color=ORANGE, lw=1 + 5 * cap[e] * 0.4, zorder=1)
        else:
            ax.plot(x, y, "-", color=GREY, lw=1 + 5 * cap[e], zorder=1)
    for i, name in enumerate(net.node_names):
        dead = i == dead_node
        ax.scatter(*pos[i], s=150, marker="X" if dead else "o", color=RED if dead else BLUE,
                   edgecolor="white", linewidth=1.2, zorder=3)
        if labels:
            ax.annotate(name, pos[i], xytext=(4, 6), textcoords="offset points", fontsize=7, color="#333")
    ax.margins(0.1)
    ax.set_aspect("equal")
    ax.axis("off")


def main() -> None:
    """Build `abilene` as a UAV instance and write the map figure and the 3-event figure."""
    raw = list_instances("sndlib")["abilene"]()
    net, _ = build_instance(raw, UavConfig.from_dict(load_config("configs/uav.yaml")), 0)
    pos = _positions(raw, net.node_names)

    fig, ax = plt.subplots(figsize=(6, 3.8))
    _draw(ax, pos, net, labels=True)
    print(_save(fig, "uav_map_abilene"))

    # Three event types on the same network (illustration, not a specific scenario).
    deg = np.bincount(np.concatenate([net.edge_u, net.edge_v]), minlength=net.n_nodes)
    busy = np.argsort(-net.cost)[[2, 4]]  # two clearly visible (long) links, for illustration
    node = int(np.argsort(-deg)[0])
    titles = ["Đứt link", "Nghẽn (giảm capacity)", "UAV tự ngắt"]
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.0))
    _draw(axs[0], pos, net, dead_edges=set(map(int, busy[:1])))
    _draw(axs[1], pos, net, slow_edges=set(map(int, busy)))
    _draw(axs[2], pos, net, dead_node=node)
    for ax, t in zip(axs, titles):
        ax.set_title(t, fontsize=12, color="#222", fontweight="bold")
    print(_save(fig, "events_three_types"))

    # Three candidate paths of one flow (IPLSng -> STTLng): the 3 cheapest of the shared candidate set.
    names = list(net.node_names)
    src, dst = names.index("IPLSng"), names.index("STTLng")
    cand = [([11, 6, 8], "Đường 1 (rẻ nhất)"), ([11, 6, 7, 14], "Đường 2"), ([2, 1, 9, 6, 8], "Đường 3")]
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.0))
    for ax, (edges, title) in zip(axs, cand):
        _draw(ax, pos, net)
        for e in edges:
            u, v = net.edge_u[e], net.edge_v[e]
            ax.plot([pos[u, 0], pos[v, 0]], [pos[u, 1], pos[v, 1]], "-", color=RED, lw=3.2, zorder=2)
        for i, tag in ((src, "s"), (dst, "t")):
            ax.scatter(*pos[i], s=210, color="#FFC000", edgecolor="white", linewidth=1.4, zorder=4)
            ax.annotate(tag, pos[i], xytext=(0, 0), textcoords="offset points", ha="center", va="center",
                        fontsize=9, fontweight="bold", color="#222", zorder=5)
        ax.set_title(title, fontsize=12, color="#222", fontweight="bold")
    print(_save(fig, "paths_example"))


if __name__ == "__main__":
    main()
