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
      |  core/candidates.py      tập đường ứng viên (nền Yen K=10 chung + đường LP, D37; + đường cũ cho thuật toán dùng lời giải cũ, D32)
      |  algorithms/   lớp trừu tượng Algorithm (base.py): thuật toán chỉ viết _solve(...), solve() chung trả SolveResult
      |                (baseline và WIR-GA đã cài; đăng ký bằng @register, khai tên trong configs/experiments.yaml)
      v
  Solution             mỗi luồng một đường (tuple id cạnh) hoặc None
      |  evaluate.py   cost, overload, invalid, churn, feasible, objective
      v
  experiments/         instances.py + run.py (đã có: chạy chuỗi sự kiện -> results/<run>/<dataset>/<instance>/<mức>_seed<k>.csv, mỗi kịch bản một file); thống kê, vẽ hình (đã có 2026-11-26: aggregate.py, stat_tests.py, report.py, plots.py; `DECISION_LOG.md` mục 61)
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
│   ├── candidates.yaml       tập đường ứng viên dùng chung (k_paths, inject_old_path, lp_paths, lp_min_flow)
│   ├── experiments.yaml      danh sách thuật toán, initial_algorithm, ngân sách, thư mục kết quả
│   ├── milp.yaml, greedy.yaml, repair.yaml, milp_old.yaml, repair_ls.yaml, ga.yaml, wir_ga.yaml   tham số từng thuật toán (configs/<tên>.yaml tự được nạp vào self.config)
│   └── static, sensitivity, ablation, scalability, stats, tuning*, machines, network_split, repetita, benchmark (.yaml)   thí nghiệm, thống kê, chỉnh tham số, chia máy, chia mạng
├── scripts/
│   ├── download_data.py      tải dataset (ghim commit, ghi sha256)
│   ├── describe_data.py      sinh data/DATASETS.md
│   ├── make_scenarios.py     sinh và lưu file kịch bản sự kiện
│   ├── make_initial_solutions.py  tính trước S₀
│   ├── run_experiment.py     chạy lưới (mạng × mức × seed × thuật toán)
│   ├── run_static.py, run_sensitivity.py, run_ablation.py   bảng tĩnh Pha 1, độ nhạy, ablation
│   ├── tune_ga.py            chỉnh tham số
│   ├── analyze_results.py    gộp kết quả, kiểm độ phủ, bảng, kiểm định, hình
│   └── ...                   case study, đo tốc độ, đo sự kiện, chọn mạng REPETITA, soát MILP, slide, số liệu cho bài báo
├── data/
│   ├── raw/{sndlib,topology_zoo,repetita}/   dataset gốc, MANIFEST.json
│   │                                (topology_zoo = bản TopoHub, 203 mạng; repetita = nguồn đang dùng cho Topology Zoo)
│   ├── scenarios/rho<rho>/<split>/<dataset>/<instance>/<mức>_seed<k>.json   kịch bản sự kiện (rho0.4: mọi tập; rho0.6, rho0.8: tập độ nhạy; tạo bằng make_scenarios.py)
│   ├── initial/              lời giải ban đầu S₀ (DATA_LAYOUT.md B.6)
│   └── DATASETS.md
├── src/
│   ├── core/                 mô hình bài toán + chấm điểm (đã có): network, uav, paths, lp_paths, candidates, lp, evaluate, split, utils, loaders/
│   ├── events/               sinh và áp dụng sự kiện (đã có): generator, store
│   ├── algorithms/           baseline và thuật toán đề xuất: base.py (lớp Algorithm + registry), greedy.py (B1), repair.py (B2), milp.py, ga_base.py (khung GA chung) + ga_scratch.py (B3), milp_old.py (B4), repair_ls.py (B5), wir_ga.py (WIR-GA)
│   └── experiments/          bộ chạy (instances, initial, run, static, sensitivity, ablation, tuning); thống kê, bảng, vẽ hình (mục 61)
├── tests/                    pytest, một file test_*.py cho mỗi phần (+ dummy_algo.py: thuật toán giả cho test)
├── results/                  kết quả CSV: results/<thí nghiệm>/<run>/[<biến thể>/]<dataset>/<instance>/<mức>_seed<k>.csv (không ghi đè; cấu trúc đầy đủ ở DATA_LAYOUT.md B.5)
├── figures/                  hình (case_study/, slides/)
└── docs/                     tài liệu
    ├── project/                  PROJECT_ARCHITECTURE.md (tài liệu này), DECISION_LOG.md (quyết định đã đưa ra), TASKS.md (việc còn chờ), LIMITATIONS.md (giả định và hạn chế)
    ├── methods/                  PATH_REPRESENTATION.md (biểu diễn đường đi), PATH_PROPOSAL.md (đề xuất đường LP), BASELINE.md (các baseline), WIR_GA.md (thuật toán đề xuất), ALGORITHM_COMPARISON.md (cách so sánh), HYPERPARAMETERS.md (siêu tham số: ba nhóm A/B/C, quy trình chỉnh)
    ├── evaluation/               EVAL_METHODS.md (các độ đo), STATISTICAL_TESTING_PLAN.md (kế hoạch kiểm định), SOTA_COMPARISON.md (đối chiếu SOTA)
    ├── datasets/                 sndlib.md, topology_zoo.md, DATA_PREPARATION.md (xử lý dữ liệu), UAV_MODEL.md (mô hình UAV), PROJECTION.md (độ dài link haversine)
    ├── guide/                    ALGORITHM_GUIDE.md (hướng dẫn viết và chạy một thuật toán, cho người cài baseline), DATA_LAYOUT.md (file kịch bản và kết quả), RUN_NOTES.md (chạy thí nghiệm trên 5 máy)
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
| `candidates.py` | `build_candidates(network, demands, k_paths, old_solution, ..., lp_paths, params)` → `CandidateSet` (đường, cost đơn vị, thời gian dựng, `n_lp`, `lp_time`). **Quyết định D2, D32, D37:** mọi thuật toán chọn đường trong cùng nền Yen (sau đó là đường LP, `add_lp_paths`, xem `lp_paths.py`): Yen $K=10$ trên mạng còn dùng được (đường hòa chi phí với đường hạng $K$ được giữ hết, `candidate_paths(..., include_ties=True)`; mặc định `False` cho các chỗ cần đúng $k$ đường như đường rẻ nhất), cộng thêm (chỉ khi nơi gọi truyền `old_solution`, tức thuật toán dùng lời giải cũ) đường cũ của luồng nếu nó còn hợp lệ mà Yen chưa liệt kê (nối vào cuối danh sách, nên danh sách có thể dài hơn $K$). Tập chỉ phụ thuộc `(network, demands, params, old_solution)`, không phụ thuộc tên thuật toán. Config `configs/candidates.yaml`. `add_old_paths(network, demands, cset, old_solution)` là bước chèn đường cũ tách riêng: tính Yen một lần rồi chèn các lời giải cũ khác nhau (bộ chạy dùng). **Tập con (2026-10-28):** `build_candidates(..., subset=...)` chỉ chạy Yen cho các luồng trong `subset` (luồng khác có danh sách rỗng, không có nghĩa là không có đường); đường của mỗi luồng không phụ thuộc luồng khác nên giống hệt bản đầy đủ. `CandidateSet.subset` ghi lại tập con, `covers(ids)` kiểm tra tập có đủ cho các luồng cần định tuyến không. |
| `lp_paths.py` | **Đã cài 2026-11-17 (I27, D37).** Phân rã luồng của LP thành đường đơn (`decompose_flows`, `lp_path_decomposition`), `build_lp_paths(network, demands, params)` (giải LP + phân rã, có thời gian), `path_lp_objective` (LP theo đường trên một tập, kiểm tra T2). `candidates.add_lp_paths` chèn các đường này giữa phần Yen và đường cũ; `lp.solve_lp_flows` trả luồng theo cung. Cấu hình `lp_paths`, `lp_min_flow` ở `configs/candidates.yaml`. |
| `lp.py` | `solve_lp_bound(network, demands, params)`: LP cho phép tách luồng, viết theo từng cạnh, có hai van xả (bỏ luồng, quá tải) với hệ số phạt của `evaluate`. Cho cận dưới và tải từng cạnh, từng nút; bộ sinh sự kiện dùng tải này. `min_max_utilization(network, demands)`: mức đầy nhỏ nhất $z^\star$ của link đông nhất khi chở hết lưu lượng (cho tách luồng); dùng để hiệu chuẩn $\rho$ và để đo. |
| `evaluate.py` | `evaluate(...) -> EvalResult`, `default_params(...)` và `is_valid_path(...)` (kiểm tra một đường là đường đơn nguồn→đích qua cạnh còn dùng được; `candidates.py` dùng lại để không tự viết lại logic). Định nghĩa chính xác từng đại lượng nằm trong docstring đầu file. Bản 2026-10-27 chạy trên list Python và cộng tải bằng một lần `np.add.at`: nhanh hơn khoảng 3–4 lần, kết quả **trùng từng bit** với bản cũ (`tests/test_evaluate_reference.py` giữ bản cũ để so). Có thêm `path_validity(network, demands, paths)`: danh sách đúng/sai theo từng luồng (cùng phép kiểm với `is_valid_path`, đổi mảng một lần cho cả danh sách); `repair.py` dùng. `load_in_demand_order(demands, ids)`: tải một cạnh cộng đúng như `evaluate` (theo thứ tự luồng, cộng tuần tự); B2 và MILP dùng để kiểm tra lại cạnh sau khi bỏ luồng, thay cho trừ dần (trừ dần có thể làm tròn xuống dưới tổng của `evaluate`). |
| `utils.py` | `load_config`, `make_rng(seed, *stream)`, `EvalCounter` (đếm số lần gọi fitness để thống kê). |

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

