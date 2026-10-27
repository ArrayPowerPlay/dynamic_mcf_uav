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
      |  core/candidates.py      tập đường ứng viên dùng chung (Yen K=10 + đường cũ)
      |  algorithms/   solve(network, demands, old_solution, time_limit, params, ...) -> SolveResult
      |                (đã có: milp, greedy, ga_scratch)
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
│   ├── events.yaml           tham số bộ sinh sự kiện
│   ├── candidates.yaml       tập đường ứng viên dùng chung (k_paths, inject_old_path)
│   ├── milp.yaml, greedy.yaml, ga.yaml   tham số từng thuật toán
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
│   ├── core/                 mô hình bài toán + chấm điểm (đã có): network, uav, paths, candidates, lp, evaluate, utils, loaders/
│   ├── events/               sinh và áp dụng sự kiện (đã có): generator, store
│   ├── algorithms/           baseline và thuật toán đề xuất: base.py, milp.py, greedy.py, ga_scratch.py (đã có); repair.py, wir_ga.py (chưa làm)
│   └── experiments/          chạy thực nghiệm, thống kê, vẽ hình (chưa làm)
├── tests/                    pytest: test_core.py, test_lp.py, test_events.py, test_candidates.py, test_milp.py, test_greedy.py, test_ga.py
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
| `candidates.py` | `build_candidates(network, demands, k_paths, old_solution)` → `CandidateSet` (đường, cost đơn vị, thời gian dựng). **Quyết định D2:** mọi thuật toán chọn đường trong cùng một tập: Yen $K=10$ trên mạng còn dùng được, cộng thêm đường cũ của luồng nếu nó còn hợp lệ mà Yen chưa liệt kê (nối vào cuối danh sách, nên danh sách có thể dài $K+1$). Tập chỉ phụ thuộc `(network, demands, old_solution)`, không phụ thuộc thuật toán. Config `configs/candidates.yaml`. |
| `lp.py` | `solve_lp_bound(network, demands, params)`: LP cho phép tách luồng, viết theo từng cạnh, có hai van xả (bỏ luồng, quá tải) với hệ số phạt của `evaluate`. Cho cận dưới và tải từng cạnh, từng nút; bộ sinh sự kiện dùng tải này. `min_max_utilization(network, demands)`: mức đầy nhỏ nhất $z^\star$ của link đông nhất khi chở hết lưu lượng (cho tách luồng); dùng để hiệu chuẩn $\rho$ và để đo. |
| `evaluate.py` | `evaluate(...) -> EvalResult`, `default_params(...)` và `is_valid_path(...)` (kiểm tra một đường là đường đơn nguồn→đích qua cạnh còn dùng được; `candidates.py` dùng lại để không tự viết lại logic). Định nghĩa chính xác từng đại lượng nằm trong docstring đầu file. Bản 2026-10-27 chạy trên list Python và cộng tải bằng một lần `np.add.at`: nhanh hơn khoảng 3–4 lần, kết quả **trùng từng bit** với bản cũ (`tests/test_evaluate_reference.py` giữ bản cũ để so). |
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

### Thuật toán (`src/algorithms/`)

Giao diện chung: `solve(network, demands, old_solution=None, time_limit=None, params, k_paths=None, candidates=None, ...) -> SolveResult`. `params` là **bắt buộc** với greedy và GA (thiếu thì báo lỗi): phải truyền hệ số phạt của kịch bản (tính trên $G_0$, cố định cả kịch bản), không tính lại trên mạng hiện tại. Áp dụng cho cả MILP (đã bỏ mặc định 1e6). `candidates` cho phép truyền tập đường dựng sẵn; thời gian dựng của nó vẫn được cộng vào `runtime`.

