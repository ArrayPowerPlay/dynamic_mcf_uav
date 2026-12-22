# Cấu trúc file kịch bản và file kết quả

Tài liệu này trả lời hai câu hỏi: **kịch bản (đầu vào) nằm ở đâu và bên trong có gì**, và **kết quả (đầu ra) được ghi ở đâu và mỗi cột nghĩa là gì**. Cách viết thuật toán nằm ở `ALGORITHM_GUIDE.md`.

Nguyên tắc chung: thuật toán **không bao giờ đọc hay ghi các file này trực tiếp**. Runner (`src/experiments/run.py`) đọc kịch bản, gọi thuật toán, rồi ghi kết quả. Bạn cần đọc tài liệu này để hiểu kết quả và để viết đúng test.

---

## Phần A. Kịch bản (`data/scenarios/`)

### A.1 Cây thư mục

```
data/scenarios/
  rho0.4/                      # mức tải ρ = 0,4 (mức chính)
    tuning/                    # tập chỉnh tham số (11 mạng)
    sensitivity/               # tập độ nhạy (11 mạng)
    test/                      # tập test, kết quả chính (68 mạng)
    excluded/                  # chỉ brain, dùng cho scalability
      <dataset>/<instance>/<mức>_seed<k>.json
  rho0.6/
    sensitivity/<dataset>/<instance>/<mức>_seed<k>.json
  rho0.8/
    sensitivity/<dataset>/<instance>/<mức>_seed<k>.json
```

Ví dụ đường dẫn đầy đủ:
`data/scenarios/rho0.4/tuning/sndlib/polska/medium_seed3.json`

| Thành phần | Giá trị | Ghi chú |
|---|---|---|
| `rho<ρ>` | `rho0.4`, `rho0.6`, `rho0.8` | Mức tải của mạng. Mức chính là `rho0.4`. Hai mức còn lại chỉ có cho tập `sensitivity` (độ nhạy theo ρ). |
| `<split>` | `tuning`, `sensitivity`, `test`, `excluded` | Mạng thuộc tập nào do `configs/network_split.yaml` quyết định (D31). Không tự đặt. |
| `<dataset>` | `sndlib`, `topology_zoo` | Nguồn dữ liệu. |
| `<instance>` | tên mạng | SNDlib: `abilene`, `polska`... Topology Zoo: `<mạng>#<ma trận lưu lượng>`, ví dụ `Belnet2010#2`. |
| `<mức>` | `light`, `medium`, `heavy` | Độ nặng của chuỗi sự kiện (nhẹ, vừa, nặng). |
| `seed<k>` | `seed0` ... `seed19` | Chỉ số chuỗi sự kiện (20 chuỗi khác nhau cho mỗi mạng và mỗi mức). Cũng là seed của thuật toán khi chạy kịch bản đó. |

Số file hiện có: `rho0.4` có 5485 file (91 mạng × 3 mức × 20 seed = 5460, cộng 25 file `brain@K*` của scalability); `rho0.6` và `rho0.8` mỗi mức 660 file (11 mạng × 3 mức × 20 seed).

**Quy tắc:** file kịch bản được sinh **một lần**, không ghi đè, không sửa tay. Mọi thuật toán đọc đúng cùng một file nên gặp đúng cùng chuỗi sự kiện. Tạo bằng `scripts/make_scenarios.py` (xem `docs/events/EVENTS_GENERATION.md`).

### A.2 Kịch bản không chứa mạng

File kịch bản chỉ lưu **chuỗi sự kiện**. Mạng ban đầu $G_0$ và danh sách luồng **không** nằm trong file; runner dựng lại từ dữ liệu gốc bằng `build_scenario_instance(dataset, instance, uav_config, instance_seed)`. Lý do: giữ file nhỏ, và dữ liệu gốc cùng cấu hình `configs/uav.yaml` đã xác định mạng duy nhất. Runner kiểm tra `meta` (mục A.3) khớp với cấu hình hiện tại, nếu lệch thì báo lỗi và yêu cầu sinh lại.

### A.3 Nội dung một file JSON

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `version` | số nguyên | Phiên bản định dạng (hiện là 1). |
| `dataset`, `instance`, `severity`, `seed` | chuỗi / số | Nhắc lại vị trí file; dùng để kiểm tra chéo. |
| `drop_penalty` | số thực | Hệ số phạt cho mỗi đơn vị lưu lượng bị bỏ. |
| `overload_penalty` | số thực | Hệ số phạt cho mỗi đơn vị quá tải. Cả hai hệ số tính **một lần trên $G_0$** và cố định cả kịch bản. Runner truyền vào `params` của thuật toán. |
| `lp_bounds` | danh sách số thực, độ dài $T+1$ | Cận dưới LP (cho phép tách luồng) trên $G_0, G_1, \dots, G_T$. `lp_bounds[t]` là cận dưới sau sự kiện thứ `t`. Cột `lp_bound` trong kết quả lấy từ đây. |
| `events` | danh sách, độ dài $T \le 10$ | Các sự kiện theo thứ tự. $T$ có thể nhỏ hơn 10 nếu không còn sự kiện an toàn nào để sinh (xem `EVENTS_GENERATION.md`). |
| `meta` | từ điển | Bản chụp cấu hình lúc sinh (xem dưới). |

Mỗi phần tử của `events`:

