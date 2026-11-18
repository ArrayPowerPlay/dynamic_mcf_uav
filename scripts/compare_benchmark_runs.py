"""Compare benchmark runs of scripts/benchmark_v13_v14.py: run-to-run noise, effect of 7 processes, long MILP budget.

Usage:
  python scripts/compare_benchmark_runs.py --baseline <run> --alone2 <run> [--long <run>] [--name comparison]

--baseline: a run with both modes (alone and loaded); --alone2: a second alone run with the same settings (noise);
--long: a run of one algorithm (MILP) with a longer time_limit, to see what the cut samples of the baseline became.
Writes results/benchmarks/<name>_<time>/comparison.md plus noise.csv and cut_cases.csv. Nothing is overwritten.
"""
from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.experiments.bench_report import (ALGO_NAMES, cut_cases, effect_vs_noise, find_budget_bound,  # noqa: E402
                                           fmt_time, load_events, noise_ratios, paired_ratios, write_csv)


def run_dir(arg: str) -> Path:
    """Resolve a run folder given absolute, relative to cwd, or relative to results/benchmarks."""
    for cand in (Path(arg), ROOT / arg, ROOT / "results" / "benchmarks" / arg):
        if (cand / "events.csv").is_file():
            return cand.resolve()
    sys.exit(f"{arg}: no events.csv found")


def time_limit_of(d: Path) -> float:
    """time_limit recorded in the run's run_meta.yaml."""
    return float(yaml.safe_load((d / "run_meta.yaml").read_text(encoding="utf-8"))["experiments_config"]["time_limit"])


def rel(d: Path) -> str:
    """Folder name relative to results/benchmarks (links in the report are relative)."""
    return d.name


def main() -> None:
    """Build the comparison report."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--alone2", required=True)
    ap.add_argument("--long")
    ap.add_argument("--name", default="comparison")
    args = ap.parse_args()
    d1, d2 = run_dir(args.baseline), run_dir(args.alone2)
    dl = run_dir(args.long) if args.long else None
    rows1, rows2 = load_events(d1 / "events.csv"), load_events(d2 / "events.csv")
    tl1 = time_limit_of(d1)
    bound = find_budget_bound(rows1, tl1)
    out = ROOT / "results" / "benchmarks" / f"{args.name}_{time.strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True, exist_ok=False)

    # --- 1. run-to-run noise: alone run 2 / alone run 1, paired by event
    keys = sorted({(r["instance"], r["algorithm"]) for r in rows1 if r["mode"] == "alone"})
    noise_rows, lines = [], []
    rows_v2 = [r for r in rows2 if r["mode"] == "alone"] + [r for r in rows1 if r["mode"] == "loaded"]
    for inst, algo in keys:
        metric = "n_evals" if algo in bound else "runtime"
        nz = noise_ratios(rows1, rows2, metric).get((inst, algo))
        if not nz:
            continue
        lo1 = paired_ratios(rows1, metric).get((inst, algo))
        lo2 = paired_ratios(rows_v2, metric).get((inst, algo))
        verdict = (effect_vs_noise(lo1["median"], lo2["median"], nz) if lo1 and lo2
                   else "không có chế độ đầy tải để so")
        noise_rows.append({"instance": inst, "algorithm": algo, "metric": metric, "n_events": nz["n"],
                           "noise_median": nz["median"], "noise_p25": nz["p25"], "noise_p75": nz["p75"],
                           "noise_min": nz["min"], "noise_max": nz["max"],
                           "loaded_vs_alone1": lo1["median"] if lo1 else "", "loaded_vs_alone2": lo2["median"] if lo2 else "",
                           "verdict": verdict})
        lines.append(f"| {inst} | {ALGO_NAMES.get(algo, algo)} | {metric} | ×{nz['median']:.2f} "
                     f"[{nz['p25']:.2f}–{nz['p75']:.2f}] ({nz['min']:.2f}–{nz['max']:.2f}) | "
                     f"{'×%.2f' % lo1['median'] if lo1 else 'n/a'} | {'×%.2f' % lo2['median'] if lo2 else 'n/a'} | "
                     f"{verdict} |")
    write_csv(out / "noise.csv", list(noise_rows[0]), noise_rows)
    noise_table = "\n".join(lines)

    # --- 2. long budget vs short budget
    long_text = "_Không có lần chạy ngân sách dài (`--long`)._"
    if dl:
        rows_l, tl_l = load_events(dl / "events.csv"), time_limit_of(dl)
        algos_l = sorted({r["algorithm"] for r in rows_l})
        cuts, parts = [], []
        for algo in algos_l:
            if algo in bound:
                continue
            for label, rows_s in (("baseline", rows1), ("alone2", rows2)):  # every 30 s run is a source of cut samples
                cuts += [{"source": label, "algorithm": algo, **c} for c in cut_cases(rows_s, rows_l, algo)]
        if cuts:
            write_csv(out / "cut_cases.csv", list(cuts[0]), cuts)
        crow = "\n".join(
            f"| {c['source']} | {c['instance']} | {c['mode']} | {c['t']} | {c['cut_short']}/{c['samples']} | "
            f"{fmt_time(c['runtime_short'])} | {fmt_time(c['runtime_long'])} | {c['status_long'] or 'n/a'} | "
            f"{c['objective_short']:.6g} | {c['objective_long']:.6g} | "
            f"{(c['objective_short'] - c['objective_long']) / c['objective_long']:+.3%} |" for c in cuts) \
            if cuts else ""
        stats = []
        for algo in algos_l:
            for inst in sorted({r["instance"] for r in rows_l}):
                for mode in ("alone", "loaded"):
                    rs = [r for r in rows_l if (r["algorithm"], r["instance"], r["mode"]) == (algo, inst, mode)]
                    if rs:
                        st = {}
                        for r in rs:
                            st[r["status"]] = st.get(r["status"], 0) + 1
                        stats.append(f"| {ALGO_NAMES.get(algo, algo)} | {inst} | {mode} | {len(rs)} | "
                                     f"{fmt_time(statistics.median(r['runtime'] for r in rs))} | "
                                     f"{fmt_time(max(r['runtime'] for r in rs))} | "
                                     f"{';'.join(f'{k}={v}' for k, v in sorted(st.items()))} |")
        pl = paired_ratios(rows_l, "runtime")
        ratio_lines = "\n".join(f"| {ALGO_NAMES.get(a, a)} | {i} | ×{v['median']:.2f} [{v['min']:.2f}–{v['max']:.2f}] | "
                                f"×{v['spread']:.2f} |" for (i, a), v in sorted(pl.items()))
        long_text = f"""Lần chạy dài: [{rel(dl)}](../{rel(dl)}/report.md), `time_limit` = {tl_l:.0f} s (baseline: {tl1:.0f} s).
