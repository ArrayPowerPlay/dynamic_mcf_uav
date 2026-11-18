"""Tests for the V13/V14 benchmark analysis (src/experiments/bench_report.py) on made-up rows, and peak_rss_mib."""
import math

from src.experiments.bench_report import (cut_cases, effect_vs_noise, find_budget_bound, group_notes, load_events,
                                          noise_ratios, paired_ratios, ratio_word, render_report, row_note,
                                          time_breakdown)
from src.experiments.bench_timing import peak_rss_mib

TL = 30.0


def _row(inst, algo, mode, t, runtime, copy=1, status="optimal", n_evals=1, objective=10.0, **kw):
    return {"instance": inst, "size_category": "small", "algorithm": algo, "mode": mode, "copy": copy, "t": t,
            "runtime": runtime, "status": status, "n_evals": n_evals, "objective": objective, "feasible": True,
            "n_dropped": 0, "overload": 0.0, "path_set_time": 1.0, "lp_path_time": 0.5, **kw}


def _rows():
    rows = []
    for t in (1, 2):
        rows.append(_row("a", "milp", "alone", t, 1.0))
        for c, rt in ((1, 2.0), (2, 4.0), (3, 3.0)):  # loaded median 3.0 -> ratio 3
            rows.append(_row("a", "milp", "loaded", t, rt, copy=c))
        rows.append(_row("a", "ga", "alone", t, 30.0, status="time_limit", n_evals=1000, objective=10.0))
        for c in (1, 2, 3):  # loaded GA does MORE evaluations than alone
            rows.append(_row("a", "ga", "loaded", t, 30.0, copy=c, status="time_limit", n_evals=1500, objective=10.0))
    return rows


def test_paired_ratios_median_range_and_spread():
    pr = paired_ratios(_rows(), "runtime")[("a", "milp")]
    assert pr["n"] == 2 and pr["median"] == 3.0 and pr["min"] == pr["max"] == 3.0
    assert pr["spread"] == 2.0  # max/min between the copies: 4 / 2


def test_budget_bound_is_found_from_data():
    assert find_budget_bound(_rows(), TL) == {"ga"}


def test_group_note_follows_the_data_not_a_fixed_text():
    """GA evaluates more when loaded: the note must say 'nhiều', never 'ít' (the old hard-coded note did)."""
    notes = {(s["algorithm"], s["mode"]): s for s in group_notes(_rows(), TL, 2, {"ga"})}
    ga, milp = notes[("ga", "loaded")], notes[("milp", "loaded")]
    assert ga["ratio_metric"] == "n_evals" and math.isclose(ga["ratio_median"], 1.5)
    assert "nhiều lần gọi fitness hơn" in ga["note"] and "ít lần" not in ga["note"]
    assert milp["ratio_metric"] == "runtime" and "chậm hơn" in milp["note"] and "tối ưu ở mọi mẫu" in milp["note"]
    assert notes[("milp", "alone")]["ratio_metric"] == ""


def test_group_note_reports_time_limit_hits_overshoot_and_short_scenarios():
    rows = [_row("b", "milp", "alone", t, rt, status=st) for t, rt, st in ((1, 5.0, "optimal"), (2, 30.52, "time_limit"))]
    s = group_notes(rows, TL, 10, set())[0]
    assert "1/2 mẫu chạm time_limit" in s["note"] and "tối ưu ở mọi mẫu" not in s["note"]
    assert "vượt time_limit" in s["note"] and "chỉ 2/10 sự kiện" in s["note"]


def test_row_note():
    assert row_note(_row("a", "milp", "alone", 1, 1.0), TL, set()) == ""
    assert "chạm time_limit" in row_note(_row("a", "milp", "alone", 1, 30.1, status="time_limit"), TL, set())
    assert row_note(_row("a", "ga", "alone", 1, 30.1, status="time_limit"), TL, {"ga"}) == ""  # GA always stops there
    assert "vượt" in row_note(_row("a", "milp", "alone", 1, 30.6), TL, set())
    assert "n_dropped=3" in row_note(_row("a", "milp", "alone", 1, 1.0, n_dropped=3), TL, set())


def test_ratio_word_thresholds():
    assert ratio_word(1.05, "runtime") == "tương đương" and ratio_word(2.0, "runtime") == "chậm hơn"
    assert ratio_word(0.5, "n_evals") == "ít lần gọi fitness hơn"