| Trường | Ý nghĩa |
|---|---|
| `kind` | Loại sự kiện thật sự áp dụng: `link_failure` (đứt link), `congestion` (nghẽn, giảm dung lượng), `uav_shutdown` (một UAV tự ngắt). |
| `drawn_kind` | Loại đã bốc theo trọng số. Khác `kind` khi loại bốc trúng không có mục tiêu an toàn nên phải đổi sang loại khác. |
| `edges` | Id các cạnh bị tác động (đứt hoặc nghẽn). |
| `nodes` | Id các nút bị xóa (`uav_shutdown`; các cạnh nối vào nút đó cũng mất theo). |
| `factors` | Hệ số nhân dung lượng của từng cạnh trong `edges` (chỉ `congestion`), ví dụ 0,6 nghĩa là còn 60% dung lượng. |
| `loads` | Lưu lượng LP đi qua từng cạnh/nút bị trúng lúc bốc (chỉ để xem lại, thuật toán không dùng). |

`meta` gồm:
- `uav_config`: tham số chuyển dữ liệu sang mạng UAV (`area_km`, `cost_scale`, `rho`, ...). Trường `rho` ở đây phải khớp tên thư mục `rho<ρ>`.
- `events_config`: toàn bộ `configs/events.yaml` lúc sinh.
- `instance_seed`: seed dựng mạng (hiện luôn là 0).

### A.4 Đọc kịch bản trong code

```python
from src.core.utils import load_config
from src.events.generator import replay
from src.events.store import load_scenario, scenario_path
from src.experiments.run import build_scenario_instance

ev_cfg, uav_cfg = load_config("configs/events.yaml"), load_config("configs/uav.yaml")
sc = load_scenario(scenario_path(ev_cfg, "sndlib", "abilene", "medium", 0, uav_cfg["rho"]))
net0, demands = build_scenario_instance("sndlib", "abilene", uav_cfg, sc.meta["instance_seed"])
networks = list(replay(net0, sc.events))     # G_1 ... G_T, networks[t-1] là mạng sau sự kiện t
```

Thông thường bạn **không cần** làm việc này; runner lo. Chỉ dùng khi viết test hoặc xem lại một kịch bản.

---

## Phần B. Kết quả (`results/`)

### B.1 Cây thư mục

Mỗi lần chạy `scripts/run_experiment.py` tạo **một thư mục mới** dưới `results/<thí nghiệm>/` (cài 2026-11-15, mục B.5), bên trong mỗi kịch bản có **một file CSV**:

```
results/
  main/<name>_<timestamp>/                 # một lần chạy, ví dụ main/main_20261109_120000 (tuning, sensitivity, ablation: thêm tầng <biến thể>/)
    run_meta.yaml                          # lệnh chạy, commit git, lam_mult, bản chụp mọi file configs/*.yaml
    <dataset>/
      <instance>/
        <mức>_seed<k>.csv                  # một kịch bản: mọi sự kiện × mọi thuật toán
        <mức>_seed<k>_trace.csv            # trace anytime đầy đủ của kịch bản đó (xem B.2b)
```

Ví dụ: `results/main/main_20261109_120000/sndlib/abilene/medium_seed0.csv`.

| Thành phần | Ý nghĩa |
|---|---|
| `<name>` | Tiền tố do cờ `--name` đặt (mặc định `main`). Đặt tên có nghĩa để biết lần chạy là gì, ví dụ `thu_greedy`. |
| `<timestamp>` | Giờ bắt đầu chạy, dạng `YYYYMMDD_HHMMSS`. |
| `<dataset>/<instance>/<mức>_seed<k>` | Đặt tên giống thư mục kịch bản (phần A), nhưng **không** có `rho<ρ>` và `<split>`. |

**Quy tắc:**
- Thư mục chạy luôn mới, không ghi đè và không xóa kết quả cũ. Ngoại lệ duy nhất là `--resume` (mục B.1b): chạy tiếp trong thư mục cũ nhưng chỉ thêm file còn thiếu, không đụng file đã có. Gặp file đã có mà không dùng `--resume` thì dừng với lỗi trước khi chạy.
- Mỗi file được ghi xong ngay khi kịch bản chạy xong; nếu một kịch bản sau bị lỗi thì các file trước vẫn còn. File được ghi ra tên tạm `*.csv.tmp` rồi đổi tên khi xong (file trace trước, file chính sau cùng), nên **file chính có mặt thì kịch bản chắc chắn trọn vẹn**. File `*.tmp` còn sót là bản dở của lần bị ngắt, bỏ qua được (`glob("*.csv")` không bắt nó).
- `results/` nằm trong git (khoảng 0,5 GB). Trước khi commit thêm một lần chạy lớn thì hỏi người điều phối.
- Cấu trúc đầy đủ cho các thí nghiệm ở mục B.5 (đã cài 2026-11-15).
- Bảng tổng hợp (gap, FFR, kiểm định, ...) và hình sinh bằng `scripts/analyze_results.py` (mục B.8); hình nằm trong `figures/`.

### B.1b Chạy tiếp khi bị gián đoạn: `--resume` (2026-11-17, đã cài)

Khi một lần chạy bị ngắt (Ctrl+C, mất điện, lỗi giữa chừng), chạy lại **đúng lệnh cũ**, bỏ `--name`, thêm `--resume <thư mục run>`:

```
python scripts/run_experiment.py --dataset sndlib --split test --n-seeds 20 --algorithms greedy repair \
       --resume results/main/main_20261109_120000
```