Dưới đây là các mẫu **chạm time_limit ở các lần chạy 30 s** (baseline và alone lần hai) và kết quả của cùng sự kiện
và cùng chế độ ở lần chạy dài (trung vị theo bản sao).
Mỗi lần chạy là một mẫu độc lập (HiGHS không hoàn toàn lặp lại giữa hai lần), nên so cùng sự kiện chỉ mang tính tham khảo.
`Objective` là objective của `evaluate`, gồm cả phạt churn so với lời giải cũ của chính MILP mà MILP từ đầu không tối ưu:
chênh lệch nhỏ (vài %) có thể do churn; chỉ chênh lớn mới phản ánh chất lượng nghiệm bị cắt.

| Lần chạy 30 s | Mạng | Chế độ | Sự kiện | Mẫu bị cắt | Runtime 30 s | Runtime dài | Trạng thái dài | Objective 30 s | Objective dài | Objective 30 s cao hơn |
|:---|:---|:---|:---:|:---:|---:|---:|:---|---:|---:|---:|
{crow or '| (không có mẫu nào chạm time_limit ở các lần chạy 30 s) | | | | | | | | | | |'}

**Thời gian MILP khi không bị cắt (ngân sách dài):**

| Thuật toán | Mạng | Chế độ | Số mẫu | Trung vị | Max | Trạng thái |
|:---|:---|:---|:---:|---:|---:|:---|
{chr(10).join(stats)}

**Đầy tải / alone ở ngân sách dài (ghép theo sự kiện):**

| Thuật toán | Mạng | Tỉ lệ trung vị [min–max] | Lệch giữa các bản sao |
|:---|:---|:---:|:---:|
{ratio_lines or '| (không có chế độ đầy tải) | | | |'}
"""

    content = f"""# So sánh các lần chạy benchmark

Tạo bởi `scripts/compare_benchmark_runs.py`; mọi số được tính từ các `events.csv` dưới đây.

| Vai trò | Thư mục | time_limit |
|:---|:---|---:|
| baseline (alone + đầy tải) | [{rel(d1)}](../{rel(d1)}/report.md) | {tl1:.0f} s |
| alone lần hai (đo nhiễu nền) | [{rel(d2)}](../{rel(d2)}/report.md) | {time_limit_of(d2):.0f} s |
{f"| ngân sách dài | [{rel(dl)}](../{rel(dl)}/report.md) | {tl_l:.0f} s |" if dl else ""}

## 1. Nhiễu nền giữa hai lần alone và hiệu ứng của 7 tiến trình

*Nhiễu nền* = tỉ lệ alone lần hai / alone lần một của cùng sự kiện: trung vị [p25–p75] (min–max). B2 và MILP so
`runtime`; GA dùng hết ngân sách nên so `n_evals`. *Đầy tải / alone* lấy lần alone thứ nhất rồi lần alone thứ hai làm
mốc. Hiệu ứng chỉ gọi là "rõ hơn nhiễu" khi vượt khoảng [p25, p75] của nhiễu ở **cả hai** mốc (và lệch khỏi 1).

| Mạng | Thuật toán | Chỉ số | Nhiễu nền (lần 2 / lần 1) | Đầy tải / alone 1 | Đầy tải / alone 2 | Kết luận |
|:---|:---|:---|:---:|:---:|:---:|:---|
{noise_table}

## 2. Ngân sách dài so với ngân sách ngắn

{long_text}
"""
    (out / "comparison.md").write_text(content, encoding="utf-8")
    print(f"Done: {out}")


if __name__ == "__main__":
    main()
