# Kiến trúc dự án

Tài liệu này mô tả cách code được tổ chức, dữ liệu chảy qua các module thế nào, và phần nào đã có / chưa có. Phát biểu bài toán nằm ở `README.md`, thống kê dataset ở `data/DATASETS.md`, mô tả dataset và cách chuyển sang mạng UAV ở `docs/datasets/`, siêu tham số ở `docs/methods/HYPERPARAMETERS.md`, quyết định đã chốt ở `docs/project/DECISION_LOG.md`, việc còn chờ ở `docs/project/TASKS.md`.

**Quy ước trạng thái.** Tài liệu phân biệt *đang chạy* (có trong code) với *đã chốt, chưa cài đặt* (đã đồng ý trong phiên làm việc 2026-10-24 nhưng code chưa theo kịp). Chi tiết thiết kế đã chốt: `docs/datasets/DATA_PREPARATION.md` và `docs/datasets/UAV_MODEL.md`.

## 1. Luồng dữ liệu tổng quát

```
 data/raw/*            file dataset gốc: SNDlib .txt (đang chạy);
                       REPETITA .graph/.demands, nguồn Topology Zoo (260 file `.graph` đã tải về `data/raw/repetita/`; `.demands` tải sau khi chọn mạng)
      |  loaders/*.py  chỉ đọc cú pháp file (SNDlib, REPETITA)
      v
  RawNetwork           nút có tên + tọa độ, link vô hướng, demand
      |  uav.py        mô hình hóa: độ dài link km (haversine), cost, capacity, lưu lượng
      |                (đang chạy: hiệu chuẩn rho bằng LP)
      v
  (Network, [Demand])  bài toán ở thời điểm t = 0
      |  events/generator.py     sinh chuỗi sự kiện bằng LP tham chiếu (core/lp.py),
      |                          ghi ra data/scenarios/ (events/store.py); mọi thuật toán đọc cùng file
      v
  G_1 ... G_T          mạng sau mỗi sự kiện
      |  core/candidates.py      tập đường ứng viên dùng chung (Yen K=10 + đường cũ)
      |  algorithms/   lớp trừu tượng Algorithm (base.py): thuật toán chỉ viết _solve(...), solve() chung trả SolveResult
      |                (baseline do thành viên cài; đăng ký bằng @register, khai tên trong configs/experiments.yaml)
      v
  Solution             mỗi luồng một đường (tuple id cạnh) hoặc None
      |  evaluate.py   cost, overload, invalid, churn, feasible, objective
      v
  experiments/         instances.py + run.py (đã có: chạy chuỗi sự kiện -> results/<run>/<dataset>/<instance>/<mức>_seed<k>.csv, mỗi kịch bản một file); thống kê, vẽ hình (chưa làm)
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
│   ├── experiments.yaml      danh sách thuật toán, initial_algorithm, ngân sách, thư mục kết quả
│   ├── milp.yaml, greedy.yaml, ga.yaml, repair.yaml, milp_old.yaml   tham số từng thuật toán (configs/<tên>.yaml tự được nạp vào self.config)
├── scripts/
│   ├── download_data.py      tải dataset (ghim commit, ghi sha256)
│   ├── describe_data.py      sinh data/DATASETS.md
│   ├── make_scenarios.py     sinh và lưu file kịch bản sự kiện
│   ├── measure_rho_events.py đo tương tác giữa mức tải rho và độ nặng sự kiện (chỉ đọc, ghi CSV vào results/)
│   └── run_experiment.py     chạy lưới (mạng × mức × seed × thuật toán), ghi results/<tên>_<giờ>/...
├── data/
│   ├── raw/{sndlib,topology_zoo}/   dataset gốc, MANIFEST.json
│   │                                (topology_zoo = bản TopoHub, 203 mạng; REPETITA sẽ thêm vào raw/repetita/)
│   ├── scenarios/{sndlib,topology_zoo}/<instance>/<mức>_seed<k>.json   kịch bản sự kiện (chưa sinh; tạo bằng make_scenarios.py)
│   └── DATASETS.md
├── src/
│   ├── core/                 mô hình bài toán + chấm điểm (đã có): network, uav, paths, candidates, lp, evaluate, utils, loaders/
│   ├── events/               sinh và áp dụng sự kiện (đã có): generator, store
│   ├── algorithms/           baseline và thuật toán đề xuất: base.py (lớp Algorithm + registry, đã có); các baseline (milp, greedy, ga_scratch, repair, milp_old) và wir_ga.py do thành viên cài
│   └── experiments/          instances.py + run.py (đã có); thống kê, vẽ hình (chưa làm)
├── tests/                    pytest: test_core.py, test_lp.py, test_events.py, test_candidates.py, test_algorithm_base.py, test_experiments.py, test_evaluate_reference.py (+ dummy_algo.py: thuật toán giả cho test)
├── results/                  kết quả thô CSV: results/<tên>_<giờ>/<dataset>/<instance>/<mức>_seed<k>.csv (mỗi kịch bản một file, không ghi đè)
├── figures/                  hình (thư mục rỗng)
└── docs/                     tài liệu
    ├── project/                  PROJECT_ARCHITECTURE.md (tài liệu này), DECISION_LOG.md (quyết định đã đưa ra), TASKS.md (việc còn chờ), LIMITATIONS.md (giả định và hạn chế)
    ├── methods/                  PATH_REPRESENTATION.md (biểu diễn đường đi), BASELINE.md (các baseline), HYPERPARAMETERS.md (siêu tham số: ba nhóm A/B/C, quy trình chỉnh)
    ├── evaluation/               EVAL_METHODS.md (các độ đo), STATISTICAL_TESTING_PLAN.md (kế hoạch kiểm định)
    ├── datasets/                 sndlib.md, topology_zoo.md, DATA_PREPARATION.md (xử lý dữ liệu), UAV_MODEL.md (mô hình UAV), PROJECTION.md (độ dài link haversine)
    ├── events/                   EVENTS.md (từng sự kiện, xác suất), EVENTS_GENERATION.md (cách sinh)
    └── references/               paper tham khảo
```