- Kịch bản nào đã có file CSV chính thì bỏ qua (in `done, skipped`); kịch bản còn thiếu chạy và ghi vào cùng thư mục. Có thể dùng để mở rộng lưới (thêm seed, thêm mạng) miễn là cấu hình giống.
- Khi chạy tiếp, bộ chạy so `run_meta.yaml` với hiện tại: `experiments_config` (đã áp các cờ ghi đè như `--time-limit`, `--algorithms`, `--lam-mult`; bỏ qua `results_dir`) và bản chụp từng file `configs/*.yaml`. **Lệch thì dừng với lỗi nêu tên khóa lệch**, vì ghép dòng của hai cấu hình vào một thư mục sẽ làm sai thống kê. Muốn đổi cấu hình thì mở lần chạy mới. Commit git khác chỉ in cảnh báo.
- Mỗi lần chạy tiếp được nối vào danh sách `resumed` (giờ, lệnh, commit) trong `run_meta.yaml`.
- Chỉ chạy tiếp được lần chạy `main` hoặc `scalability`; tuning chưa hỗ trợ; sensitivity chạy tiếp bằng `run_sensitivity.py --resume <thư mục run>` (lặp lại đúng các cờ của lệnh đầu). Thư mục chạy trước 2026-11-15 không có `run_meta.yaml` đủ nên không chạy tiếp được.
- S₀ đọc từ `data/initial/` (mục B.6), nên chạy tiếp xuất phát từ đúng cùng S₀ với lần đầu.

### B.2b File trace anytime (2026-11-14)

Mỗi kịch bản có thêm file `<mức>_seed<k>_trace.csv`: một dòng cho mỗi lần lời giải tốt nhất của một lần giải được cải thiện. Cột: `dataset`, `instance`, `severity`, `seed`, `t` (sự kiện), `algorithm`, `time` (giây từ lúc bắt đầu `_solve`), `objective`, `feasible`, `n_dropped`. Từ đây đọc được kết quả ở mốc thời gian bất kỳ (1 s, 5 s, 30 s, ...) mà không phải chốt mốc trước; `t_feas` và `t_1pct` ở file chính được tính từ cùng dữ liệu này.

### B.2 Một dòng là gì

Mỗi dòng ứng với **một cặp (sự kiện `t`, thuật toán)** trong một kịch bản. Kịch bản có $T$ sự kiện và chạy $A$ thuật toán thì file có $T \times A$ dòng (không tính dòng tiêu đề). Với mỗi thuật toán, các dòng theo thứ tự `t = 1, 2, ...` tạo thành **chuỗi riêng của nó**: lời giải ở sự kiện `t` là lời giải cũ của sự kiện `t+1`. Vì vậy `churn` của một thuật toán không so với thuật toán khác.

### B.3 Các cột

**Định danh**

| Cột | Ý nghĩa |
|---|---|
| `dataset`, `instance`, `severity`, `seed` | Khớp với đường dẫn kịch bản. `seed` cũng là seed của thuật toán. |
| `t` | Số thứ tự sự kiện, từ 1. |
| `event_kind` | Loại sự kiện `t` (`link_failure`, `congestion`, `uav_shutdown`). |
| `algorithm` | Tên đăng ký của thuật toán. |

**Chất lượng lời giải**

| Cột | Ý nghĩa |
|---|---|
| `objective` | Mục tiêu = cost + phạt bỏ luồng + phạt quá tải + λ·churn. **Càng nhỏ càng tốt.** |
| `cost` | Chi phí định tuyến thuần $\sum_k d_k \sum_{e \in P_k} c_e$ trên các luồng được chở. |
| `lp_bound` | Cận dưới LP trên $G_t$ (từ `lp_bounds[t]` của kịch bản). |
| `ratio` | `objective / lp_bound`. Có cả λ·churn nên **không** phải Gap của bài: Gap (%) = $100 \times ((\text{objective} - \text{lam} \cdot \text{churn}) / \text{lp\_bound} - 1)$ (`EVAL_METHODS.md` mục 1). `ratio` nhỏ hơn 1 rõ rệt khi `lam × churn` = 0 là lỗi (sai số làm tròn cỡ 1e-15 thì bỏ qua). |

**Tính khả thi**

| Cột | Ý nghĩa |
|---|---|
| `overload` | Tổng tải vượt dung lượng trên mọi cạnh. Lời giải tốt phải bằng 0. |
| `n_dropped` | Số luồng bị bỏ (đường là `None`). Khối lượng bị bỏ **không có cột riêng**: tính ngược từ `objective`, `cost`, `lam`, `churn`, `overload` và `drop_penalty` của file kịch bản (`EVAL_METHODS.md` mục 4, B.8). |
| `n_invalid` | Số luồng có đường sai (không nối liền nguồn đến đích, không phải đường đơn, hoặc đi qua link/UAV đã chết). |
| `feasible` | `True` nếu `n_invalid = 0` **và** `overload = 0`. Lưu ý: vẫn cho phép bỏ luồng. "Khả thi đầy đủ" (FFR) còn đòi `n_dropped = 0`. |

**Ổn định đường đi**

| Cột | Ý nghĩa |
|---|---|
| `churn` | Số luồng có đường khác so với lời giải trước. |

**Thời gian và ngân sách**

| Cột | Ý nghĩa |
|---|---|
| `runtime` | Giây chạy của `_solve`. **Không** gồm thời gian dựng/cập nhật tập đường (D24). |
| `path_set_time` | Giây cập nhật tập đường Yen sau sự kiện này. Dùng chung mọi thuật toán nên mọi dòng cùng `t` có giá trị giống nhau. |
| `lp_path_time` | Giây giải LP và phân rã thành đường LP sau sự kiện này (D37), tính lại ở mọi sự kiện, ngoài `runtime`. Bằng 0 khi `lp_paths: false`. Cũng chung mọi thuật toán. |
| `t_feas` | Giây (tính từ lúc bắt đầu `_solve`) đến lời giải **khả thi đầy đủ** đầu tiên (không đường sai, không quá tải, không bỏ luồng). **Để trống** nếu chưa đạt, gọi là NR (not reached). |
| `t_1pct` | Giây đến lời giải khả thi đầy đủ đầu tiên có `objective ≤ 1,01 × lp_bound`. Để trống nếu không đạt. |
| `status` | Trạng thái do thuật toán đặt (`done`, `optimal`, `time_limit`, ...). |
| `n_evals` | Số lần thuật toán gọi `self.score` (số lần tính fitness). |

