# Kiến trúc dự án

Tài liệu này mô tả cách code được tổ chức, dữ liệu chảy qua các module thế nào, và phần nào đã có / chưa có. Phát biểu bài toán nằm ở `README.md`, thống kê dataset ở `data/DATASETS.md`.

## 1. Luồng dữ liệu tổng quát

```
 data/raw/*            file dataset gốc (SNDlib .txt, Topology Zoo .gml)
      |  loaders/*.py  chỉ đọc cú pháp file
      v
  RawNetwork           nút có tên + tọa độ, link vô hướng, demand
      |  uav.py        mô hình hóa: tọa độ km, cost, capacity, co demand
      v
  (Network, [Demand])  bài toán ở thời điểm t = 0
      |  events/generator.py     sinh chuỗi sự kiện, áp dụng từng bước
      v
  G_1 ... G_T          mạng sau mỗi sự kiện
      |  algorithms/   (chưa làm) solve(network, demands, old_solution, time_limit)
      v
  Solution             mỗi luồng một đường (tuple id cạnh) hoặc None
      |  evaluate.py   cost, overload, invalid, churn, feasible, objective
      v
  experiments/         (chưa làm) chạy nhiều seed, thống kê, vẽ hình -> results/, figures/
```

Nguyên tắc: **mỗi tầng chỉ biết tầng ngay dưới nó**. Thuật toán chỉ làm việc với `Network`, `Demand`, `Solution`, không biết định dạng file. Mọi so sánh đều đi qua đúng một hàm `evaluate`.

## 2. Cấu trúc thư mục

```
dynamic_mcf_uav/
├── README.md                 phát biểu bài toán
├── CLAUDE.md                 quy ước làm việc với Claude Code
├── pyproject.toml, uv.lock   môi trường (uv)
├── configs/
│   ├── uav.yaml              tham số chuyển dataset -> mạng UAV
│   └── events.yaml           tham số bộ sinh sự kiện
├── scripts/
│   ├── download_data.py      tải dataset (ghim commit, ghi sha256)
│   └── describe_data.py      sinh data/DATASETS.md
├── data/
│   ├── raw/{sndlib,topology_zoo}/   dataset gốc, MANIFEST.json
│   └── DATASETS.md
├── src/
│   ├── core/                 mô hình bài toán + chấm điểm (đã có)
│   ├── events/               sinh và áp dụng sự kiện (đã có)
│   ├── algorithms/           baseline và thuật toán đề xuất (chưa làm)
│   └── experiments/          chạy thực nghiệm, thống kê, vẽ hình (chưa làm)
├── tests/                    pytest
├── results/                  kết quả thô CSV/JSON (chưa có)
├── figures/                  hình (chưa có)
└── docs/                     tài liệu
```

## 3. Các module trong `src/core/`

| File | Vai trò |
|---|---|
| `network.py` | Kiểu dữ liệu `Network`, `Demand`, `Solution`. `Network` bất biến; sự kiện tạo bản sao mới bằng `with_changes`. |
| `loaders/base.py` | `RawNetwork`, `RawLink`, `RawDemand`: dạng trung gian, không phụ thuộc định dạng file. |
| `loaders/sndlib.py` | Đọc định dạng SNDlib native (NODES, LINKS, DEMANDS). Bỏ qua META và ADMISSIBLE_PATHS. |
| `uav.py` | `build_instance(raw, cfg, seed)`: chiếu tọa độ về vùng 10x10 km, cost = khoảng cách bình phương, capacity = module 1 (gộp link song song), co demand, tùy chọn lấy mẫu K demand. |
| `paths.py` | Yen k đường rẻ nhất (`candidate_paths`), định tuyến đường rẻ nhất (`cheapest_path_solution`), cost một đường, đổi đường cạnh sang dãy nút. |
| `evaluate.py` | `evaluate(...) -> EvalResult` và `default_params(...)`. Định nghĩa chính xác từng đại lượng nằm trong docstring đầu file. |
| `utils.py` | `load_config`, `make_rng(seed, *stream)`, `EvalCounter` (đếm số lần gọi fitness để so sánh cùng ngân sách). |

### Quy ước biểu diễn
- Nút là số nguyên 0..n-1, cạnh là số nguyên 0..m-1. Cạnh vô hướng, dung lượng dùng chung hai chiều, không có cạnh song song.
- Một **đường** là `tuple` các id cạnh. `Solution.paths[k]` là đường của luồng k, hoặc `None` nếu luồng bị bỏ.
- Cạnh **dùng được** khi `edge_alive`, cả hai đầu `node_alive`, và dung lượng dương. `Network.graph()` chỉ chứa phần dùng được.

