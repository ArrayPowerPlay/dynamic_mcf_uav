"""Build the presentation deck (.pptx, then .pdf via LibreOffice) from the HUST PowerPoint template.

Only Part B (data & experiment setup, scripts/slides_part_b.py) is filled in; the other parts (A intro, C methods,
D experiments, E discussion) are title-only placeholders for other team members. Before every part there is an
outline slide with that part highlighted. Helpers live in scripts/slide_kit.py.

Usage:
  uv run python scripts/build_slides.py --template /mnt/d/Downloads/hust_powerpoint_template_part01.pptx
Outputs docs/slides/dynamic_mcf_uav.pptx (+ .pdf if `soffice` is on PATH). Existing files are never
overwritten: a numeric suffix is added.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR

from slide_kit import GREY, INK, OUT_DIR, RED, WHITE, Deck, add_text, box
from slides_part_b import B_SLIDES

PARTS = [("A", "Giới thiệu", "bối cảnh, bài toán tĩnh và động, câu hỏi nghiên cứu"),
         ("B", "Dữ liệu và thiết lập thí nghiệm", "nguồn dữ liệu, mô hình UAV, tập đường, sự kiện"),
         ("C", "Phương pháp", "baseline và WIR-GA"),
         ("D", "Thực nghiệm", "kết quả chính, kiểm định, ablation, độ nhạy, case study"),
         ("E", "Thảo luận và kết luận", "hạn chế, hướng phát triển, công trình liên quan")]


def cover(d: Deck) -> None:
    """Cover slide on the HUST red layout."""
    s = d._new(next(iter(d.layouts)), number=False)  # first layout = HUST red cover
    add_text(s, 4.0, 0.45, 8.9, 1.7, ["Cập nhật nhanh định tuyến đa chặng", "cho mạng relay UAV"], size=32, color=WHITE,
             bold=True, anchor=MSO_ANCHOR.MIDDLE, space=0)
    add_text(s, 4.0, 4.55, 8.0, 1.0, [("Dynamic min-cost flow & WIR-GA", {"size": 20, "bold": True}),
                                      ("Nhóm đề tài · Tính toán tiến hóa · 2026", {"size": 16})], color=WHITE)
    d.notes(s, "Trang bìa. Tên đề tài lấy từ paper.tex.")


def agenda(d: Deck, active: str | None = None) -> None:
    """Outline slide. `active` = part letter to highlight (red); the others stay grey. None = plain overview."""
    notes = ("Mục lục theo cấu trúc báo cáo của đề." if active is None
             else f"Mục lục: đang chuyển sang phần {active}; các phần khác để màu xám.")
    s = d.content("Nội dung trình bày", notes)
    for i, (k, t, sub) in enumerate(PARTS):
        y = 1.2 + i * 1.08
        hl = active is None or k == active
        box(s, 0.9, y, 0.8, 0.8, k, fill=RED if hl else "D9D9D9", color=WHITE if hl else GREY, bold=True, size=26,
            shape=MSO_SHAPE.OVAL)
        add_text(s, 1.95, y + 0.02, 8.5, 0.8, [(t, {"size": 22, "bold": True, "color": RED if (active == k) else (INK if hl else "7F7F7F")}),
                                               (sub, {"size": 14, "color": GREY})], anchor=MSO_ANCHOR.MIDDLE, space=0)


def placeholders(d: Deck, items: list[tuple[str, str]]) -> None:
    """Title-only slides for other team members; the hint goes to the speaker notes."""
    for t, h in items:
        d.placeholder(t, h)


def other_parts(d: Deck) -> None:
    """Outline + placeholder slides for parts A, C, D, E, the Part B block in between, and the closing slide."""
    agenda(d, "A")
    placeholders(d, [("Bối cảnh và động cơ", "UAV relay sau thiên tai, mạng đổi liên tục (README mục 1–2)"),
                     ("Bài toán tĩnh: unsplittable MCF", "công thức cost/capacity, NP-hard, LP làm cận dưới (README mục 1)"),
                     ("Bài toán động", "3 loại sự kiện, mục tiêu cost + λ·churn (README mục 2)"),
                     ("Câu hỏi nghiên cứu và đóng góp", "giả thuyết H1–H5 (docs/methods/WIR_GA.md mục 1)")])
    agenda(d, "B")
    for fn in B_SLIDES:
        fn(d)
    agenda(d, "C")
    placeholders(d, [("Các baseline", "LP bound, MILP, B1–B5 (docs/methods/BASELINE.md)"),
                     ("WIR-GA: ý tưởng", "Warm-start · Impact-focused · Repair (docs/methods/WIR_GA.md mục 2)"),
                     ("WIR-GA: chi tiết", "neo S_rep, 3 tầng luồng, đột biến, sửa Lamarckian, bộ nhớ (WIR_GA.md mục 3)"),
                     ("Tính chất và độ phức tạp", "T1–T6, bảng độ phức tạp (WIR_GA.md mục 4–5)")])
    agenda(d, "D")
    placeholders(d, [("Quy trình thí nghiệm", "6 thuật toán, ngân sách 30 s, 5 máy chia theo seed (paper.tex mục Quy trình, Hạ tầng)"),
                     ("Kết quả chính", "gap, churn, feasibility, T_feas (results/main, analysis_*)"),
                     ("Kiểm định thống kê", "Friedman → Wilcoxon + Holm (results/main/analysis_*/summary/pairwise_*.csv)"),
                     ("Ablation", "−anchor, −prefer, −I, −W_mem, −W, −revert (results/ablation)"),
                     ("Độ nhạy và scalability", "ρ, λ, κ_p; K tăng tới 14 311 (results/sensitivity, results/scalability)"),
                     ("Case study: nobel-eu", "figures/case_study/*.png")])
    agenda(d, "E")
    placeholders(d, [("Thảo luận và hạn chế", "docs/project/LIMITATIONS.md"), ("Kết luận", "tóm tắt đóng góp và hướng mở"),
                     ("Công trình liên quan", "Ni et al. 2026, SNDlib, Topology Zoo, dynamic MCF (docs/evaluation/SOTA_COMPARISON.md)")])
    s = d._new("Content with Caption")
    add_text(s, 3.2, 2.6, 7.6, 1.8, ["THANK YOU", "FOR YOUR LISTENING !"], size=36, color=RED, bold=True, space=0,
             anchor=MSO_ANCHOR.MIDDLE)


def unique_path(path: Path) -> Path:
    """`path`, or `path` with a numeric suffix if it exists (no overwriting)."""
    out, k = path, 1
    while out.exists():
        out, k = path.with_name(f"{path.stem}_{k}{path.suffix}"), k + 1
    return out


def main() -> None:
    """Build the deck, save it and convert it to PDF with LibreOffice."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--template", required=True, type=Path)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()

    d = Deck(args.template)
    cover(d)
    agenda(d)
    other_parts(d)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = unique_path(args.out_dir / "dynamic_mcf_uav.pptx")
    d.prs.save(str(out))
    print("saved", out, f"({len(d.prs.slides)} slides)")
    if not args.no_pdf and shutil.which("soffice"):
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out.parent), str(out)],
                       check=True, capture_output=True, timeout=900)
        print("pdf", out.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