def test_time_breakdown_counts_path_times_once_per_event():
    rows = [_row("a", "milp", "alone", t, 2.0) for t in (1, 2)] + [_row("a", "repair", "alone", t, 1.0) for t in (1, 2)]
    res = [{"instance": "a", "mode": "alone", "rows": rows, "wall": 20.0, "peak_rss_mib": 100.0}]
    b = time_breakdown(res)[0]
    assert b["solve"] == 6.0 and b["yen"] == 2.0 and b["lp"] == 1.0 and b["other"] == 11.0 and b["rss_max"] == 100.0


def test_peak_rss_is_positive():
    peak = peak_rss_mib()
    assert peak is not None and peak > 1.0


def test_thresholds_come_from_config():
    from src.experiments.bench_report import thresholds
    assert thresholds() == {"budget_frac": 0.95, "overshoot_tol": 0.25, "ratio_tol": 0.10}


def test_noise_ratios_and_verdict():
    a = [_row("a", "milp", "alone", t, rt) for t, rt in ((1, 1.0), (2, 2.0), (3, 4.0))]
    b = [_row("a", "milp", "alone", t, rt) for t, rt in ((1, 1.1), (2, 1.8), (3, 4.4))]
    nz = noise_ratios(a, b)[("a", "milp")]
    assert nz["n"] == 3 and math.isclose(nz["median"], 1.1) and math.isclose(nz["min"], 0.9) and math.isclose(nz["max"], 1.1)
    assert effect_vs_noise(3.0, 2.5, nz) == "tăng, rõ hơn nhiễu"
    assert effect_vs_noise(1.05, 1.2, nz) == "chưa phân biệt được với nhiễu"
    assert effect_vs_noise(0.3, 0.2, nz) == "giảm, rõ hơn nhiễu"
    assert effect_vs_noise(3.0, 1.0, nz) == "chưa phân biệt được với nhiễu"  # must beat noise against BOTH alone runs


def test_cut_cases_pairs_short_and_long_budget():
    short = [_row("a", "milp", "loaded", 2, 30.5, copy=c, status="time_limit", objective=110.0) for c in (1, 2)]
    short += [_row("a", "milp", "loaded", 1, 5.0, copy=1)]  # not cut: must not appear
    long = [_row("a", "milp", "loaded", 2, 90.0, copy=c, status="optimal", objective=100.0) for c in (1, 2)]
    out = cut_cases(short, long, "milp")
    assert len(out) == 1 and out[0]["t"] == 2 and out[0]["cut_short"] == 2 and out[0]["samples"] == 2
    assert out[0]["runtime_long"] == 90.0 and out[0]["status_long"] == "optimal=2" and out[0]["objective_long"] == 100.0


def test_load_events_roundtrip(tmp_path):
    from src.experiments.bench_report import ROW_FIELDS, write_csv
    r = {k: "" for k in ROW_FIELDS}
    r.update(_row("a", "milp", "alone", 3, 1.5), seed=0, n_flows=10)
    write_csv(tmp_path / "events.csv", ROW_FIELDS, [r])
    back = load_events(tmp_path / "events.csv")[0]
    assert back["t"] == 3 and back["runtime"] == 1.5 and back["feasible"] is True and back["copy"] == 1


def test_report_without_loaded_mode_and_ram(tmp_path):
    """An alone-only run with --skip-ram still renders and says so instead of showing empty tables."""
    rows = [_row("a", "milp", "alone", t, 1.0, size_category="small", copy=1) for t in (1, 2)]
    for r in rows:
        r["note"] = ""
    res = [{"instance": "a", "mode": "alone", "rows": rows, "wall": 5.0, "peak_rss_mib": 50.0}]
    render_report(tmp_path / "r.md", run_name="t", params={"x": 1}, machine={"CPU": "c"}, rows=rows,
                  summary=group_notes(rows, TL, 10, set()), breakdown=time_breakdown(res), ram_rows=[], time_limit=TL,
                  budget_bound=set(), algorithms=["milp"], instances=["a"], workers=7, wall_total=5.0,
                  skipped=["a, 7 bản sao: quá RAM"])
    text = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert "không có chế độ đầy tải" in text and "--skip-ram" in text and "**Không chạy:** a, 7 bản sao" in text


def test_run_copies_runs_simultaneous_processes():
    """Integration: 2 fresh processes run the same tiny scenario at once (B2 on polska) and return their rows."""
    from src.experiments.bench_timing import run_copies
    spec = {"dataset": "sndlib", "instance": "polska", "severity": "medium", "seed": 0, "algorithms": ["repair"],
            "time_limit": 1.0, "warmup": None, "barrier_timeout": 300.0}
    res = run_copies(spec, 2)
    assert sorted(r["copy"] for r in res) == [1, 2]
    assert all(len(r["rows"]) == 5 and r["wall"] > 0 and r["peak_rss_mib"] > 1 for r in res)