| File | Vai trò |
|---|---|
| `base.py` | `SolveResult(solution, runtime, status, trace, n_evals, meta)` và `TracePoint(t, objective, feasible, n_dropped)`. `runtime` gồm cả thời gian dựng tập đường. `trace` là các lần lời giải tốt nhất cải thiện (để đọc $T_{\text{feas}}$); thuật toán không có thông tin anytime để trống. |
| `milp.py` | Baseline MILP path-indexed (HiGHS), giải lại từ đầu, trên tập đường chung (`old_solution` chỉ làm đường cũ có mặt trong tập; mô hình chưa có số hạng churn). **Dung lượng là ràng buộc cứng** `tải ≤ u_e·(1 − fit_tol)`, bỏ luồng là lối thoát duy nhất, không còn biến slack quá tải (với slack và hai hệ số phạt bằng nhau, solver chọn quá tải nhỏ thay vì bỏ luồng; đã gặp ở germany50 và ta2, $\rho=0{,}8$). Lời giải luôn có overload bằng 0; sau khi làm tròn nếu vẫn có cạnh quá tải (do dung sai HiGHS) thì bỏ các luồng nhỏ nhất trên cạnh đó (`meta["repaired"]`). `time_limit` tính **tổng** (dựng tập đường + dựng mô hình + HiGHS). Hết giờ mà chưa có nghiệm thì trả lời giải greedy, ghi `meta["fallback"] = "greedy"`. `params` bắt buộc (chỉ dùng `drop_penalty`). `status`: optimal / time_limit / infeasible / ...; không có `trace` (scipy không có callback). Config `milp.yaml`: `time_limit`, `mip_rel_gap`, `fit_tol`. |
| `greedy.py` | **B1.** Xếp luồng giảm dần theo $d_k$, mỗi luồng lấy đường rẻ nhất trong tập chung mà mọi cạnh còn đủ chỗ, không có thì bỏ. Không bao giờ quá tải. Ngưỡng `fit_tol` (`configs/greedy.yaml`): đường chỉ nhận nếu `tải + d <= dung lượng·(1 − fit_tol)`, để phép kiểm `overload == 0` chính xác của `evaluate` không bị lệch do làm tròn; hệ quả: luồng vừa khít đúng bằng dung lượng còn lại bị từ chối. Hàm `greedy_route` còn là bộ khởi tạo cho GA và (sau này) bộ sửa của repair. Vòng trong dùng list Python thay cho truy cập từng phần tử numpy. |
| `ga_scratch.py` | **B3.** GA giải từ đầu. Nhiễm sắc thể: vector nguyên độ dài $K$, gen $k$ = chỉ số đường trong tập chung, giá trị $\ge n_k$ là bỏ luồng. Fitness lấy từ `evaluate` (đếm bằng `EvalCounter`). So sánh cá thể theo **luật khả thi của Deb**: lời giải `feasible` (không đường sai, không quá tải; được bỏ luồng) luôn hơn lời giải không khả thi, cùng loại thì `objective` nhỏ hơn thắng. Không có luật này GA chọn quá tải nhỏ thay vì bỏ luồng vì hai hệ số phạt bằng nhau trên mỗi đơn vị (đã gặp: germany50, $\rho=0{,}8$). Cá thể đã đánh giá được tra trong cache (khóa là băm của nhiễm sắc thể) và không tốn ngân sách; `meta["cache_hits"]` ghi số lần trúng. Chọn lọc giải đấu, lai đều, đột biến từng gen (chọn đường lệch về phía rẻ hoặc bỏ luồng), giữ tinh hoa. Quần thể đầu: ngẫu nhiên lệch về đường rẻ, cộng lời giải greedy nếu `seed_greedy`. Không dùng lời giải cũ (chỉ có trong tập đường và số hạng churn của `objective`). Dừng khi hết `max_evals`, hết `time_limit` (gồm cả dựng tập đường), hoặc cả một thế hệ không có cá thể mới (`status = "converged"`). Báo lỗi nếu `pop_size <= n_elite` hoặc không đặt ngân sách nào. Cài bằng NumPy, không dùng DEAP. |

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
- Ngẫu nhiên đi qua `make_rng(seed, stream...)`: mỗi nguồn ngẫu nhiên (chọn demand = stream 2, sự kiện = stream 3 kèm mức, thuật toán = stream 4) có luồng riêng, nên thêm một nguồn mới không làm đổi kết quả của nguồn cũ.
- Dataset tải bằng `scripts/download_data.py`, ghim theo commit; `data/raw/MANIFEST.json` ghi nguồn và sha256.

## 6. Kiểm thử

`tests/test_core.py` (pytest) kiểm tra: số nút/link/demand của abilene, tính tái lập của `build_instance`, các ca của `evaluate` (hợp lệ, quá tải, bỏ luồng, đường sai, churn, cạnh đã chết), Yen trả đúng thứ tự, `make_rng` và `EvalCounter`. `tests/test_lp.py` kiểm tra LP (giá trị, tách luồng, van xả, cận dưới). `tests/test_events.py` kiểm tra bộ sinh sự kiện và file kịch bản (chi tiết ở `docs/events/EVENTS_GENERATION.md` mục 7). `tests/test_candidates.py`: thứ tự cost, chèn đường cũ (hợp lệ / đã chết / tắt chèn), luồng không có đường. `tests/test_milp.py`: MILP (khả thi, cận dưới LP, bỏ luồng khi rẻ hơn, không quá tải dù bỏ luồng đắt hơn, thiếu `params` báo lỗi, hết giờ thì dùng greedy, ngân sách tính cả thời gian dựng tập đường, `_enforce_capacity`). `tests/test_greedy.py`: ưu tiên đường rẻ, dồn sang đường khác khi hết chỗ, bỏ luồng mà không quá tải, bỏ qua lời giải cũ. `tests/test_ga.py`: ngân sách số lần fitness, luật Deb (chọn bỏ luồng thay vì quá tải), tái lập theo seed, không tệ hơn greedy và trace đơn điệu theo thứ tự Deb, giới hạn thời gian, luồng không có đường, báo lỗi khi thiếu `params` hoặc cấu hình sai. `tests/test_evaluate_reference.py`: `evaluate` trùng từng bit với bản cũ. Tổng 59 test.

