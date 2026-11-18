"""Analysis and report of the V13/V14 timing benchmark (rows made by bench_timing.py).

Every number and every sentence of the report is computed from the rows: ratios are paired per (instance, algorithm,
event) between the single run ("alone") and the copies run at the same time ("loaded"); notes come from rules over the
data (status, overshoot, ratio direction), never from fixed text about results. Only the "limits" section is static,
and it states properties of the design, not results.
"""
from __future__ import annotations

import csv
import statistics
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..core.utils import load_config
from .run import FIELDS

ROW_FIELDS = FIELDS + ["mode", "copy", "size_category", "note"]
SUMMARY_FIELDS = ["instance", "size_category", "algorithm", "mode", "n_events", "n_samples", "runtime_mean",
                  "runtime_median", "runtime_max", "n_evals_median", "status_counts", "ratio_metric",
                  "ratio_median", "ratio_min", "ratio_max", "copy_spread", "note"]
NL = chr(10)  # newline for f-string expressions
ALGO_NAMES = {"repair": "B2 (repair)", "milp": "MILP", "ga_scratch": "B3 (GA)"}
NUMERIC = ("t", "copy", "objective", "runtime", "path_set_time", "lp_path_time", "n_evals", "n_dropped", "overload",
           "n_flows")  # columns of events.csv converted back to numbers by load_events


@lru_cache(maxsize=1)
def thresholds() -> dict[str, float]:
    """Thresholds of the automatic notes: the `report` section of configs/benchmark.yaml."""
    return {k: float(v) for k, v in load_config("configs/benchmark.yaml")["report"].items()}


def fmt_time(seconds: float) -> str:
    """Seconds as ms below 0.1 s, else as s."""
    return f"{seconds * 1000:.2f} ms" if seconds < 0.1 else f"{seconds:.3f} s"


def find_budget_bound(rows: list[dict], time_limit: float) -> set[str]:
    """Algorithms whose median alone runtime reaches budget_frac * time_limit (they use the whole budget: GA)."""
    by_algo: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["mode"] == "alone":
            by_algo[r["algorithm"]].append(r["runtime"])
    return {a for a, v in by_algo.items() if v and statistics.median(v) >= thresholds()['budget_frac'] * time_limit}


def paired_ratios(rows: list[dict], metric: str) -> dict[tuple[str, str], dict[str, float]]:
    """Per (instance, algorithm): loaded/alone ratio of `metric`, paired by event.

    The loaded value of an event is the median over the copies; `spread` is the median over events of
    max/min between the copies (noise between identical runs). Events without a positive alone value are skipped.
    """
    alone = {(r["instance"], r["algorithm"], r["t"]): r[metric] for r in rows if r["mode"] == "alone"}
    loaded: dict[tuple, list[float]] = defaultdict(list)
    for r in rows:
        if r["mode"] == "loaded":
            loaded[(r["instance"], r["algorithm"], r["t"])].append(r[metric])
    ratios: dict[tuple, list[float]] = defaultdict(list)
    spreads: dict[tuple, list[float]] = defaultdict(list)
    for key, vals in loaded.items():
        a = alone.get(key)
        if a is None or a <= 0 or not vals:
            continue
        ratios[key[:2]].append(statistics.median(vals) / a)
        if min(vals) > 0:
            spreads[key[:2]].append(max(vals) / min(vals))
    return {k: {"n": len(v), "median": statistics.median(v), "min": min(v), "max": max(v),
                "spread": statistics.median(spreads[k]) if spreads[k] else float("nan")}
            for k, v in ratios.items()}


def ratio_word(ratio: float, metric: str) -> str:
    """Direction of a loaded/alone ratio in words; threshold `ratio_tol` (runtime up = slower, n_evals up = more)."""
    words = {"runtime": ("nhanh hơn", "chậm hơn"), "n_evals": ("ít lần gọi fitness hơn", "nhiều lần gọi fitness hơn"),
             "objective": ("objective tốt hơn", "objective tệ hơn")}
    lo, hi = words[metric]
    return lo if ratio < 1 - thresholds()['ratio_tol'] else hi if ratio > 1 + thresholds()['ratio_tol'] else "tương đương"