### Chấm điểm (`evaluate`)
- `cost`: tổng d_k nhân tổng cost cạnh trên đường, chỉ tính luồng hợp lệ.
- `overload`: tổng phần tải vượt dung lượng trên các cạnh.
- `n_invalid`: số đường không liền mạch, không đơn, hoặc đi qua cạnh/nút đã chết. Có invalid thì `feasible = False`.
- `n_dropped`: số luồng `None`. Được phép, nhưng bị phạt nặng trong `objective`.
- `churn`: số luồng có đường khác `old_solution`.
- `objective = cost + drop_penalty * (lưu lượng bị bỏ hoặc invalid) + lam * churn`.
- `fitness = objective + overload_penalty * overload` (dùng cho tìm kiếm có penalty).

## 4. Sinh sự kiện (`src/events/generator.py`)

- `Event(kind, edges, nodes, factors)` là một thay đổi của mạng. Ba loại: `link_failure`, `congestion`, `uav_shutdown`.
- `apply_event(network, event)` trả về mạng mới, không sửa mạng cũ.
- `generate_scenario(network, demands, severity, seed, cfg)` sinh `n_events` sự kiện **tuần tự**: sự kiện sau chọn trên mạng sau sự kiện trước. Loại sự kiện bốc theo trọng số của mức (`light`, `medium`, `heavy`) trong `configs/events.yaml`.
  - `link_failure`: chọn trong 25% cạnh chở nhiều luồng nhất (tính bằng định tuyến đường rẻ nhất).
  - `congestion`: chọn ngẫu nhiên đều các cạnh dùng được, nhân dung lượng với hệ số ngẫu nhiên.
  - `uav_shutdown`: chọn ngẫu nhiên đều một UAV còn sống.
- `replay(network, events)` dựng lại chuỗi mạng G_1..G_T.
- Cùng seed thì cùng kịch bản, nên mọi thuật toán gặp đúng cùng chuỗi sự kiện. Kịch bản **không** phụ thuộc lời giải của thuật toán đang chạy.
- Dataset không có dữ liệu pin, nên không mô phỏng pin; "hết pin" chỉ là một UAV tự ngắt ngẫu nhiên.

## 5. Cấu hình và tái lập

- Tham số mô hình nằm trong `configs/*.yaml`, không hard-code.
- Ngẫu nhiên đi qua `make_rng(seed, stream...)`: mỗi nguồn ngẫu nhiên (chọn demand = stream 2, sự kiện = stream 3 kèm mức) có luồng riêng, nên thêm một nguồn mới không làm đổi kết quả của nguồn cũ.
- Dataset tải bằng `scripts/download_data.py`, ghim theo commit; `data/raw/MANIFEST.json` ghi nguồn và sha256.

## 6. Kiểm thử

`tests/test_core.py` (pytest) kiểm tra: số nút/link/demand của abilene, tính tái lập của `build_instance`, các ca của `evaluate` (hợp lệ, quá tải, bỏ luồng, đường sai, churn, cạnh đã chết), Yen trả đúng thứ tự, sự kiện tái lập được và không sửa mạng gốc, `make_rng` và `EvalCounter`.

Chạy: `uv run pytest`.

## 7. Phần chưa làm

| Hạng mục | Ghi chú |
|---|---|
| Loader Topology Zoo / Internet2 / GEANT | File GML đã tải, chờ kiểm tra rồi mới viết; cần sinh demand và dung lượng vì file không có |
| Cận dưới LP (cho phép tách luồng) | Dự kiến dùng SciPy HiGHS |
| Baseline Pha 1 | Chưa chốt |
| Thuật toán đề xuất (sửa lời giải cũ rồi cải thiện) | Pha 2 |
| `src/experiments/` | Chạy 20-30 seed, kiểm định thống kê, lưu CSV, vẽ hình |

## 8. Cách thêm thành phần mới

- **Dataset mới**: thêm `loaders/<tên>.py` trả về `RawNetwork`; nếu thiếu capacity hoặc demand thì xử lý trong `uav.py`, không xử lý trong loader.
- **Thuật toán mới**: thêm `algorithms/<tên>.py` với giao diện chung `solve(network, demands, old_solution, time_limit)`; mọi chấm điểm gọi `evaluate`, đếm lần gọi bằng `EvalCounter`; tham số đặt trong `configs/`.
- **Loại sự kiện mới**: thêm nhánh trong `apply_event` và `_make_event`, thêm trọng số vào `configs/events.yaml`.
