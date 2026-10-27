# Kiến trúc dự án

Tài liệu này mô tả cách code được tổ chức, dữ liệu chảy qua các module thế nào, và phần nào đã có / chưa có. Phát biểu bài toán nằm ở `README.md`, thống kê dataset ở `data/DATASETS.md`, mô tả dataset và cách chuyển sang mạng UAV ở `docs/datasets/`, siêu tham số ở `docs/HYPERPARAMETERS.md`, quyết định đã chốt và việc cần làm ở `docs/DECISION_LOG.md`.

**Quy ước trạng thái.** Tài liệu phân biệt *đang chạy* (có trong code) với *đã chốt, chưa cài đặt* (đã đồng ý trong phiên làm việc 2026-10-24 nhưng code chưa theo kịp). Chi tiết thiết kế đã chốt: `docs/datasets/DATASETS_TO_UAV.md`.

## 1. Luồng dữ liệu tổng quát

```
 data/raw/*            file dataset gốc: SNDlib .txt (đang chạy);
                       REPETITA .graph/.demands, nguồn Topology Zoo (chưa tải về)
      |  loaders/*.py  chỉ đọc cú pháp file (REPETITA: chưa viết)
      v
  RawNetwork           nút có tên + tọa độ, link vô hướng, demand
      |  uav.py        mô hình hóa: tọa độ km, cost, capacity, lưu lượng
      |                (đang chạy: hiệu chuẩn rho bằng LP)
      v
  (Network, [Demand])  bài toán ở thời điểm t = 0
      |  events/generator.py     sinh chuỗi sự kiện bằng LP tham chiếu (core/lp.py),
      |                          ghi ra data/scenarios/ (events/store.py); mọi thuật toán đọc cùng file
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
├── pyproject.toml, uv.lock   môi trường (uv); .python-version: bản Python
├── configs/
│   ├── uav.yaml              tham số chuyển dataset -> mạng UAV
│   └── events.yaml           tham số bộ sinh sự kiện
├── scripts/
│   ├── download_data.py      tải dataset (ghim commit, ghi sha256)
│   ├── describe_data.py      sinh data/DATASETS.md
│   ├── make_scenarios.py     sinh và lưu file kịch bản sự kiện
│   └── measure_rho_events.py đo tương tác giữa mức tải rho và độ nặng sự kiện (chỉ đọc, ghi CSV vào results/)
├── data/
│   ├── raw/{sndlib,topology_zoo}/   dataset gốc, MANIFEST.json
│   │                                (topology_zoo = bản TopoHub, 203 mạng; REPETITA sẽ thêm vào raw/repetita/)
│   ├── scenarios/{sndlib,topology_zoo}/<instance>/<mức>_seed<k>.json   kịch bản sự kiện (chưa sinh; tạo bằng make_scenarios.py)
│   └── DATASETS.md
├── src/
│   ├── core/                 mô hình bài toán + chấm điểm (đã có): network, uav, paths, lp, evaluate, utils, loaders/
│   ├── events/               sinh và áp dụng sự kiện (đã có): generator, store
│   ├── algorithms/           baseline và thuật toán đề xuất: milp.py (đã có); ga_scratch.py, wir_ga.py (chưa làm)
│   └── experiments/          chạy thực nghiệm, thống kê, vẽ hình (chưa làm)
├── tests/                    pytest: test_core.py, test_lp.py, test_events.py
├── results/                  kết quả thô CSV (hiện có rho_events_*.csv từ measure_rho_events.py)
├── figures/                  hình (thư mục rỗng)
└── docs/                     tài liệu
    ├── PROJECT_ARCHITECTURE.md   tài liệu này
    ├── HYPERPARAMETERS.md        siêu tham số: ý nghĩa, cách chọn, giá trị đề xuất
    ├── DECISION_LOG.md           quyết định đã chốt và việc cần làm tiếp
    ├── datasets/                 sndlib.md, topology_zoo.md, DATASETS_TO_UAV.md (cách chuyển dataset thành mạng UAV, giả định)
    ├── events/                   EVENTS.md (từng sự kiện, xác suất), EVENTS_GENERATION.md (cách sinh)
    └── references/               paper tham khảo
```

## 3. Các module trong `src/core/`