## 3. Các module trong `src/core/`

| File | Vai trò |
|---|---|
| `network.py` | Kiểu dữ liệu `Network`, `Demand`, `Solution`. `Network` bất biến; sự kiện tạo bản sao mới bằng `with_changes`. |
| `loaders/base.py` | `RawNetwork`, `RawLink`, `RawDemand`: dạng trung gian, không phụ thuộc định dạng file. |
| `loaders/sndlib.py` | Đọc định dạng SNDlib native (NODES, LINKS, DEMANDS). Bỏ qua META và ADMISSIBLE_PATHS. |
| `loaders/repetita.py`, `loaders/repetita_select.py`, `scripts/select_repetita.py`, `configs/repetita.yaml` | **Đã cài (2026-11-05).** `repetita.py` đọc `.graph` và `.demands` của REPETITA (bộ `inverseCapacity`), bỏ nút ở tọa độ (0, 0), gộp hai cạnh có hướng thành một link vô hướng, xóa 9 mạng trống, bỏ luồng giữa hai mảnh không nối nhau, đặt tên instance `<mạng>#<ma trận>`. `repetita_select.py` (không đọc file) lọc mạng rỗng, không luồng, quá 2000 luồng, bản chụp trùng, rồi bốc mạng theo cỡ và một ma trận mỗi mạng, và thay mạng có từ 25% link gần miễn phí (D25); `select_repetita.py` tải file và ghi `SELECTION.json` (`DATA_PREPARATION.md` mục 4). `make_scenarios.py --dataset topology_zoo` đọc `SELECTION.json`. |
| `uav.py` | `build_instance(raw, cfg, seed)` *(đang chạy)*: độ dài link = haversine, thu để hai nút xa nhất cách 10 km (`link_lengths_km`), cost = độ dài bình phương, capacity = module 1 (gộp link song song), hiệu chuẩn mức tải $\rho$ bằng LP (`calibrate_demands`: nhân lưu lượng với $\rho / z^\star_0$), tùy chọn lấy mẫu K demand. Dùng cho cả hai dataset. |
| `paths.py` | Yen k đường rẻ nhất (`candidate_paths`), định tuyến đường rẻ nhất (`cheapest_path_solution`), cost một đường, đổi đường cạnh sang dãy nút. |
| `candidates.py` | `build_candidates(network, demands, k_paths, old_solution)` → `CandidateSet` (đường, cost đơn vị, thời gian dựng). **Quyết định D2:** mọi thuật toán chọn đường trong cùng một tập: Yen $K=10$ trên mạng còn dùng được, cộng thêm đường cũ của luồng nếu nó còn hợp lệ mà Yen chưa liệt kê (nối vào cuối danh sách, nên danh sách có thể dài $K+1$). Tập chỉ phụ thuộc `(network, demands, old_solution)`, không phụ thuộc thuật toán. Config `configs/candidates.yaml`. `add_old_paths(network, demands, cset, old_solution)` là bước chèn đường cũ tách riêng: tính Yen một lần rồi chèn các lời giải cũ khác nhau (dùng trong `scripts/compare_evict_rules.py`). **Tập con (2026-10-28):** `build_candidates(..., subset=...)` chỉ chạy Yen cho các luồng trong `subset` (luồng khác có danh sách rỗng, không có nghĩa là không có đường); đường của mỗi luồng không phụ thuộc luồng khác nên giống hệt bản đầy đủ. `CandidateSet.subset` ghi lại tập con, `covers(ids)` kiểm tra tập có đủ cho các luồng cần định tuyến không. |
| `lp.py` | `solve_lp_bound(network, demands, params)`: LP cho phép tách luồng, viết theo từng cạnh, có hai van xả (bỏ luồng, quá tải) với hệ số phạt của `evaluate`. Cho cận dưới và tải từng cạnh, từng nút; bộ sinh sự kiện dùng tải này. `min_max_utilization(network, demands)`: mức đầy nhỏ nhất $z^\star$ của link đông nhất khi chở hết lưu lượng (cho tách luồng); dùng để hiệu chuẩn $\rho$ và để đo. |
| `evaluate.py` | `evaluate(...) -> EvalResult`, `default_params(...)` và `is_valid_path(...)` (kiểm tra một đường là đường đơn nguồn→đích qua cạnh còn dùng được; `candidates.py` dùng lại để không tự viết lại logic). Định nghĩa chính xác từng đại lượng nằm trong docstring đầu file. Bản 2026-10-27 chạy trên list Python và cộng tải bằng một lần `np.add.at`: nhanh hơn khoảng 3–4 lần, kết quả **trùng từng bit** với bản cũ (`tests/test_evaluate_reference.py` giữ bản cũ để so). Có thêm `path_validity(network, demands, paths)`: danh sách đúng/sai theo từng luồng (cùng phép kiểm với `is_valid_path`, đổi mảng một lần cho cả danh sách); `repair.py` dùng. `load_in_demand_order(demands, ids)`: tải một cạnh cộng đúng như `evaluate` (theo thứ tự luồng, cộng tuần tự); B2 và MILP dùng để kiểm tra lại cạnh sau khi bỏ luồng, thay cho trừ dần (trừ dần có thể làm tròn xuống dưới tổng của `evaluate`). |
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
| `base.py` | `SolveResult(solution, runtime, status, trace, n_evals, meta)` và `TracePoint(t, objective, feasible, n_dropped)`. `runtime` gồm cả thời gian dựng tập đường. `trace` là các lần lời giải tốt nhất cải thiện (để đọc $T_{\text{feas}}$); thuật toán không có thông tin anytime để trống. `require_full(candidates, K)`: greedy, GA, MILP gọi để từ chối tập đường chỉ dựng cho một tập con. |
| `milp.py` | Baseline MILP path-indexed (HiGHS), giải lại từ đầu, trên tập đường chung (`old_solution` chỉ làm đường cũ có mặt trong tập; mô hình chưa có số hạng churn). **Dung lượng là ràng buộc cứng** `tải ≤ u_e·(1 − fit_tol)`, bỏ luồng là lối thoát duy nhất, không còn biến slack quá tải (với slack và hai hệ số phạt bằng nhau, solver chọn quá tải nhỏ thay vì bỏ luồng; đã gặp ở germany50 và ta2, $\rho=0{,}8$). Lời giải luôn có overload bằng 0; sau khi làm tròn nếu vẫn có cạnh quá tải (do dung sai HiGHS) thì bỏ các luồng nhỏ nhất trên cạnh đó (`meta["repaired"]`). `time_limit` tính **tổng** (dựng tập đường + dựng mô hình + HiGHS). Lời giải greedy dựng trước làm điểm xuất phát (mô phỏng MIP start, vì `scipy.milp` không có): trả lời giải **tốt hơn** giữa MILP và greedy theo luật Deb (khả thi trước, rồi `objective` không có churn), `meta["picked"]` = `milp` / `greedy`; nên MILP không bao giờ tệ hơn greedy. Hết giờ mà chưa có nghiệm thì trả lời giải greedy, ghi `meta["fallback"] = "greedy"`. `params` bắt buộc (chỉ dùng `drop_penalty`). `status`: optimal / time_limit / infeasible / ...; không có `trace` (scipy không có callback). Config `milp.yaml`: `time_limit`, `mip_rel_gap`, `fit_tol`. Phần dựng mô hình tách thành `solve_model(...)`, dùng chung với `milp_old.py`: có thể chỉ tối ưu một tập luồng tự do (`free`) trên tải cố định của các luồng còn lại (`base_load`) và thêm số hạng churn (`old`, `lam`). `_enforce_capacity` cũng cộng lại tải sau mỗi lần bỏ luồng. |
| `greedy.py` | **B1.** Xếp luồng giảm dần theo $d_k$, mỗi luồng lấy đường rẻ nhất trong tập chung mà mọi cạnh còn đủ chỗ, không có thì bỏ. Không bao giờ quá tải. Ngưỡng `fit_tol` (`configs/greedy.yaml`): đường chỉ nhận nếu `tải + d <= dung lượng·(1 − fit_tol)`, để phép kiểm `overload == 0` chính xác của `evaluate` không bị lệch do làm tròn; hệ quả: luồng vừa khít đúng bằng dung lượng còn lại bị từ chối. Hàm `greedy_route` còn là bộ khởi tạo cho GA và (sau này) bộ sửa của repair. Vòng trong dùng list Python thay cho truy cập từng phần tử numpy. `greedy_route(..., base=...)` nhận thêm một lời giải nền: các đường trong `base` được giữ nguyên và trừ vào dung lượng trước, mặc định chỉ định tuyến những luồng chưa có đường; `repair.py` dùng. |
| `repair.py` | **B2.** Chỉ sửa chỗ hỏng, không tìm kiếm. (1) Giữ mọi đường cũ còn hợp lệ trên mạng mới; (2) cạnh nào tải vượt **dung lượng** (sau nghẽn) thì đuổi một luồng khỏi cạnh đó, lặp tới khi vừa. Ngưỡng là chính dung lượng mà `evaluate` kiểm tra, không phải biên `fit_tol` (biên này chỉ dùng khi đặt luồng mới), nên lời giải cũ hợp lệ không bao giờ bị đụng tới. Luồng bị đuổi chọn theo `evict_rule` (`configs/repair.yaml`): `largest` (mặc định, luồng lớn nhất), `smallest_sufficient`, `most_edges`, `most_edges_sufficient`; hòa thì chỉ số nhỏ. (3) định tuyến lại các luồng chưa có đường (đường hỏng, bị đuổi, hoặc trước đó đã bị bỏ) bằng đúng luật của greedy (giảm dần theo $d_k$, đường rẻ nhất còn chỗ, không có thì bỏ). Không có `old_solution` thì kết quả bằng B1. Không bao giờ quá tải. Chính là WIR-GA bỏ phần GA: nếu WIR-GA không hơn B2 thì phần tìm kiếm không đóng góp gì. `meta`: `n_kept`, `n_broken`, `n_evicted`, `n_dropped`. Config `configs/repair.yaml` (`evict_rule`); `fit_tol` dùng chung với greedy. Hai bước đầu là `keep_old(...)`, bước 3 là `route_unrouted(...)` (cả hai dùng lại ở `milp_old.py`). Không truyền `candidates` thì B2 chạy `keep_old` trước rồi chỉ dựng tập đường cho các luồng chưa có đường (`subset`); kết quả giống hệt khi dùng tập đầy đủ. Sau mỗi lần đuổi, tải các cạnh liên quan được cộng lại từ đầu (`load_in_demand_order`), không trừ dần. |
| `milp_old.py` | **B4.** MILP biết lời giải cũ, hai chế độ (`mode` trong `configs/milp_old.yaml` hoặc tham số): `fix` giữ các đường cũ còn hợp lệ và vừa dung lượng (bước 1–2 của B2) rồi giải MILP chính xác cho các luồng còn lại trên phần dung lượng họ để lại; `churn` giải lại tất cả với số hạng $\lambda\cdot$churn ($\lambda$ = `params.lam`; giữ đường cũ tiết kiệm $\lambda$, luồng đã bị bỏ mà vẫn bỏ cũng tiết kiệm $\lambda$; $\lambda=0$ thì bằng MILP từ đầu). `scipy.milp` không có warm start, nên mô phỏng bằng cách lấy lời giải B2 làm điểm xuất phát và trả lời giải **tốt hơn** giữa kết quả MILP và B2 (theo `objective` có $\lambda$; `meta["picked"]`). Không có `old_solution` thì cả hai chế độ bằng MILP từ đầu. `time_limit`, `mip_rel_gap`, `fit_tol` dùng chung `milp.yaml`; ngân sách tổng gồm cả dựng tập đường; hết giờ chưa có nghiệm thì trả lời giải B2 (`meta["fallback"] = "repair"`). Không bao giờ quá tải. Chế độ `fix` dùng cùng `evict_rule` với B2. `keep_old` chạy một lần cho cả lời giải B2 xuất phát và các luồng cố định của `fix`. Chế độ `fix` chỉ dựng tập đường cho các luồng tự do; `churn` dựng tập đầy đủ. Chọn giữa MILP và B2 theo luật Deb (khả thi trước, rồi `objective`); `meta["n_dropped"]` là của lời giải trả về. |
| `ga_scratch.py` | **B3.** GA giải từ đầu. Nhiễm sắc thể: vector nguyên độ dài $K$, gen $k$ = chỉ số đường trong tập chung, giá trị $\ge n_k$ là bỏ luồng. Fitness lấy từ `evaluate` (đếm bằng `EvalCounter`). So sánh cá thể theo **luật khả thi của Deb**: lời giải `feasible` (không đường sai, không quá tải; được bỏ luồng) luôn hơn lời giải không khả thi, cùng loại thì `objective` nhỏ hơn thắng. Không có luật này GA chọn quá tải nhỏ thay vì bỏ luồng vì hai hệ số phạt bằng nhau trên mỗi đơn vị (đã gặp: germany50, $\rho=0{,}8$). Cá thể đã đánh giá được tra trong cache (khóa là băm của nhiễm sắc thể) và không tốn ngân sách; `meta["cache_hits"]` ghi số lần trúng. Chọn lọc giải đấu, lai đều, đột biến từng gen (chọn đường lệch về phía rẻ hoặc bỏ luồng), giữ tinh hoa. Quần thể đầu: ngẫu nhiên lệch về đường rẻ, cộng lời giải greedy nếu `seed_greedy`. Không dùng lời giải cũ (chỉ có trong tập đường và số hạng churn của `objective`). Dừng khi hết `max_evals`, hết `time_limit` (gồm cả dựng tập đường), hoặc cả một thế hệ không có cá thể mới (`status = "converged"`). Báo lỗi nếu `pop_size <= n_elite` hoặc không đặt ngân sách nào. Cài bằng NumPy, không dùng DEAP. |

