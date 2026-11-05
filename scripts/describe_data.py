"""Generate data/DATASETS.md: per-network statistics only (descriptions live in docs/datasets/).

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

HEADER = """# Datasets: thống kê sinh tự động

File này do `scripts/describe_data.py` sinh ra, không sửa tay. Nguồn, định dạng và ý nghĩa các trường nằm ở `docs/datasets/sndlib.md` và `docs/datasets/topology_zoo.md`; cách đổi sang mạng UAV nằm ở `docs/datasets/DATA_PREPARATION.md` và `docs/datasets/UAV_MODEL.md`. Tải dữ liệu: `python scripts/download_data.py`.

## SNDlib: Thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": Tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.

"""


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
    topo = len(glob.glob(str(ROOT / "data/raw/topology_zoo/*.gml")))
    tail = (f"\n## Topology Zoo / Internet2 / GEANT\n{topo} file GML đã tải về, chưa được xử lý "
            "(xem `docs/datasets/topology_zoo.md`).\n")
    (ROOT / "data/DATASETS.md").write_text(HEADER + "\n".join(rows) + "\n" + tail, encoding="utf-8")


if __name__ == "__main__":
    main()