| File | Vai trò |
|---|---|
| `network.py` | Kiểu dữ liệu `Network`, `Demand`, `Solution`. `Network` bất biến; sự kiện tạo bản sao mới bằng `with_changes`. |
| `loaders/base.py` | `RawNetwork`, `RawLink`, `RawDemand`: dạng trung gian, không phụ thuộc định dạng file. |
| `loaders/sndlib.py` | Đọc định dạng SNDlib native (NODES, LINKS, DEMANDS). Bỏ qua META và ADMISSIBLE_PATHS. |
| `loaders/repetita.py` | **Chưa có.** Đã chốt: đọc `.graph` và `.demands` của REPETITA (bộ `inverseCapacity`), bỏ nút ở tọa độ (0, 0), gộp hai cạnh có hướng thành một link vô hướng, xóa 9 mạng trống, bỏ luồng giữa hai mảnh không nối nhau, sinh 5 instance mỗi mạng (mỗi ma trận một instance). |
| `uav.py` | `build_instance(raw, cfg, seed)` *(đang chạy)*: chiếu tọa độ (azimuthal equidistant) về vùng 10x10 km, cost = khoảng cách bình phương, capacity = module 1 (gộp link song song), hiệu chuẩn mức tải $\rho$ bằng LP (`calibrate_demands`: nhân lưu lượng với $\rho / z^\star_0$), tùy chọn lấy mẫu K demand. Dùng cho cả hai dataset. |
| `paths.py` | Yen k đường rẻ nhất (`candidate_paths`), định tuyến đường rẻ nhất (`cheapest_path_solution`), cost một đường, đổi đường cạnh sang dãy nút. |
| `lp.py` | `solve_lp_bound(network, demands, params)`: LP cho phép tách luồng, viết theo từng cạnh, có hai van xả (bỏ luồng, quá tải) với hệ số phạt của `evaluate`. Cho cận dưới và tải từng cạnh, từng nút; bộ sinh sự kiện dùng tải này. `min_max_utilization(network, demands)`: mức đầy nhỏ nhất $z^\star$ của link đông nhất khi chở hết lưu lượng (cho tách luồng); dùng để hiệu chuẩn $\rho$ và để đo. |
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
- `objective = cost + drop_penalty * (lưu lượng bị bỏ hoặc invalid) + lam * churn + overload_penalty * overload`. Càng nhỏ càng tốt; đây là giá trị duy nhất mọi thuật toán cực tiểu hóa (thuật toán di truyền dùng nó làm fitness, ưu tiên cá thể có giá trị thấp).

## 4. Sinh sự kiện (`src/events/`)

Chi tiết đầy đủ: `docs/events/EVENTS_GENERATION.md`; từng sự kiện và xác suất: `docs/events/EVENTS.md`.

- `Event(kind, edges, nodes, factors, drawn_kind, loads)` là một thay đổi của mạng. Ba loại: `link_failure`, `congestion`, `uav_shutdown`. `drawn_kind` là loại đã bốc theo trọng số (khác `kind` khi loại đã bốc không có mục tiêu an toàn); `loads` là tải LP của đối tượng bị trúng.
- `apply_event(network, event)` trả về mạng mới, không sửa mạng cũ.
- `generate_scenario(network, demands, severity, seed, cfg, ...)` trả về `Scenario` (các sự kiện, cận dưới LP của $G_0..G_T$, hệ số phạt). Sự kiện được sinh **tuần tự**: sự kiện sau chọn trên mạng sau sự kiện trước, dựa vào tải của LP tham chiếu (không phụ thuộc thuật toán nào được so sánh). Chọn đối tượng: lọc an toàn (số thành phần liên thông không tăng; `uav_shutdown` chỉ UAV trung chuyển) rồi lấy top theo tải (`flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac`) rồi bốc đều trong top.
- Loại đã bốc không làm được thì thử loại kế tiếp **cho cùng lượt**; dừng sớm khi không loại nào làm được.
- **Quy tắc chặn** (`feasibility_guard`): sự kiện làm LP phải bỏ/quá tải thêm thì bị từ chối và bốc lại (`max_tries`); `congestion` không nghẽn lại cạnh đã nghẽn. Kịch bản có thể ngắn hơn `n_events`.
- `replay(network, events)` dựng lại chuỗi mạng G_1..G_T.
- `store.py`: `scenario_path`, `save_scenario` (không ghi đè), `load_scenario`. File `data/scenarios/<dataset>/<instance>/<mức>_seed<k>.json`, tạo bằng `scripts/make_scenarios.py`.
- Cùng seed thì cùng kịch bản, nên mọi thuật toán gặp đúng cùng chuỗi sự kiện. Kịch bản **không** phụ thuộc lời giải của thuật toán đang chạy.
- Dataset không có dữ liệu pin, nên không mô phỏng pin; "hết pin" chỉ là một UAV tự ngắt.