## 4. Sinh sự kiện (`src/events/`)

Chi tiết đầy đủ: `docs/events/EVENTS_GENERATION.md`; từng sự kiện và xác suất: `docs/events/EVENTS.md`.

- `Event(kind, edges, nodes, factors, drawn_kind, loads)` là một thay đổi của mạng. Ba loại: `link_failure`, `congestion`, `uav_shutdown`. `drawn_kind` là loại đã bốc theo trọng số (khác `kind` khi loại đã bốc không có mục tiêu an toàn); `loads` là tải LP của đối tượng bị trúng.
- `apply_event(network, event)` trả về mạng mới, không sửa mạng cũ.
- `generate_scenario(network, demands, severity, seed, cfg, ...)` trả về `Scenario` (các sự kiện, cận dưới LP của $G_0..G_T$, hệ số phạt). Sự kiện được sinh **tuần tự**: sự kiện sau chọn trên mạng sau sự kiện trước, dựa vào tải của LP tham chiếu (không phụ thuộc thuật toán nào được so sánh). Chọn đối tượng: lọc an toàn (số thành phần liên thông không tăng; `uav_shutdown` chỉ UAV trung chuyển) rồi lấy top theo tải (`flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac`) rồi bốc đều trong top.
- Loại đã bốc không làm được thì thử loại kế tiếp **cho cùng lượt**; dừng sớm khi không loại nào làm được.
- **Quy tắc chặn** (`feasibility_guard`): sự kiện làm LP phải bỏ/quá tải thêm thì bị từ chối và bốc lại (`max_tries`); `congestion` không nghẽn lại cạnh đã nghẽn. Kịch bản có thể ngắn hơn `n_events`.
- `replay(network, events)` dựng lại chuỗi mạng G_1..G_T.
- `store.py`: `scenario_path`, `save_scenario` (không ghi đè), `load_scenario`. File `data/scenarios/rho<rho>/<split>/<dataset>/<instance>/<mức>_seed<k>.json`, tạo bằng `scripts/make_scenarios.py`.
- Cùng seed thì cùng kịch bản, nên mọi thuật toán gặp đúng cùng chuỗi sự kiện. Kịch bản **không** phụ thuộc lời giải của thuật toán đang chạy.
- Dataset không có dữ liệu pin, nên không mô phỏng pin; "hết pin" chỉ là một UAV tự ngắt.

