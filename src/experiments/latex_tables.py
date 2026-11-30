"""LaTeX tables of the main and sensitivity analyses (booktabs, decimal comma), written by scripts/analyze_results.py.

Built only from the rows report.py already writes to CSV, so the paper tables and the CSVs never disagree:
  - descriptive_table: per algorithm, Mean Gap (overall and per severity), P90 Gap, FFR, churn rate, mean runtime;
  - pairwise_table: proposed vs every baseline per tested metric, median d with bootstrap CI, W/T/L, Holm p,
    rank-biserial r; Friedman p in the caption;
  - sensitivity_table: Gap at the base variant and ΔGap of every other variant, * when the bootstrap CI excludes 0.
  - ablation_table: per tested metric, the mean over networks of every WIR-GA variant and its paired difference to the
    full method (median d with bootstrap CI, W/T/L, Holm p).
Every caption says how many seeds were used; fewer than planned puts "Bản tạm" (provisional) in front, so a table
made from partial data cannot pass as final. Labels (B2, WIR-GA, ...) come from configs/stats.yaml `labels`.
"""
from __future__ import annotations

import json
import math
from collections.abc import Iterable
from typing import Any

SEVERITY_VI = {"light": "nhẹ", "medium": "vừa", "heavy": "nặng"}
METRIC_VI = {"gap": ("Gap", "điểm \\%"), "churn_rate": ("Churn", "điểm \\%"), "t_feas_cap": ("$T_{\\mathrm{feas}}$", "s")}
PARAM_TEX = {"rho": "$\\rho$", "lam_mult": "$\\lambda/\\bar c$", "k_paths": "$\\kappa_{\\mathrm{p}}$"}


def tex_num(x: float | None, nd: int = 2, sign: bool = False) -> str:
    """Number in math mode with a decimal comma and thin-space thousands; '--' for None/nan.

    A value that rounds to zero never gets a minus sign (float noise such as -1e-13); `sign` adds '+' to positives.
    """
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    body = f"{abs(x):,.{nd}f}".replace(",", "\\,").replace(".", "{,}")
    nonzero = round(abs(x), nd) > 0
    lead = "-" if x < 0 and nonzero else ("+" if sign and x > 0 and nonzero else "")
    return f"${lead}{body}$"


