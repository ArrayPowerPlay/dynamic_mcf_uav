"""Part B of the deck (data and experiment setup), written so that a presenter can read each slide and explain it:
real file samples for every dataset, every concept defined where it first appears, formulas as LaTeX pictures,
and a speaker-note script per slide.

Numbers come from the project docs (docs/datasets/*, docs/events/*, docs/methods/PATH_REPRESENTATION.md, paper.tex)
and from the real files in data/ (the abilene worked examples were computed with the project code, rho = 0.4).
"""
from __future__ import annotations

from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from slide_kit import (BLUE, DRED, FONT, GREY, LBLUE, LIGHT, LIGHT2, ORANGE, RED, WHITE, INK, Deck, add_text, arrow,
                       box, card, code_box, formula_box, gloss, note_box, pic, rgb, stat, table, tex)

L, W = 0.37, 12.6  # left margin and content width (inches)
CEN = [PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 8


# ----------------------------------------------------------------------------- B1-B2: sources and pipeline
def b_overview(d: Deck) -> None:
    """Data sources at a glance: what SNDlib, Topology Zoo and REPETITA are, and why none is usable as is."""
    s = d.content("Nguồn dữ liệu", (
        "LỜI TRÌNH BÀY: Chưa có bộ dữ liệu công khai nào về mạng UAV sau thiên tai, nên nhóm mượn hai bộ mạng viễn thông thật. "
        "Mỗi nút của mạng thật được coi là một UAV, mỗi đường truyền là một link vô tuyến.\n"
        "SNDlib: 26 mạng, tạo ra cho bài toán thiết kế mạng. Abilene là mạng Internet2 (mạng trục nối các đại học Mỹ), "
        "GÉANT là mạng nghiên cứu - giáo dục châu Âu; cả hai nằm trong SNDlib. "
        "Topology Zoo chỉ có sơ đồ; REPETITA lấy sơ đồ đó và bổ sung dung lượng, độ trễ và ma trận lưu lượng.\n"
        "Chốt: không bộ nào dùng thẳng được, nên các slide sau là cách ta làm sạch và chuẩn hóa chúng.\n"
        "Nguồn: paper.tex mục Nguồn dữ liệu; docs/datasets/sndlib.md, topology_zoo.md."))
    add_text(s, L, 0.88, W, 0.6, "Chưa có dữ liệu công khai nào về mạng UAV sau thiên tai, nên ta **mượn hai bộ mạng viễn thông thật**: "
             "mỗi nút (router) coi là một UAV, mỗi đường truyền là một link vô tuyến.", size=13.5, color=GREY)
    card(s, L, 1.5, 6.2, 3.45, "SNDlib (Orlowski và cs., 2010)", [
        "**Là gì:** thư viện mạng viễn thông thật, tạo ra cho bài toán *thiết kế mạng* (nên lắp bao nhiêu thiết bị dung lượng lên mỗi đường truyền)",
        "**26 mạng:** từ 10 nút (`dfn-bwin`) đến 161 nút (`brain`); từ 22 đến 14 311 luồng",
        "Có hai mạng nổi tiếng: `abilene` = mạng trục **Internet2** nối các trường đại học Mỹ (12 nút, 15 link, 132 luồng); "
        "`geant` = mạng nghiên cứu **GÉANT** nối các nước châu Âu (22 nút, 36 link, 462 luồng)",
        "Mỗi mạng là **1 file văn bản**: tọa độ nút, link kèm dung lượng, danh sách luồng"], size=13.5)
    card(s, 6.77, 1.5, 6.2, 3.45, "Topology Zoo qua REPETITA", [
        "**Topology Zoo** (Knight và cs., 2011): kho sơ đồ mạng thật của nhà mạng và mạng giáo dục; **chỉ có sơ đồ** "
        "(nút, vị trí, link), không có dung lượng và lưu lượng",
        "**REPETITA** (Gay, Schaus, Vissicchio): bộ dữ liệu để so sánh thuật toán định tuyến; lấy sơ đồ của Zoo rồi "
        "**bổ sung dung lượng, độ trễ và 5 ma trận lưu lượng** cho mỗi mạng",
        "Ta dùng thư mục `2016TopologyZooUCL_inverseCapacity`: **260 mạng**; mỗi mạng 1 file `.graph` (sơ đồ) + 5 file `.demands` (lưu lượng)"],
         accent=BLUE, size=13.5)
    gloss(s, L, 5.1, 6.2, 1.65, [
        ("Luồng (demand)", "một yêu cầu: gửi d đơn vị dữ liệu từ nút nguồn s tới nút đích t"),
        ("Ma trận lưu lượng", "bảng liệt kê mọi luồng của một mạng"),
        ("Dung lượng (capacity)", "lượng dữ liệu tối đa một link chở được")], title="Ba khái niệm dùng suốt bài", size=12.5)
    box(s, 6.77, 5.1, 6.2, 1.65, [
        ("Vì sao không dùng thẳng?", {"size": 13, "bold": True, "color": RED}),
        ("Không bộ nào có đủ ba thứ bài toán cần: **sơ đồ + dung lượng cố định + lưu lượng**. SNDlib coi dung lượng là mức khởi "
         "điểm có thể lắp thêm; Zoo gốc thiếu cả dung lượng lẫn lưu lượng. ⇒ phải làm sạch và chuẩn hóa (các slide sau).",
         {"size": 12.5})], fill=LIGHT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=3)


def b_pipeline(d: Deck) -> None:
    """Whole-pipeline diagram: data preparation -> event loop -> analysis, each stage in plain words."""
    s = d.content("Pipeline tổng thể của dự án", (
        "LỜI TRÌNH BÀY: Đây là bản đồ của cả phần B; mỗi ô sẽ có một slide giải thích riêng.\n"
        "Tầng 1 (chuẩn bị dữ liệu, làm một lần cho mỗi mạng): đọc file, đổi mạng viễn thông thành mạng UAV, dựng mạng ban đầu G0 "
        "và lời giải xuất phát S0.\n"
        "Tầng 2 (vòng lặp sự kiện): sinh chuỗi sự kiện, áp lên mạng, dựng danh sách đường ứng viên, gọi thuật toán, chấm điểm. "
        "Lời giải S_t của lượt này thành lời giải cũ của lượt sau.\n"
        "Tầng 3: gom kết quả, kiểm định thống kê, vẽ hình. Mọi so sánh đều qua đúng một hàm chấm điểm.\n"
        "Nguồn: docs/project/PROJECT_ARCHITECTURE.md mục 1."))

    def lane(y, label, x=L):
        add_text(s, x, y, 12, 0.32, label, size=13, color=RED, bold=True)

    def stage(x, y, w, h, title, sub, fill):
        box(s, x, y, w, h, [(title, {"size": 13.5, "bold": True}), (sub, {"size": 11, "color": GREY if fill == LIGHT2 else INK})],
            fill=fill, space=2)

    lane(0.9, "①  Chuẩn bị dữ liệu (một lần cho mỗi mạng)")
    w1, g1, y1, h1 = 2.85, 0.4, 1.25, 1.15
    t1 = [("Dataset gốc", "SNDlib (26 mạng) · Topology Zoo qua REPETITA (260 mạng)", LIGHT2),
          ("Đọc file", "chuyển file văn bản thành bảng nút, link, luồng", LIGHT2),
          ("Mô hình UAV", "nút → UAV; tính độ dài, chi phí, dung lượng link; chuẩn hóa lưu lượng theo mức tải ρ", LIGHT2),
          ("Instance G₀ và S₀", "mạng ban đầu, K luồng, lời giải xuất phát S₀ (giải bằng MILP), hệ số phạt λ", LIGHT)]
    for i, (a, b, f) in enumerate(t1):
        x = L + i * (w1 + g1)
        stage(x, y1, w1, h1, a, b, f)
        if i:
            arrow(s, x - g1 + 0.03, y1 + h1 / 2, x - 0.03, y1 + h1 / 2)

    lane(2.62, "②  Vòng lặp theo sự kiện t = 1 … T (T ≤ 10); mỗi thuật toán đi theo chuỗi lời giải riêng của nó")
    w2, g2, y2, h2 = 2.2, 0.4, 2.98, 1.3
    t2 = [("Sinh sự kiện", "chuỗi ≤ 10 sự kiện, sinh một lần, ghi file JSON dùng chung", LIGHT2),
          ("Mạng G_t", "áp sự kiện: xóa link / UAV hoặc giảm dung lượng", LIGHT2),
          ("Tập đường Π", "mỗi luồng có ≤ ~10 đường ứng viên (Yen + LP)", LIGHT2),
          ("Thuật toán", "nhận (G_t, luồng, lời giải cũ, 30 s) → trả lời giải mới S_t", LIGHT),
          ("Chấm điểm", "một hàm evaluate duy nhất: chi phí, quá tải, churn, objective", LIGHT2)]
    xs = [L + (4 - i) * (w2 + g2) for i in range(5)]
    for (a, b, f), x in zip(t2, xs):
        stage(x, y2, w2, h2, a, b, f)
    for i in range(4):
        arrow(s, xs[i] - 0.03, y2 + h2 / 2, xs[i + 1] + w2 + 0.03, y2 + h2 / 2)
    arrow(s, 11.8, y1 + h1 + 0.03, 11.8, y2 - 0.03)
    add_text(s, xs[3] - 0.5, y2 + h2 + 0.03, w2 + 1.0, 0.35, "↺ S_t thành lời giải cũ của sự kiện sau", size=11, color=RED,
             align=PP_ALIGN.CENTER)

    lane(4.9, "③  Phân tích kết quả", x=L)
    t3 = [("CSV thô", "mỗi lần chạy một thư mục mới, không ghi đè", LIGHT2),
          ("Tổng hợp", "gap so với cận dưới, churn, thời gian, runtime", LIGHT2),
          ("Kiểm định", "Friedman → Wilcoxon + Holm (so sánh thuật toán)", LIGHT2),
          ("Hình và báo cáo", "biểu đồ, bảng cho bài báo", LIGHT2)]
    y3, h3 = 5.25, 1.05
    xs3 = [L + i * (w1 + g1) for i in range(4)]
    for (a, b, f), x in zip(t3, xs3):
        stage(x, y3, w1, h3, a, b, f)
    for i in range(3):
        arrow(s, xs3[i] + w1 + 0.03, y3 + h3 / 2, xs3[i + 1] - 0.03, y3 + h3 / 2)
    arrow(s, 1.8, y2 + h2 + 0.03, 1.8, y3 - 0.03)
    add_text(s, L, 6.4, 12.4, 0.4, "Màu hồng nhạt = ô quan trọng của mỗi tầng. Các thuật ngữ (ρ, S₀, λ, Yen, sự kiện…) được giải thích ở các slide sau.",
             size=10.5, color=GREY)


# ----------------------------------------------------------------------------- B3-B4: SNDlib
def b_snd_file(d: Deck) -> None:
    """SNDlib (1/2): a real file excerpt (abilene) and the meaning of every field."""
    s = d.content("SNDlib (1/2): một file thật trông như thế nào", (
        "LỜI TRÌNH BÀY: Đây là file thật abilene.txt, đã rút gọn bằng dấu ba chấm. File chia làm các khối: META (ghi chú nguồn), "
        "NODES (nút), LINKS (link), DEMANDS (luồng).\n"
        "NODES: mỗi dòng là tên nút và tọa độ (kinh độ, vĩ độ). Ví dụ ATLAM5 ở -84,38 / 33,75, tức vùng Atlanta.\n"
        "LINKS: ví dụ link ATLAM5_ATLAng nối hai nút, đã lắp sẵn 9920 Mbit/s, và có thể lắp thêm một 'module' (gói thiết bị) "
        "dung lượng 40 000 với giá 133. Vì SNDlib sinh ra cho bài toán thiết kế mạng nên mới có khái niệm giá lắp thêm; ta không dùng giá.\n"
        "DEMANDS: IPLSng_STTLng cần gửi 3580 Mbit/s từ IPLSng tới STTLng; routing_unit = 1; UNLIMITED = không giới hạn số chặng.\n"
        "Nguồn: docs/datasets/sndlib.md mục 4; data/raw/sndlib/abilene.txt."))
    code_box(s, L, 0.95, 6.1, 5.8, [
        "?SNDlib native format; type: network; version: 1.0",
        "META (",
        "  unit   = [[MBITPERSEC]]",
        "  origin = Yin Zhang, ... total demand 3Tbps",
        ")",
        "",
        "NODES (",
        "  ATLAM5 ( [[-84.3833 33.75]] )",
        "  ATLAng ( -85.50 34.50 )",
        "  ... (12 nút)",
        ")",
        "",
        "LINKS (",
        "  ATLAM5_ATLAng ( ATLAng ATLAM5 ) [[9920.00]] 0.00 0.00 0.00",
        "                ( [[40000.00 133.00]] )",
        "  ATLAng_WASHng ( WASHng ATLAng ) 9920.00 0.00 0.00 0.00",
        "                ( 40000.00 901.00 )",
        "  ... (15 link)",
        ")",
        "",
        "DEMANDS (",
        "  IPLSng_STTLng ( IPLSng STTLng ) 1 [[3580.00]] UNLIMITED",
        "  CHINng_ATLAM5 ( CHINng ATLAM5 ) 1 2770.00 UNLIMITED",
        "  ... (132 luồng = 12 × 11)",
        ")",
    ], size=10.5, title="abilene.txt (rút gọn)")
    X = 6.65
    add_text(s, X, 0.92, 6.3, 0.3, "**NODES**  ·  `tên_nút ( kinh_độ vĩ_độ )`", size=12.5, color=RED)
    add_text(s, X, 1.22, 6.3, 0.62, "Mỗi dòng là một nút (router) và vị trí địa lý. Ví dụ `ATLAM5` ở kinh độ −84,38, vĩ độ 33,75 (vùng Atlanta, Mỹ). "
             "`META` chỉ ghi nguồn gốc và đơn vị (Mbit/s = triệu bit mỗi giây).", size=11.5)
    add_text(s, X, 1.95, 6.3, 0.3, "**LINKS**  ·  mỗi dòng một đường truyền", size=12.5, color=RED)
    table(s, X, 2.27, [2.55, 3.75], [
        ["Trường", "Ý nghĩa"],
        ["`link_id`", "tên link"],
        ["`( source target )`", "hai nút ở hai đầu link"],
        ["`pre_installed_capacity`", "dung lượng đã lắp sẵn (ở đây 9920)"],
        ["`pre_installed_capacity_cost`, `routing_cost`, `setup_cost`", "giá phần lắp sẵn; giá mỗi đơn vị lưu lượng; phí cố định khi dùng link (abilene: đều 0)"],
        ["`( module_capacity module_cost )`", "một “module” = gói thiết bị lắp thêm: gói dung lượng 40 000 giá 133"]],
          size=10.5, row_h=0.3)
    add_text(s, X, 4.72, 6.3, 0.3, "**DEMANDS**  ·  mỗi dòng một luồng", size=12.5, color=RED)
    table(s, X, 5.04, [2.55, 3.75], [
        ["Trường", "Ý nghĩa"],
        ["`( source target )`", "nút nguồn và nút đích của luồng"],
        ["`routing_unit`", "luồng được định tuyến theo bội của đơn vị này (luôn là 1)"],
        ["`demand_value`", "lưu lượng cần chở (3580 Mbit/s)"],
        ["`max_path_length`", "giới hạn số chặng; `UNLIMITED` = không giới hạn"]],
          size=10.5, row_h=0.3)


def b_snd_use(d: Deck) -> None:
    """SNDlib (2/2): which fields we read or drop, and why the raw data cannot be used directly."""
    s = d.content("SNDlib (2/2): dùng gì, bỏ gì, vì sao chưa dùng thẳng", (
        "LỜI TRÌNH BÀY: Bảng bên trái nói ta giữ gì, bỏ gì. Ta giữ: tọa độ (để tính độ dài link), hai đầu link, dung lượng của module đầu tiên, và luồng. "
        "Ta bỏ mọi loại giá (routing/setup/module) vì chi phí của ta tự định nghĩa theo khoảng cách. "
        "Link song song (nhiều link cùng hai nút, 7/26 mạng) được gộp, cộng dung lượng, như hai sợi cáp chạy song song.\n"
        "Bên phải: vì sao không dùng nguyên số liệu. SNDlib hỏi 'nên lắp bao nhiêu dung lượng', nên dung lượng chỉ là mức khởi điểm. "
        "Ví dụ abilene: tổng lưu lượng 3 000 002, tổng dung lượng chỉ 600 000, gấp 5 lần; nếu tính mỗi luồng chiếm dung lượng ở từng link trên đường thì gấp ~17 lần. "
        "Vì thế ta phải co lưu lượng về mức hợp lý bằng tham số ρ (slide 'Mức tải ρ').\n"
        "Nguồn: docs/datasets/sndlib.md mục 6, 7."))
    rows = [["Thông tin trong file", "Dùng?", "Lý do"],
            ["Tọa độ nút", "✔", "tính độ dài link (haversine)"],
            ["Hai đầu link", "✔", "dựng đồ thị mạng"],
            ["Dung lượng của **module đầu tiên**", "✔", "làm dung lượng link; link không có module thì lấy dung lượng lắp sẵn"],
            ["Link song song (7/26 mạng)", "gộp", "nhiều link cùng hai nút → 1 link, cộng dung lượng (như hai sợi cáp song song)"],
            ["Các module còn lại, mọi loại giá", "✘", "giá lắp đặt thuộc bài toán thiết kế mạng; chi phí của ta tự định nghĩa theo khoảng cách"],
            ["`max_path_length`", "✘", "chỉ 3/26 file có; ta không giới hạn số chặng"],
            ["`ADMISSIBLE_PATHS` (danh sách đường cho phép)", "✘", "chỉ 2/26 file không rỗng; ta tự dựng tập đường (slide Tập đường ứng viên)"],
            ["Luồng: nguồn, đích, `demand_value`", "✔", "làm K luồng của bài toán"]]
    table(s, L, 1.0, [3.1, 0.75, 3.55], rows, size=11.5, row_h=0.5, align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    box(s, 8.0, 1.0, 4.97, 3.6, [
        ("Vì sao dữ liệu thô chưa dùng thẳng được?", {"size": 14, "bold": True, "color": RED}),
        ("SNDlib hỏi: *cần lắp thêm bao nhiêu dung lượng?* Nên dung lượng trong file là **mức khởi điểm có thể mở rộng**, không phải trần cứng.", {"size": 12}),
        ("Bài toán của ta có dung lượng **cố định**, nên lấy nguyên số liệu thì không chở nổi:", {"size": 12}),
        ("• `abilene`: tổng lưu lượng 3 000 002, tổng dung lượng 600 000 → gấp **5 lần**", {"size": 12}),
        ("• 15/26 mạng có luồng **lớn hơn cả link lớn nhất** → không thể đi trọn một đường", {"size": 12}),
        ("• Trừ `brain`, chỉ 6/25 mạng chở hết lưu lượng, kể cả khi cho tách luồng", {"size": 12})],
        fill=LIGHT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=5)
    box(s, 8.0, 4.75, 4.97, 1.0, "⇒ phải **co lưu lượng** về mức hợp lý bằng một tham số mức tải ρ (slide “Mức tải ρ”)",
        fill=LBLUE, line=BLUE, size=12.5, align=PP_ALIGN.LEFT)
    gloss(s, L, 5.95, 12.6, 0.8, [("Module", "một “gói” dung lượng có thể lắp thêm vào link (như thêm một làn xe)."),
                                  ("Tách luồng", "chia một luồng ra nhiều đường cùng lúc; bài toán của ta **cấm** việc này (mỗi luồng đi trọn một đường).")],
          title="Giải thích", size=11)


# ----------------------------------------------------------------------------- B5-B7: Topology Zoo / REPETITA
def b_zoo(d: Deck) -> None:
    """Topology Zoo and REPETITA: the three versions and what each provides."""
    s = d.content("Topology Zoo và REPETITA: ba phiên bản", (
        "LỜI TRÌNH BÀY: Có ba thứ dễ nhầm.\n"
        "1) Topology Zoo gốc: bộ sơ đồ mạng thật do Knight và cộng sự thu thập (IEEE JSAC 2011), file GML. Chỉ có sơ đồ: nút, vị trí, link.\n"
        "2) TopoHub: kho của Piotr Jurkiewicz, xử lý lại từ Zoo (bỏ nút không biết vị trí, thêm chiều dài link theo km). Nhóm có tải về nhưng chỉ để tham khảo; "
        "ảnh code bên phải là một đoạn file GML của TopoHub (mạng Abilene).\n"
        "3) REPETITA: bộ so sánh thuật toán định tuyến (Gay, Schaus, Vissicchio), lấy mạng từ Zoo và BỔ SUNG dung lượng, độ trễ, 5 ma trận lưu lượng. Đây là nguồn chính của nhóm.\n"
        "Lý do chọn REPETITA: nhóm ít phải tự đặt quy tắc vì dung lượng và lưu lượng đã được công bố, và có 260 mạng (nhiều hơn 203 của TopoHub).\n"
        "Nguồn: docs/datasets/topology_zoo.md mục 1, 5."))
    rows = [["Phiên bản", "Có gì", "Thiếu gì", "Vai trò với ta"],
            ["**Topology Zoo gốc**", "sơ đồ mạng thật (file GML): nút, vị trí, link", "dung lượng, lưu lượng", "nguồn gốc"],
            ["**TopoHub**", "Zoo xử lý lại: bỏ nút chưa biết vị trí, thêm chiều dài link (km); 203 mạng", "dung lượng, lưu lượng", "chỉ tham khảo"],
            ["**REPETITA**", "sơ đồ của Zoo **+ dung lượng + độ trễ + 5 ma trận lưu lượng**; 260 mạng", "(đủ dữ liệu)", "**nguồn chính của ta**"]]
    table(s, L, 1.0, [1.9, 3.6, 1.7, 1.5], rows, size=12, row_h=0.8, first_bold=False)
    code_box(s, 9.3, 1.0, 3.67, 3.1, [
        "graph [",
        "  name \"abilene\"",
        "  directed 0",
        "  node [",
        "    id 0",
        "    label \"New York\"",
        "    lon -74.01  lat 40.71 ]",
        "  node [ id 1  label \"Chicago\"",
        "    lon -87.65  lat 41.85 ]",
        "  ...",
        "  edge [ source 0  target 1",
        "    dist 1146.16 ]",
        "]"], size=10, title="Mẫu GML (TopoHub, Abilene)")
    add_text(s, 9.3, 4.25, 3.67, 0.9, "GML là định dạng văn bản mô tả đồ thị. `directed 0` = link vô hướng; `dist` = chiều dài link (km). "
             "**Không có dung lượng hay lưu lượng.**", size=11, color=GREY)
    box(s, L, 4.4, 8.7, 1.1, [("Vì sao chọn REPETITA?", {"size": 13, "bold": True, "color": RED}),
                              ("Dung lượng và lưu lượng đã được công bố sẵn nên ta ít phải tự đặt quy tắc; thêm nữa REPETITA có 260 mạng, nhiều hơn 203 của TopoHub.",
                               {"size": 12})], fill=LIGHT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=3)
    gloss(s, L, 5.65, 12.6, 1.1, [
        ("Sơ đồ mạng (topology)", "danh sách nút và link cho biết ai nối với ai, và nút ở đâu."),
        ("Mạng của nhà mạng / mạng giáo dục", "đa số nút là thành phố hoặc trung tâm dữ liệu, nên tọa độ chỉ chính xác đến mức thành phố.")],
          title="Giải thích", size=11.5)


def b_graph_file(d: Deck) -> None:
    """REPETITA (1/2): the .graph file, a real excerpt (Abilene) and every field, including IGP weight and delay."""
    s = d.content("REPETITA (1/2): file .graph (sơ đồ mạng)", (
        "LỜI TRÌNH BÀY: Đây là file Abilene.graph thật (rút gọn). Khối NODES: số nút, rồi mỗi dòng gồm tên nút, kinh độ x, vĩ độ y. "
        "Khối EDGES: số cạnh CÓ HƯỚNG (28) — mỗi link vật lý xuất hiện hai lần, edge_0 là New York→Chicago, edge_1 là Chicago→New York. "
        "Mỗi cạnh có weight, bw, delay.\n"
        "IGP weight: IGP (Interior Gateway Protocol) là giao thức định tuyến bên trong một nhà mạng, ví dụ OSPF. Mỗi link được gán một con số, router chọn đường có tổng số nhỏ nhất. "
        "Theo tên bộ, 'inverseCapacity' đặt weight tỉ lệ nghịch với dung lượng (link to thì rẻ) — nhóm chưa kiểm tra. Ta KHÔNG dùng vì chi phí của ta tự định nghĩa theo khoảng cách.\n"
        "Delay: độ trễ truyền của link (thời gian một gói tin đi hết link). File không ghi đơn vị; tỉ lệ khoảng 1,7 mỗi km. Ta không dùng vì mục tiêu của ta là chi phí + churn, không có ràng buộc về trễ.\n"
        "bw: dung lượng một chiều. Abilene: 9 953 280, trùng tốc độ OC-192 (~10 Gbit/s) nếu tính bằng kbit/s (suy luận của nhóm).\n"
        "Nguồn: docs/datasets/topology_zoo.md mục 3.1; data/raw/repetita/Abilene.graph."))
    code_box(s, L, 0.95, 5.6, 5.8, [
        "NODES 11",
        "label x y",
        "0_New_York [[-74.00597 40.71427]]",
        "1_Chicago -87.65005 41.85003",
        "2_Washington_DC -77.03637 38.89511",
        "3_Seattle -122.33207 47.60621",
        "...  (11 nút)",
        "",
        "EDGES 28",
        "label  src dest weight bw delay",
        "edge_0  0   1    [[10]]   [[9953280]]  [[1913]]",
        "edge_1  1   0    10   9953280  1913",
        "edge_2  0   2    10   9953280   552",
        "edge_3  2   0    10   9953280   552",
        "...  (28 cạnh có hướng = 14 link)",
        "",
        "# edge_0 và edge_1 là cùng một link vật lý",
        "# (New York–Chicago), hai chiều ngược nhau",
    ], size=10.5, title="Abilene.graph (rút gọn)")
    X = 6.2
    table(s, X, 0.95, [1.55, 5.2], [
        ["Trường", "Ý nghĩa"],
        ["`NODES n`", "số nút; mỗi dòng sau là `tên x y`, với x = kinh độ, y = vĩ độ (độ). Tọa độ (0, 0) = chưa biết vị trí"],
        ["`EDGES m`", "số cạnh **có hướng**; mỗi link vật lý xuất hiện **2 lần** (chiều đi và chiều về)"],
        ["`src`, `dest`", "chỉ số nút đầu và nút cuối của cạnh (đếm từ 0)"],
        ["`bw`", "dung lượng của cạnh có hướng (không ghi đơn vị). Abilene: 9 953 280"],
        ["`weight`", "trọng số định tuyến IGP (xem khung dưới)"],
        ["`delay`", "độ trễ của cạnh (xem khung dưới)"]], size=11, row_h=0.44)
    gloss(s, X, 4.35, 6.75, 2.4, [
        ("IGP weight", "IGP (Interior Gateway Protocol) là giao thức định tuyến *bên trong một nhà mạng* (như OSPF). Mỗi link được gán một con số; "
         "router chọn đường có tổng con số nhỏ nhất. Bộ `inverseCapacity` đặt weight tỉ lệ nghịch với dung lượng. **Ta không dùng**: chi phí của ta tự định nghĩa theo khoảng cách."),
        ("Delay (độ trễ)", "thời gian một gói tin đi hết link; file không ghi đơn vị, tỉ lệ khoảng 1,7 mỗi km. **Ta không dùng**: mục tiêu là chi phí và churn, không có ràng buộc về trễ.")],
          title="Hai trường ta KHÔNG dùng", size=11)


def b_demands_file(d: Deck) -> None:
    """REPETITA (2/2): the .demands file (traffic matrix) and what we keep from REPETITA."""
    s = d.content("REPETITA (2/2): file .demands (ma trận lưu lượng)", (
        "LỜI TRÌNH BÀY: File .demands liệt kê các luồng. Đây là mẫu thật của mạng Abvt, ma trận số 3 (506 luồng = 23 × 22). "
        "Mỗi dòng: tên luồng, nút nguồn, nút đích, lưu lượng bw.\n"
        "Ở cả 260 mạng, ma trận gồm luồng giữa MỌI cặp nút có thứ tự, tức N×(N−1) luồng. Mỗi mạng có 5 ma trận (0000–0004) khác nhau thật; "
        "ta chỉ bốc ngẫu nhiên 1 ma trận cho mỗi mạng vì 5 ma trận chung bản đồ nên không độc lập, nhân thời gian chạy lên 5 lần mà thông tin thống kê gần như không tăng.\n"
        "Theo bài báo REPETITA, lưu lượng được sinh bằng mô hình hấp dẫn (gravity: nút lớn trao đổi nhiều hơn) rồi co để link đầy nhất đạt 90% — nhóm chưa kiểm tra lại. "
        "Dù thế, ta vẫn sẽ chuẩn hóa lại theo ρ.\n"
        "Nguồn: docs/datasets/topology_zoo.md mục 3.2; data/raw/repetita/Abvt.0003.demands."))
    code_box(s, L, 0.95, 4.6, 2.35, [
        "DEMANDS 506",
        "label    src dest bw",
        "demand_0  0   1   [[23861]]",
        "demand_1  0   2   16518",
        "demand_2  0   3   6370",
        "demand_3  0   4   2346",
        "...  (506 luồng = 23 × 22)",
        ], size=10.5, title="Abvt.0003.demands (rút gọn)")
    table(s, 5.2, 0.95, [1.5, 6.27], [
        ["Trường", "Ý nghĩa"],
        ["`DEMANDS k`", "số luồng của ma trận"],
        ["`label`", "tên luồng"],
        ["`src`, `dest`", "chỉ số nút nguồn và nút đích"],
        ["`bw`", "lưu lượng cần chở (ví dụ luồng 0 → 1 cần 23 861)"]], size=11.5, row_h=0.42)
    add_text(s, 5.2, 3.15, 7.77, 1.2, [
        "Luôn là luồng giữa **mọi cặp nút có thứ tự**: N nút → N × (N − 1) luồng (Abvt: 23 × 22 = 506)",
        "Mỗi mạng có **5 ma trận** khác nhau (`.0000` … `.0004`): ta bốc ngẫu nhiên **1** cho mỗi mạng",
        "Theo bài báo REPETITA, lưu lượng sinh bằng *mô hình hấp dẫn* rồi co sao cho link đầy nhất đạt 90%"],
             size=12, bullet=True, space=4)
    note_box(s, L, 3.4, 4.6, 0.95, ["Đọc dòng `demand_0 0 1 23861`: luồng đi từ nút 0 tới nút 1, cần chở 23 861 đơn vị dữ liệu."],
             size=11.5, fill=LBLUE, line=BLUE)
    gloss(s, L, 4.5, 4.6, 2.25, [
        ("Ma trận lưu lượng", "bảng cho biết mỗi cặp (nguồn, đích) cần gửi bao nhiêu dữ liệu."),
        ("Mô hình hấp dẫn", "nút “lớn” trao đổi nhiều dữ liệu hơn với nhau, giống hai thành phố lớn có nhiều chuyến bay hơn.")],
          title="Giải thích", size=11.5)
    add_text(s, 5.2, 4.4, 7.77, 0.3, "Tóm lại, từ REPETITA ta lấy gì?", size=13.5, bold=True, color=RED)
    table(s, 5.2, 4.75, [3.4, 0.8, 3.57], [
        ["Thông tin", "Dùng?", "Dùng để"],
        ["tọa độ nút (trừ (0, 0)), hai đầu cạnh", "✔", "dựng mạng, tính độ dài link"],
        ["`bw` của cạnh", "✔", "dung lượng link (một chiều = dung lượng chung)"],
        ["luồng (`src`, `dest`, `bw`) của 1 ma trận", "✔", "K luồng của bài toán"],
        ["`weight` (IGP), `delay`", "✘", "không phù hợp mục tiêu của ta"]], size=11, row_h=0.4,
          align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])


# ----------------------------------------------------------------------------- B8-B10: cleaning, selection, split
def b_clean(d: Deck) -> None:
    """REPETITA cleaning slide."""
    s = d.content("Làm sạch dữ liệu REPETITA", (
        "LỜI TRÌNH BÀY: REPETITA có ba điểm cần xử lý.\n"
        "(a) Nhiều mạng có nút ở tọa độ (0, 0) — điểm giữa Đại Tây Dương, không có thành phố nào. Nhóm suy luận đây là chỗ giữ chỗ cho 'chưa biết vị trí' "
        "(TopoHub cũng xóa các nút đó). Nếu giữ, khi thu bản đồ về 10 km thì mọi nút thật bị dồn vào một góc, link thật ngắn đi trung vị 5,4 lần. Nên ta xóa nút và link nối vào. "
        "9 mạng toàn nút (0,0) bị xóa hẳn, còn 251 mạng. Cái giá: luồng có đầu mút bị xóa cũng mất (169/251 mạng, trung vị 36% luồng), và 34 mạng bị chia thành nhiều mảnh.\n"
        "(b) Mỗi link xuất hiện hai lần (hai chiều); ta gộp thành một link vô tuyến, hai chiều dùng chung dung lượng. Vì thế mạng chặt hơn dữ liệu gốc.\n"
        "(c) Nhiều nút trùng tọa độ vì dữ liệu chỉ chính xác đến mức thành phố; ta giữ chúng, link giữa chúng có chi phí rất nhỏ nhưng khác 0.\n"
        "Nguồn: docs/datasets/DATA_PREPARATION.md mục 3; topology_zoo.md mục 3.3."))
    steps = [("a", "Bỏ nút ở tọa độ (0, 0) và các link nối vào nó",
              ["**Vì sao:** (0, 0) là điểm giữa Đại Tây Dương, không phải thành phố nào; ta suy luận đó là chỗ giữ chỗ cho “chưa biết vị trí” (178/260 mạng có)",
               "Nếu giữ, khi thu bản đồ về 10 km mọi nút thật bị dồn vào một góc → link thật ngắn đi trung vị 5,4 lần",
               "Hệ quả: 9 mạng toàn (0, 0) bị xóa → còn **251 mạng**; luồng có đầu mút bị xóa cũng mất (169/251 mạng, trung vị 36% luồng); 34 mạng bị chia thành nhiều mảnh"]),
             ("b", "Gộp hai cạnh có hướng thành một link vô hướng",
              ["Mỗi link vô tuyến chở hai chiều **dùng chung** một dung lượng → mạng chặt hơn dữ liệu gốc (nơi mỗi chiều có dung lượng riêng)",
               "Link song song (88/260 mạng) được gộp thành một link, cộng dung lượng"]),
             ("c", "Giữ các nút trùng vị trí",
              ["Nhiều địa điểm trong cùng một thành phố bị ghi **cùng tọa độ** (dữ liệu chỉ chính xác đến mức thành phố) → link giữa chúng dài 0",
               "Ta cộng thêm ε = 10⁻⁶ vào chi phí để không đúng bằng 0; 91/251 mạng có ít nhất một link ngắn hơn 10 m"])]
    ys, hs = [0.95, 3.42, 5.05], [2.35, 1.5, 1.65]
    for (k, t, ls), y, h in zip(steps, ys, hs):
        box(s, L, y, 0.6, 0.6, k, fill=RED, color=WHITE, bold=True, size=22, shape=MSO_SHAPE.OVAL)
        box(s, 1.1, y, 8.5, h, "", fill=LIGHT2, radius=0.03)
        add_text(s, 1.2, y + 0.05, 8.3, 0.4, t, size=14.5, bold=True, color=RED)
        add_text(s, 1.2, y + 0.45, 8.3, h - 0.5, ls, size=12.5, bullet=True, space=4)
    stat(s, 9.9, 1.0, 3.07, 1.4, "260 → 251", "mạng REPETITA sau khi xóa 9 mạng toàn (0, 0)")
    stat(s, 9.9, 2.6, 3.07, 1.4, "178 / 260", "mạng có ít nhất một nút ở tọa độ (0, 0)")
    stat(s, 9.9, 4.2, 3.07, 1.4, "34", "mạng bị chia thành nhiều mảnh sau khi xóa", accent=BLUE)
    add_text(s, 9.9, 5.75, 3.07, 0.9, "Link “ngắn” hay “dài” luôn tính **sau khi thu bản đồ về 10 km** (xem slide Độ dài link).", size=10.5, color=GREY)


def b_select(d: Deck) -> None:
    """Network selection (funnel) with the Jaccard formula."""
    s = d.content("Chọn mạng Topology Zoo", (
        "LỜI TRÌNH BÀY: Chạy 20 seed × 3 mức nặng nhẹ trên cả 251 mạng là quá đắt, nên nhóm viết một script tất định (có seed) lọc và bốc 65 mạng.\n"
        "(i) Loại mạng có K > 2000 luồng, vì 30 giây không đủ; mạng lớn xét riêng ở thí nghiệm scalability. "
        "(ii) Bỏ bản chụp trùng: cùng một mạng nhưng chụp ở các năm khác nhau (ví dụ Garr2011, Garr2012); nếu hai bản có từ 90% link trùng nhau thì bỏ một bản. "
        "Độ trùng đo bằng chỉ số Jaccard = số link chung / số link của hai bản gộp lại. Còn 181 mạng. "
        "(iii) Chia theo cỡ rồi bốc 25 / 30 / 10 mạng = 65 mạng, mỗi mạng 1 ma trận. "
        "(iv) Mạng có từ 25% link ngắn hơn 30 m (sau khi thu về 10 km) có chi phí gần 0 nên bài toán suy biến; 6 mạng bị thay bằng mạng khác cùng cỡ.\n"
        "Nguồn: docs/datasets/DATA_PREPARATION.md mục 4; configs/repetita.yaml."))
    add_text(s, L, 0.88, W, 0.5, "Chạy 20 seed × 3 mức trên cả 251 mạng là quá đắt → một script tất định (có seed) lọc rồi bốc **65 mạng**.", size=13.5, color=GREY)
    steps = [("251 mạng", "sau làm sạch", LIGHT2),
             ("(i) Loại K > 2000", "30 s không đủ cho mạng lớn hơn; mạng lớn để dành cho thí nghiệm scalability", LIGHT2),
             ("(ii) Bỏ bản chụp trùng", "cùng mạng chụp ở các năm khác nhau: bỏ bản có ≥ 90% link trùng (chỉ số Jaccard)", LIGHT2),
             ("Còn 181 mạng", "nhỏ K < 200: 56 · vừa 200–999: 101 · lớn 1000–2000: 24", LIGHT),
             ("(iii) Bốc 25 / 30 / 10", "= 65 mạng (nhỏ / vừa / lớn), mỗi mạng 1 ma trận", LIGHT)]
    w, g = 2.3, 0.275
    for i, (a, b, f) in enumerate(steps):
        x = L + i * (w + g)
        box(s, x, 1.45, w, 1.75, [(a, {"size": 13.5, "bold": True, "color": RED}), (b, {"size": 11.5})], fill=f, space=4)
        if i:
            arrow(s, x - g + 0.02, 2.3, x - 0.02, 2.3)
    formula_box(s, L, 3.4, 4.6, 1.25, [r"J(A,B)=\frac{|A\cap B|}{|A\cup B|}\geq 0.9"], size=19, fill=WHITE, line=BLUE,
                caption="Jaccard: A, B = tập link của hai bản chụp; J = 1 là giống hệt")
    box(s, 5.1, 3.4, 7.87, 1.25, ["**(iv) Thay mạng suy biến:** mạng có ≥ 25% link ngắn hơn 30 m (sau khi thu về 10 km) có chi phí gần 0 "
                                  "→ bài toán suy biến; **6 mạng** bị thay bằng mạng cùng cỡ."], fill=WHITE, line=ORANGE, size=12.5, align=PP_ALIGN.LEFT)
    card(s, L, 4.85, 4.1, 1.9, "Vì sao chỉ 1 ma trận mỗi mạng?", [
        "5 ma trận của một mạng chung một bản đồ → không độc lập",
        "Kiểm định gom theo mạng nên thêm ma trận hầu như không thêm thông tin, mà nhân thời gian chạy lên 5"], size=11, title_size=13, accent=BLUE)
    card(s, 4.6, 4.85, 4.1, 1.9, "SNDlib", [
        "Dùng **25 mạng** (trừ `brain`)",
        "`brain` (161 nút, 14 311 luồng) chỉ dùng cho thí nghiệm scalability"], size=11, title_size=13, accent=BLUE)
    gloss(s, 8.83, 4.85, 4.14, 1.9, [
        ("K", "số luồng của mạng"),
        ("Scalability", "thí nghiệm tăng dần cỡ bài toán để xem thuật toán còn chạy nổi không"),
        ("Tất định / seed", "chạy lại cho đúng kết quả cũ")], title="Giải thích", size=11)


def b_split(d: Deck) -> None:
    """Network split slide (Table 1 of paper.tex) with the meaning of tuning / sensitivity / test."""
    s = d.content("Chia tập mạng: chỉnh tham số / độ nhạy / test", (
        "LỜI TRÌNH BÀY: Tổng cộng 90 mạng (25 SNDlib + 65 Topology Zoo) chia KHÔNG GIAO NHAU thành ba tập. "
        "Giống như đề ôn thi và đề thi thật: tham số thuật toán được chọn trên tập chỉnh, rồi báo cáo kết quả trên tập test chưa từng thấy.\n"
        "Tập chỉnh (11 mạng): chọn tham số của thuật toán. Tập độ nhạy (11 mạng): thay một tham số xem kết quả đổi bao nhiêu (sensitivity) và ablation (tắt từng thành phần để xem nó đóng góp bao nhiêu). "
        "Tập test (68 mạng): chỉ để báo cáo kết quả chính.\n"
        "Bảng: mỗi ô là nhỏ nhất / trung vị / lớn nhất. Ngoài ra brain dành riêng cho scalability.\n"
        "Nguồn: paper.tex Bảng 1 (đo trên instance sau khi dựng, ρ = 0,4); configs/network_split.yaml."))
    add_text(s, L, 0.88, 4.2, 0.9, "**90 mạng** (25 SNDlib + 65 Topology Zoo) chia **không giao nhau** thành 3 tập", size=13)
    for i, (big, small, col) in enumerate([("11", "tập chỉnh (tuning): chọn tham số thuật toán", BLUE),
                                           ("11", "tập độ nhạy: sensitivity + ablation", ORANGE),
                                           ("68", "tập test: chỉ báo cáo kết quả chính", RED)]):
        stat(s, L, 1.7 + i * 1.35, 4.2, 1.2, big, small, accent=col)
    rows = [["Nguồn", "Tập", "Số mạng", "Nút", "Link", "K (luồng)"],
            ["SNDlib", "chỉnh", "4", "12 / 23,5 / 65", "18 / 40,5 / 108", "66 / 381 / 1869"],
            ["SNDlib", "độ nhạy", "4", "12 / 27,5 / 50", "15 / 46 / 88", "67 / 255 / 662"],
            ["SNDlib", "test", "17", "10 / 24 / 54", "21 / 49 / 89", "22 / 396 / 1501"],
            ["Topology Zoo", "chỉnh", "7", "3 / 16 / 34", "2 / 20 / 46", "6 / 240 / 1122"],
            ["Topology Zoo", "độ nhạy", "7", "6 / 24 / 45", "6 / 29 / 56", "30 / 552 / 1972"],
            ["Topology Zoo", "test", "51", "5 / 19 / 43", "3 / 25 / 70", "8 / 342 / 1806"],
            ["SNDlib `brain`", "scalability", "1", "161", "166", "14 311"]]
    table(s, 4.85, 0.95, [1.5, 1.15, 0.85, 1.5, 1.6, 1.5], rows, size=11.5, row_h=0.4,
          align=[PP_ALIGN.LEFT, PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 4)
    add_text(s, 4.85, 4.2, 8.1, 0.3, "Mỗi ô: nhỏ nhất / trung vị / lớn nhất.", size=10.5, color=GREY, italic=True)
    gloss(s, 4.85, 4.55, 8.12, 2.2, [
        ("Tập chỉnh (tuning)", "dùng để chọn tham số thuật toán — như đề ôn thi."),
        ("Tập độ nhạy", "đổi từng tham số (mức tải ρ, λ…) để xem kết quả nhạy đến đâu; và **ablation**: tắt từng thành phần của thuật toán để biết nó đóng góp bao nhiêu."),
        ("Tập test", "chỉ dùng để báo cáo kết quả chính — như đề thi thật; các tham số được phân tích **chưa từng được chọn** trên chính các mạng này."),
        ("Cách chia", "6 mạng chia theo cỡ + 5 mạng bốc từ tập test cũ (phân tầng theo cỡ, có seed); SNDlib mà nhóm đã xem kết quả khi thiết kế bị đưa ra khỏi tập test.")],
          title="Giải thích", size=11)


# ----------------------------------------------------------------------------- B11-B15: UAV model, formulas
def b_uav(d: Deck) -> None:
    """UAV network model slide: mapping from dataset concepts to UAV concepts, with the abilene map."""
    s = d.content("Mô hình mạng UAV", (
        "LỜI TRÌNH BÀY: Sau làm sạch, ta đổi mạng viễn thông thành mạng UAV theo bảng ánh xạ bên phải. Mỗi nút là một UAV đặt tại vị trí thật; mỗi link là một đường truyền vô tuyến điểm-điểm giữa hai UAV, hai chiều dùng chung dung lượng.\n"
        "Bối cảnh: sau thiên tai, đội UAV làm trạm chuyển tiếp (relay) để chuyền dữ liệu từ đội cứu hộ, camera, cảm biến về trung tâm chỉ huy qua nhiều chặng. "
        "Mỗi luồng đi trọn trên một đường, giống như một xe tải chở nguyên lô hàng, không chia lô hàng thành nhiều xe. "
        "UAV không phải đầu mút của luồng nào chỉ làm nhiệm vụ trung chuyển.\n"
        "Dataset không có dữ liệu pin nên ta không mô phỏng pin: 'hết pin' = sự kiện ngẫu nhiên chọn một UAV tự ngắt.\n"
        "Hình: mạng abilene (12 UAV, 15 link), dựng bằng chính code của dự án. Nguồn: docs/datasets/UAV_MODEL.md mục 1."))
    pic(s, "uav_map_abilene", L, 0.95, w=5.4)
    add_text(s, L, 4.1, 5.4, 0.5, "`abilene`: 12 UAV, 15 link, 132 luồng (độ dày nét ∝ dung lượng; các link bằng nhau vì mỗi link 1 module)",
             size=10.5, color=GREY, align=PP_ALIGN.CENTER)
    gloss(s, L, 4.7, 5.4, 2.05, [
        ("Relay (trạm trung chuyển)", "UAV nhận dữ liệu rồi chuyển tiếp cho UAV kế bên."),
        ("Đa chặng", "dữ liệu đi qua nhiều link liên tiếp, mỗi link là một chặng."),
        ("Không tách luồng", "mỗi luồng đi trọn trên một đường (một xe chở nguyên lô hàng)."),
        ("UAV chỉ trung chuyển", "UAV không phải nguồn hay đích của luồng nào.")], title="Giải thích", size=11)
    rows = [["Trong dataset", "Trong bài toán UAV"],
            ["Nút (router, thành phố)", "**một UAV** đặt tại vị trí thật; chỉ độ dài link được dùng"],
            ["Link", "đường truyền **vô tuyến điểm–điểm** giữa hai UAV; hai chiều **dùng chung** dung lượng u_e"],
            ["Dung lượng link", "u_e, cố định trong một instance (sự kiện có thể giảm)"],
            ["Chi phí", "c_e cho **một đơn vị** lưu lượng đi qua link e (slide Độ dài link)"],
            ["Luồng (s, t, d)", "dữ liệu từ nguồn s (đội cứu hộ, camera…) tới đích t (trung tâm chỉ huy), khối lượng d; đi trọn trên **một đường**"],
            ["Không có dữ liệu pin", "không mô phỏng pin; “UAV hết pin” = sự kiện **UAV tự ngắt**"]]
    table(s, 6.0, 0.95, [2.1, 4.87], rows, size=11.5, row_h=0.72)


def b_geo(d: Deck) -> None:
    """Link length (haversine) and cost, as LaTeX formulas with a worked example on a real abilene link."""
    s = d.content("Độ dài link và chi phí", (
        "LỜI TRÌNH BÀY: Mỗi link cần hai con số: độ dài và chi phí. Độ dài tính từ kinh độ, vĩ độ của hai UAV bằng công thức haversine "
        "— khoảng cách đường chim bay trên mặt cầu (Trái Đất). Không chiếu phẳng vì chi phí tỉ lệ với bình phương độ dài, nên sai 5% độ dài là sai ~10% chi phí; "
        "các phép chiếu phẳng sai hơn 5% ở 19/244 mạng.\n"
        "Bước 1: h là đại lượng trung gian. Bước 2: δ là góc ở tâm Trái Đất giữa hai điểm (radian). "
        "Bước 3: thu nhỏ bản đồ để hai nút xa nhau nhất cách đúng A = 10 km (một hệ số chung cho mọi link nên không đổi thứ tự đường rẻ/đắt). "
        "Bước 4: chi phí để chuyển một đơn vị dữ liệu qua link bằng κ nhân bình phương độ dài, cộng ε rất nhỏ để link giữa hai UAV trùng vị trí không có chi phí đúng 0.\n"
        "Vì sao bình phương? Theo suy hao không gian tự do, công suất phát cần để giữ cùng chất lượng sóng tăng theo d² (như Ni và cs., 2026) — đây là suy luận của nhóm, không phải câu trong bài báo đó. "
        "So với chi phí ∝ d, bình phương làm khoảng 1/3 số luồng đổi đường rẻ nhất, và đường dài thêm ~22% số chặng.\n"
        "LaTeX của công thức: h=\\sin^2\\frac{\\Delta\\varphi}{2}+\\cos\\varphi_i\\cos\\varphi_j\\sin^2\\frac{\\Delta\\psi}{2}; \\delta=2\\,\\mathrm{atan2}(\\sqrt h,\\sqrt{1-h}); "
        "L_{ij}=\\frac{A}{\\delta_{max}}\\delta_{ij}; c_e=\\kappa L_e^2+\\varepsilon.\n"
        "Nguồn: docs/datasets/UAV_MODEL.md mục 2, PROJECTION.md; src/core/uav.py."))
    rows = [
        (r"h=\sin^{2}\frac{\Delta\varphi}{2}+\cos\varphi_i\,\cos\varphi_j\,\sin^{2}\frac{\Delta\psi}{2}",
         "**φ** = vĩ độ, **ψ** = kinh độ (radian); i, j là hai đầu link; Δφ = φ_j − φ_i, Δψ = ψ_j − ψ_i. h chỉ là đại lượng trung gian."),
        (r"\delta_{ij}=2\,\mathrm{atan2}\left(\sqrt{h},\ \sqrt{1-h}\right)",
         "**δ** = góc ở tâm Trái Đất giữa hai UAV (radian). Nhân với bán kính Trái Đất (6371 km) là ra khoảng cách đường chim bay."),
        (r"L_{ij}=\frac{A}{\delta_{\max}}\;\delta_{ij}",
         "Thu bản đồ: δ_{max} = góc của cặp UAV xa nhau nhất, **A = 10 km**. Một hệ số chung cho mọi link nên không đổi thứ tự đường rẻ / đắt."),
        (r"c_e=\kappa\,L_e^{2}+\varepsilon",
         "**c_e** = chi phí chuyển một đơn vị dữ liệu qua link e; κ = 1; ε = 10⁻⁶ (để link giữa hai UAV trùng vị trí không có chi phí đúng 0).")]
    for i, (f, t) in enumerate(rows):
        y = 0.95 + i * 1.2
        box(s, L, y + 0.05, 0.45, 0.45, str(i + 1), fill=RED, color=WHITE, bold=True, size=14, shape=MSO_SHAPE.OVAL)
        p = tex(s, f, 1.0, y, size=19, max_w=6.8)
        p.top = Inches(y + 0.05 + (0.5 - p.height / 914400) / 2) if p.height / 914400 < 0.5 else Inches(y)
        add_text(s, 1.0, y + 0.55, 6.8, 0.62, t, size=11.5, color=INK)
    box(s, 7.95, 0.95, 5.02, 3.05, [
        ("Ví dụ thật: link Chicago – New York của `abilene`", {"size": 12.5, "bold": True, "color": RED}),
        ("φ_i = 41,83°, ψ_i = −87,62°;  φ_j = 40,78°, ψ_j = −73,97°", {"size": 12}),
        ("Δφ = −1,05°, Δψ = 13,65°  ⇒  h = 0,00805", {"size": 12}),
        ("δ = 0,1797 rad (≈ 1145 km ngoài đời thật)", {"size": 12}),
        ("Cặp xa nhất: New York – Sunnyvale, δ_{max} = 0,6456 rad", {"size": 12}),
        ("L = 10 / 0,6456 × 0,1797 = **2,78 km**", {"size": 12.5}),
        ("c = 2,78² ≈ **7,75** (mỗi đơn vị lưu lượng đi qua link này tốn 7,75)", {"size": 12})],
        fill=LIGHT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=3)
    gloss(s, 7.95, 4.15, 5.02, 2.6, [
        ("Vì sao haversine, không chiếu phẳng?", "chi phí ∝ L² nên sai 5% độ dài là sai ≈ 10% chi phí; phép chiếu phẳng sai > 5% ở 19/244 mạng."),
        ("Vì sao bình phương?", "suy hao không gian tự do: công suất phát cần để giữ chất lượng sóng ∝ d² (suy luận theo Ni và cs., 2026). "
         "So với chi phí ∝ d: đổi đường rẻ nhất của ≈ 1/3 số luồng; đường dài thêm ≈ 22% số chặng."),
        ("Haversine", "công thức tính khoảng cách đường chim bay giữa hai điểm trên mặt cầu từ kinh độ, vĩ độ.")], title="Giải thích", size=11)
    add_text(s, L, 5.85, 7.4, 0.9, "Chỉ **độ dài link** được dùng; không có tọa độ phẳng nào trong mô hình. Thu bản đồ về 10 km chỉ nhân mọi chi phí với cùng một hệ số, "
             "nên không đổi thứ hạng thuật toán.", size=11, color=GREY)


def b_rho(d: Deck) -> None:
    """Load level rho: calibration of traffic with the min-max-utilisation LP, with a worked abilene example."""
    s = d.content("Dung lượng và mức tải ρ: chuẩn hóa lưu lượng", (
        "LỜI TRÌNH BÀY: Dung lượng và lưu lượng đến từ các nguồn khác nhau, nên giá trị tuyệt đối của lưu lượng không có ý nghĩa; ta phải chuẩn hóa. "
        "Dung lượng link: SNDlib lấy module đầu tiên; REPETITA lấy bw một chiều làm dung lượng chung.\n"
        "Mức đầy (utilization) của link e = tải trên link / dung lượng = ℓ_e / u_e. "
        "Hình dung: có rất nhiều xe cần đi qua một mạng đường, ta được phép chia nhỏ mỗi đoàn xe ra nhiều tuyến. Hỏi: chia thế nào để đoạn đường đông nhất vẫn thoáng nhất? "
        "Đó là một bài toán quy hoạch tuyến tính (LP) gọi là min-max utilization; mức đầy của đoạn đông nhất ở lời giải tối ưu là z∗.\n"
        "Ta chọn một số ρ (ví dụ 0,4) rồi nhân mọi lưu lượng với ρ / z∗₀ để đoạn đông nhất đúng bằng ρ. Vì z∗ tỉ lệ tuyến tính với lưu lượng nên chỉ cần giải LP một lần. "
        "Các luồng giữ đúng tỉ lệ so với nhau như dữ liệu gốc.\n"
        "Ví dụ abilene (số đo bằng code dự án): với lưu lượng thô, z∗₀ = 25,5 (đoạn đông nhất bị vượt 25 lần dù đã tách luồng); hệ số co = 0,4/25,5 = 0,0157; "
        "luồng IPLSng_STTLng từ 3580 xuống 56,1; sau co z∗ = 0,4. ρ = 0,4 là mức chính; 0,6 và 0,8 chỉ dùng cho độ nhạy.\n"
        "Lưu ý: ρ chỉ mô tả mạng ở thời điểm đầu; sự kiện nhắm vào chỗ đông nên sau vài sự kiện mạng gần bão hòa.\n"
        "Nguồn: docs/datasets/UAV_MODEL.md mục 3–5; src/core/uav.py (calibrate_demands)."))
    add_text(s, L, 0.9, 6.5, 1.5, [
        "**Mức đầy** (utilization) của link e = tải ÷ dung lượng = ℓ_e / u_e  (ℓ_e: tổng lưu lượng các luồng đang đi qua e)",
        "Hình dung: một đoàn xe đi qua mạng đường, được **phép chia nhỏ** ra nhiều tuyến. Chia sao để **đoạn đông nhất vẫn thoáng nhất**? "
        "Mức đầy của đoạn đó là z∗"], size=12.5, bullet=True, space=5)
    formula_box(s, L, 2.5, 6.5, 1.55, [r"z_0^{*}=\min\ \max_{e\in E}\ \frac{\ell_e}{u_e}"], size=22,
                fill=LIGHT, caption="z∗₀: nghiệm LP “min–max utilization” trên mạng ban đầu G₀ (cho phép tách luồng)")
    formula_box(s, L, 4.2, 6.5, 1.3, [r"d_k\ \leftarrow\ \frac{\rho}{z_0^{*}}\;d_k"], size=22, fill=LIGHT, line=RED,
                caption="Nhân mọi lưu lượng với ρ / z∗₀ → đoạn đông nhất đúng bằng ρ")
    add_text(s, L, 5.6, 6.5, 1.15, [
        "z∗ tuyến tính theo (d_k) nên chỉ cần giải LP **một lần**; các luồng giữ nguyên **tỉ lệ** như dữ liệu gốc",
        "ρ chỉ mô tả mạng lúc đầu: sự kiện nhắm vào chỗ đông nên sau vài sự kiện mạng gần bão hòa"], size=11.5, bullet=True, space=3)
    box(s, 7.1, 0.95, 5.87, 2.3, [
        ("Ví dụ thật: `abilene`", {"size": 13, "bold": True, "color": RED}),
        ("Lưu lượng thô: z∗₀ = **25,5** (đoạn đông nhất vượt dung lượng 25 lần, dù đã tách luồng)", {"size": 12.5}),
        ("Hệ số co = 0,4 / 25,5 ≈ **0,0157**", {"size": 12.5}),
        ("Luồng IPLSng → STTLng: 3580 → **56,1**", {"size": 12.5}),
        ("Sau khi co: z∗ = **0,4** ✔", {"size": 12.5})], fill=LIGHT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=3)
    add_text(s, 7.1, 3.4, 5.87, 0.3, "Đoạn đông nhất đầy bao nhiêu (lời giải tách luồng tốt nhất)", size=11.5, color=GREY)
    for i, (rho, lab, col) in enumerate([(0.4, "ρ = 0,4 · **mức chính**", RED), (0.6, "ρ = 0,6 · chỉ độ nhạy", ORANGE),
                                         (0.8, "ρ = 0,8 · chỉ độ nhạy", "7F7F7F")]):
        y = 3.75 + i * 0.75
        box(s, 7.1, y, 5.87, 0.38, "", fill="E7E6E6", radius=0.3)
        box(s, 7.1, y, 5.87 * rho, 0.38, "", fill=col, radius=0.3)
        add_text(s, 7.1, y + 0.38, 5.87, 0.3, lab, size=11.5)
    note_box(s, 7.1, 5.95, 5.87, 0.8, ["**LP** (quy hoạch tuyến tính): tối ưu với biến liên tục, cho phép chia một luồng ra nhiều đường nên cho kết quả **tốt hơn hoặc bằng** bài toán thật (không tách)."],
             size=10.5)


def b_objective(d: Deck) -> None:
    """Problem and objective function F, with each term explained."""
    s = d.content("Bài toán và hàm mục tiêu", (
        "LỜI TRÌNH BÀY: Một lời giải S gán cho mỗi luồng k một đường P_k từ nguồn tới đích (hoặc bỏ luồng đó). Hàm mục tiêu F gồm bốn số hạng, càng nhỏ càng tốt:\n"
        "① Chi phí định tuyến: mỗi luồng trả lưu lượng d_k nhân tổng đơn giá các link trên đường.\n"
        "② Phạt bỏ luồng: luồng không có đường bị phạt M cho mỗi đơn vị lưu lượng.\n"
        "③ Phạt quá tải: tổng lượng vượt dung lượng trên các link, nhân M.\n"
        "④ Phạt churn: λ nhân số luồng phải đổi đường so với lời giải trước S^prev. Pha 1 đặt λ = 0; Pha 2 đặt λ theo công thức ở slide sau.\n"
        "Chỉ có MỘT hàm evaluate chấm điểm cho mọi thuật toán và mọi phép đo. Churn được tính cho mọi thuật toán, kể cả thuật toán giải từ đầu không đọc S^prev.\n"
        "Bài toán động: mạng thay đổi qua chuỗi tối đa T = 10 sự kiện G_0→G_1→…→G_T. Sau sự kiện t, thuật toán nhận G_t, lời giải trước S_{t-1} của chính nó và 30 giây, rồi trả về S_t.\n"
        "LaTeX: F(S;S^{prev})=\\sum_{k:P_k\\neq\\emptyset}d_k c(P_k)+M\\sum_{k:P_k=\\emptyset}d_k+M\\,o(S)+\\lambda\\,|\\{k:P_k\\neq P_k^{prev}\\}|\n"
        "Nguồn: paper.tex mục Bài toán và ký hiệu; src/core/evaluate.py."))
    formula_box(s, L, 0.95, W, 1.2, [r"F(S;S^{\mathrm{prev}})=\sum_{k:\,P_k\neq\emptyset}d_k\,c(P_k)\;+\;M\!\!\sum_{k:\,P_k=\emptyset}\!\!d_k\;+\;M\,o(S)\;+\;\lambda\,\left|\{k:\ P_k\neq P_k^{\mathrm{prev}}\}\right|"],
                size=19, fill=LIGHT, line=RED)
    heads = [("① Chi phí định tuyến", RED, r"c(P)=\sum_{e\in P}c_e",
              "mỗi luồng trả **lưu lượng d_k × tổng đơn giá c_e** của các link trên đường P_k"),
             ("② Phạt bỏ luồng", ORANGE, r"M\sum_{k:\,P_k=\emptyset}d_k",
              "luồng không có đường (P_k = ∅) bị phạt M **cho mỗi đơn vị** lưu lượng"),
             ("③ Phạt quá tải", BLUE, r"o(S)=\sum_{e}\max\{0,\ \ell_e-u_e\}",
              "tổng lượng vượt dung lượng; ℓ_e = tổng lưu lượng các luồng đi qua link e"),
             ("④ Phạt churn", DRED, r"\lambda\left|\{k:\ P_k\neq P_k^{\mathrm{prev}}\}\right|",
              "λ × số luồng **đổi đường** so với lời giải trước S^prev")]
    w, g = 3.0, 0.2
    for i, (t, col, f, txt) in enumerate(heads):
        x = L + i * (w + g)
        box(s, x, 2.35, w, 0.45, t, fill=col, color=WHITE, bold=True, size=13)
        box(s, x, 2.8, w, 1.9, "", fill=LIGHT2, radius=0.03)
        p = tex(s, f, x + 0.05, 2.9, size=17, max_w=w - 0.1, align="center")
        add_text(s, x + 0.08, 3.6, w - 0.16, 1.1, txt, size=12)
    gloss(s, L, 4.9, 7.0, 1.85, [
        ("S = (P₁, …, P_K)", "lời giải: mỗi luồng k một **đường đơn** P_k (không đi lại một nút) từ s_k tới t_k, hoặc P_k = ∅ nếu bỏ luồng"),
        ("d_k, c_e, u_e", "lưu lượng của luồng k; chi phí và dung lượng của link e"),
        ("Churn", "số luồng phải đổi đường: giống đổi tuyến của nhiều xe một lúc thì gây xáo trộn, nên bị phạt")], title="Ký hiệu", size=11)
    gloss(s, 7.55, 4.9, 5.42, 1.85, [
        ("M", "hệ số phạt cho mỗi đơn vị bỏ luồng / quá tải; đủ lớn để bỏ luôn tệ hơn chở"),
        ("λ", "hệ số phạt cho mỗi luồng đổi đường (Pha 1: λ = 0)"),
        ("Một hàm chấm duy nhất", "mọi thuật toán và mọi phép đo dùng cùng một hàm evaluate")], title="Hai hệ số phạt", size=11, accent=BLUE, fill=LBLUE)


def b_s0(d: Deck) -> None:
    """Initial solution S0, lambda and M with formulas and the abilene numbers."""
    s = d.content("Lời giải ban đầu S₀, hệ số phạt λ và M", (
        "LỜI TRÌNH BÀY: S0 là điểm xuất phát chung: lời giải của mạng ban đầu G0, trước khi có sự kiện nào. Mọi thuật toán xuất phát từ cùng S0.\n"
        "S0 tính bằng MILP — quy hoạch tuyến tính nguyên hỗn hợp: chọn cho mỗi luồng đúng một đường trong danh sách ứng viên sao cho tổng chi phí nhỏ nhất và không link nào quá tải. "
        "Bộ giải (HiGHS/OR-Tools) tìm nghiệm tối ưu, hoặc nghiệm tốt nhất trong 60 giây. Tính một lần cho mỗi (mạng, ρ, κ_p) và lưu lại; 113 file: 112 optimal, 1 hết thời gian.\n"
        "λ (phạt mỗi luồng đổi đường) đặt theo thang chi phí: λ = m_λ × c̄, với c̄ là chi phí trung bình mỗi luồng của S0. Pha 2: m_λ = 1; độ nhạy quét m_λ ∈ {0; 0,5; 1; 2}. "
        "Phạt là hằng số cho mỗi luồng, không nhân với lưu lượng.\n"
        "M = 10 × đơn giá lớn nhất của đường rẻ nhất trên G0, nên bỏ hoặc làm quá tải một đơn vị luôn đắt hơn chở nó. Tính một lần cho mỗi kịch bản, giữ cố định.\n"
        "Ví dụ abilene (ρ = 0,4): S0 chi phí 764 877 cho 132 luồng, MILP tối ưu → c̄ ≈ 5794 → λ ≈ 5794; M ≈ 306,2. (Chi phí S0 trùng cận dưới LP.)\n"
        "LaTeX: \\bar c=\\mathrm{cost}(S_0)/n_0; \\lambda=m_\\lambda\\bar c; M=10\\max_k c(P_k^{min}).\n"
        "Nguồn: paper.tex mục Lời giải ban đầu S0 và λ; data/initial/rho0.4/sndlib/abilene.json; scripts/make_initial_solutions.py."))
    card(s, L, 0.95, 6.2, 3.3, "S₀: điểm xuất phát chung", [
        "S₀ là lời giải của mạng ban đầu G₀ (chưa có sự kiện); **mọi thuật toán xuất phát từ cùng S₀**",
        "Tính bằng **MILP** trên tập đường ứng viên, giới hạn 60 s; tính một lần cho mỗi (mạng, ρ, κ_p) rồi lưu lại",
        "113 file: **112 tối ưu**, 1 hết thời gian",
        "Scalability: giới hạn 600 s, cả 5 mức đều tối ưu"], size=13.5)
    card(s, 6.77, 0.95, 6.2, 3.3, "Hệ số phạt λ và M", [
        "**λ** phạt mỗi luồng đổi đường: đặt theo thang chi phí, là hằng số cho mỗi luồng (không nhân theo lưu lượng)",
        "Pha 2: m_λ = 1; độ nhạy quét m_λ ∈ {0; 0,5; 1; 2}; Pha 1: λ = 0",
        "**M** phạt bỏ luồng / quá tải: bỏ hoặc làm quá tải 1 đơn vị luôn đắt hơn chở nó; tính một lần cho mỗi kịch bản"],
         accent=BLUE, size=13.5)
    formula_box(s, L, 4.4, 4.05, 1.0, [r"\bar c=\frac{\mathrm{cost}(S_0)}{n_{\mathrm{routed}}}"], size=18, fill=LIGHT,
                caption="c̄ = chi phí trung bình mỗi luồng chở được của S₀")
    formula_box(s, 4.55, 4.4, 4.05, 1.0, [r"\lambda=m_\lambda\,\bar c"], size=20, fill=LIGHT, line=RED,
                caption="m_λ = 1 ở Pha 2")
    formula_box(s, 8.73, 4.4, 4.24, 1.0, [r"M=10\cdot\max_k\ c\!\left(P_k^{\min}\right)"], size=17, fill=LIGHT,
                caption="P_k^min = đường rẻ nhất của luồng k trên G₀")
    box(s, L, 5.55, 5.2, 1.2, [("Ví dụ thật: `abilene`, ρ = 0,4", {"size": 12, "bold": True, "color": RED}),
                               ("cost(S₀) = 764 877 cho 132 luồng → c̄ ≈ 5794 → **λ ≈ 5794**; **M ≈ 306,2**", {"size": 11.5})],
        fill=WHITE, line=RED, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=3)
    gloss(s, 5.7, 5.55, 7.27, 1.2, [
        ("MILP", "quy hoạch tuyến tính nguyên hỗn hợp: **chọn đúng 1 đường** cho mỗi luồng, tổng chi phí nhỏ nhất, không link nào quá tải; bộ giải tìm nghiệm tối ưu hoặc tốt nhất trong thời hạn."),
        ("LP", "bản nới lỏng cho phép tách luồng → làm cận dưới cho chi phí.")], title="Giải thích", size=10.5)


# ----------------------------------------------------------------------------- B16-B17: candidate paths
def b_paths(d: Deck) -> None:
    """Shared candidate path set: why it exists and its three layers."""
    s = d.content("Tập đường ứng viên dùng chung (1/2)", (
        "LỜI TRÌNH BÀY: Một luồng có thể đi theo rất nhiều đường trong mạng, số đường tăng theo hàm mũ; nếu để thuật toán tự tìm trong tất cả thì quá lớn. "
        "Nên mỗi luồng k chỉ được chọn trong một danh sách ngắn Π_k các đường ứng viên trên mạng G_t hiện tại. Mọi thuật toán chọn trong cùng một nền này nên so sánh công bằng.\n"
        "Danh sách có 3 lớp: (1) Phần Yen: 10 đường đơn rẻ nhất tìm bằng thuật toán Yen (chỉ xét chi phí, chưa xét tải). "
        "(2) Phần LP: các đường mà lời giải LP cận dưới dùng cho luồng đó; LP biết dung lượng nên có những đường vòng mà Yen không liệt kê. "
        "(3) Đường cũ: nếu đường của lời giải trước vẫn hợp lệ và chưa có trong danh sách thì thêm vào.\n"
        "Thuật toán giải từ đầu (B1 greedy, MILP, B3 GA) dùng Π^cold = Y ∪ L, không nhận đường cũ; thuật toán dùng lời giải cũ (B2, B4, B5, WIR-GA) dùng Π^warm = Π^cold ∪ {P^prev}. "
        "'Cùng nền' nghĩa là cùng Y ∪ L và cùng hàm chấm, không phải cùng thông tin đầu vào.\n"
        "Cập nhật Yen tăng dần sau sự kiện (chỉ chạy lại cho luồng bị ảnh hưởng). Thời gian dựng ghi ở cột riêng, không tính vào ngân sách 30 giây của thuật toán.\n"
        "Nguồn: paper.tex mục Tập đường ứng viên; docs/methods/PATH_REPRESENTATION.md."))
    add_text(s, L, 0.88, W, 0.75, "Một luồng có thể đi theo cực nhiều đường (số đường tăng theo hàm mũ theo số link). Để mọi thuật toán làm việc trên cùng một không gian nhỏ, "
             "mỗi luồng k chỉ được chọn trong danh sách **Π_k** trên mạng G_t hiện tại.", size=12.5, color=GREY)
    layers = [("① Phần Yen  Y_k", "**10 đường đơn rẻ nhất** (giữ cả đường hòa chi phí) trên các link còn dùng được, chỉ xét chi phí, chưa xét tải", RED),
              ("② Phần LP  L_k", "các đường mà **lời giải LP** dùng cho luồng đó (LP chia luồng thành nhiều đường). LP biết dung lượng nên có những đường vòng mà Yen không liệt kê", ORANGE),
              ("③ Đường cũ  P_k^prev", "đường của lời giải trước, **nếu còn hợp lệ** trên G_t và chưa có trong danh sách; thêm vào cuối", BLUE)]
    for i, (a, b, col) in enumerate(layers):
        y = 1.75 + i * 1.2
        box(s, L, y, 2.5, 1.05, a, fill=col, color=WHITE, bold=True, size=14)
        box(s, 2.9, y, 5.5, 1.05, b, fill=LIGHT2, size=11.5, align=PP_ALIGN.LEFT, radius=0.04)
    formula_box(s, 8.65, 1.75, 4.32, 1.5, [r"\Pi^{\mathrm{cold}}=Y\cup L"], size=20, fill=LIGHT, line=RED,
                caption="giải từ đầu: B1, MILP, B3 (không nhận đường cũ)")
    formula_box(s, 8.65, 3.4, 4.32, 1.5, [r"\Pi^{\mathrm{warm}}=\Pi^{\mathrm{cold}}\cup\{P^{\mathrm{prev}}\}"], size=18, fill=LBLUE,
                line=BLUE, caption="dùng lời giải cũ: B2, B4, B5, WIR-GA")
    gloss(s, L, 5.4, 6.3, 1.35, [
        ("Thuật toán Yen", "tìm K đường **đơn** (không đi lại một nút) rẻ nhất giữa hai nút, theo thứ tự chi phí tăng dần."),
        ("“Cùng nền”", "cùng Y ∪ L và cùng hàm chấm; **không** phải cùng thông tin đầu vào.")], title="Giải thích", size=10.5)
    note_box(s, 6.85, 5.4, 6.12, 1.35, [
        "Yen được cập nhật **tăng dần** sau mỗi sự kiện (chỉ chạy lại cho luồng bị ảnh hưởng)",
        "Thời gian dựng tập đường ghi ở cột riêng, **không** tính vào ngân sách 30 s của thuật toán"], size=11.5)


def b_paths2(d: Deck) -> None:
    """Candidate paths (2/2): a real flow of abilene with its three cheapest candidate paths."""
    s = d.content("Tập đường ứng viên (2/2): ví dụ một luồng thật", (
        "LỜI TRÌNH BÀY: Lấy luồng IPLSng → STTLng của abilene (Indianapolis → Seattle), lưu lượng 56,1 sau chuẩn hóa. "
        "Ba hình là ba đường rẻ nhất trong danh sách ứng viên (đường đỏ; s = nguồn, t = đích).\n"
        "Đường 1 đi Indianapolis – Kansas City – Denver – Seattle, đơn giá 22,66 nên chi phí luồng = 56,1 × 22,66 ≈ 1271. Đường 2 đi vòng qua Sunnyvale, đơn giá 29,25. "
        "Đường 3 đi vòng về phía nam qua Atlanta và Houston, đơn giá 33,03.\n"
        "Thuật toán không cần nghĩ tới mọi đường: nó chỉ chọn 1 trong ≤ 10 đường này cho mỗi luồng. Nếu đường 1 bị đứt hoặc đầy, nó chuyển sang đường 2 hoặc 3 — việc đổi đường này được tính là 1 churn. "
        "Ở abilene, trung bình mỗi luồng có ≈ 7,2 đường ứng viên.\n"
        "Số đo bằng code dự án (build_candidates với lp_paths = True, ρ = 0,4). Hình: scripts/make_slide_figures.py."))
    add_text(s, L, 0.88, W, 0.62, "Luồng `IPLSng → STTLng` của `abilene` (Indianapolis → Seattle), lưu lượng d = 56,1. Ba đường rẻ nhất trong Π_k (đường đỏ; **s** = nguồn, **t** = đích):",
             size=12.5, color=GREY)
    pic(s, "paths_example", 0.6, 1.45, w=12.1)
    rows = [["Đường", "Các nút đi qua", "Số chặng", "Đơn giá c(P)", "Chi phí d_k · c(P)"],
            ["1 (rẻ nhất)", "IPLSng → KSCYng → DNVRng → STTLng", "3", "22,66", "≈ 1271"],
            ["2", "IPLSng → KSCYng → DNVRng → SNVAng → STTLng", "4", "29,25", "≈ 1641"],
            ["3", "IPLSng → ATLAng → HSTNng → KSCYng → DNVRng → STTLng", "5", "33,03", "≈ 1853"]]
    table(s, L, 4.15, [1.3, 6.1, 1.2, 1.7, 2.3], rows, size=11.5, row_h=0.4,
          align=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    note_box(s, L, 5.85, W, 0.9, [
        "Thuật toán chỉ chọn **1 trong ≤ 10 đường** cho mỗi luồng (ở abilene trung bình ≈ 7,2 đường); nếu đường 1 đứt hoặc đầy, nó chuyển sang đường 2 hoặc 3 và việc đổi đường tính là **1 churn**",
        "Đơn giá c(P) = tổng chi phí c_e của các link trên đường (đơn vị chi phí cho mỗi đơn vị lưu lượng)"], size=11.5)


# ----------------------------------------------------------------------------- B18-B23: events
def b_events(d: Deck) -> None:
    """Event model slide: three event types with analogies and the congestion formula."""
    s = d.content("Mô hình sự kiện", (
        "LỜI TRÌNH BÀY: Một sự kiện là một thay đổi của mạng tại thời điểm t: mạng G_{t-1} thành G_t. Mỗi lượt có đúng MỘT sự kiện, nhưng có thể tác động nhiều link cùng lúc. Có ba loại. "
        "Ví dụ đời thường với mạng đường bộ: đứt link là sập một cây cầu; nghẽn là con đường bị ngập, chỉ đi được một phần; UAV tự ngắt là một ngã tư bị đóng cùng mọi con đường dẫn vào.\n"
        "1) Đứt link: xóa 1–3 link đang chở nhiều lưu lượng; luồng đi qua đó buộc phải đổi đường.\n"
        "2) Nghẽn: dung lượng một số link bị nhân với β < 1 (u_e ← β u_e); link vẫn còn nhưng chở được ít hơn, lời giải cũ có thể bị quá tải.\n"
        "3) UAV tự ngắt = 'hết pin': xóa một UAV chỉ trung chuyển cùng mọi link nối vào nó. UAV là nguồn hoặc đích của luồng nào thì không bao giờ bị chọn.\n"
        "Quy tắc an toàn chung: sự kiện không làm mạng tách thành hai mảnh — không đứt 'cầu' (link mà bỏ đi thì mạng tách đôi), không tắt 'điểm khớp' (nút mà bỏ đi thì mạng tách đôi).\n"
        "Hình minh họa trên abilene, không phải một kịch bản cụ thể. Nguồn: docs/events/EVENTS.md."))
    pic(s, "events_three_types", 0.55, 0.9, w=12.2)
    add_text(s, L, 3.45, W, 0.3, "Minh họa trên `abilene` (nét đứt đỏ: link đứt; cam: link bị giảm dung lượng; X: UAV bị tắt)", size=10.5, color=GREY, align=PP_ALIGN.CENTER)
    card(s, L, 3.85, 4.1, 2.9, "Đứt link", [
        "Xóa **1–3 link** đang chở nhiều lưu lượng; luồng đi qua đó buộc phải đổi đường",
        "Giống: sập một **cây cầu**",
        "Không đứt “cầu” (link mà bỏ đi thì mạng tách đôi)"], size=12.5, title_size=14)
    card(s, 4.6, 3.85, 4.1, 2.9, "Nghẽn", [
        "1–3 link bị giảm dung lượng; link vẫn còn nhưng chở được ít hơn, lời giải cũ có thể **quá tải**",
        "Giống: con đường bị **ngập**, chỉ đi được một phần",
        "β = hệ số dung lượng còn lại, bốc trong [0,4; 0,8] theo mức"], size=12.5, title_size=14, accent=ORANGE)
    tex(s, r"u_e\ \leftarrow\ \beta\,u_e,\quad \beta<1", 4.75, 6.25, size=15, max_w=3.8, align="center")
    card(s, 8.83, 3.85, 4.14, 2.9, "UAV tự ngắt (= “hết pin”)", [
        "Xóa **1 UAV chỉ trung chuyển** cùng mọi link nối vào nó",
        "Giống: một **ngã tư bị đóng** cùng mọi con đường dẫn vào",
        "Không bao giờ chọn UAV là nguồn / đích của luồng"], size=12.5, title_size=14, accent=DRED)


def b_fair(d: Deck) -> None:
    """Fair-and-hard events slide (reference LP)."""
    s = d.content("Sự kiện khó và công bằng", (
        "LỜI TRÌNH BÀY: Có hai yêu cầu cùng lúc. Công bằng: mọi thuật toán phải gặp cùng một chuỗi sự kiện. Khó: sự kiện phải nhắm vào chỗ mạng đang dùng nhiều, nếu không chẳng làm ai khó chịu.\n"
        "Nếu 'chỗ đang dùng' đo bằng lời giải của chính thuật toán thì thuật toán nào dồn luồng vào ít link sẽ bị nhắm nhiều hơn — thiên vị. "
        "Cách giải: đo 'chỗ đang dùng' bằng nghiệm LP tách luồng — một lời giải tham chiếu không thuộc thuật toán nào. Chuỗi sự kiện sinh một lần, ghi ra file JSON, mọi thuật toán chỉ đọc.\n"
        "Mỗi lượt có đúng một sự kiện; sự kiện sau chọn trên mạng sau sự kiện trước; sự kiện đến sau khi thuật toán trả lời xong lượt trước. "
        "Kịch bản có thể ngắn hơn T = 10 nếu không còn sự kiện an toàn (slide Sự kiện thực tế).\n"
        "Nguồn: paper.tex 'Mục tiêu: sự kiện khó và công bằng'; docs/events/EVENTS_GENERATION.md."))
    box(s, L, 0.95, 6.1, 2.8, [("Vấn đề", {"size": 15, "bold": True, "color": RED}),
                               ("Mọi thuật toán phải gặp **cùng chuỗi sự kiện**, và sự kiện phải **khó**: nhắm vào chỗ mạng đang dùng nhiều.", {"size": 14}),
                               ("Nếu “chỗ đang dùng” đo bằng lời giải của **chính thuật toán**, thì thuật toán dồn luồng vào ít link sẽ bị nhắm nhiều hơn → **thiên vị**.", {"size": 14})],
        fill=LIGHT2, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=6)
    box(s, 6.87, 0.95, 6.1, 2.8, [("Cách giải", {"size": 15, "bold": True, "color": BLUE}),
                                  ("“Chỗ đang dùng” đo bằng **nghiệm LP cho phép tách luồng** (lời giải tham chiếu, không thuộc thuật toán nào).", {"size": 14}),
                                  ("Chuỗi sự kiện được sinh **một lần**, ghi ra **file JSON**; mọi thuật toán chỉ đọc file đó.", {"size": 14})],
        fill=LBLUE, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=6)
    arrow(s, 6.5, 2.35, 6.84, 2.35, color=RED)
    add_text(s, L, 3.95, 7.4, 2.8, [
        "Mỗi lượt t có **đúng một** sự kiện (có thể tác động nhiều đối tượng); sự kiện sau chọn trên mạng sau sự kiện trước",
        "Sự kiện **không phụ thuộc** thuật toán đang chạy → cùng seed = cùng kịch bản cho mọi thuật toán",
        "Sự kiện đến **sau khi** thuật toán trả lời xong lượt trước, không đến giữa lúc đang chạy",
        "Kịch bản có thể ngắn hơn T = 10 nếu hết sự kiện an toàn (xem slide Sự kiện thực tế)"], size=13.5, bullet=True, space=8)
    gloss(s, 8.0, 3.95, 4.97, 2.8, [
        ("LP tham chiếu", "bài toán LP tách luồng trên mạng hiện tại; cho biết link nào đang chở nhiều nhất."),
        ("Thiên vị", "một thuật toán được lợi hoặc bị hại chỉ vì cách sinh sự kiện, không phải vì nó tốt hay dở."),
        ("Seed", "số khởi tạo bộ sinh ngẫu nhiên; cùng seed ⇒ cùng chuỗi sự kiện.")], title="Giải thích", size=12.5)


def b_severity(d: Deck) -> None:
    """Severity levels slide (Table 2 of paper.tex) with how to read the draw probabilities."""
    s = d.content("Ba mức độ nặng nhẹ", (
        "LỜI TRÌNH BÀY: Mỗi kịch bản có một mức: nhẹ, vừa hoặc nặng. Mức quy định ba thứ: xác suất bốc từng loại sự kiện, số link bị tác động mỗi lần, và mức giảm dung lượng β. "
        "Mức nặng: ít đứt link hơn nhưng nhiều UAV tắt hơn (0,35), mỗi lần đứt 2–3 link, và β nhỏ hơn (0,4–0,6).\n"
        "Cẩn thận: đây là xác suất BỐC loại sự kiện, chưa phải xác suất loại đó thực sự xảy ra, vì loại được bốc có thể không có mục tiêu an toàn (ví dụ mạng không có UAV chỉ trung chuyển), khi đó bị thay bằng loại kế tiếp. "
        "Vì vậy xác suất thực tế lệch bảng này (slide Sự kiện thực tế).\n"
        "Mức vừa được dùng cho thí nghiệm độ nhạy và scalability; thí nghiệm chính chạy cả ba mức.\n"
        "Nguồn: paper.tex Bảng 2; configs/events.yaml; docs/events/EVENTS.md mục 2–3."))
    rows = [["", "Nhẹ", "Vừa", "Nặng"],
            ["Xác suất bốc: đứt link / nghẽn / tắt UAV", "0,45 / 0,45 / 0,10", "0,35 / 0,40 / 0,25", "0,30 / 0,35 / 0,35"],
            ["Số link đứt mỗi lần", "1", "1–2", "2–3"],
            ["Số link nghẽn mỗi lần", "1", "1–2", "2–3"],
            ["Hệ số dung lượng còn lại β", "0,6–0,8", "0,5–0,7", "0,4–0,6"]]
    table(s, L, 1.0, [4.9, 2.55, 2.55, 2.6], rows, size=13.5, row_h=0.6,
          align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER], first_bold=True)
    add_text(s, L, 4.15, 7.2, 2.6, [
        "Số link bị tác động và β bốc **đều** trong khoảng của từng mức",
        "Mức **vừa** là mức dùng cho độ nhạy và scalability; thí nghiệm chính chạy cả 3 mức",
        "Xác suất ở dòng đầu là xác suất **bốc** loại sự kiện, chưa phải xác suất loại đó **thực sự xảy ra**: nếu loại được bốc không có mục tiêu an toàn "
        "thì bị thay bằng loại kế tiếp ⇒ xác suất thực tế lệch bảng (xem slide Sự kiện thực tế)"], size=13, bullet=True, space=7)
    gloss(s, 7.8, 4.15, 5.17, 2.6, [
        ("Cách đọc", "mức **nặng** ⇒ 35% lượt bốc ra “UAV tự ngắt”, mỗi lần đứt hoặc nghẽn 2–3 link, và link nghẽn chỉ còn 40–60% dung lượng."),
        ("β", "hệ số nhân vào dung lượng của link bị nghẽn (β = 0,5 ⇒ còn một nửa)."),
        ("Bốc đều", "mọi giá trị trong khoảng có khả năng như nhau.")], title="Giải thích", size=12.5)


def b_gen(d: Deck) -> None:
    """One-event generation procedure slide."""
    s = d.content("Sinh sự kiện: một lượt", (
        "LỜI TRÌNH BÀY: Mỗi lượt sinh sự kiện đi qua 4 bước. Mỗi lần thử tốn đúng một lần giải LP; tối đa 5 lần thử mỗi loại.\n"
        "1) Xáo loại: bốc có trọng số theo mức, không lặp; loại đứng đầu là loại được bốc, hai loại sau là dự phòng.\n"
        "2) Chọn đối tượng: lọc những đối tượng an toàn (không làm mạng tách mảnh), xếp hạng theo tải LP của mạng trước, rồi bốc ĐỀU trong phần đầu của bảng xếp hạng (top f). "
        "Không lấy ứng viên đầu bảng, nếu không mọi seed có cùng sự kiện đầu tiên.\n"
        "3) Giải LP trên mạng sau sự kiện.\n"
        "4) Feasibility guard (chốt chặn khả thi): nhận sự kiện nếu LP không phải bỏ thêm luồng hay để thêm link quá tải (dung sai 1e-6). Nếu bị chặn hoặc không có ứng viên an toàn, thử loại kế tiếp của cùng lượt; "
        "cả ba loại đều không được thì kịch bản dừng sớm.\n"
        "Nguồn: paper.tex 'Sinh một lượt'; docs/events/EVENTS_GENERATION.md; src/events/generator.py."))
    steps = [("1 · Xáo loại", "bốc có trọng số theo mức, không lặp: loại đứng đầu = loại được bốc, 2 loại sau là dự phòng"),
             ("2 · Chọn đối tượng", "lọc an toàn → xếp hạng theo tải LP của mạng trước → bốc **đều** trong phần đầu (top f)"),
             ("3 · Giải LP", "trên mạng sau sự kiện G_{t−1} ⊕ e (tối đa 5 lần thử mỗi loại)"),
             ("4 · Chốt chặn khả thi", "nhận e nếu LP **không phải bỏ thêm luồng** và không để thêm link quá tải (dung sai 10⁻⁶)")]
    w, g = 2.95, 0.27
    for i, (a, b) in enumerate(steps):
        x = L + i * (w + g)
        box(s, x, 0.95, w, 1.75, [(a, {"size": 14, "bold": True, "color": RED}), (b, {"size": 11.5})], fill=LIGHT if i == 3 else LIGHT2, space=4)
        if i:
            arrow(s, x - g + 0.02, 1.8, x - 0.02, 1.8)
    box(s, L, 2.9, 6.2, 0.9, "Bị chặn, hoặc loại không có ứng viên an toàn → thử **loại kế tiếp** của cùng lượt", fill=WHITE, line=ORANGE, size=12)
    box(s, 6.77, 2.9, 6.2, 0.9, "Cả ba loại đều không nhận được → kịch bản **dừng sớm** (ít hơn T sự kiện)", fill=WHITE, line=ORANGE, size=12)
    card(s, L, 4.0, 4.1, 2.75, "Lọc an toàn", [
        "Không làm tăng số mảnh liên thông (không đứt cầu, không tắt điểm khớp)",
        "Đối tượng phải có tải theo LP",
        "UAV tự ngắt chỉ chọn UAV chỉ trung chuyển; link đã nghẽn không bị nghẽn lại"], size=12.5, title_size=13)
    card(s, 4.6, 4.0, 4.1, 2.75, "Xếp hạng và bốc", [
        "Thước đo: tải LP của link (đứt); tải/dung lượng (nghẽn); tải qua nút (tắt UAV)",
        "Lấy phần đầu f = 0,5 / 0,5 / 0,25, rồi **bốc đều** theo seed",
        "Không lấy ứng viên đầu bảng, nếu không mọi seed có cùng sự kiện đầu tiên"], size=12.5, title_size=13, accent=BLUE)
    gloss(s, 8.83, 4.0, 4.14, 2.75, [
        ("Cầu / điểm khớp", "link / nút mà bỏ đi thì mạng tách thành hai mảnh."),
        ("Top f", "chỉ xét phần đầu f của bảng xếp hạng (ví dụ f = 0,5 = nửa link bận nhất)."),
        ("Chốt chặn khả thi", "từ chối sự kiện làm mạng không còn chở nổi lưu lượng.")], title="Giải thích", size=12)


def b_real_events(d: Deck) -> None:
    """Actual event counts slide (Table 3) with a native chart."""
    s = d.content("Sự kiện thực tế trong tập test", (
        "LỜI TRÌNH BÀY: Do các quy tắc an toàn, số sự kiện thực tế ít hơn lý thuyết. Biểu đồ: số sự kiện trung bình mỗi kịch bản (tối đa 10). SNDlib gần đủ 10 ở mức nhẹ và vừa; "
        "Topology Zoo ít hơn, nhất là mức nặng (6,14), vì mạng Zoo thưa (nhiều cầu, nhiều nút lá): số link có thể đứt chỉ ≤ m − n + 1.\n"
        "Bảng: tắt UAV chỉ xảy ra ở 5/26 mạng SNDlib (brain, ta2, zib54, sun, ta1); mạng REPETITA có luồng giữa mọi cặp nút nên không có UAV chỉ trung chuyển → 0 sự kiện tắt UAV ở Topology Zoo. "
        "Xác suất thực của đứt/nghẽn ở mức vừa ≈ 0,467 / 0,533.\n"
        "Vì vậy báo cáo phải tách theo loại sự kiện và gom theo mạng, không cộng thô theo sự kiện.\n"
        "Nguồn: paper.tex Bảng 3 (tập test, ρ = 0,4, seed 0–19, đọc từ file kịch bản)."))
    cd = CategoryChartData()
    cd.categories = ["Nhẹ", "Vừa", "Nặng"]
    cd.add_series("SNDlib (17 mạng)", (10.00, 9.89, 8.76))
    cd.add_series("Topology Zoo (51 mạng)", (9.25, 8.22, 6.14))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(L), Inches(1.4), Inches(5.9), Inches(4.2), cd)
    ch = gf.chart
    ch.has_legend, ch.legend.position, ch.legend.include_in_layout = True, XL_LEGEND_POSITION.BOTTOM, False
    ch.legend.font.size, ch.legend.font.name = Pt(12), FONT
    ch.value_axis.maximum_scale, ch.value_axis.minimum_scale = 10.5, 0
    ch.value_axis.tick_labels.font.size = ch.category_axis.tick_labels.font.size = Pt(12)
    ch.value_axis.major_gridlines.format.line.color.rgb = rgb("D9D9D9")
    for ser, col in zip(ch.plots[0].series, (RED, ORANGE)):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
    pl = ch.plots[0]
    pl.has_data_labels = True
    pl.data_labels.font.size, pl.data_labels.number_format = Pt(11), "0.0"
    pl.data_labels.number_format_is_linked = False
    add_text(s, L, 0.95, 5.9, 0.4, "Số sự kiện trung bình mỗi kịch bản (tối đa 10)", size=13.5, bold=True)
    add_text(s, 6.6, 0.95, 6.3, 0.4, "Số sự kiện theo loại thực sự xảy ra (cả 3 mức)", size=13.5, bold=True)
    table(s, 6.6, 1.4, [1.9, 1.5, 1.45, 1.5], [["Nguồn", "Đứt link", "Nghẽn", "Tắt UAV"],
                                                ["SNDlib", "4277", "5197", "265"], ["Topology Zoo", "6210", "17 866", "0"]],
          size=12.5, row_h=0.45, align=[PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 3)
    add_text(s, 6.6, 2.9, 6.37, 3.0, [
        "**Tắt UAV** chỉ xảy ra ở 5/26 mạng SNDlib (`brain`, `ta2`, `zib54`, `sun`, `ta1`). Mạng REPETITA có luồng giữa **mọi cặp nút**, nên không có UAV chỉ trung chuyển → **0** ở Topology Zoo",
        "Xác suất thực đứt / nghẽn ở mức vừa ≈ 0,467 / 0,533 (khác bảng bốc)",
        "Mạng Zoo **thưa** (nhiều cầu, nhiều nút lá) → số link có thể đứt ≤ m − n + 1 (m link, n nút) → kịch bản **ngắn hơn** T = 10",
        "⇒ báo cáo **tách theo loại sự kiện**, gom theo mạng, không cộng thô theo sự kiện"], size=12, bullet=True, space=5)
    gloss(s, L, 5.7, 5.9, 1.05, [("Nút lá", "nút chỉ có một link; link đó là “cầu” nên không được phép đứt."),
                                 ("Gom theo mạng", "mỗi mạng tính một số, rồi mới so sánh giữa các mạng (tránh để mạng lớn lấn át).")], title="Giải thích", size=10.5)


def b_files(d: Deck) -> None:
    """Scenario file (real excerpt) and reproducibility slide."""
    s = d.content("Kịch bản, seed và tái lập", (
        "LỜI TRÌNH BÀY: Một kịch bản = một file JSON cho mỗi (mạng, mức nặng nhẹ, seed, ρ). Tập test có 68 mạng × 3 mức × 20 seed = 4080 kịch bản. "
        "Hình bên trái là file thật của mạng sun, mức nặng, seed 0 (rút gọn): kind là loại sự kiện thực sự xảy ra, drawn_kind là loại được bốc (có thể khác nếu bị thay), "
        "edges/nodes là link hoặc UAV bị tác động, factors là các β, loads là tải LP lúc chọn; lp_bounds là cận dưới LP ở G_0…G_T (để tính gap); drop_penalty/overload_penalty là M.\n"
        "Ví dụ này: sự kiện 1 là UAV số 23 tự ngắt; cận dưới LP đi từ 17 888 lên 31 780, tức mạng sau 10 sự kiện đắt gấp ~1,8 lần.\n"
        "Tái lập: ngẫu nhiên qua bộ sinh có seed RIÊNG cho từng việc (chọn luồng, sự kiện, thuật toán, chọn mạng, chia tập); mỗi lần chạy ghi thư mục mới kèm run_meta.yaml (lệnh, commit git, cấu hình); "
        "--resume chạy tiếp sau khi bị ngắt; mọi tham số ở configs/*.yaml; file kịch bản không bao giờ bị ghi đè.\n"
        "Nguồn: paper.tex 'File kịch bản', 'Tái lập'; docs/guide/DATA_LAYOUT.md; data/scenarios/rho0.4/sensitivity/sndlib/sun/heavy_seed0.json."))
    code_box(s, L, 0.95, 6.7, 5.8, [
        "{ \"instance\": \"sun\",  \"severity\": \"heavy\",  \"seed\": 0,",
        "  \"drop_penalty\": 1357.66,  \"overload_penalty\": 1357.66,",
        "  \"lp_bounds\": [[[17888.4]], 18822.1, 19009.0, ..., [[31780.1]]],",
        "  \"events\": [",
        "    { \"kind\": \"[[uav_shutdown]]\",  \"drawn_kind\": \"uav_shutdown\",",
        "      \"edges\": [],  \"nodes\": [[[23]]],",
        "      \"factors\": [],  \"loads\": [71.7] },",
        "    { \"kind\": \"[[congestion]]\",  \"drawn_kind\": \"congestion\",",
        "      \"edges\": [[[2, 7, 9]]],  \"nodes\": [],",
        "      \"factors\": [[[0.56, 0.49, 0.57]]],",
        "      \"loads\": [42.1, 64.5, 64.0] },",
        "    { \"kind\": \"[[link_failure]]\",  \"drawn_kind\": \"link_failure\",",
        "      \"edges\": [6, 25, 42],  \"nodes\": [],",
        "      \"factors\": [],  \"loads\": [70.0, 67.8, 40.5] },",
        "    ...  (tổng cộng 10 sự kiện)",
        "  ] }"], size=11.5, title="sun · mức nặng · seed 0 (rút gọn)")
    add_text(s, 7.3, 0.95, 5.67, 2.9, [
        ("**Đọc file này**", {"size": 13, "color": RED}),
        ("`kind`: loại sự kiện **thực sự xảy ra**; `drawn_kind`: loại được bốc (khác nhau nếu bị thay)", {"bullet": True}),
        ("`edges` / `nodes`: link hoặc UAV bị tác động; `factors`: các hệ số β của nghẽn", {"bullet": True}),
        ("`loads`: tải LP của đối tượng lúc chọn (vì sao nó bị chọn)", {"bullet": True}),
        ("`lp_bounds`: cận dưới LP ở G₀ … G_T, dùng tính gap; ở đây tăng 17 888 → 31 780 (mạng sau 10 sự kiện đắt ≈ 1,8 lần)", {"bullet": True}),
        ("`drop_penalty`, `overload_penalty`: hệ số M", {"bullet": True})], size=12.5, space=4)
    stat(s, 7.3, 3.95, 2.7, 1.2, "4080", "kịch bản tập test = 68 mạng × 3 mức × 20 seed", accent=RED)
    stat(s, 10.2, 3.95, 2.77, 1.2, "T ≤ 10", "sự kiện mỗi kịch bản", accent=BLUE)
    card(s, 7.3, 5.3, 5.67, 1.45, "Tái lập", [
        "Seed riêng cho từng việc; mỗi lần chạy: thư mục mới + `run_meta.yaml`; `--resume` chạy tiếp; mọi tham số ở `configs/*.yaml`; "
        "file kịch bản **không bao giờ bị ghi đè**"], size=10.5, title_size=12, accent=ORANGE, bullet=False)


B_SLIDES = [b_overview, b_pipeline, b_snd_file, b_snd_use, b_zoo, b_graph_file, b_demands_file, b_clean, b_select, b_split,
            b_uav, b_geo, b_rho, b_objective, b_s0, b_paths, b_paths2, b_events, b_fair, b_severity, b_gen, b_real_events,
            b_files]
