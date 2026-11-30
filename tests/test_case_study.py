"""Tests for the I28 case study replay, flow selection, and figure export (src/experiments/case_study.py)."""
from __future__ import annotations

import json

from src.experiments.case_study import (
    export_summary,
    plot_case_study_map,
    plot_case_study_trace,
    replay_until_event,
    select_highlight_flows,
)


def test_case_study_replay_and_plot(tmp_path):
    """Replay abilene seed0 t=1 with a short budget and verify both PNGs and JSON summary are created."""
    case = replay_until_event("sndlib", "abilene", "medium", seed=0, target_t=1, rho=0.4, time_limit=1.0)
    assert set(case.snapshots) == {"repair", "repair_ls", "ga_scratch", "wir_ga", "milp_old"}
    for snap in case.snapshots.values():
        assert snap.eval_result.feasible
    highlight = select_highlight_flows(case, max_flows=3)
    assert len(highlight) >= 1
    map_file = plot_case_study_map(tmp_path / "map.png", case, highlight)
    trace_file = plot_case_study_trace(tmp_path / "trace.png", case)
    summary_file = export_summary(tmp_path / "summary.json", case, highlight)
    assert map_file.exists() and map_file.stat().st_size > 1000
    assert trace_file.exists() and trace_file.stat().st_size > 1000
    data = json.loads(summary_file.read_text(encoding="utf-8"))
    assert data["instance"] == "abilene"
    assert set(data["algorithms"]) == {"repair", "repair_ls", "ga_scratch", "wir_ga", "milp_old"}