## 5. Cấu hình và tái lập

- Tham số mô hình nằm trong `configs/*.yaml`, không hard-code.
- Ngẫu nhiên đi qua `make_rng(seed, stream...)`: mỗi nguồn ngẫu nhiên (chọn demand = stream 2, sự kiện = stream 3 kèm mức, thuật toán = stream 4) có luồng riêng, nên thêm một nguồn mới không làm đổi kết quả của nguồn cũ. Thí nghiệm: mỗi kịch bản chạy mỗi thuật toán một lần, seed thuật toán = chỉ số seed của kịch bản (`DECISION_LOG.md` mục 25).
- Dataset tải bằng `scripts/download_data.py`, ghim theo commit; `data/raw/MANIFEST.json` ghi nguồn và sha256.

## 6. Kiểm thử

`tests/test_core.py` (pytest) kiểm tra: số nút/link/demand của abilene, tính tái lập của `build_instance`, các ca của `evaluate` (hợp lệ, quá tải, bỏ luồng, đường sai, churn, cạnh đã chết), Yen trả đúng thứ tự, `make_rng` và `EvalCounter`. `tests/test_lp.py` kiểm tra LP (giá trị, tách luồng, van xả, cận dưới). `tests/test_events.py` kiểm tra bộ sinh sự kiện và file kịch bản (chi tiết ở `docs/events/EVENTS_GENERATION.md` mục 7). `tests/test_candidates.py`: thứ tự cost, chèn đường cũ (hợp lệ / đã chết / tắt chèn), luồng không có đường. `tests/test_milp.py`: MILP (khả thi, cận dưới LP, bỏ luồng khi rẻ hơn, không quá tải dù bỏ luồng đắt hơn, thiếu `params` báo lỗi, hết giờ thì dùng greedy, ngân sách tính cả thời gian dựng tập đường, `_enforce_capacity`). `tests/test_greedy.py`: ưu tiên đường rẻ, dồn sang đường khác khi hết chỗ, bỏ luồng mà không quá tải, bỏ qua lời giải cũ. `tests/test_ga.py`: ngân sách số lần fitness, luật Deb (chọn bỏ luồng thay vì quá tải), tái lập theo seed, không tệ hơn greedy và trace đơn điệu theo thứ tự Deb, giới hạn thời gian, luồng không có đường, báo lỗi khi thiếu `params` hoặc cấu hình sai. `tests/test_evaluate_reference.py`: `evaluate` trùng từng bit với bản cũ. `tests/test_repair.py`: bằng greedy khi không có lời giải cũ, giữ nguyên lời giải hợp lệ (churn 0), chỉ định tuyến lại luồng bị hỏng, đuổi luồng lớn nhất trên cạnh nghẽn, hòa chọn chỉ số nhỏ, định tuyến lại luồng từng bị bỏ, bỏ luồng mà không quá tải, báo lỗi khi thiếu `params`, `path_validity`, và một ca nghẽn trên abilene (hợp lệ, churn không vượt số luồng buộc phải đổi và không vượt greedy). `tests/test_milp_old.py`: thiếu `params` hoặc sai `mode` báo lỗi; không có lời giải cũ thì bằng MILP từ đầu; không bao giờ tệ hơn B2 và không quá tải; chế độ `fix` giữ nguyên luồng không bị ảnh hưởng (kể cả khi không có gì hỏng); chế độ `churn` đổi $\lambda$ lấy ổn định, không tính phí cho luồng vẫn bị bỏ; hết giờ thì dùng B2; một ca nghẽn trên abilene. Thêm 2026-10-28: các luật đuổi chọn đúng luồng, lời giải cũ hợp lệ nằm sát dung lượng không bị đuổi, luật lạ báo lỗi; `add_old_paths` cho kết quả như `build_candidates`. Tập con: dựng theo tập con cho đúng các đường của bản đầy đủ; B2 và B4-fix với tập con cho đúng lời giải như với tập đầy đủ qua một chuỗi sự kiện; greedy, GA, MILP, B4-churn từ chối tập con; B2 từ chối tập con không đủ. Hồi quy 2026-10-28: B2 và `_enforce_capacity` không để lại quá tải một ulp do trừ dần; B4 báo `n_dropped` của lời giải trả về; B4 không chọn kết quả MILP không khả thi dù `objective` thấp hơn. Tổng 98 test.

