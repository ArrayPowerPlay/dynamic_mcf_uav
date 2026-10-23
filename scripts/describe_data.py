"""Generate data/DATASETS.md: sources, formats and per-network statistics.

Usage: python scripts/describe_data.py   (needs data/raw/ from scripts/download_data.py)
"""
from __future__ import annotations

import glob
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

## SNDlib: định dạng
- `NODES`: tên nút + (lon, lat). `LINKS`: vô hướng, `pre_cap`, các module (dung lượng, giá). `DEMANDS`: (nguồn, đích, giá trị).
- Tất cả 26 file đều có tọa độ cho mọi nút; không có self-loop; không có demand nguồn = đích.
- Một số mạng có link song song (brain, giul39, janos-*, sun, ta1, zib54): khi đổi sang mạng UAV, gộp thành một link, cộng dung lượng.
- Một số mạng có nhiều demand cùng cặp (nguồn, đích) (ta1, ta2, zib54): giữ nguyên, mỗi demand là một luồng riêng.
- **Vấn đề cần xử lý:** demand lớn nhất thường vượt dung lượng một module (vd. abilene: 424969 so với 40000) nên bài toán không tách luồng vô nghiệm nếu không đổi tỉ lệ. `configs/uav.yaml` đặt `demand_scale: null` (tự co để tải trung bình dưới định tuyến đường rẻ nhất = `target_util`) và cắt mỗi demand tối đa `max_demand_frac` × dung lượng trung vị.

## SNDlib: thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.
"""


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
    topo = len(glob.glob(str(ROOT / "data/raw/topology_zoo/*.gml")))
    tail = (f"\n## Topology Zoo / Internet2 / GEANT\n{topo} file GML đã tải về, **chưa được xử lý**: "
            "cần bạn xem trước rồi mới viết loader (`src/core/loaders/topology_zoo.py`). Các file không có "
            "demand và (thường) không có dung lượng, nên cần sinh demand/dung lượng theo seed.\n")
    (ROOT / "data/DATASETS.md").write_text(HEADER + "\n".join(rows) + "\n" + tail)


if __name__ == "__main__":
    main()
