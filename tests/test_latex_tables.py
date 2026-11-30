"""Tests of src/experiments/latex_tables.py: number format, seed note, and the three paper tables."""
from __future__ import annotations

import json
import math

from src.experiments import latex_tables as lt

LABELS = {"wir_ga": "WIR-GA", "repair": "B2", "milp": "MILP"}


def test_tex_num_and_p():
    assert lt.tex_num(1234.5) == "$1\\,234{,}50$" and lt.tex_num(-1e-12) == "$0{,}00$"
    assert lt.tex_num(0.5, sign=True) == "$+0{,}50$" and lt.tex_num(-0.004, sign=True) == "$0{,}00$"
    assert lt.tex_num(math.nan) == "--" and lt.tex_num(None) == "--"
    assert lt.tex_p(1e-5) == "$<10^{-4}$" and lt.tex_p(0.0723) == "$0{,}072$"


def test_data_note_runs_and_provisional():
    note, prov = lt.data_note([16, 4, 5, 6, 7, 17, 18, 19, 9], 20)
    assert note == "$9/20$ seed: $4$--$7$, $9$, $16$--$19$" and prov
    assert lt.data_note(range(20), 20) == ("$20/20$ seed: $0$--$19$", False)
    assert lt.data_note(range(20), 20, partial=True)[1]


def _pair(metric, baseline, d, holm, sig):
    return {"metric": metric, "baseline": baseline, "median_d": d, "ci_lo": d - 1, "ci_hi": d + 1, "wins": 3,
            "ties": 1, "losses": 0, "holm_p": holm, "rank_biserial": -1.0, "significant": sig}


def test_pairwise_table_rows_stars_and_caption():
    fr = [{"metric": "gap", "n_blocks": 4, "p_perm": 1e-5}, {"metric": "churn_rate", "n_blocks": 4, "p_perm": 0.2}]
    pairs = [_pair("gap", "repair", -2.0, 1e-5, True), _pair("gap", "milp", 1.5, 0.3, False),
             _pair("churn_rate", "repair", 0.0, 0.9, False), _pair("churn_rate", "milp", -0.2, 0.01, False)]
    tex = lt.pairwise_table(fr, pairs, "wir_ga", ["repair", "milp"], LABELS, range(20), 20, 0.05)
    assert "Bản tạm" not in tex and "$20/20$ seed" in tex and "\\label{tab:stat-main}" in tex
    assert "Gap (điểm \\%) & B2 & $-2{,}00$ [$-3{,}00$; $-1{,}00$] & $3/1/0$ & $<10^{-4}$$^{*}$" in tex
    assert " & MILP & $+1{,}50$" in tex and "$0{,}300$ &" in tex
    assert "$0{,}010$ &" in tex and "$0{,}010$$^{*}$" not in tex   # Friedman not passed: no star
    assert "Friedman (p hoán vị): Gap $<10^{-4}$; Churn $0{,}200$" in tex
    assert tex.count("\\midrule") == 2


def _sens(alg, variant, params, gap, d, lo, hi):
    return {"algorithm": alg, "variant": variant, "variant_params": json.dumps(params), "gap": gap,
            "delta_gap": d, "delta_gap_ci_lo": lo, "delta_gap_ci_hi": hi}


