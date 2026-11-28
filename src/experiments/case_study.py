"""Case study replay and visualization for I28 (UAV relay routing before/after an event).

Replays a stored scenario up to a chosen event t using the exact candidate-set and per-algorithm
chain pipeline of `src/experiments/run.py`, extracts the actual paths of affected and make-room
flows, and plots:
1. A 6-panel UAV network map comparing Old solution (S_{t-1}), B2 (repair), B5 (repair_ls),
   B3 (ga_scratch), WIR-GA (wir_ga), and B4 (milp_old);
2. A companion anytime-convergence trace and summary metrics figure.

Figures are written to figures/case_study/ and structured summaries to results/case_study/.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from ..algorithms.base import SolveResult, get_algorithm
from ..core.candidates import add_lp_paths, add_old_paths, build_candidates, lp_paths_enabled, update_candidates
from ..core.evaluate import EvalParams, EvalResult, evaluate
from ..core.lp_paths import build_lp_paths
from ..core.network import Demand, Network, Path as RoutePath, Solution
from ..core.uav import UavConfig
from ..core.utils import ROOT, load_config
from ..events.generator import Event, replay
from ..events.store import load_scenario, scenario_path
from .initial import compute_initial, initial_path, load_initial, save_initial
from .instances import build_named_instance, list_instances
from .lam import compute_lambda
from .run import first_time

DISPLAY_NAMES = {
    "repair": "B2 (Repair-only)",
    "repair_ls": "B5 (Repair+LS)",
    "ga_scratch": "B3 (GA scratch)",
    "wir_ga": "WIR-GA (Proposed)",
    "milp_old": "B4 (MILP-old)",
}
FLOW_COLORS = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e")


@dataclass(frozen=True)
class AlgoSnapshot:
    """Captured state of one algorithm at the target event t."""

    name: str
    old_solution: Solution
    result: SolveResult
    eval_result: EvalResult
    gap_pct: float
    t_feas: float | None


@dataclass(frozen=True)
class CaseStudyData:
    """All networks, coordinates, demands, and per-algorithm results for one case-study event."""

    dataset: str
    instance: str
    severity: str
    seed: int
    target_t: int
    rho: float
    lam_mult: float
    k_paths: int
    net_prev: Network
    net_curr: Network
    event: Event
    demands: list[Demand]
    lonlat: np.ndarray
    lp_bound: float
    params: EvalParams
    snapshots: dict[str, AlgoSnapshot]


def gap_without_churn(eval_res: EvalResult, lp_bound: float, params: EvalParams) -> float:
    """Compute Gap (%) against the LP lower bound excluding the churn penalty (EVAL_METHODS.md 1)."""
    if lp_bound <= 0:
        return float("nan")
    no_churn_obj = eval_res.objective - params.lam * eval_res.churn
    return 100.0 * (no_churn_obj / lp_bound - 1.0)


def replay_until_event(
    dataset: str,
    instance: str,
    severity: str,
    seed: int,
    target_t: int,
    *,
    rho: float | None = None,
    lam_mult: float = 1.0,
    k_paths: int | None = None,
    time_limit: float = 30.0,
    algorithms: tuple[str, ...] = ("repair", "repair_ls", "ga_scratch", "wir_ga", "milp_old"),
    allow_compute_s0: bool = False,
) -> CaseStudyData:
    """Replay a stored scenario through event `target_t` and capture solutions for all `algorithms`."""
    if target_t < 1:
        raise ValueError(f"target_t must be >= 1, got {target_t}")
    uav_cfg = load_config("configs/uav.yaml")
    if rho is not None:
        uav_cfg["rho"] = float(rho)
    eff_rho = float(uav_cfg["rho"])
    ev_cfg = load_config("configs/events.yaml")
    cand_cfg = load_config("configs/candidates.yaml")
    eff_k = int(cand_cfg["k_paths"] if k_paths is None else k_paths)
    use_lp = lp_paths_enabled()

    sc = load_scenario(scenario_path(ev_cfg, dataset, instance, severity, seed, eff_rho))
    if target_t > len(sc.events):
        raise ValueError(f"target_t={target_t} exceeds scenario length {len(sc.events)}")
    raw = list_instances(dataset)[instance]()
    net0, dem = build_named_instance(dataset, instance, uav_cfg, sc.meta["instance_seed"])
    lonlat = np.array([raw.nodes[name] for name in net0.node_names], dtype=float)

    s0_path = initial_path(dataset, instance, eff_rho, k_paths=eff_k, lp_paths=use_lp)
    if s0_path.exists():
        s0, _ = load_initial(s0_path, expected_demands=len(dem), expected_rho=eff_rho,
                             expected_k_paths=eff_k, expected_lp_paths=use_lp)
    elif allow_compute_s0:
        params0 = EvalParams(0.0, sc.drop_penalty, sc.overload_penalty)
        s0, meta = compute_initial(net0, dem, initial_algo="milp", time_limit=60.0, params=params0,
                                   k_paths=eff_k, seed=sc.meta["instance_seed"], dataset=dataset,
                                   instance=instance, rho=eff_rho, lp_paths=use_lp)
        save_initial(s0, s0_path, meta)
    else:
        raise FileNotFoundError(f"Missing S_0 file {s0_path}; pass allow_compute_s0=True to build it")

    lam, _ = compute_lambda(net0, dem, s0, lam_mult)
    params = EvalParams(lam, sc.drop_penalty, sc.overload_penalty)
    solvers = {a: get_algorithm(a, seed=seed) for a in algorithms}
    olds = {a: s0 for a in algorithms}
    yen = build_candidates(net0, dem, k_paths=eff_k, inject_old_path=False, lp_paths=False)

    prev = net0
    nets = list(replay(net0, sc.events[:target_t]))
    snapshots: dict[str, AlgoSnapshot] = {}
    for t in range(1, target_t + 1):
        net_t, ev = nets[t - 1], sc.events[t - 1]
        yen = update_candidates(yen, prev, net_t, dem, k_paths=eff_k)
        base = add_lp_paths(net_t, dem, yen, build_lp_paths(net_t, dem, params, cand_cfg["lp_min_flow"])) if use_lp else yen
        for a in algorithms:
            alg = solvers[a]
            cands = add_old_paths(net_t, dem, base, olds[a]) if alg.uses_old_solution else base
            res = alg.solve(net_t, dem, olds[a], time_limit, params, cands)
            ev_res = evaluate(net_t, dem, res.solution, olds[a], params)
            if t == target_t:
                t_feas = first_time(res.trace, lambda pt: pt.feasible and pt.n_dropped == 0)
                snapshots[a] = AlgoSnapshot(
                    name=a,
                    old_solution=olds[a],
                    result=res,
                    eval_result=ev_res,
                    gap_pct=gap_without_churn(ev_res, sc.lp_bounds[t], params),
                    t_feas=t_feas,
                )
            olds[a] = res.solution
        if t < target_t:
            prev = net_t

    return CaseStudyData(
        dataset=dataset,
        instance=instance,
        severity=severity,
        seed=seed,
        target_t=target_t,
        rho=eff_rho,
        lam_mult=lam_mult,
        k_paths=eff_k,
        net_prev=prev,
        net_curr=nets[-1],
        event=sc.events[target_t - 1],
        demands=dem,
        lonlat=lonlat,
        lp_bound=sc.lp_bounds[target_t],
        params=params,
        snapshots=snapshots,
    )


def _path_is_alive(net: Network, path: RoutePath | None) -> bool:
    """True if `path` is non-None and every edge on it is usable on `net`."""
    if path is None:
        return False
    usable = net.usable_mask()
    return all(usable[e] for e in path)


def select_highlight_flows(case: CaseStudyData, max_flows: int = 4) -> list[tuple[int, str]]:
    """Choose illustrative flow indices and roles to highlight on the case study map.

    Priority:
    1. Flows dropped by B2 (repair) and successfully routed by WIR-GA;
    2. Flows whose old path remained alive on G_t, kept by B2, but shifted by WIR-GA (make-room);
    3. Fallback: flows affected by the event or changed between WIR-GA and B3.
    """
    b2 = case.snapshots["repair"]
    wir = case.snapshots["wir_ga"]
    b3 = case.snapshots.get("ga_scratch")
    chosen: list[tuple[int, str]] = []
    seen: set[int] = set()

    # 1) Dropped by B2, rescued by WIR-GA (largest demand first)
    rescued = [
        k for k in range(len(case.demands))
        if b2.result.solution.paths[k] is None and wir.result.solution.paths[k] is not None
    ]
    rescued.sort(key=lambda k: -case.demands[k].value)
    for k in rescued[:2]:
        chosen.append((k, "rescued (B2 dropped -> WIR-GA routed)"))
        seen.add(k)

    # 2) Unaffected old path kept by B2, shifted by WIR-GA (make-room move)
    make_room = [
        k for k in range(len(case.demands))
        if k not in seen
        and _path_is_alive(case.net_curr, wir.old_solution.paths[k])
        and b2.result.solution.paths[k] == b2.old_solution.paths[k]
        and wir.result.solution.paths[k] != wir.old_solution.paths[k]
    ]
    make_room.sort(key=lambda k: -case.demands[k].value)
    for k in make_room[:2]:
        if len(chosen) < max_flows:
            chosen.append((k, "shifted by WIR-GA (make-room)"))
            seen.add(k)

    # 3) Fill remaining slots with flows that changed path in WIR-GA or B3
    if len(chosen) < max_flows:
        others = [
            k for k in range(len(case.demands))
            if k not in seen and (
                wir.result.solution.paths[k] != wir.old_solution.paths[k]
                or (b3 is not None and b3.result.solution.paths[k] != wir.result.solution.paths[k])
            )
        ]
        others.sort(key=lambda k: -case.demands[k].value)
        for k in others:
            if len(chosen) >= max_flows:
                break
            chosen.append((k, "rerouted"))
            seen.add(k)

    return chosen


def _draw_panel(
    ax: plt.Axes,
    net: Network,
    lonlat: np.ndarray,
    demands: list[Demand],
    sol: Solution,
    highlight: list[tuple[int, str]],
    title: str,
    *,
    event: Event | None = None,
    mark_upcoming_event: bool = False,
) -> None:
    """Render one UAV network snapshot with highlighted flow routes."""
    usable = net.usable_mask()
    for e in range(net.n_edges):
        u, v = int(net.edge_u[e]), int(net.edge_v[e])
        xs, ys = [lonlat[u, 0], lonlat[v, 0]], [lonlat[u, 1], lonlat[v, 1]]
        if not net.edge_alive[e] or not net.node_alive[u] or not net.node_alive[v]:
            ax.plot(xs, ys, color="#d92d20", lw=1.2, ls=":", alpha=0.55, zorder=1)
        elif not usable[e]:
            ax.plot(xs, ys, color="#98a2b3", lw=0.8, ls=":", alpha=0.4, zorder=1)
        else:
            ax.plot(xs, ys, color="#cbd5e1", lw=1.0, alpha=0.85, zorder=1)

    if event is not None:
        if event.kind in ("link_failure", "congestion"):
            col = "#ef4444" if event.kind == "link_failure" else "#f59e0b"
            ls = "--" if mark_upcoming_event or event.kind == "link_failure" else "-"
            for e in event.edges:
                u, v = int(net.edge_u[e]), int(net.edge_v[e])
                ax.plot([lonlat[u, 0], lonlat[v, 0]], [lonlat[u, 1], lonlat[v, 1]],
                        color=col, lw=2.8, ls=ls, alpha=0.9, zorder=3)
        elif event.kind == "uav_shutdown":
            for n in event.nodes:
                ax.scatter([lonlat[n, 0]], [lonlat[n, 1]], s=110, facecolors="none",
                           edgecolors="#ef4444", linewidths=2.0, marker="X", zorder=5)

    # Nodes
    alive_idx = np.flatnonzero(net.node_alive)
    dead_idx = np.flatnonzero(~net.node_alive)
    ax.scatter(lonlat[alive_idx, 0], lonlat[alive_idx, 1], s=26, color="#334155", zorder=4)
    if len(dead_idx):
        ax.scatter(lonlat[dead_idx, 0], lonlat[dead_idx, 1], s=70, color="#ef4444", marker="x", lw=2.0, zorder=5)

    # Highlighted flows with slight perpendicular offset so overlapping routes remain visible
    n_hi = len(highlight)
    for idx, (k, _) in enumerate(highlight):
        color = FLOW_COLORS[idx % len(FLOW_COLORS)]
        d = demands[k]
        path = sol.paths[k]
        offset_scale = (idx - (n_hi - 1) / 2.0) * 0.08
        if path is None:
            ax.plot([lonlat[d.src, 0], lonlat[d.dst, 0]], [lonlat[d.src, 1], lonlat[d.dst, 1]],
                    color=color, lw=2.0, ls="--", alpha=0.9, zorder=6)
            t_pos = 0.38 + 0.24 * (idx % 2)
            mx = (1.0 - t_pos) * lonlat[d.src, 0] + t_pos * lonlat[d.dst, 0]
            my = (1.0 - t_pos) * lonlat[d.src, 1] + t_pos * lonlat[d.dst, 1]
            ax.text(mx, my, f"F{k} DROP", color=color, fontsize=7, fontweight="bold",
                    ha="center", va="center", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=color, alpha=0.92),
                    zorder=7)
        else:
            for e in path:
                u, v = int(net.edge_u[e]), int(net.edge_v[e])
                dx, dy = lonlat[v, 0] - lonlat[u, 0], lonlat[v, 1] - lonlat[u, 1]
                norm = float(np.hypot(dx, dy)) or 1.0
                ox, oy = -dy / norm * offset_scale, dx / norm * offset_scale
                ax.plot([lonlat[u, 0] + ox, lonlat[v, 0] + ox], [lonlat[u, 1] + oy, lonlat[v, 1] + oy],
                        color=color, lw=2.4, alpha=0.9, zorder=6)
        ax.scatter([lonlat[d.src, 0], lonlat[d.dst, 0]], [lonlat[d.src, 1], lonlat[d.dst, 1]],
                   s=48, color=color, edgecolors="white", linewidths=0.8, zorder=7)

    ax.set_title(title, fontsize=9.5, pad=6)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_aspect("equal", adjustable="datalim")


def plot_case_study_map(out_path: Path, case: CaseStudyData, highlight: list[tuple[int, str]]) -> Path:
    """Plot the 6-panel UAV network comparison: Old solution, B2, B5, B3, WIR-GA, and B4."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 9.2))
    order = ("repair", "repair_ls", "ga_scratch", "wir_ga", "milp_old")
    old_sol = case.snapshots["wir_ga"].old_solution
    old_eval = evaluate(case.net_prev, case.demands, old_sol, None, EvalParams(0.0, case.params.drop_penalty, case.params.overload_penalty))
    _draw_panel(
        axes[0, 0], case.net_prev, case.lonlat, case.demands, old_sol, highlight,
        f"Old solution S_{{t-1}} (drop={old_eval.n_dropped}, event: {case.event.kind})",
        event=case.event, mark_upcoming_event=True,
    )
    panel_axes = [axes[0, 1], axes[0, 2], axes[1, 0], axes[1, 1], axes[1, 2]]
    for ax, algo in zip(panel_axes, order):
        snap = case.snapshots[algo]
        t_str = f"T_feas={snap.t_feas:.3f}s" if snap.t_feas is not None else "T_feas=NR"
        title = (f"{DISPLAY_NAMES[algo]}\n"
                 f"Gap={snap.gap_pct:.2f}%, drop={snap.eval_result.n_dropped}, "
                 f"churn={snap.eval_result.churn}, {t_str}")
        _draw_panel(ax, case.net_curr, case.lonlat, case.demands, snap.result.solution, highlight, title, event=case.event)

    handles = [
        Line2D([0], [0], color=FLOW_COLORS[i % len(FLOW_COLORS)], lw=2.4,
               label=f"F{k} ({case.net_prev.node_names[case.demands[k].src]}->{case.net_prev.node_names[case.demands[k].dst]}, "
                     f"d={case.demands[k].value:.2f}): {role}")
        for i, (k, role) in enumerate(highlight)
    ]
    handles.append(Line2D([0], [0], color="#ef4444", lw=2.4, ls="--", label=f"Event: {case.event.kind}"))
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle(
        f"Case study: {case.instance} (rho={case.rho}, lam_mult={case.lam_mult}, seed={case.seed}, event t={case.target_t})",
        fontsize=12, fontweight="bold", y=0.98,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0.0, 0.08, 1.0, 0.95))
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def plot_case_study_trace(out_path: Path, case: CaseStudyData) -> Path:
    """Plot anytime convergence (Gap vs time) and a summary table of all compared algorithms."""
    fig, (ax_tr, ax_tbl) = plt.subplots(1, 2, figsize=(12.5, 4.3), gridspec_kw={"width_ratios": [1.25, 1.0]})
    colors = {"repair": "#64748b", "repair_ls": "#f59e0b", "ga_scratch": "#2563eb", "wir_ga": "#16a34a", "milp_old": "#dc2626"}
    for algo in ("ga_scratch", "wir_ga"):
        snap = case.snapshots[algo]
        # Note: trace stores full objective (cost + lam*churn); plot full objective ratio (%) for anytime view
        pts = [(max(1e-4, pt.t), 100.0 * (pt.objective / case.lp_bound - 1.0))
               for pt in snap.result.trace if pt.feasible and pt.n_dropped == 0]
        if pts:
            xs, ys = zip(*pts)
            ax_tr.step(xs, ys, where="post", color=colors[algo], lw=2.0, label=f"{DISPLAY_NAMES[algo]} (full obj vs LB)")
            ax_tr.scatter([xs[0]], [ys[0]], color=colors[algo], s=42, zorder=5)
    for algo in ("repair", "repair_ls", "milp_old"):
        snap = case.snapshots[algo]
        full_ratio = 100.0 * (snap.eval_result.objective / case.lp_bound - 1.0)
        ls = "--" if algo != "milp_old" else ":"
        ax_tr.axhline(full_ratio, color=colors[algo], ls=ls, lw=1.5,
                      label=f"{DISPLAY_NAMES[algo]} ({full_ratio:.1f}%, rt={snap.result.runtime:.3f}s)")
    ax_tr.set_xscale("log")
    ax_tr.set_xlabel("Elapsed time (s, log scale)")
    ax_tr.set_ylabel("Full objective (cost + lam*churn) vs LP (%)")
    ax_tr.set_title("Anytime convergence & final objective ratio")
    ax_tr.grid(True, which="both", ls=":", alpha=0.5)
    ax_tr.legend(fontsize=7.5, loc="upper right")

    ax_tbl.axis("off")
    col_labels = ["Algorithm", "Gap (%)", "Drop", "Churn", "T_feas (s)", "Runtime (s)"]
    cell_text = []
    for algo in ("repair", "repair_ls", "ga_scratch", "wir_ga", "milp_old"):
        s = case.snapshots[algo]
        tf = f"{s.t_feas:.3f}" if s.t_feas is not None else "NR"
        cell_text.append([
            DISPLAY_NAMES[algo],
            f"{s.gap_pct:.2f}",
            str(s.eval_result.n_dropped),
            str(s.eval_result.churn),
            tf,
            f"{s.result.runtime:.3f}",
        ])
    table = ax_tbl.table(
        cellText=cell_text, colLabels=col_labels, loc="center", cellLoc="center",
        colWidths=[0.32, 0.13, 0.10, 0.12, 0.16, 0.17],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.2)
    table.scale(1.0, 1.55)
    ax_tbl.set_title(f"Metrics at t={case.target_t} ({case.event.kind}, K={len(case.demands)})", fontsize=10, pad=10)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _path_names(net: Network, path: RoutePath | None) -> list[str] | None:
    """Convert an edge-id path into ordered node names for readable summaries."""
    if path is None:
        return None
    if not path:
        return []
    # Reconstruct node sequence from edge endpoints
    nodes = [int(net.edge_u[path[0]]), int(net.edge_v[path[0]])]
    if len(path) > 1:
        e1_nodes = {int(net.edge_u[path[1]]), int(net.edge_v[path[1]])}
        if nodes[0] in e1_nodes:
            nodes = [nodes[1], nodes[0]]
    for e in path[1:]:
        u, v = int(net.edge_u[e]), int(net.edge_v[e])
        nodes.append(v if u == nodes[-1] else u)
    return [net.node_names[n] for n in nodes]