Mọi thuật toán kế thừa lớp trừu tượng `Algorithm` (`base.py`) và chỉ viết hàm `_solve(network, demands, old_solution, time_limit, params, candidates) -> Solution`. Hướng dẫn cho người cài: `docs/guide/ALGORITHM_GUIDE.md`.

`Algorithm.solve(network, demands, old_solution, time_limit, params, candidates) -> SolveResult` là hàm chung cho mọi thuật toán. Nó:
- yêu cầu `params` (hệ số phạt của kịch bản, tính trên $G_0$, cố định cả kịch bản; không tính lại trên mạng hiện tại);
- dựng tập đường nếu chưa được truyền (`build_candidates`; chỉ truyền `old_solution` nếu lớp con đặt `uses_old_solution = True`, mặc định `False` cho thuật toán giải từ đầu, D32); thời gian dựng **không** tính vào `runtime` (D24), ghi ở `meta["cand_time"]`;
- từ chối tập đường chỉ dựng cho một tập con, trừ khi lớp con đặt `needs_full_candidates = False`;
- đo `runtime` quanh `_solve`, đếm lần gọi fitness (`n_evals`) và ghi `trace`, qua `self.score(sol)`.

| Thành phần | Vai trò |
|---|---|
| `Algorithm` | Lớp cha. Có sẵn `self.seed`, `self.rng` (`make_rng(seed, 4)`), `self.config` (nạp từ `configs/<tên>.yaml` nếu có), `self.status`, `self.meta`, `self.score(sol)`. |
| `self.score(sol)` | Gọi `evaluate` (một lần gọi fitness, tăng `n_evals`) và thêm một `TracePoint` nếu `objective` tốt hơn mọi lần trước. Thuật toán không gọi `score` thì `solve()` ghi một điểm cuối (không đếm). |
| `SolveResult(solution, runtime, status, trace, n_evals, meta)` | Kết quả một lần gọi. `trace` đọc ra $T_{\text{feas}}$ và $T_{1\%}$. |
| `TracePoint(t, objective, feasible, n_dropped)` | Lời giải tốt nhất tại thời điểm `t` (giây kể từ lúc bắt đầu `_solve`). |
| `@register("tên")`, `get_algorithm(tên, seed)`, `available_algorithms()` | Đăng ký và tạo thuật toán theo tên. Mọi module trong `src/algorithms/` được tự import nên không cần khai báo ở nơi khác. |
| `example_cheapest_fit.py` | Thuật toán mẫu (đường rẻ nhất còn chỗ), dùng làm khuôn để copy. |
| `greedy.py` (B1, tên `greedy`) | `greedy_route(network, demands, cands, fit_tol, order, base)`: xếp luồng theo $d_k$ giảm dần (hoặc theo `order`), mỗi luồng vào đường rẻ nhất mà mọi cạnh còn `load + d <= capacity·(1 − fit_tol)`, không có thì bỏ; `base` là các đường giữ cố định, chiếm sức chứa trước. Lớp `Greedy` gọi nó với `base=None` (giải từ đầu). Config `configs/greedy.yaml` (`fit_tol`). |
| `repair.py` (B2, tên `repair`) | Hàm module dùng lại cho B4, B5: `keep_old(network, demands, old_solution, rule) -> (kept, stats)` (bước 1–2: giữ đường cũ còn hợp lệ, gọi `evict_overloaded` gỡ quá tải theo `evict_rule`; không sửa đầu vào), `unrouted(kept)` (chỉ số luồng chưa có đường), `route_unrouted(network, demands, kept, cands, fit_tol)` (bước 3: `greedy_route` với `base = kept`; báo lỗi nếu tập đường không phủ các luồng cần xếp). Lớp `Repair` đặt `needs_full_candidates = False`, đọc `fit_tol` từ `configs/greedy.yaml` một lần trong `__init__`. Config `configs/repair.yaml` (`evict_rule`). |
| `repair_ls.py` (B5, tên `repair_ls`) | Nghiệm B2 (`keep_old` + `route_unrouted`) rồi leo đồi first-improvement: mỗi vòng thử gỡ từng luồng và đặt lại vào ứng viên còn chỗ có $d_k c(P) + \lambda [P \ne$ đường cũ$]$ nhỏ nhất (`best_reroute`), chấm qua `self.score`, chỉ giữ khi `objective` giảm hẳn; luồng đang bị bỏ mà không còn chỗ thì thử nhường chỗ (`make_room`: đặt vào, đuổi luồng chắn bằng `evict_overloaded`, xếp lại bằng `greedy_route`); dừng ở `local_optimum` hoặc `time_limit`. `uses_old_solution = True`, cần tập đường đầy đủ. Config `configs/repair_ls.yaml` (`order`, `make_room`, `improve_tol`); `evict_rule`, `fit_tol` đọc từ `repair.yaml`, `greedy.yaml`. |