`t_feas` và `t_1pct` đọc từ `trace` (mỗi lần lời giải tốt nhất cải thiện). Thuật toán không gọi `self.score` trong vòng tìm kiếm thì chỉ có một điểm cuối, nên hai cột này gần bằng `runtime` hoặc trống.

**Kích thước bài toán (cho đồ thị scalability)**

| Cột | Ý nghĩa |
|---|---|
| `n_flows` | Số luồng $K$. |
| `n_nodes` | Số UAV còn sống ở $G_t$. |
| `n_edges` | Số link dùng được ở $G_t$ (còn sống, hai đầu còn sống, dung lượng > 0). |

Danh sách cột chuẩn nằm ở `FIELDS` trong `src/experiments/run.py`; nếu hai nơi lệch nhau thì code là đúng.

### B.4 Đọc kết quả (ví dụ)

Dự án chưa dùng pandas (CLAUDE.md không liệt kê); ví dụ dưới dùng thư viện chuẩn và NumPy:

```python
import csv, glob
import numpy as np

rows = []
for f in glob.glob("results/main/main_20261109_120000/**/*.csv", recursive=True):
    with open(f, newline="") as fh:
        rows += list(csv.DictReader(fh))          # mọi giá trị là chuỗi; "" nghĩa là trống (NR)

for algo in sorted({r["algorithm"] for r in rows}):
    r = [x for x in rows if x["algorithm"] == algo]
    gap = np.mean([100 * ((float(x["objective"]) - float(x["lam"]) * int(x["churn"])) / float(x["lp_bound"]) - 1) for x in r])
    ffr = np.mean([int(x["n_invalid"]) == 0 and float(x["overload"]) == 0 and int(x["n_dropped"]) == 0 for x in r])
    print(f"{algo}: gap {gap:.2f}%  FFR {100 * ffr:.1f}%  runtime {np.mean([float(x['runtime']) for x in r]):.3f}s")
```

Khi tổng hợp, nhớ các điểm sau (chi tiết trong `docs/evaluation/EVAL_METHODS.md`):
- Lấy trung bình trên các sự kiện của một kịch bản trước, rồi mới tổng hợp qua seed; đơn vị thống kê lớn hơn là **mạng**, không phải dòng.
- `t_feas` trống thì **giữ** dòng đó và tính là NR trong tỉ lệ đạt; đừng bỏ dòng.
- Kịch bản có thể có ít hơn 10 sự kiện (thậm chí 0 ở mức nặng với ρ = 0,8); đừng giả định đủ 10.

### B.5 Cấu trúc cho các thí nghiệm (chốt 2026-11-09; **đã cài 2026-11-15**, `--resume` cài 2026-11-17, `DECISION_LOG.md` mục 45, 49)

Cài trong `src/experiments/run.py` (`run_experiment(..., experiment, variant, variant_params, run_dir)`, `new_run_dir`, `write_run_meta`) và cờ `--experiment main|scalability` của `scripts/run_experiment.py`; tuning chạy bằng `scripts/tune_ga.py`. Tuning, sensitivity và ablation bắt buộc có biến thể kèm `variant_params`; tên biến thể phải là một tên thư mục (chữ, số, `. _ + -`), main và scalability không được có. Thêm biến thể vào một lần chạy có sẵn thì thí nghiệm phải trùng với `run_meta.yaml`. `k_paths` (nếu ghi đè) dùng chung cho S₀ và tập đường Yen của mọi sự kiện. **Sensitivity có runner riêng (I25, 2026-11-26):** `scripts/run_sensitivity.py` + `src/experiments/sensitivity.py` + `configs/sensitivity.yaml` (8 biến thể OFAT, 5 thuật toán, mức vừa, 10 seed). Tên biến thể, `variant_params` và tham số áp cho bộ chạy đều sinh từ một dict; `run_experiment` từ chối nếu nhãn khác tham số thực tế (`check_variant_matches_settings`). `run_experiment.py` vẫn không nhận biến thể. Ghi đè tham số một thuật toán (dùng cho tuning): `algorithm_configs: {tên: {tham số: giá trị}}` trong overrides, gộp lên file config của thuật toán, tên tham số sai thì báo lỗi. `--resume` và ghi file qua tên tạm đã cài (B.1b); riêng sensitivity có `--resume` riêng (`check_resume`: so `run_meta.yaml`, bỏ qua kịch bản đã có CSV).

```
results/
  main/<run>/<dataset>/<instance>/<mức>_seed<k>.csv                       # không có tầng biến thể
  tuning/<run>/<biến thể>/<dataset>/<instance>/<mức>_seed<k>.csv
  sensitivity/<run>/<biến thể>/<dataset>/<instance>/<mức>_seed<k>.csv
  scalability/<run>/<dataset>/<mạng>@K<k>/<mức>_seed<n>.csv              # K nằm trong tên mạng
  static/<run>/<dataset>/<instance>.csv                                    # bảng tĩnh Pha 1 (I30): t = 0, một dòng mỗi (thuật toán, seed thuật toán)
  ablation/<run>/<biến thể>/<dataset>/<instance>/<mức>_seed<k>.csv        # ablation WIR-GA (I32), lần 1
  ablation_v2/ablation/<run>/<biến thể>/<dataset>/<instance>/<mức>_seed<k>.csv   # ablation lần 2 (configs/ablation_v2.yaml)
```