def export_summary(out_path: Path, case: CaseStudyData, highlight: list[tuple[int, str]]) -> Path:
    """Write a JSON summary of metrics and highlighted flow routes for the report."""
    algos = {}
    for name, snap in case.snapshots.items():
        algos[name] = {
            "gap_pct": snap.gap_pct,
            "objective": snap.eval_result.objective,
            "cost": snap.eval_result.cost,
            "n_dropped": snap.eval_result.n_dropped,
            "churn": snap.eval_result.churn,
            "feasible": snap.eval_result.feasible,
            "t_feas": snap.t_feas,
            "runtime": snap.result.runtime,
            "status": snap.result.status,
        }
    flows = []
    for k, role in highlight:
        d = case.demands[k]
        flows.append({
            "flow_id": k,
            "demand_id": d.id,
            "src": case.net_prev.node_names[d.src],
            "dst": case.net_prev.node_names[d.dst],
            "value": d.value,
            "role": role,
            "old_path_wir_ga": _path_names(case.net_prev, case.snapshots["wir_ga"].old_solution.paths[k]),
            "paths": {
                name: _path_names(case.net_curr, snap.result.solution.paths[k])
                for name, snap in case.snapshots.items()
            },
        })
    payload: dict[str, Any] = {
        "dataset": case.dataset,
        "instance": case.instance,
        "severity": case.severity,
        "seed": case.seed,
        "target_t": case.target_t,
        "rho": case.rho,
        "lam_mult": case.lam_mult,
        "k_paths": case.k_paths,
        "event": {
            "kind": case.event.kind,
            "edges": [(case.net_prev.node_names[int(case.net_prev.edge_u[e])],
                       case.net_prev.node_names[int(case.net_prev.edge_v[e])]) for e in case.event.edges],
            "nodes": [case.net_prev.node_names[n] for n in case.event.nodes],
            "factors": list(case.event.factors),
        },
        "lp_bound": case.lp_bound,
        "algorithms": algos,
        "highlighted_flows": flows,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path
