"""Generate data/DATASETS.md: sources, formats and per-network statistics.

Usage: python scripts/describe_data.py   (needs data/raw/ from scripts/download_data.py)
"""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.loaders.sndlib import load_sndlib  # noqa: E402
from src.core.paths import cheapest_path_solution  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402

HEADER = """# Datasets

## Nguồn và cách tải
`python scripts/download_data.py` tải về `data/raw/` (ghim theo commit, ghi sha256 vào `data/raw/MANIFEST.json`).

| Dataset | Thư mục | Nguồn thực tế | Ghi chú |
|---|---|---|---|
| SNDlib (26 mạng) | `data/raw/sndlib/*.txt` | GitHub `Subramanyam-Lab/RobustOptLagrangianDual.jl` (`data/SNDLIB`) | File gốc định dạng SNDlib native. Site chính thức `sndlib.put.poznan.pl` trả chứng chỉ TLS sai tên miền nên không tải trực tiếp được; chưa đối chiếu sha256 với bản chính thức. |
| Topology Zoo + Internet2/Abilene + GEANT | `data/raw/topology_zoo/*.gml` | GitHub `piotrjurkiewicz/topohub` (`data/topozoo`, MIT) | Đây là bản GML đã được TopoHub xử lý lại (có thêm khối `stats`, nhãn nút/tọa độ), **không** phải file gốc của topology-zoo.org (site timeout). Chưa kiểm tra chi tiết. |

## SNDlib: các trường và ý nghĩa
Mỗi mạng là một file `.txt` gồm các khối `NODES`, `LINKS`, `DEMANDS` (cùng `META` và `ADMISSIBLE_PATHS` tùy chọn). Mô tả đầy đủ: `docs/datasets/sndlib.md`.

**`NODES`**: mỗi dòng `tên ( kinh_độ vĩ_độ )`.

| Trường | Ý nghĩa |
|---|---|
| tên nút | định danh, thường là tên thành phố |
| kinh độ, vĩ độ | vị trí địa lý (độ); ta dùng để tính khoảng cách giữa các nút |

**`LINKS`**: mỗi dòng `tên ( nút_1 nút_2 ) pre_cap pre_cap_cost routing_cost setup_cost ( {dung_lượng_module giá_module}* )`. Link vô hướng, dung lượng dùng chung hai chiều.

| Trường | Ý nghĩa | Ta có dùng? |
|---|---|---|
| tên link | định danh | không |
| `nút_1`, `nút_2` | hai đầu link | có |
| `pre_cap` | dung lượng đã lắp sẵn | chỉ khi link không có module |
| `pre_cap_cost` | chi phí của phần lắp sẵn | không |
| `routing_cost` | chi phí cho mỗi đơn vị lưu lượng đi qua link | không (cost UAV tính từ khoảng cách) |
| `setup_cost` | phí cố định khi dùng link | không |
| module (dung lượng, giá) | các cỡ dung lượng có thể lắp thêm và giá của chúng | lấy dung lượng module đầu tiên làm dung lượng link; bỏ giá và các module sau |

**`DEMANDS`**: mỗi dòng `tên ( nguồn đích ) routing_unit giá_trị max_path_length`.

| Trường | Ý nghĩa | Ta có dùng? |
|---|---|---|
| `nguồn`, `đích` | hai đầu mút của luồng | có |
| `routing_unit` | luồng được định tuyến theo bội của đơn vị này (luôn bằng 1 ở 26 file) | không |
| `giá_trị` | lượng dữ liệu cần chở (đơn vị tùy mạng) | có (sau khi đổi tỉ lệ) |
| `max_path_length` | số link tối đa trên đường, hoặc `UNLIMITED` | không |

**`META`** (tùy chọn): ghi chú nguồn gốc, đơn vị, năm. **`ADMISSIBLE_PATHS`** (tùy chọn): danh sách đường được phép cho từng demand; ta bỏ qua.

Bảng "SNDlib: trường nào có ở mạng nào" bên dưới cho biết mạng nào dùng các trường tùy chọn hoặc hiếm.

## SNDlib: nhận xét chung
- Tất cả 26 file đều có tọa độ cho mọi nút; không có self-loop; không có demand nguồn = đích.
- Một số mạng có link song song (brain, giul39, janos-*, sun, ta1, zib54): khi đổi sang mạng UAV, gộp thành một link, cộng dung lượng.
- Một số mạng có nhiều demand cùng cặp (nguồn, đích) (ta1, ta2, zib54): giữ nguyên, mỗi demand là một luồng riêng.
- **Vấn đề cần xử lý:** demand lớn nhất thường vượt dung lượng một module (vd. abilene: 424969 so với 40000) nên bài toán không tách luồng vô nghiệm nếu không đổi tỉ lệ. `configs/uav.yaml` đặt `demand_scale: null` và `rho` (nhân mọi demand để mức đầy nhỏ nhất của link đông nhất khi cho tách luồng đúng bằng `rho`).

## SNDlib: thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.
"""