- **Static (I30, cài 2026-11-28, `DECISION_LOG.md` mục 67):** `scripts/run_static.py` + `src/experiments/static.py` + `configs/static.yaml`. Bài toán lúc t = 0 trên mỗi mạng test, giải từ đầu (không lời giải cũ, churn 0, λ = 0); cột ở `STATIC_FIELDS` (giống CSV chính nhưng bỏ `severity`, `t`, `event_kind`, `variant`, `cbar`, `lp_path_time`; `seed` là seed thuật toán; `lp_bound` = `lp_bounds[0]` của file kịch bản; `path_set_time` = thời gian dựng tập Yen ∪ LP trên G₀, ngoài `runtime`). Kèm `<instance>_trace.csv`. `--resume` bỏ qua mạng đã có CSV.

- **`<run>`** là một lần bấm lệnh chạy, tên `<tiền tố từ --name>_<giờ bắt đầu>`. Ví dụ: `results/main/wir_ga_s0-9_20261123_090000/`, `results/sensitivity/sens_wirga_20261117_143000/`. Mỗi `<run>` có `run_meta.yaml` (lệnh chạy, commit git, bản chụp các config) và, sau khi phân tích, thư mục `summary/` chứa bảng tổng hợp. Hình nằm ở `figures/<thí nghiệm>/<run>/`.
- **`<biến thể>`** chỉ có ở tuning, sensitivity và ablation (tên ablation lấy từ `variants` của `configs/wir_ga.yaml`); với tuning và sensitivity, tên **liệt kê đủ giá trị mọi tham số đang được quét**, theo thứ tự cố định, để mở một file là biết cấu hình:
  - sensitivity (thứ tự `rho`, `lam`, `k`; `lam` tính theo bội của c̄): `rho0.4_lam1_k10` là base (mọi tham số ở mức chính, **cũng là một biến thể bình thường**), `rho0.6_lam1_k10`, `rho0.8_lam1_k10`, `rho0.4_lam0_k10`, `rho0.4_lam0.5_k10`, `rho0.4_lam2_k10`, `rho0.4_lam1_k5`, `rho0.4_lam1_k20`. Nếu quét thêm tham số GA thì nối tiếp vào tên, ví dụ `..._pop20_mut2`. Biến thể `rho0.6_...` đọc kịch bản từ `data/scenarios/rho0.6/`; các biến thể khác dùng `rho0.4/`. S₀ của mỗi biến thể lấy ở `data/initial/rho<ρ>[_k<k>]_lp/`, nên cần thêm S₀ `rho0.4_k5_lp`, `rho0.4_k20_lp` (11 mạng mỗi thư mục); tạo một lần bằng `run_sensitivity.py --prepare-initial` rồi chia sẻ qua git (chạy `--machine` mà thiếu S₀ thì báo lỗi, để mọi máy xuất phát từ cùng S₀).
  - tuning: `pop50_mut2_bias0.5` (tên tham số do người chỉnh đặt, liệt kê đủ tham số đang quét).
- **Scalability:** các mức K sinh kịch bản khác nhau (sự kiện chọn theo tải LP, mà tải LP đổi theo số luồng), nên mỗi mức là một "mạng" riêng tên `brain@K1000`, `brain@K2000`, ... nằm trong `data/scenarios/rho0.4/excluded/sndlib/<mạng>@K<k>/` (mức vừa, seed 0–4, cấu hình `configs/scalability.yaml`; sinh bằng `make_scenarios.py --scalability`, S₀ bằng `make_initial_solutions.py --scalability`). Mỗi mức giữ K luồng là tiền tố của một lần xáo trộn có seed (nên các mức lồng nhau) lấy **trước** khi hiệu chỉnh theo ρ, nên mỗi mức có tải ρ = 0,4 riêng (lưu lượng mỗi luồng nhỏ đi khi K lớn). Không có tầng biến thể. Tên `<mạng>@K<k>` do `src/experiments/instances.py` (`build_named_instance`) hiểu; `list_instances` không liệt kê các mức này, và `split_of` xếp chúng cùng tập với mạng gốc (`brain@K1000` là `excluded`).
- **Ba cột thêm vào mọi dòng CSV:** `experiment` (`main`, `tuning`, `sensitivity`, `scalability`, `ablation`); `variant` (tên biến thể, trùng tên thư mục; trống với main và scalability); `variant_params` (JSON **đủ mọi tham số được quét**; sensitivity: `{"rho": 0.6, "lam_mult": 1.0, "k_paths": 10}`, khóa trùng tên khóa của bộ chạy; `lam_mult` là hệ số nhân của c̄, không phải λ).
- **Lời giải ban đầu S₀** lưu một lần cho mỗi (ρ, mạng) ở `data/initial/rho<ρ>[_k<k>][_lp]/<dataset>/<instance>.json` (từ D37 thí nghiệm chính dùng `rho<ρ>_lp/`, xem B.6) và mọi lần chạy đọc lại, để mọi thuật toán xuất phát từ cùng S₀ dù chạy ở các lần chạy hoặc máy khác nhau.
- **Chạy tiếp được (đã cài 2026-11-17, xem B.1b):** `run_experiment --resume <thư mục run>` bỏ qua kịch bản đã có file CSV. Mỗi file được ghi ra tên tạm rồi đổi tên khi xong, nên file nào có mặt thì chắc chắn trọn vẹn.
- Gộp kết quả nhiều lần chạy bằng cách đọc mọi CSV dưới `results/<thí nghiệm>/*/` và nhóm theo các cột `algorithm`, `variant`, `seed` (đã cài 2026-11-26: `src/experiments/aggregate.py`, mục B.8).