def row_note(r: dict, time_limit: float, budget_bound: set[str]) -> str:
    """Rule-based note of one row: time_limit hit, budget overshoot, not fully feasible."""
    notes = []
    if r["status"] == "time_limit" and r["algorithm"] not in budget_bound:
        notes.append("chạm time_limit, chưa chứng minh tối ưu")
    if r["runtime"] > time_limit + thresholds()['overshoot_tol']:
        notes.append(f"runtime {r['runtime']:.2f} s vượt time_limit {time_limit:.0f} s")
    if not r["feasible"] or r["n_dropped"] > 0:
        notes.append(f"không khả thi hoàn toàn (n_dropped={r['n_dropped']}, overload={r['overload']:.3g})")
    return "; ".join(notes)


def group_notes(rows: list[dict], time_limit: float, max_events: int, budget_bound: set[str]
                ) -> list[dict[str, Any]]:
    """One summary row per (instance, algorithm, mode) with statistics and a rule-based note."""
    runtime_ratio = paired_ratios(rows, "runtime")
    evals_ratio = paired_ratios(rows, "n_evals")
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["instance"], r["size_category"], r["algorithm"], r["mode"])].append(r)
    out = []
    for (inst, size, algo, mode), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2], kv[0][3])):
        rts = [r["runtime"] for r in rs]
        statuses = Counter(r["status"] for r in rs)
        n_ev = len({r["t"] for r in rs})
        bound = algo in budget_bound
        metric = "n_evals" if bound else "runtime"
        pr = (evals_ratio if bound else runtime_ratio).get((inst, algo)) if mode == "loaded" else None
        notes = []
        if bound:
            notes.append(f"dùng hết ngân sách {time_limit:.0f} s mỗi sự kiện (dừng theo time_limit)")
        elif statuses.get("time_limit"):
            notes.append(f"{statuses['time_limit']}/{len(rs)} mẫu chạm time_limit (chưa chứng minh tối ưu)")
        elif "optimal" in statuses and len(statuses) == 1:
            notes.append("tối ưu ở mọi mẫu")
        if max(rts) > time_limit + thresholds()['overshoot_tol']:
            notes.append(f"max {max(rts):.2f} s vượt time_limit {time_limit:.0f} s")
        if n_ev < max_events:
            notes.append(f"chỉ {n_ev}/{max_events} sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1)")
        if pr:
            notes.append(f"{metric} đầy tải/alone: trung vị ×{pr['median']:.2f} [{pr['min']:.2f}–{pr['max']:.2f}] "
                         f"({ratio_word(pr['median'], metric)})")
        out.append({"instance": inst, "size_category": size, "algorithm": algo, "mode": mode, "n_events": n_ev,
                    "n_samples": len(rs), "runtime_mean": statistics.mean(rts), "runtime_median": statistics.median(rts),
                    "runtime_max": max(rts), "n_evals_median": statistics.median(r["n_evals"] for r in rs),
                    "status_counts": ";".join(f"{k}={v}" for k, v in sorted(statuses.items())),
                    "ratio_metric": metric if pr else "", "ratio_median": pr["median"] if pr else "",
                    "ratio_min": pr["min"] if pr else "", "ratio_max": pr["max"] if pr else "",
                    "copy_spread": pr["spread"] if pr else "", "note": "; ".join(notes)})
    return out