Chạy: `uv run pytest`.

## 7. Phần chưa làm

| Hạng mục | Ghi chú |
|---|---|
| Chọn mạng REPETITA | Loader đã viết; D20b đã chốt (25 / 30 / 10) và `select_repetita.py` đã chạy đầy đủ, ghi 65 mạng vào `SELECTION.json`. Đã dùng REPETITA làm nguồn Topology Zoo vì có sẵn dung lượng và lưu lượng. Mạng Abilene (Internet2) và Geant có trong bộ này; chưa kiểm tra có đủ yêu cầu "Internet2/GEANT" của đề bài hay không |
| Kịch bản cho REPETITA | `SELECTION.json` đã có (65 mạng); chưa sinh file kịch bản (`make_scenarios.py --dataset topology_zoo --n-seeds 20`) |
| ~~Baseline MILP~~ | **Đã làm 2026-10-27:** `src/algorithms/milp.py` (path-indexed MILP, HiGHS, solve-from-scratch). Config `configs/milp.yaml`. Test `tests/test_milp.py` (7 tests). Biểu diễn path-based, nay dùng tập đường chung (D2 đã chốt 2026-10-27, xem mục 3). |
| ~~Baseline B1 greedy, B3 GA từ đầu~~ | **Đã làm 2026-10-27:** `src/algorithms/greedy.py`, `ga_scratch.py`, cùng `core/candidates.py` (D2 chốt) và `algorithms/base.py`. Config `candidates.yaml`, `greedy.yaml`, `ga.yaml`. Còn lại: B2 repair-only, B4 MILP biết lời giải cũ |
| ~~Baseline B2 repair-only~~ | **Đã làm 2026-10-28:** `src/algorithms/repair.py` (`DECISION_LOG.md` mục 9) |
| ~~Baseline B4 MILP biết lời giải cũ~~ | **Đã làm 2026-10-28:** `src/algorithms/milp_old.py` (`DECISION_LOG.md` mục 10). Chưa có warm start thật (cần `highspy`, thư viện mới) |
| ~~Sửa MILP~~ | **Đã làm 2026-10-27** (`DECISION_LOG.md` mục 8). Còn lại: dung sai overload trong `evaluate` (kiểm tra `== 0.0` chính xác; MILP và greedy đã tự chừa biên `fit_tol` nên không còn cần gấp) |
| Thuật toán đề xuất (sửa lời giải cũ rồi cải thiện) | Pha 2 |
| `src/experiments/` | Chạy 20-30 seed, kiểm định thống kê, lưu CSV, vẽ hình |

## 8. Cách thêm thành phần mới

- **Dataset mới**: thêm `loaders/<tên>.py` trả về `RawNetwork`; nếu thiếu capacity hoặc demand thì xử lý trong `uav.py`, không xử lý trong loader. Việc làm sạch riêng của một dataset (ví dụ bỏ nút ở tọa độ (0, 0) của REPETITA) đặt trong bước chuẩn bị của dataset đó và phải ghi vào `docs/datasets/DATA_PREPARATION.md`.
- **Thuật toán mới**: thêm `algorithms/<tên>.py` với giao diện chung `solve(network, demands, old_solution, time_limit, params, ...) -> SolveResult`; chọn đường trong `build_candidates` (không tự sinh tập đường riêng); mọi chấm điểm gọi `evaluate`, đếm lần gọi bằng `EvalCounter`; ngẫu nhiên qua `make_rng(seed, 4)`; tham số đặt trong `configs/<tên>.yaml`.
- **Loại sự kiện mới**: thêm nhánh trong `apply_event` và `_make_event` (kèm hàm chọn đối tượng theo tải LP), thêm trọng số vào `configs/events.yaml`, cập nhật `docs/events/`.
