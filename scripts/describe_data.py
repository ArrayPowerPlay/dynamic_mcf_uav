"""Generate data/DATASETS.md: per-network statistics only (descriptions live in docs/datasets/).

Usage: python scripts/describe_data.py   (needs data/raw/ from scripts/download_data.py)
"""
from __future__ import annotations

import glob
import re
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.loaders.sndlib import load_sndlib  # noqa: E402
from src.core.paths import cheapest_path_solution  # noqa: E402
from src.core.uav import UavConfig, build_instance  # noqa: E402
from src.core.utils import load_config  # noqa: E402

HEADER = """# Datasets: thống kê sinh tự động

File này do `scripts/describe_data.py` sinh ra, không sửa tay. Nguồn, định dạng và ý nghĩa các trường nằm ở `docs/datasets/sndlib.md` và `docs/datasets/topology_zoo.md`; cách đổi sang mạng UAV nằm ở `docs/datasets/DATA_PREPARATION.md` và `docs/datasets/UAV_MODEL.md`. Tải dữ liệu: `python scripts/download_data.py`.

## SNDlib: Thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": Tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.

"""


def _gml_counts(path: str) -> tuple[int, int]:
    """Return (nodes, links) of a TopoHub GML file by counting its `node [` and `edge [` blocks."""
    text = Path(path).read_text(encoding="utf-8")
    return len(re.findall(r"\bnode \[", text)), len(re.findall(r"\bedge \[", text))


def _topology_section() -> str:
    """Build the "Topology Zoo / Internet2 / GEANT" section from the downloaded TopoHub GML files."""
    files = sorted(glob.glob(str(ROOT / "data/raw/topology_zoo/*.gml")))
    counts = {Path(f).stem: _gml_counts(f) for f in files}
    nodes = [c[0] for c in counts.values()]
    links = [c[1] for c in counts.values()]
    out = ["\n## Topology Zoo / Internet2 / GEANT\n",
           "Nguồn chính của Topology Zoo là **REPETITA** (bộ `inverseCapacity`, 260 mạng, 251 dùng được sau khi xóa 9 mạng "
           "trống): có sẵn dung lượng và lưu lượng. **Chưa tải vào `data/raw/` và chưa có loader**; thống kê REPETITA nằm ở "
           "`docs/datasets/topology_zoo.md` mục 4.\n",
           f"Các file GML đang có trong `data/raw/topology_zoo/` là bản **TopoHub** ({len(files)} mạng), chỉ để tham khảo, "
           "chưa được xử lý và không dùng làm nguồn chính. Chỉ có bản đồ (nút, tọa độ, chiều dài link), không có dung lượng "
           "hay lưu lượng. "
           f"Số nút: nhỏ nhất {min(nodes)}, trung vị {statistics.median(nodes):g}, lớn nhất {max(nodes)}; "
           f"số link: nhỏ nhất {min(links)}, trung vị {statistics.median(links):g}, lớn nhất {max(links)}.\n",
           "Internet2 và GEANT trong bản này (Internet2 là tên khác của Abilene). SNDlib cũng có `abilene` và `geant` "
           "(bảng trên), là các bản đang dùng.\n",
           "| File GML | Nút | Link |", "|---|---|---|"]
    for name, (n, m) in counts.items():
        if name == "Abilene" or name.startswith("Geant"):
            out.append(f"| {name} | {n} | {m} |")
    return "\n".join(out) + "\n"


def main() -> None:
    cfg = UavConfig.from_dict(load_config("configs/uav.yaml"))
    rows = ["| Mạng | Nút | Link gốc | Link UAV | K | Σ Demand gốc | Max demand gốc | Dung lượng module 0 | Max util(SP) | Over(SP) |",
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
    tail = _topology_section()
    (ROOT / "data/DATASETS.md").write_text(HEADER + "\n".join(rows) + "\n" + tail, encoding="utf-8")


if __name__ == "__main__":
    main()