def time_breakdown(results: list[dict]) -> list[dict[str, Any]]:
    """Machine seconds per scenario run, split into algorithm time and the rest (median over the copies).

    `results` are worker results (rows, wall, peak_rss_mib, mode, instance). path_set_time and lp_path_time are logged
    once per event (the same for all algorithms), so they are counted once per t. `other` = wall - the three sums
    (evaluate, loading S_0, rebuilding the instance, replaying events).
    """
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for res in results:
        groups[(res["instance"], res["mode"])].append(res)
    out = []
    for (inst, mode), rs in groups.items():
        cols: dict[str, list[float]] = defaultdict(list)
        for res in rs:
            rows = res["rows"]
            solve = sum(r["runtime"] for r in rows)
            yen = sum({r["t"]: r["path_set_time"] for r in rows}.values())
            lp = sum({r["t"]: r["lp_path_time"] for r in rows}.values())
            for k, v in (("solve", solve), ("yen", yen), ("lp", lp), ("other", res["wall"] - solve - yen - lp),
                         ("wall", res["wall"]), ("rss", res["peak_rss_mib"] or float("nan"))):
                cols[k].append(v)
        out.append({"instance": inst, "mode": mode, "copies": len(rs),
                    **{k: statistics.median(v) for k, v in cols.items()}, "rss_max": max(cols["rss"])})
    return out


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """Write rows as CSV; refuses to overwrite an existing file."""
    if path.exists():
        raise FileExistsError(f"{path} already exists (results are never overwritten)")
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _paired_table(rows: list[dict], budget_bound: set[str], algorithms: list[str], instances: list[str]) -> str:
    """Markdown table of the paired alone vs loaded comparison (V14a)."""
    metrics = {"runtime": paired_ratios(rows, "runtime"), "n_evals": paired_ratios(rows, "n_evals"),
               "objective": paired_ratios(rows, "objective")}

    def med(inst: str, algo: str, mode: str, metric: str) -> float:
        """Median of `metric` over all rows of (instance, algorithm, mode)."""
        return statistics.median(r[metric] for r in rows
                                 if (r["instance"], r["algorithm"], r["mode"]) == (inst, algo, mode))

    lines = [("| Mạng | Thuật toán | Chỉ số | Alone (trung vị) | Đầy tải (trung vị, mọi bản sao) | "
             "Tỉ lệ theo cặp: trung vị [min–max] | Lệch giữa các bản sao (max/min) | Nhận xét |"),
             "|:---|:---|:---|---:|---:|:---:|:---:|:---|"]
    for inst in instances:
        for algo in algorithms:
            for metric in (("n_evals", "objective") if algo in budget_bound else ("runtime",)):
                pr = metrics[metric].get((inst, algo))
                if not pr:
                    continue
                a, b = med(inst, algo, "alone", metric), med(inst, algo, "loaded", metric)
                fmt = fmt_time if metric == "runtime" else (lambda x: f"{x:,.1f}")
                lines.append(f"| {inst} | {ALGO_NAMES.get(algo, algo)} | {metric} | {fmt(a)} | {fmt(b)} | "
                             f"×{pr['median']:.2f} [{pr['min']:.2f}–{pr['max']:.2f}] | ×{pr['spread']:.2f} | "
                             f"{ratio_word(pr['median'], metric)} |")
    return "\n".join(lines)