def field_presence(path: str) -> dict[str, str]:
    """Count which optional SNDlib fields a raw file uses (read straight from the text)."""
    text = Path(path).read_text(encoding="latin-1")
    sections: dict[str, list[str]] = {}
    cur = ""
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"^(\w+)\s*\($", line)
        if m:
            cur = m.group(1)
            sections[cur] = []
        elif line == ")":
            cur = ""
        elif cur and line and not line.startswith("#"):
            sections[cur].append(line)
    links = [re.match(r"^\S+\s*\(\s*\S+\s+\S+\s*\)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*\(([^)]*)\)", l)
             for l in sections.get("LINKS", [])]
    links = [m for m in links if m]
    n_mod = [len(m.group(5).split()) // 2 for m in links]
    dem = [l.split() for l in sections.get("DEMANDS", [])]
    return {
        "META": "có" if sections.get("META") else "-",
        "pre_cap > 0": f"{sum(float(m.group(1)) > 0 for m in links)}/{len(links)}",
        "routing_cost > 0": f"{sum(float(m.group(3)) > 0 for m in links)}/{len(links)}",
        "setup_cost > 0": f"{sum(float(m.group(4)) > 0 for m in links)}/{len(links)}",
        "module/link": f"{min(n_mod)}-{max(n_mod)}",
        "max_path_length": "có" if any(d[-1] != "UNLIMITED" for d in dem) else "-",
        "ADMISSIBLE_PATHS": "-" if re.search(r"ADMISSIBLE_PATHS\s*\(\s*\)", text) else "có",
    }


def main() -> None:
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    rows = ["| mạng | nút | link gốc | link UAV | K | Σ demand gốc | max demand gốc | dung lượng module 0 | max util(SP) | over(SP) |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    from src.core.evaluate import evaluate

    for f in sorted(glob.glob(str(ROOT / "data/raw/sndlib/*.txt"))):
        raw = load_sndlib(f)
        net, dem = build_instance(raw, cfg, 0)
        sol = cheapest_path_solution(net, dem)
        load = np.zeros(net.n_edges)
        for d, p in zip(dem, sol.paths):
            if p:
                load[list(p)] += d.value
        r = evaluate(net, dem, sol)
        m0 = sorted({l.modules[0][0] for l in raw.links if l.modules})
        rows.append(f"| {raw.name} | {len(raw.nodes)} | {len(raw.links)} | {net.n_edges} | {len(dem)} | "
                    f"{sum(d.value for d in raw.demands):.4g} | {max(d.value for d in raw.demands):.4g} | "
                    f"{m0[0] if m0 else 0:.4g} | {(load / net.capacity).max():.2f} | {r.overload:.3g} |")
    cols = ["META", "pre_cap > 0", "routing_cost > 0", "setup_cost > 0", "module/link",
            "max_path_length", "ADMISSIBLE_PATHS"]
    frows = ["| mạng | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for f in sorted(glob.glob(str(ROOT / "data/raw/sndlib/*.txt"))):
        fp = field_presence(f)
        frows.append(f"| {Path(f).stem} | " + " | ".join(fp[c] for c in cols) + " |")
    fields = ("\n## SNDlib: trường nào có ở mạng nào\n"
              "`pre_cap > 0`, `routing_cost > 0`, `setup_cost > 0`: số link có giá trị dương trên tổng số link. "
              "`module/link`: số module ít nhất và nhiều nhất trên một link (0 nghĩa là có link không có module). "
              "`-`: mạng không dùng trường đó.\n\n" + "\n".join(frows) + "\n")
    topo = len(glob.glob(str(ROOT / "data/raw/topology_zoo/*.gml")))
    tail = (f"\n## Topology Zoo / Internet2 / GEANT\n{topo} file GML đã tải về, **chưa được xử lý**: "
            "cần bạn xem trước rồi mới viết loader (`src/core/loaders/topology_zoo.py`). Các file không có "
            "demand và (thường) không có dung lượng, nên cần sinh demand/dung lượng theo seed.\n")
    (ROOT / "data/DATASETS.md").write_text(HEADER + "\n".join(rows) + "\n" + fields + tail)


if __name__ == "__main__":
    main()