## 5. Cấu hình và tái lập

- Tham số mô hình nằm trong `configs/*.yaml`, không hard-code.
- Ngẫu nhiên đi qua `make_rng(seed, stream...)`: mỗi nguồn ngẫu nhiên (chọn demand = stream 2, sự kiện = stream 3 kèm mức) có luồng riêng, nên thêm một nguồn mới không làm đổi kết quả của nguồn cũ.
- Dataset tải bằng `scripts/download_data.py`, ghim theo commit; `data/raw/MANIFEST.json` ghi nguồn và sha256.

## 6. Kiểm thử

`tests/test_core.py` (pytest) kiểm tra: số nút/link/demand của abilene, tính tái lập của `build_instance`, các ca của `evaluate` (hợp lệ, quá tải, bỏ luồng, đường sai, churn, cạnh đã chết), Yen trả đúng thứ tự, `make_rng` và `EvalCounter`. `tests/test_lp.py` kiểm tra LP (giá trị, tách luồng, van xả, cận dưới). `tests/test_events.py` kiểm tra bộ sinh sự kiện và file kịch bản (chi tiết ở `docs/events/EVENTS_GENERATION.md` mục 7).

Chạy: `uv run pytest`.

## 7. Phần chưa làm

| Hạng mục | Ghi chú |
|---|---|
| Loader REPETITA (Topology Zoo) | Đã chốt dùng REPETITA làm nguồn Topology Zoo vì có sẵn dung lượng và lưu lượng; cần kế hoạch được duyệt trước khi viết. Gồm tải về `data/raw/` và ghi sha256. Mạng Abilene (Internet2) và Geant có trong bộ này; chưa kiểm tra có đủ yêu cầu "Internet2/GEANT" của đề bài hay không |
| Hiệu chuẩn $\rho$ | $\rho$ đã cài (các mức $\{0{,}4; 0{,}6; 0{,}8\}$, chính $0{,}4$) thay `target_util` và `max_demand_frac`. |
| Chỉnh độ nặng của sự kiện | Đã có quy tắc chặn sự kiện làm mạng vô nghiệm và không nghẽn lặp; ở $\rho = 0{,}4$ số sự kiện thực tế trung vị $10 / 6 / 4$ (nhẹ / vừa / nặng); tham số độ nặng giữ nguyên (`docs/events/EVENTS_GENERATION.md` mục 7.1) |
| Kịch bản cho REPETITA | Chờ loader REPETITA |
| ~~Baseline MILP~~ | **Đã làm 2026-10-27:** `src/algorithms/milp.py` (path-indexed MILP, HiGHS, solve-from-scratch). Config `configs/milp.yaml`. Test `tests/test_milp.py` (7 tests, 35/35 passed). Biểu diễn path-based với K=10 đường Yen (quyết định D2 tạm chốt theo config). |
| Baseline Pha 1 (thuật toán) | Chưa chốt |
| Thuật toán đề xuất (sửa lời giải cũ rồi cải thiện) | Pha 2 |
| `src/experiments/` | Chạy 20-30 seed, kiểm định thống kê, lưu CSV, vẽ hình |

## 8. Cách thêm thành phần mới

- **Dataset mới**: thêm `loaders/<tên>.py` trả về `RawNetwork`; nếu thiếu capacity hoặc demand thì xử lý trong `uav.py`, không xử lý trong loader. Việc làm sạch riêng của một dataset (ví dụ bỏ nút ở tọa độ (0, 0) của REPETITA) đặt trong bước chuẩn bị của dataset đó và phải ghi vào `docs/datasets/DATASETS_TO_UAV.md`.
- **Thuật toán mới**: thêm `algorithms/<tên>.py` với giao diện chung `solve(network, demands, old_solution, time_limit)`; mọi chấm điểm gọi `evaluate`, đếm lần gọi bằng `EvalCounter`; tham số đặt trong `configs/`.
- **Loại sự kiện mới**: thêm nhánh trong `apply_event` và `_make_event` (kèm hàm chọn đối tượng theo tải LP), thêm trọng số vào `configs/events.yaml`, cập nhật `docs/events/`.