def render_report(path: Path, *, run_name: str, params: dict[str, Any], machine: dict[str, Any], rows: list[dict],
                  summary: list[dict], breakdown: list[dict], ram_rows: list[dict], time_limit: float,
                  budget_bound: set[str], algorithms: list[str], instances: list[str], workers: int,
                  wall_total: float, skipped: list[str] | None = None) -> None:
    """Write the Markdown report: parameters, per-group table with notes, V14a pairs, machine time, V14b RAM.

    `skipped` lists the simultaneous runs that were not made (RAM guard); they are named in the limits section.
    """
    has_loaded = any(r["mode"] == "loaded" for r in rows)
    paired = (_paired_table(rows, budget_bound, algorithms, instances) if has_loaded
              else "_Lần chạy này không có chế độ đầy tải (xem `--modes`), nên không có so sánh ghép cặp._")
    skipped_text = "".join(f"- **Không chạy:** {line}{NL}" for line in (skipped or []))
    ptable = "\n".join(f"| {k} | {v} |" for k, v in params.items())
    mtable = "\n".join(f"| {k} | {v if v is not None else 'không đọc được'} |" for k, v in machine.items())
    stable = "\n".join(
        f"| **{s['instance']}** *({s['size_category']})* | {ALGO_NAMES.get(s['algorithm'], s['algorithm'])} | "
        f"{'alone' if s['mode'] == 'alone' else f'{workers} bản sao'} | {s['n_events']} | {fmt_time(s['runtime_mean'])} | "
        f"{fmt_time(s['runtime_median'])} | {fmt_time(s['runtime_max'])} | {s['status_counts']} | {s['note']} |"
        for s in summary)
    btable = "\n".join(
        f"| {b['instance']} | {'alone' if b['mode'] == 'alone' else f'{workers} bản sao'} | {fmt_time(b['solve'])} | "
        f"{fmt_time(b['yen'])} | {fmt_time(b['lp'])} | {fmt_time(b['other'])} | {fmt_time(b['wall'])} | "
        f"{b['rss_max']:.0f} |" for b in breakdown)
    ram_lines = [("| Thuật toán | Mạng | K (số luồng) | RAM peak của 1 tiến trình (MiB) | "
                 f"{workers} × peak (GiB) | RAM máy (GiB) | Ghi chú |"), "|:---|:---|---:|---:|---:|---:|:---|"]
    total_gib = machine.get("RAM tổng (GiB)")
    for rr in ram_rows:
        peak = rr["peak_rss_mib"]
        ram_lines.append(f"| {ALGO_NAMES.get(rr['algorithm'], rr['algorithm'])} | {rr['instance']} | {rr['n_flows']} | "
                         f"{'n/a' if peak is None else f'{peak:.0f}'} | "
                         f"{'n/a' if peak is None else f'{workers * peak / 1024:.2f}'} | "
                         f"{'n/a' if total_gib is None else total_gib} | {rr['note']} |")
    ram_block = (NL.join(ram_lines) if ram_rows else "_Lần chạy này không đo RAM riêng (`--skip-ram`); đỉnh bộ nhớ "
                 "của từng lần chạy nằm ở cột `RSS max` của mục 4._")
    content = f"""# Benchmark V13/V14 — {run_name}

Đo giờ máy của {", ".join(ALGO_NAMES.get(a, a) for a in algorithms)} trên {len(instances)} mạng ({", ".join(instances)}),
1 seed. Mỗi lần chạy gọi `run_scenario` của `src/experiments/run.py` (Yen + đường LP của D37, đường cũ chỉ cho
thuật toán dùng lời giải cũ, D32) với `time_limit` ghi ở mục 1. Mọi số và nhận xét dưới đây được tính từ dữ liệu
của lần chạy này.

- **Từng sự kiện (có cột `note`):** [events.csv](events.csv) · **Tóm tắt theo nhóm:** [summary.csv](summary.csv)
- **Tổng thời gian chạy script:** {wall_total:.0f} s

## 1. Thông số chạy

| Tham số | Giá trị |
|:---|:---|
{ptable}

**Máy đo**

| | |
|:---|:---|
{mtable}

## 2. Kết quả theo (mạng, thuật toán, chế độ)

Chế độ *alone*: 1 tiến trình duy nhất. Chế độ *{workers} bản sao*: {workers} tiến trình chạy **cùng một kịch bản**
cùng lúc (bắt đầu đồng thời, nên cả {workers} đều bận suốt lúc đo); thống kê gộp mọi bản sao. Thời gian là `runtime`
của `solve()` (giây/sự kiện), chưa gồm thời gian dựng tập đường (xem mục 4).

| Mạng (cỡ) | Thuật toán | Chế độ | Số sự kiện | TB/sự kiện | Trung vị | Max | Trạng thái | Ghi chú |
|:---|:---|:---|:---:|---:|---:|---:|:---|:---|
{stable}

## 3. V14(a): một mình so với đầy tải ({workers} tiến trình)

Tỉ lệ ghép theo cặp (mạng, thuật toán, sự kiện): giá trị đầy tải của một sự kiện là trung vị của {workers} bản sao
chia cho giá trị alone của cùng sự kiện. B2 và MILP so thời gian giải. GA dùng hết `time_limit` nên `runtime` không
so được: so số lần gọi fitness (`n_evals`, chỉ là chỉ báo, phụ thuộc cache và nội dung sự kiện) và `objective`.

{paired}

## 4. Giờ máy của một kịch bản (trung vị theo bản sao)

Giây mỗi kịch bản (tổng các thuật toán của lần chạy). `Dựng đường Yen` và `Đường LP` là `path_set_time`, `lp_path_time`, nằm ngoài
`runtime` (D24). `Còn lại` = tổng thời gian trừ ba cột kia (evaluate, nạp S₀, dựng instance, phát lại sự kiện).
`RSS max` là đỉnh bộ nhớ (peak working set) lớn nhất của một tiến trình trong nhóm đó.

| Mạng | Chế độ | Σ solve | Dựng đường Yen | Đường LP | Còn lại | Tổng | RSS max (MiB) |
|:---|:---|---:|---:|---:|---:|---:|---:|
{btable}

## 5. V14(b): RAM trên mạng lớn

Mỗi thuật toán chạy trong một tiến trình mới, đủ số sự kiện và `time_limit`; số đo là peak working set của cả tiến
trình (gồm Python, thư viện, S₀, tập đường), không phải chỉ heap Python.

{ram_block}

## 6. Giới hạn của phép đo

- Một seed; mỗi chế độ của mỗi mạng chỉ chạy một lần trong thư mục này. Độ nhiễu giữa hai lần chạy alone nằm ở
  `comparison.md` (`scripts/compare_benchmark_runs.py`); cột "lệch giữa các bản sao" chỉ cho thấy độ nhiễu giữa
  {workers} bản sao chạy cùng lúc.
- {workers} bản sao cùng một kịch bản có cùng mẫu truy cập bộ nhớ nên tranh chấp cache/băng thông có thể nặng hơn khi
  {workers} kịch bản khác nhau; số trên không tự suy ra được cho máy có CPU hay số lõi khác (xem bảng máy đo).
- Mọi tiến trình chạy một lượt khởi động (cùng `run_scenario`, ngân sách ngắn, mạng nhỏ nhất) trước khi đo, nên thời
  gian khởi động tiến trình và cache lạnh không nằm trong số đo.
- Mỗi tiến trình bị ép 1 luồng BLAS/OpenMP (D38); số luồng HiGHS lấy từ `configs/milp.yaml` (mục 1).
{skipped_text}"""
    path.write_text(content, encoding="utf-8")