def test_sensitivity_table_columns_and_stars():
    base = {"rho": 0.4, "lam_mult": 1.0, "k_paths": 10}
    rows = [_sens("wir_ga", "b", base, 2.0, 0.0, 0.0, 0.0),
            _sens("wir_ga", "k20", {**base, "k_paths": 20}, 1.0, -1.0, -2.0, 0.5),
            _sens("wir_ga", "k5", {**base, "k_paths": 5}, 4.0, 2.0, 1.0, 3.0),
            _sens("wir_ga", "r08", {**base, "rho": 0.8}, 9.0, 7.0, 5.0, 9.0),
            _sens("repair", "b", base, 20.0, 0.0, 0.0, 0.0),
            _sens("repair", "r08", {**base, "rho": 0.8}, 50.0, 1e-16, -1e-15, 1e-15)]
    tex = lt.sensitivity_table(rows, "b", ["wir_ga", "repair"], LABELS, [2, 3, 8, 9], 10)
    assert "Bản tạm" in tex and "$4/10$ seed: $2$--$3$, $8$--$9$" in tex
    assert "Thuật toán & Gap & $0{,}8$ & $5$ & $20$ \\\\" in tex            # rho before k_paths, values sorted
    assert "WIR-GA & $2{,}00$ & $+7{,}00^{*}$ & $+2{,}00^{*}$ & $-1{,}00$ \\\\" in tex
    assert "B2 & $20{,}00$ & $0{,}00$ & -- & -- \\\\" in tex                # float noise: no sign, no star


def test_descriptive_table():
    overall = [{"algorithm": "wir_ga", "n_events": 13468, "mean_gap": 31.5, "p90_gap": 10.2, "ffr": 90.94,
                "churn_rate": 8.9, "mean_runtime": 30.0}]
    sev = [{"algorithm": "wir_ga", "severity": s, "mean_gap": g} for s, g in (("light", 30.0), ("heavy", 31.0))]
    tex = lt.descriptive_table(overall, sev, ["wir_ga", "repair"], LABELS, [4, 5], 20)
    assert "TB nhẹ & TB nặng" in tex and "TB vừa" not in tex and "$13\\,468$ sự kiện" in tex
    assert "WIR-GA & $31{,}50$ & $10{,}20$ & $30{,}00$ & $31{,}00$ & $90{,}9$ & $8{,}90$ & $30{,}00$ \\\\" in tex
    assert "B2 &" not in tex                                                   # no rows: skipped


def test_ablation_table_sign_flip_and_stars():
    fr = [{"metric": "gap", "n_blocks": 11, "p_perm": 1e-5}, {"metric": "churn_rate", "n_blocks": 11, "p_perm": 0.3}]
    # pairs hold d = full - variant: d = -2 means the variant is 2 points worse than full
    pairs = [{**_pair("gap", "no_warm", -2.0, 1e-5, True), "wins": 9, "ties": 1, "losses": 1},
             {**_pair("gap", "no_memory", 0.5, 0.4, False), "wins": 4, "ties": 0, "losses": 7},
             {**_pair("churn_rate", "no_warm", 0.0, 0.9, False), "wins": 2, "ties": 7, "losses": 2},
             {**_pair("churn_rate", "no_memory", -0.2, 0.01, False), "wins": 8, "ties": 0, "losses": 3}]
    means = {"gap": {"full": 10.0, "no_warm": 12.0, "no_memory": 9.5},
             "churn_rate": {"full": 5.0, "no_warm": 5.0, "no_memory": 5.2}}
    labels = {"full": "Đầy đủ", "no_warm": "$-$ấm", "no_memory": "$-$nhớ"}
    tex = lt.ablation_table(fr, pairs, means, "full", ["no_warm", "no_memory"], labels, [0, 1], 10, 0.05)
    assert "Bản tạm" in tex and "$2/10$ seed" in tex and "\\label{tab:ablation}" in tex
    assert "Gap (điểm \\%) & Đầy đủ & $10{,}00$ & -- & -- & -- \\\\" in tex
    assert " & $-$ấm & $12{,}00$ & $+2{,}00$ [$1{,}00$; $3{,}00$] & $1/1/9$ & $<10^{-4}$$^{*}$ \\\\" in tex
    assert " & $-$nhớ & $9{,}50$ & $-0{,}50$" in tex and "$0{,}400$ \\\\" in tex
    assert "$0{,}010$ \\\\" in tex and "$0{,}010$$^{*}$" not in tex     # Friedman not passed: no star
    assert tex.count("\\midrule") == 2