### B.6 Lời giải ban đầu S₀ (`data/initial/`) (chốt 2026-11-09; đã cài trong `src/experiments/initial.py`)

S₀ là lời giải tính trên mạng $G_0$ trước khi có sự kiện nào. Mọi thuật toán phải xuất phát từ **cùng một S₀**, nên S₀ được tính **một lần** rồi lưu ra file, các lần chạy sau chỉ đọc lại.

```
data/initial/
  rho0.4/
    sndlib/
      abilene.json                         # S₀ của mạng abilene ở rho = 0.4
      brain@K1000.json                     # scalability: mỗi mức K là một "mạng" riêng (thực tế nằm ở rho0.4_lp/, xem dưới)
  rho0.4_k5_lp/ ...                        # biến thể k_paths khác mặc định có thư mục riêng (`rho<ρ>_k<k>[_lp]`, `src/experiments/initial.py`)
  rho0.4_lp/ ...                           # S₀ tính trên Yen ∪ LP (D37, đã cài và đã tính đủ 113 file; cộng 5 mức `brain@K*` của scalability): thư mục S₀ của thí nghiệm chính và của scalability; rho0.4/ là S₀ trên Yen thuần (cũ, giữ để so sánh và cho biến thể `lp_paths: false`)
```

- **Khóa của một file** là (ρ, mạng) và `k_paths` khi khác mặc định (10). Không phụ thuộc mức nặng/nhẹ hay seed, vì S₀ tính trước mọi sự kiện.
- **Nội dung file JSON:**
  - `paths`: danh sách có đúng $K$ phần tử (theo thứ tự luồng); mỗi phần tử là danh sách id cạnh của đường đi, hoặc `null` nếu luồng bị bỏ. Đây là dạng lưu của `Solution.paths` (`src/core/network.py`).
  - `meta`: `dataset`, `instance`, `rho`, `k_paths`, thuật toán tạo ra (mặc định `milp`), giới hạn thời gian, `instance_seed`, giá trị mục tiêu, commit git. Dùng để kiểm tra file khớp với kịch bản đang chạy.
- **Cách runner dùng:** nếu file có sẵn thì đọc; nếu chưa có thì tính bằng `initial_algorithm`, ghi file, rồi dùng. Khi đọc, nếu `meta` không khớp (khác ρ, `k_paths`, số luồng) thì báo lỗi, không tự tính lại âm thầm.
- **Quy tắc:** không ghi đè S₀ đã có (muốn đổi thì xóa tay có chủ ý, vì mọi kết quả đã chạy phụ thuộc vào nó). Ghi ra tên tạm rồi đổi tên khi xong, để chạy trên nhiều máy không đọc phải file dở.
- S₀ cũng là đầu vào tính $\bar c$ (chi phí trung bình một luồng) để đặt $\lambda = m \times \bar c$ (I19; $m$ là hệ số nhân, cách lưu xem B.7).

### B.7 Hệ số phạt đổi đường λ (chốt 2026-11-09; **đã cài 2026-11-15**: `src/experiments/lam.py`, `compute_lambda`)

λ **không lưu thành một con số riêng**. Mỗi mạng có $\bar c$ khác nhau nên λ khác nhau; độ nhạy lại quét hệ số nhân (0; 0,5; 1; 2). Vì vậy λ được **tính lại từ S₀ mỗi lần chạy**:

$$\bar c = \frac{\text{tổng chi phí đường đi của S}_0}{\text{số luồng S}_0 \text{ chở được}}, \qquad \lambda = m \times \bar c$$

- **Cấu hình:** `configs/experiments.yaml` có khóa `lam_mult` ($m$; Pha 1 là 0, Pha 2 là 1; hiện đặt `1.0`; ghi đè bằng cờ `--lam-mult`). Bộ chạy báo lỗi nếu config còn khóa `lam` cũ. Tên khớp với `lam1` trong tên biến thể (mục B.5): đó là hệ số nhân, không phải λ thật.
- **Một hàm duy nhất** tính $\bar c$ và λ (ví dụ `compute_lambda(s0, ..., mult)`). Chi phí lấy từ hàm `evaluate` chung, chỉ tính phần chi phí đường đi (không tính phạt). Mẫu số chỉ đếm luồng được chở nên luồng bị bỏ không kéo $\bar c$ xuống. Mọi thuật toán nhận λ qua `EvalParams`, không ai tự tính.
- **Runner** gọi hàm này một lần cho mỗi kịch bản, sau khi đọc S₀. S₀ không cần λ (chưa có lời giải cũ nên churn bằng 0) nên không có vòng phụ thuộc.
- **Ghi vết:** CSV kết quả thêm cột `lam` và `cbar`; `run_meta.yaml` ghi `lam_mult`. Đọc CSV là biết kịch bản dùng λ nào.
- **Không** lưu λ hay $\bar c$ trong file S₀ hay file kịch bản: dữ liệu suy ra được thì không lưu hai nơi, tránh lệch khi đổi cách tính chi phí.

### B.8 Bảng tổng hợp, kiểm định và hình: `scripts/analyze_results.py` (2026-11-26, Sheet tuần 9 mục 7)