Chạy: `uv run pytest`.

## 7. Phần chưa làm

| Hạng mục | Ghi chú |
|---|---|
| Loader REPETITA (Topology Zoo) | Đã chốt dùng REPETITA làm nguồn Topology Zoo vì có sẵn dung lượng và lưu lượng; cần kế hoạch được duyệt trước khi viết. Gồm tải về `data/raw/` và ghi sha256. Mạng Abilene (Internet2) và Geant có trong bộ này; chưa kiểm tra có đủ yêu cầu "Internet2/GEANT" của đề bài hay không |
| Hiệu chuẩn $\rho$ | $\rho$ đã cài (các mức $\{0{,}4; 0{,}6; 0{,}8\}$, chính $0{,}4$) thay `target_util` và `max_demand_frac`. |
| Chỉnh độ nặng của sự kiện | Đã có quy tắc chặn sự kiện làm mạng vô nghiệm và không nghẽn lặp; ở $\rho = 0{,}4$ số sự kiện thực tế trung vị $10 / 6 / 4$ (nhẹ / vừa / nặng); tham số độ nặng giữ nguyên (`docs/events/EVENTS_GENERATION.md` mục 7.1) |
| Kịch bản cho REPETITA | Chờ loader REPETITA |
| ~~Baseline MILP~~ | **Đã làm 2026-10-27:** `src/algorithms/milp.py` (path-indexed MILP, HiGHS, solve-from-scratch). Config `configs/milp.yaml`. Test `tests/test_milp.py` (7 tests). Biểu diễn path-based, nay dùng tập đường chung (D2 đã chốt 2026-10-27, xem mục 3). |
| ~~Baseline B1 greedy, B3 GA từ đầu~~ | **Đã làm 2026-10-27:** `src/algorithms/greedy.py`, `ga_scratch.py`, cùng `core/candidates.py` (D2 chốt) và `algorithms/base.py`. Config `candidates.yaml`, `greedy.yaml`, `ga.yaml`. Còn lại: B2 repair-only, B4 MILP biết lời giải cũ |
| Baseline B2 (repair-only), B4 (MILP biết lời giải cũ) | Chưa làm |
| ~~Sửa MILP~~ | **Đã làm 2026-10-27** (`DECISION_LOG.md` mục 8). Còn lại: dung sai overload trong `evaluate` (kiểm tra `== 0.0` chính xác; MILP và greedy đã tự chừa biên `fit_tol` nên không còn cần gấp) |
| Thuật toán đề xuất (sửa lời giải cũ rồi cải thiện) | Pha 2 |
| `src/experiments/` | Chạy 20-30 seed, kiểm định thống kê, lưu CSV, vẽ hình |

## 8. Cách thêm thành phần mới

- **Dataset mới**: thêm `loaders/<tên>.py` trả về `RawNetwork`; nếu thiếu capacity hoặc demand thì xử lý trong `uav.py`, không xử lý trong loader. Việc làm sạch riêng của một dataset (ví dụ bỏ nút ở tọa độ (0, 0) của REPETITA) đặt trong bước chuẩn bị của dataset đó và phải ghi vào `docs/datasets/DATASETS_TO_UAV.md`.
- **Thuật toán mới**: thêm `algorithms/<tên>.py` với giao diện chung `solve(network, demands, old_solution, time_limit, params, ...) -> SolveResult`; chọn đường trong `build_candidates` (không tự sinh tập đường riêng); mọi chấm điểm gọi `evaluate`, đếm lần gọi bằng `EvalCounter`; ngẫu nhiên qua `make_rng(seed, 4)`; tham số đặt trong `configs/<tên>.yaml`.
- **Loại sự kiện mới**: thêm nhánh trong `apply_event` và `_make_event` (kèm hàm chọn đối tượng theo tải LP), thêm trọng số vào `configs/events.yaml`, cập nhật `docs/events/`.