def load_events(path: Path) -> list[dict]:
    """Read an events.csv written by a benchmark run; numeric columns become floats (t, copy and counts stay ints)."""
    with Path(path).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in NUMERIC:
            r[k] = float(r[k])
        for k in ("t", "copy", "n_evals", "n_dropped", "n_flows"):
            r[k] = int(r[k])
        r["feasible"] = r["feasible"] == "True"
    return rows


def noise_ratios(rows_a: list[dict], rows_b: list[dict], metric: str = "runtime"
                 ) -> dict[tuple[str, str], dict[str, float]]:
    """Run-to-run noise: per (instance, algorithm), ratio B/A of `metric` over the alone rows, paired by event.

    Gives the median, the quartiles (p25, p75) and min/max of the event-level ratios. The loaded/alone effect is
    called clear only if it lies outside [p25, p75] against both alone runs (see `effect_vs_noise`).
    """
    a = {(r["instance"], r["algorithm"], r["t"]): r[metric] for r in rows_a if r["mode"] == "alone"}
    out: dict[tuple, list[float]] = defaultdict(list)
    for r in rows_b:
        key = (r["instance"], r["algorithm"], r["t"])
        if r["mode"] == "alone" and a.get(key, 0) > 0:
            out[key[:2]].append(r[metric] / a[key])
    res = {}
    for k, v in out.items():
        q = statistics.quantiles(v, n=4, method="inclusive") if len(v) >= 2 else [v[0]] * 3
        res[k] = {"n": len(v), "median": statistics.median(v), "p25": q[0], "p75": q[2], "min": min(v), "max": max(v)}
    return res


def effect_vs_noise(ratio_vs_a: float, ratio_vs_b: float, noise: dict[str, float]) -> str:
    """Whether a loaded/alone ratio is clear against run-to-run noise, using both alone runs as the reference.

    Clear if the ratio is above 1 and above p75 of the noise against both alone runs (increase), or below 1 and
    below p25 against both (decrease); otherwise it cannot be told apart from noise.
    """
    lo, hi = min(ratio_vs_a, ratio_vs_b), max(ratio_vs_a, ratio_vs_b)
    if lo > 1 and lo > noise["p75"]:
        return "tăng, rõ hơn nhiễu"
    if hi < 1 and hi < noise["p25"]:
        return "giảm, rõ hơn nhiễu"
    return "chưa phân biệt được với nhiễu"


def cut_cases(rows_short: list[dict], rows_long: list[dict], algorithm: str) -> list[dict[str, Any]]:
    """Samples of `algorithm` that stopped at the short budget (status time_limit) and what the long budget gave.

    One entry per (instance, mode, event t) with at least one time_limit sample in `rows_short`: how many samples were
    cut, and the median runtime, status and objective of the same event/mode in `rows_long` (median over its copies).
    """
    def pick(rows: list[dict]) -> dict[tuple, list[dict]]:
        """Rows of `algorithm` grouped by (instance, mode, event t)."""
        out: dict[tuple, list[dict]] = defaultdict(list)
        for r in rows:
            if r["algorithm"] == algorithm:
                out[(r["instance"], r["mode"], r["t"])].append(r)
        return out
    short, long = pick(rows_short), pick(rows_long)
    res = []
    for key, rs in sorted(short.items()):
        n_cut = sum(r["status"] == "time_limit" for r in rs)
        if not n_cut:
            continue
        lg = long.get(key, [])
        res.append({"instance": key[0], "mode": key[1], "t": key[2], "samples": len(rs), "cut_short": n_cut,
                    "runtime_short": statistics.median(r["runtime"] for r in rs),
                    "objective_short": statistics.median(r["objective"] for r in rs),
                    "samples_long": len(lg),
                    "runtime_long": statistics.median(r["runtime"] for r in lg) if lg else float("nan"),
                    "status_long": ";".join(f"{k}={v}" for k, v in sorted(Counter(r["status"] for r in lg).items())),
                    "objective_long": statistics.median(r["objective"] for r in lg) if lg else float("nan")})
    return res