```
python scripts/analyze_results.py --experiment main --coverage-only   # chỉ kiểm tra thiếu/trùng
python scripts/analyze_results.py --experiment main                   # gộp mọi lần chạy, bảng + kiểm định + hình
python scripts/analyze_results.py --experiment sensitivity --algorithms repair ga_scratch milp_old repair_ls wir_ga   # ΔGap theo biến thể (EVAL_METHODS mục 6)
python scripts/analyze_results.py --experiment static                 # bảng tĩnh Pha 1 (I30), CSV + LaTeX
python scripts/analyze_results.py --experiment ablation               # biến thể WIR-GA so với full (I32), CSV + LaTeX
python scripts/analyze_results.py --experiment ablation --config configs/ablation_v2.yaml   # ablation lần 2
python scripts/analyze_results.py --experiment scalability            # T_feas, FFR, path_set_time theo K (I33), CSV + LaTeX + hình
```

Độ nhạy phải kèm `--algorithms`: thí nghiệm này không chạy MILP từ đầu, mà danh sách mặc định có MILP nên script sẽ báo thiếu và dừng.

- **Đọc:** mọi thư mục có `run_meta.yaml` dưới `results/<thí nghiệm>/` (hoặc `--runs`), bỏ file trace và thư mục `summary/`. Một đơn vị kết quả là (`algorithm`, `variant`, `dataset`, `instance`, `severity`, `seed`).
- **Kiểm tra phủ** (luôn ghi `coverage_<giờ>.csv`), so với file kịch bản của tập (`split`, seed, mức trong `configs/stats.yaml`):
  - `duplicate`: cùng đơn vị ở hơn một CSV (hai máy chạy trùng seed); giữ lần chạy sớm nhất;
  - `superseded` (chạy lại, mục `rerun` của `configs/stats.yaml`, I31): đơn vị của `milp`/`milp_old` có ở cả lần chạy trước bản sửa HiGHS 1 luồng (commit `88d2804`) và lần chạy sau; **giữ lần chạy sau bản sửa** (nhiều lần sau thì lần sớm nhất trong số đó), bỏ dòng cũ; không chặn. Lần chạy "sau bản sửa" = `git_commit` trong `run_meta.yaml` có commit sửa là tổ tiên (`git merge-base --is-ancestor`, bỏ đuôi `-dirty`); commit không có trong repo local thì script dừng, cần `git fetch`;
  - `old_code`: đơn vị của `milp`/`milp_old` chỉ có ở lần chạy trước bản sửa; vẫn giữ dòng cũ. Chặn kiểm định nếu thí nghiệm đặt `rerun_required: true` (thí nghiệm chính), chỉ báo nếu `false` (độ nhạy, chạy lại không bắt buộc, hạn chế E19);
  - `replaced` (mục `replaced` của thí nghiệm trong `configs/stats.yaml`, `DECISION_LOG.md` mục 75): CSV hỏng được liệt kê đích danh (đường dẫn tính từ `results/<thí nghiệm>/`) thì **không đọc**, dùng bản chạy lại; không chặn. Không xóa, không sửa file. Run có trong danh sách được đọc mà file không tồn tại thì script dừng (tránh gõ sai);
  - `missing`: kịch bản không có dòng của một thuật toán;
  - `incomplete`: số dòng khác số sự kiện của kịch bản;
  - `extra`: dòng của kịch bản ngoài tập mong đợi (seed, mức, tập khác); không chặn;
  - `bad_gap`: Gap không hữu hạn hoặc âm quá 1e-6 %, phải điều tra (`STATISTICAL_TESTING_PLAN.md` mục 6);
  - `bad_volume`: khối lượng bị bỏ tính ngược không hữu hạn hoặc vượt 100% tổng khối lượng (xem bên dưới), phải điều tra.

  Có `duplicate`, `missing`, `incomplete`, `bad_gap`, `bad_volume` (hoặc `old_code` khi `rerun_required`) thì script dừng trước khi kiểm định, trừ khi thêm `--partial` (chạy thử: mỗi mạng chỉ dùng các kịch bản mọi thuật toán đều có).