**Trạng thái (2026-11-23).** B1 greedy, B2 repair-only, MILP từ đầu, B3 GA từ đầu, B4 MILP biết lời giải cũ (`milp_old`), B5 repair + leo đồi (`repair_ls`, 2026-11-23) và WIR-GA **đã cài** trên lớp `Algorithm` (`DECISION_LOG.md` mục 34, 41, 44, 48, 50, 57). B3 và WIR-GA kế thừa lớp trừu tượng `GeneticAlgorithm` (`ga_base.py`); tham số GA dùng chung ở `configs/ga.yaml`. Thiết kế: `docs/methods/BASELINE.md`. Mã cũ dạng hàm còn trong lịch sử git (commit `0625300`). `configs/{milp,greedy,repair,milp_old}.yaml` giữ nguyên để dùng lại; `configs/ga.yaml` đã thêm lại cùng B3 (mục 44).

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

`tests/test_core.py` (pytest) kiểm tra: số nút/link/demand của abilene, tính tái lập của `build_instance`, các ca của `evaluate` (hợp lệ, quá tải, bỏ luồng, đường sai, churn, cạnh đã chết), Yen trả đúng thứ tự, `make_rng` và `EvalCounter`. `tests/test_lp.py` kiểm tra LP (giá trị, tách luồng, van xả, cận dưới). `tests/test_events.py` kiểm tra bộ sinh sự kiện và file kịch bản, kể cả thư mục `rho<rho>` (chi tiết ở `docs/events/EVENTS_GENERATION.md` mục 7). `tests/test_candidates.py`: thứ tự cost, chèn đường cũ, luồng không có đường, dựng theo tập con, cập nhật tăng dần. `tests/test_network_split.py`: chia mạng theo D31 và vị trí file kịch bản. `tests/test_evaluate_reference.py`: `evaluate` trùng từng bit với bản cũ. `tests/test_algorithm_base.py`: lớp `Algorithm` và registry (kết quả `solve()`, `params` bắt buộc, tên lạ, tên trùng, tập đường một phần) dùng thuật toán giả `tests/dummy_algo.py`. `tests/test_experiments.py`: runner trên một kịch bản nhỏ (số dòng, đủ cột, cấu trúc thư mục kết quả và `run_meta.yaml`, λ = `lam_mult` × c̄, kiểm tra biến thể, `k_paths` tới mọi tập đường). `tests/test_lam.py`: c̄ chỉ tính luồng chở hợp lệ. `tests/test_tuning.py`: tên biến thể, hạng trung bình, bỏ kịch bản thiếu, chấm bằng config đã lưu. `tests/test_algorithm_contract.py`: test hợp đồng tự chạy cho mọi thuật toán đã đăng ký (`docs/guide/ALGORITHM_GUIDE.md` mục 6.1). `tests/test_greedy.py`, `tests/test_repair.py`: B1, B2 và các hàm `greedy_route`, `keep_old`, `route_unrouted`, `evict_overloaded`. Các thuật toán còn lại, phần thí nghiệm và thống kê có file test riêng trong `tests/`. Tổng 464 test (`pytest --collect-only`, 2026-12-15).

