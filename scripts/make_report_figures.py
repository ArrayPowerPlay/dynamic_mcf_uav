"""Write the TikZ/pgfplots figures of the report's data section and case study.

Reads the files made by scripts/make_report_data.py and writes figures/report/*.tex (vector figures that
main.tex pulls in with \\input). Existing files are never overwritten.

Usage:
  uv run python scripts/make_report_figures.py --instances results/report/instances_X.csv \\
      --case results/case_study/<run1>.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "report"


def _write(name: str, text: str) -> None:
    """Create one figure file; fail if it already exists."""
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("x", encoding="utf-8") as f:
        f.write(text)
    print("wrote", OUT / name, len(text), "chars")


def _project(nodes: dict[str, list[float]], width: float) -> dict[str, tuple[float, float]]:
    """Drawing-only equirectangular projection of lon/lat into a box `width` cm wide."""
    k = math.cos(math.radians(sum(p[1] for p in nodes.values()) / len(nodes)))
    xs = {n: p[0] * k for n, p in nodes.items()}
    x0, x1 = min(xs.values()), max(xs.values())
    y0 = min(p[1] for p in nodes.values())
    s = width / (x1 - x0)
    return {n: (round((xs[n] - x0) * s, 2), round((p[1] - y0) * s, 2)) for n, p in nodes.items()}


def data_figure(instances: Path, case: dict) -> None:
    """Two panels: one example UAV network, and links vs flows of every instance by split."""
    pos = _project(case["nodes"], 6.0)
    ids = {n: f"n{i}" for i, n in enumerate(pos)}
    out = ["\\begin{tikzpicture}[baseline=(current bounding box.south)]"]
    out += [f"\\coordinate ({ids[n]}) at ({x},{y});" for n, (x, y) in pos.items()]
    out.append("\\draw[gray!70] " + " ".join(f"({ids[e[0]]})--({ids[e[1]]})" for e in case["edges"]) + ";")
    out.append("\\foreach \\p in {" + ",".join(ids.values()) + "} \\fill[blue!60!black] (\\p) circle (1.6pt);")
    out.append("\\node[font=\\scriptsize] at (3,-0.55) {(a) Mạng \\texttt{nobel-eu}: 28 UAV, 41 link};")
    out.append("\\end{tikzpicture}\\hfill")
    rows = list(csv.DictReader(instances.open(encoding="utf-8")))
    out += ["\\begin{tikzpicture}[baseline=(current bounding box.south)]",
            "\\begin{loglogaxis}[width=8.2cm,height=6.2cm,xlabel={Số link},ylabel={Số luồng $K$},",
            "  tick label style={font=\\scriptsize},label style={font=\\scriptsize},",
            "  legend style={font=\\scriptsize,at={(0.98,0.03)},anchor=south east},legend cell align=left]"]
    for split, style, label in (("test", "mark=*,blue!60,mark size=1.3pt", "test"),
                                ("tuning", "mark=square*,orange,mark size=1.7pt", "chỉnh"),
                                ("sensitivity", "mark=triangle*,green!50!black,mark size=2.2pt", "độ nhạy"),
                                ("excluded", "mark=x,red,mark size=3pt,thick", "\\texttt{brain}")):
        pts = " ".join(f"({r['links']},{r['flows']})" for r in rows if r["split"] == split)
        out += [f"\\addplot[only marks,{style}] coordinates {{{pts}}};", f"\\addlegendentry{{{label}}}"]
    out += ["\\end{loglogaxis}",
            "\\node[font=\\scriptsize] at (3.3,-1.15) {(b) Kích thước 91 mạng};",
            "\\end{tikzpicture}"]
    _write("data_overview.tex", "\n".join(out) + "\n")


def case_map(case: dict) -> None:
    """Four panels: routes of the two critical flows before the event and after each kind of method."""
    pos = _project(case["nodes"], 6.6)
    ids = {n: f"n{i}" for i, n in enumerate(pos)}
    alive = [e for e in case["edges"] if e[5] and not e[6]]
    cut = [e for e in case["edges"] if e[6]]
    flows = sorted(case["dropped_by_b2"])  # [F363, F367]
    algo = case["algorithms"]
    panels = [("(a) Trước sự kiện (lời giải cũ của WIR-GA)", "wir_ga", "old"),
              ("(b) B2: bỏ cả hai luồng", "repair", "new"),
              ("(c) B5: cứu F367 bằng đường vòng, bỏ F363", "repair_ls", "new"),
              ("(d) WIR-GA (B3 chọn cùng đường): chở cả hai", "wir_ga", "new")]
    labels = {"Stockholm": "above", "Berlin": "right", "Hamburg": "above left", "Frankfurt": "right",
              "Strasbourg": "above", "Lyon": "below left", "Zurich": "below left", "Milan": "below", "Paris": "below left",
              "Brussels": "above left", "Munich": "right"}
    base = [f"\\coordinate ({ids[n]}) at ({x},{y});" for n, (x, y) in pos.items()]
    base.append("\\draw[gray!55] " + " ".join(f"({ids[e[0]]})--({ids[e[1]]})" for e in alive) + ";")
    base.append("\\draw[red,very thick,densely dashed] "
                + " ".join(f"({ids[e[0]]})--({ids[e[1]]})" for e in cut) + ";")
    dots = ["\\foreach \\p in {" + ",".join(ids.values()) + "} \\fill[black!70] (\\p) circle (1.3pt);"]
    dots += [f"\\node[{d},font=\\tiny,inner sep=1.5pt] at ({ids[n]}) {{{n}}};" for n, d in labels.items()]
    out = ["\\def\\casebase{%"] + base + ["}", "\\def\\casenodes{%"] + dots + ["}"]
    for i, (title, name, when) in enumerate(panels):
        out.append("\\begin{tikzpicture}\\casebase")
        for k, style, shift in zip(flows, ("blue!80!black", "orange!90!black"), (-1.2, 1.2)):
            path = algo[name]["flows"][k][when]
            if path:
                out.append(f"\\draw[{style},line width=1.3pt,transform canvas={{xshift={shift}pt}}] "
                           + "--".join(f"({ids[n]})" for n in path) + ";")
        out.append("\\casenodes")
        out.append(f"\\node[font=\\scriptsize] at (3.3,-0.6) {{{title}}};")
        out.append("\\end{tikzpicture}" + ("\\hfill" if i % 2 == 0 else "\\\\[6pt]" if i == 1 else ""))
    _write("case_map.tex", "\n".join(out) + "\n")


def _thin(trace: list[list[float]], n: int = 28) -> list[list[float]]:
    """Keep about `n` points of a trace, evenly spread on a log time axis, plus the first and last."""
    if len(trace) <= n:
        return trace
    lo, hi = math.log(trace[0][0]), math.log(trace[-1][0])
    kept, next_t = [trace[0]], lo
    for t, v in trace[1:-1]:
        if math.log(t) >= next_t:
            kept.append([t, v])
            next_t = math.log(t) + (hi - lo) / n
    return kept + [trace[-1]]


def case_trace(case: dict) -> None:
    """Anytime curves of the full objective (as % above the LP bound) for all five methods."""
    lb = case["lp_bound"]

    def pct(v: float) -> float:
        return round(100 * (v / lb - 1), 2)

    algo = case["algorithms"]
    out = ["\\begin{tikzpicture}",
           "\\begin{semilogxaxis}[width=0.92\\textwidth,height=6.4cm,xmin=0.001,xmax=40,ymin=20,ymax=52,",
           "  xlabel={Thời gian (s, thang log)},ylabel={$100\\,(F/LB-1)$ (\\%)},grid=major,",
           "  tick label style={font=\\scriptsize},label style={font=\\small},",
           "  legend style={font=\\scriptsize},legend pos=north west,legend cell align=left]"]
    for name, style, label in (("ga_scratch", "blue,thick", "B3"), ("wir_ga", "green!55!black,thick", "WIR-GA")):
        tr = _thin(algo[name]["trace"])
        pts = " ".join(f"({t:.3g},{pct(v)})" for t, v in tr + [[30.0, tr[-1][1]]])
        out += [f"\\addplot[const plot,{style}] coordinates {{{pts}}};", f"\\addlegendentry{{{label}}}"]
    for name, style, label in (("repair", "gray,mark=square*", "B2"), ("repair_ls", "orange,mark=triangle*", "B5"),
                               ("milp_old", "red,mark=diamond*", "B4")):
        a = algo[name]
        t0 = a["t_feas"] if a["t_feas"] is not None else a["runtime"]
        v = pct(a["objective"])
        out += [f"\\addplot[{style},densely dashed,mark indices={{1}}] coordinates {{({t0:.3g},{v}) (30,{v})}};",
                f"\\addlegendentry{{{label}}}"]
    out += ["\\end{semilogxaxis}", "\\end{tikzpicture}"]
    _write("case_trace.tex", "\n".join(out) + "\n")


def main() -> None:
    """Parse the input files and write the three figures."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--instances", type=Path, required=True)
    ap.add_argument("--case", type=Path, required=True)
    args = ap.parse_args()
    case = json.loads(args.case.read_text(encoding="utf-8"))
    data_figure(args.instances, case)
    case_map(case)
    case_trace(case)


if __name__ == "__main__":
    main()