- **Gap tính lại, không dùng cột `ratio`:** `ratio` = `objective / lp_bound` mà `objective` có cả λ·churn. Gap theo `EVAL_METHODS.md` mục 1 không gồm phần phạt này: Gap = 100 × ((`objective` − `lam` × `churn`) / `lp_bound` − 1).
- **Khối lượng luồng bị bỏ** (cột `dropped_vol`, % tổng khối lượng; `dropped_flows` là % số luồng): tính ngược từ CSV theo `EVAL_METHODS.md` mục 4, nên **không cần chạy lại** và không cần cột mới trong CSV. Script đọc `drop_penalty`, `overload_penalty` và `meta.instance_seed` trong file kịch bản, dựng lại mạng để lấy tổng $\sum d_k$ (`aggregate.VolumeInfo`), và chỉ đọc khi dòng có bỏ luồng. Vì vậy phải giữ nguyên file kịch bản và các cột của CSV (`RUN_NOTES.md` mục 3).
- **Ghi ra** (mọi tên file có đuôi giờ phân tích, không ghi đè): `<run>/summary/` gồm `coverage`, `descriptive` (chung, theo mức, theo loại sự kiện), `friedman`, `pairwise` (Wilcoxon, Holm, sign test, rank-biserial, CI), `blocks` (bảng $Y[b,a]$), hoặc `sensitivity`; hình ở `figures/<thí nghiệm>/<run>/`. `<run>` là lần chạy được phân tích nếu `--runs` chỉ có một; nếu gộp nhiều lần chạy thì là thư mục mới `results/<thí nghiệm>/<name>_<giờ>/` chứa `analysis_meta.yaml` (danh sách lần chạy đã gộp) và `summary/`; thư mục này không có `run_meta.yaml` nên lần gộp sau bỏ qua nó.
- **Bảng LaTeX cho bài** (`tables_<giờ>.tex` trong `summary/`, `src/experiments/latex_tables.py`, `DECISION_LOG.md` mục 71): thí nghiệm chính có bảng mô tả (`tab:main-desc`: Gap TB, P90, TB theo mức, FFR, churn, thời gian) và bảng kiểm định (`tab:stat-main`: trung vị $d_b$ kèm CI, T/H/B, $p_{\mathrm{Holm}}$, $r$, `*` khi có ý nghĩa và Friedman đạt, p Friedman trong chú thích); độ nhạy có bảng `tab:sens` (Gap gốc và ΔGap, `*` khi CI không chứa 0). Số lấy từ đúng các hàng ghi ra CSV, dấu phẩy thập phân; tên thuật toán theo `labels` của `configs/stats.yaml`. Chú thích ghi số seed thực có; ít hơn số seed dự kiến hoặc có `--partial` thì chú thích bắt đầu bằng **Bản tạm**. Khi đủ dữ liệu: chạy lại lệnh, dán file `.tex` mới vào báo cáo.
- **Ablation WIR-GA** (`--experiment ablation`, I32, `DECISION_LOG.md` mục 73): đọc `results/ablation/*/<biến thể>/...`; chỉ dòng `wir_ga`, mỗi biến thể của `configs/ablation.yaml` đóng vai một thuật toán. Kiểm phủ từng biến thể (cùng các loại lỗi ở trên; biến thể lạ báo `extra`). Kiểm định theo `STATISTICAL_TESTING_PLAN.md`: Friedman trên các biến thể, rồi `full` so với từng biến thể còn lại bằng Wilcoxon ghép theo mạng, Holm trong từng chỉ số; chỉ số Gap và churn (`configs/stats.yaml`, mục `ablation`). `summary/` có `coverage`, `descriptive`, `friedman`, `pairwise` (`baseline` = biến thể, $d$ = `full` − biến thể, âm là `full` tốt hơn), `blocks`, `tables_<giờ>.tex` (`tab:ablation`, dấu đã đổi để $\tilde d$ dương là bỏ thành phần làm kém đi) và hình hộp theo mạng trong `figures/ablation/`.
- **Ablation lần 2** (`--config configs/ablation_v2.yaml`): cùng cách phân tích, nhưng mạng, số seed và thư mục kết quả (`results_dir`) lấy từ file config đó: 42 mạng test có K ≥ 200, 5 seed, 5 biến thể. Chạy lại: `scripts/run_ablation.py --config configs/ablation_v2.yaml --time-limit 5 --workers 7 --name t5`. Kết quả: `WIR_GA.md` mục 8.
- **Scalability** (`--experiment scalability`, I33, `DECISION_LOG.md` mục 74): đọc `results/scalability/*/`; mức, seed và thuật toán lấy từ `configs/scalability.yaml` (5 mức `brain@K*` × 6 thuật toán × 5 seed), kiểm phủ như thí nghiệm chính (`milp`/`milp_old` chạy trước bản sửa là `old_code`, không chặn). **Chỉ mô tả, không kiểm định** (một mạng, các mức lồng nhau, không phải khối độc lập). `summary/` có `coverage`, `scalability_levels_<giờ>.csv` (mỗi dòng một cặp thuật toán × mức: tỉ lệ đạt, FFR, trung vị $T_{\mathrm{feas}}$ trên các lượt đạt, Gap TB, runtime TB, tỉ lệ $K$, tỉ lệ $T$ so với mức trước và số mũ $b$ của $T \sim K^b$; tỉ lệ chỉ tính khi cả hai mức đạt ít nhất `min_reach` = 50% lượt), `scalability_path_set_<giờ>.csv` (theo mức và loại sự kiện: trung vị và lớn nhất của `path_set_time`, trung vị `lp_path_time`; mỗi sự kiện đếm một lần vì hai cột này chung mọi thuật toán), `tables_<giờ>.tex` (`tab:scal`, `tab:scal-path`) và ba hình trong `figures/scalability/` (`scal_t_feas`, `scal_ffr`, `scal_path_set`).
- **Bảng tĩnh Pha 1** (`--experiment static`, I30 phần b, `src/experiments/static_report.py`, `DECISION_LOG.md` mục 70): đọc `results/static/*/<dataset>/<instance>.csv` (bỏ `*_trace.csv`); đơn vị (mạng, thuật toán, seed thuật toán), trùng thì giữ lần chạy sớm nhất (`duplicate`); so với tập test (`split` của mục `static` trong `configs/stats.yaml`) và số seed mỗi thuật toán của `configs/static.yaml` để báo `missing`/`extra`; `missing` hoặc `duplicate` thì dừng, trừ khi `--partial`. Gap = 100 × (`objective` / `lp_bound` − 1) (t = 0, không churn), FFR = 100 nếu không đường sai, không quá tải, không bỏ luồng. Mỗi mạng: trung bình qua seed (B3 thêm độ lệch chuẩn). Nhóm: bộ dữ liệu × cỡ theo K (nhỏ < 200, vừa < 1000, lớn còn lại, như `configs/network_split.yaml`), từng bộ dữ liệu và "tất cả"; mỗi mạng một phiếu, kèm trung vị Gap vì vài mạng bỏ luồng có Gap hàng trăm %. Ghi ra `static_networks_<giờ>.csv`, `static_groups_<giờ>.csv` và `static_tables_<giờ>.tex` (hai bảng booktabs, dấu phẩy thập phân: `tab:static-summary`, `tab:static-detail`). Chỉ mô tả, không kiểm định (mục 66).