Chạy: `uv run pytest`.

## 7. Phần chưa làm

| Hạng mục | Ghi chú |
|---|---|
| Chọn mạng REPETITA | Loader đã viết; D20b đã chốt (25 / 30 / 10) và `select_repetita.py` đã chạy đầy đủ, ghi 65 mạng vào `SELECTION.json`. Đã dùng REPETITA làm nguồn Topology Zoo vì có sẵn dung lượng và lưu lượng. Mạng Abilene (Internet2) và Geant có trong bộ này; chưa kiểm tra có đủ yêu cầu "Internet2/GEANT" của đề bài hay không |
| Cài các baseline trên lớp `Algorithm` | Xong cả B1–B5 và WIR-GA (B5 ngày 2026-11-23, `DECISION_LOG.md` mục 57). Thí nghiệm chính đã chạy xong. |
| Kịch bản ρ = 0,6 và 0,8 (tập độ nhạy), kịch bản scalability (các mức K lồng nhau của `brain`) | ρ = 0,6 / 0,8: **đã sinh** (660 file mỗi mức, `make_scenarios.py --rho`); scalability: **đã sinh 2026-11-26** (`make_scenarios.py --scalability`, `DECISION_LOG.md` mục 63) |
| Cấu hình output cho tuning / sensitivity / scalability | **Đã cài 2026-11-15** (`DATA_LAYOUT.md` B.5): `results/<thí nghiệm>/<run>/[<biến thể>/]<dataset>/<instance>/<mức>_seed<k>.csv`, `run_meta.yaml`, cột `experiment`, `variant`, `variant_params`, `lam`, `cbar`. `--resume` đã cài 2026-11-17 (`DATA_LAYOUT.md` B.1b). Tuning GA: `scripts/tune_ga.py` + `src/experiments/tuning.py` + `configs/tuning.yaml` |