def tex_p(p: float, floor: float = 1e-4) -> str:
    """p-value: '$<10^{-4}$' below `floor`, else three decimals."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "--"
    return "$<10^{-4}$" if p < floor else tex_num(p, 3)


def data_note(seeds: Iterable[int], planned: int, partial: bool = False, unit: str = "seed") -> tuple[str, bool]:
    """('8/20 seed: 4--7, 16--19', provisional?) for a caption; runs of consecutive seeds are joined with '--'.

    Provisional when fewer seeds than planned, or when `partial` (scenarios dropped by --partial)."""
    s = sorted({int(x) for x in seeds})
    runs, start = [], None
    for i, x in enumerate(s):
        if start is None:
            start = x
        if i + 1 == len(s) or s[i + 1] != x + 1:
            runs.append(f"${start}$" if start == x else f"${start}$--${x}$")
            start = None
    return f"${len(s)}/{planned}$ {unit}: " + ", ".join(runs), len(s) < planned or partial


def _caption(text: str, note: str, provisional: bool) -> str:
    head = "\\textbf{Bản tạm} " if provisional else ""
    return f"\\caption{{{head}({note}). {text}}}"


def descriptive_table(overall: list[dict], by_severity: list[dict], algorithms: list[str], labels: dict[str, str],
                      seeds: Iterable[int], planned: int, partial: bool = False, label: str = "tab:main-desc") -> str:
    """Per algorithm: Mean Gap overall and per severity, P90 Gap, FFR, churn rate, mean runtime (event level)."""
    sevs = [s for s in ("light", "medium", "heavy") if any(r.get("severity") == s for r in by_severity)]
    note, prov = data_note(seeds, planned, partial)
    n_ev = {r["algorithm"]: r["n_events"] for r in overall}
    lines = ["\\begin{table}[t]", "\\centering",
             _caption("Mô tả theo sự kiện. Gap (\\%) so với cận dưới LP, không gồm phạt đổi đường; FFR: \\% sự kiện có "
                      "lời giải khả thi đầy đủ; churn: \\% luồng đổi đường; thời gian: trung bình mỗi sự kiện (s). "
                      f"Mỗi thuật toán {tex_num(float(max(n_ev.values(), default=0)), 0)} sự kiện.", note, prov),
             f"\\label{{{label}}}", "\\small", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}l" + "r" * (2 + len(sevs)) + "rrr@{}}", "\\toprule",
             f" & \\multicolumn{{{2 + len(sevs)}}}{{c}}{{Gap (\\%)}} & & & \\\\",
             f"\\cmidrule(lr){{2-{3 + len(sevs)}}}",
             "Thuật toán & TB & P90 & " + " & ".join(f"TB {SEVERITY_VI[s]}" for s in sevs)
             + " & FFR (\\%) & Churn (\\%) & Thời gian (s) \\\\", "\\midrule"]
    by = {(r["algorithm"], r.get("severity")): r for r in by_severity}
    for a in algorithms:
        r = next((x for x in overall if x["algorithm"] == a), None)
        if r is None:
            continue
        sev_cells = " & ".join(tex_num(by[(a, s)]["mean_gap"]) if (a, s) in by else "--" for s in sevs)
        lines.append(f"{labels.get(a, a)} & {tex_num(r['mean_gap'])} & {tex_num(r['p90_gap'])} & {sev_cells} & "
                     f"{tex_num(r['ffr'], 1)} & {tex_num(r['churn_rate'])} & {tex_num(r['mean_runtime'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def pairwise_table(friedman: list[dict], pairs: list[dict], proposed: str, baselines: list[str],
                   labels: dict[str, str], seeds: Iterable[int], planned: int, alpha: float,
                   partial: bool = False, label: str = "tab:stat-main") -> str:
    """Proposed vs each baseline, one block of rows per tested metric (STATISTICAL_TESTING_PLAN.md)."""
    note, prov = data_note(seeds, planned, partial)
    pl = labels.get(proposed, proposed)
    n_blocks = max((int(f["n_blocks"]) for f in friedman), default=0)
    fr = "; ".join(f"{METRIC_VI.get(f['metric'], (f['metric'],))[0]} {tex_p(float(f['p_perm']))}" for f in friedman)
    text = (f"${n_blocks}$ mạng. {pl} so với từng baseline. $\\tilde d$: trung vị $d_b$ (âm là {pl} tốt hơn) kèm CI "
            f"bootstrap $95\\%$; T/H/B: số mạng {pl} thắng / hòa / thua; $p_{{\\mathrm{{Holm}}}}$: Wilcoxon (hoán vị) "
            f"hiệu chỉnh Holm trong từng chỉ số; $r$: rank-biserial; $^{{*}}$: $p_{{\\mathrm{{Holm}}}}<{tex_num(alpha, 2)[1:-1]}$ "
            f"và Friedman đạt. Friedman (p hoán vị): {fr}.")
    lines = ["\\begin{table}[t]", "\\centering", _caption(text, note, prov), f"\\label{{{label}}}", "\\small",
             "\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
             "Chỉ số & Baseline & $\\tilde d$ [CI $95\\%$] & T/H/B & $p_{\\mathrm{Holm}}$ & $r$ \\\\", "\\midrule"]
    metrics = [f["metric"] for f in friedman]
    for i, m in enumerate(metrics):
        name, unit = METRIC_VI.get(m, (m, ""))
        first = True
        for b in baselines:
            r = next((p for p in pairs if p["metric"] == m and p["baseline"] == b), None)
            if r is None:
                continue
            head = f"{name} ({unit})" if first else ""
            first = False
            star = "$^{*}$" if r.get("significant") in (True, "True") else ""
            d = (f"{tex_num(float(r['median_d']), sign=True)} [{tex_num(float(r['ci_lo']))}; "
                 f"{tex_num(float(r['ci_hi']))}]")
            lines.append(f"{head} & {labels.get(b, b)} & {d} & ${r['wins']}/{r['ties']}/{r['losses']}$ & "
                         f"{tex_p(float(r['holm_p']))}{star} & {tex_num(float(r['rank_biserial']), sign=True)} \\\\")
        if i + 1 < len(metrics):
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def _params(row: dict[str, Any]) -> dict[str, Any]:
    vp = row.get("variant_params") or "{}"
    return json.loads(vp) if isinstance(vp, str) else dict(vp)


def sensitivity_table(sens: list[dict], base_variant: str, algorithms: list[str], labels: dict[str, str],
                      seeds: Iterable[int], planned: int, partial: bool = False, metric: str = "gap",
                      label: str = "tab:sens") -> str:
    """Base value of `metric` and Δ of every one-factor variant; * when the bootstrap CI of Δ excludes 0."""
    base_rows = [r for r in sens if r["variant"] == base_variant]
    if not base_rows:
        raise ValueError(f"base variant {base_variant!r} not in the sensitivity rows")
    base = _params(base_rows[0])
    cols: list[tuple[str, Any, str]] = []                       # (parameter, value, variant)
    for v in sorted({r["variant"] for r in sens} - {base_variant}):
        p = _params(next(r for r in sens if r["variant"] == v))
        changed = [k for k in p if p[k] != base.get(k)]
        if len(changed) == 1:
            cols.append((changed[0], p[changed[0]], v))
    order = list(PARAM_TEX) + sorted({c[0] for c in cols} - set(PARAM_TEX))
    cols.sort(key=lambda c: (order.index(c[0]), float(c[1])))
    groups = [(k, [c for c in cols if c[0] == k]) for k in order if any(c[0] == k for c in cols)]
    note, prov = data_note(seeds, planned, partial)
    name = METRIC_VI.get(metric, (metric,))[0]
    text = (f"{name} trung bình (\\%) ở biến thể gốc và $\\Delta${name} (điểm \\%) khi đổi một tham số, trung bình theo "
            "mạng; $^{*}$: CI $95\\%$ bootstrap theo mạng không chứa $0$.")
    spec = "@{}lr" + "r" * len(cols) + "@{}"
    head1 = " & Gốc & " + " & ".join(f"\\multicolumn{{{len(cs)}}}{{c}}{{{PARAM_TEX.get(k, k)}}}" for k, cs in groups)
    rules, col = [], 3
    for i, (_, cs) in enumerate(groups):
        rules.append(f"\\cmidrule({'lr' if i + 1 < len(groups) else 'l'}){{{col}-{col + len(cs) - 1}}}")
        col += len(cs)
    head2 = f"Thuật toán & {name} & " + " & ".join(tex_num(float(c[1]), 1 if float(c[1]) % 1 else 0)
                                                     for _, cs in groups for c in cs)
    lines = ["\\begin{table}[t]", "\\centering", _caption(text, note, prov), f"\\label{{{label}}}", "\\small",
             f"\\begin{{tabular}}{{{spec}}}", "\\toprule", head1 + " \\\\", "".join(rules), head2 + " \\\\", "\\midrule"]
    by = {(r["algorithm"], r["variant"]): r for r in sens}
    for a in algorithms:
        if (a, base_variant) not in by:
            continue
        cells = []
        for _, _, v in cols:
            r = by.get((a, v))
            if r is None:
                cells.append("--")
                continue
            d, lo, hi = (float(r[f"delta_{metric}"]), float(r[f"delta_{metric}_ci_lo"]),
                         float(r[f"delta_{metric}_ci_hi"]))
            star = "^{*}" if (lo > 1e-9 or hi < -1e-9) else ""
            cells.append(tex_num(d, sign=True)[:-1] + star + "$" if star else tex_num(d, sign=True))
        lines.append(f"{labels.get(a, a)} & {tex_num(float(by[(a, base_variant)][metric]))} & " + " & ".join(cells)
                     + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def ablation_table(friedman: list[dict], pairs: list[dict], means: dict[str, dict[str, float]], reference: str,
                   variants: list[str], labels: dict[str, str], seeds: Iterable[int], planned: int, alpha: float,
                   partial: bool = False, label: str = "tab:ablation") -> str:
    """WIR-GA ablation: per tested metric, mean over networks of each variant and d = variant - reference vs `reference`.

    `means[metric][variant]` = mean of the per-network values; `pairs` rows are those of report.tests with the reference
    as `proposed` (d = reference - variant, so the sign is flipped here: d > 0 means removing the part made it worse).
    """
    note, prov = data_note(seeds, planned, partial)
    rl = labels.get(reference, reference)
    n_blocks = max((int(f["n_blocks"]) for f in friedman), default=0)
    fr = "; ".join(f"{METRIC_VI.get(f['metric'], (f['metric'],))[0]} {tex_p(float(f['p_perm']))}" for f in friedman)
    text = (f"Ablation WIR-GA, ${n_blocks}$ mạng. TB: trung bình theo mạng. $\\tilde d$: trung vị theo mạng của (biến thể "
            f"$-$ {rl}) kèm CI bootstrap $95\\%$ (dương là bỏ thành phần làm kém đi, vì Gap và churn càng nhỏ càng tốt); "
            f"T/H/B: số mạng biến thể tốt hơn / hòa / kém hơn {rl}; $p_{{\\mathrm{{Holm}}}}$: Wilcoxon (hoán vị) hiệu chỉnh "
            f"Holm trong từng chỉ số; $^{{*}}$: $p_{{\\mathrm{{Holm}}}}<{tex_num(alpha, 2)[1:-1]}$ và Friedman đạt. "
            f"Friedman (p hoán vị): {fr}.")
    lines = ["\\begin{table}[t]", "\\centering", _caption(text, note, prov), f"\\label{{{label}}}", "\\small",
             "\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
             "Chỉ số & Biến thể & TB & $\\tilde d$ [CI $95\\%$] & T/H/B & $p_{\\mathrm{Holm}}$ \\\\", "\\midrule"]
    metrics = [f["metric"] for f in friedman]
    for i, m in enumerate(metrics):
        name, unit = METRIC_VI.get(m, (m, ""))
        lines.append(f"{name} ({unit}) & {rl} & {tex_num(means[m][reference])} & -- & -- & -- \\\\")
        for v in variants:
            r = next((p for p in pairs if p["metric"] == m and p["baseline"] == v), None)
            if r is None:
                continue
            # pairs hold d = reference - variant: negate (and swap the CI ends, wins and losses) to read variant - reference
            d, lo, hi = -float(r["median_d"]), -float(r["ci_hi"]), -float(r["ci_lo"])
            star = "$^{*}$" if r.get("significant") in (True, "True") else ""
            lines.append(f" & {labels.get(v, v)} & {tex_num(means[m][v])} & {tex_num(d, sign=True)} [{tex_num(lo)}; "
                         f"{tex_num(hi)}] & ${r['losses']}/{r['ties']}/{r['wins']}$ & "
                         f"{tex_p(float(r['holm_p']))}{star} \\\\")
        if i + 1 < len(metrics):
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)