## 8. Cách thêm thành phần mới

- **Dataset mới**: thêm `loaders/<tên>.py` trả về `RawNetwork`; nếu thiếu capacity hoặc demand thì xử lý trong `uav.py`, không xử lý trong loader. Việc làm sạch riêng của một dataset (ví dụ bỏ nút ở tọa độ (0, 0) của REPETITA) đặt trong bước chuẩn bị của dataset đó và phải ghi vào `docs/datasets/DATA_PREPARATION.md`.
- **Thuật toán mới**: theo `docs/guide/ALGORITHM_GUIDE.md`. Tóm tắt: tạo `algorithms/<tên>.py` với lớp kế thừa `Algorithm` có `@register("<tên>")` và hàm `_solve`; chọn đường trong tập `candidates` được truyền vào (không tự sinh tập đường riêng); mọi chấm điểm gọi `self.score` (cuối cùng là `evaluate`); ngẫu nhiên qua `self.rng`; tham số đặt trong `configs/<tên>.yaml`; thêm tên vào `algorithms` trong `configs/experiments.yaml`.
- **Loại sự kiện mới**: thêm nhánh trong `apply_event` và `_make_event` (kèm hàm chọn đối tượng theo tải LP), thêm trọng số vào `configs/events.yaml`, cập nhật `docs/events/`.
