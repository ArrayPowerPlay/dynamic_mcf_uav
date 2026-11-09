# Hướng dẫn viết và chạy một thuật toán

Tài liệu này dành cho người cài thuật toán (baseline hoặc thuật toán đề xuất). Đọc hết trong 10 phút là đủ để viết một thuật toán chạy được trong hệ thống chung.

## 1. Ý tưởng chính

Hệ thống lo hết phần chung: đọc kịch bản, cập nhật tập đường ứng viên, chấm điểm, ghi file kết quả. **Bạn chỉ viết một việc: cho một mạng và danh sách luồng, trả về đường đi cho từng luồng.** Việc đó nằm trong một hàm tên `_solve`.

Mọi thuật toán kế thừa lớp `Algorithm` (file `src/algorithms/base.py`), nên chúng cho ra file kết quả cùng định dạng và so sánh được với nhau.

## 2. Đặt file ở đâu

| Việc | Vị trí |
|---|---|
| Code thuật toán | `src/algorithms/<ten>.py` (một file, một hoặc vài lớp) |
| Tham số của thuật toán (nếu có) | `configs/<ten>.yaml` (không viết cứng tham số trong code) |
| Test | `tests/test_<ten>.py` |

`<ten>` là tên đăng ký của thuật toán, ví dụ `greedy`, `ga_scratch`. Tên file `.py` và tên đăng ký nên giống nhau cho dễ tìm.

Thư mục `src/algorithms/` được tự động import, nên **không cần sửa file nào khác** để hệ thống thấy thuật toán mới (ngoài bước 4 ở mục 4).

## 3. Mẫu tối thiểu

File mẫu chạy được: `src/algorithms/example_cheapest_fit.py`. Hãy copy nó rồi sửa. Khung của một thuật toán:

```python
"""Comment đầu file: thuật toán làm gì (code và comment bằng tiếng Anh, ngắn gọn)."""
from __future__ import annotations

from ..core.candidates import CandidateSet
from ..core.evaluate import EvalParams
from ..core.network import Demand, Network, Solution
from .base import Algorithm, register


@register("ten_thuat_toan")            # tên dùng trong configs/experiments.yaml
class TenThuatToan(Algorithm):
    """Docstring: mô tả thuật toán."""

    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Return one path (or None) per demand."""
        paths = [None] * len(demands)
        # ... chọn đường cho từng luồng từ candidates.paths[k] ...
        sol = Solution(tuple(paths))
        self.score(sol)               # xem mục 5
        return sol
```

### Các đầu vào của `_solve`

| Tên | Là gì |
|---|---|
| `network` | Mạng hiện tại (sau sự kiện). `network.capacity[e]` là dung lượng cạnh `e`, `network.cost[e]` là chi phí một đơn vị luồng, `network.n_edges` là số cạnh. Mạng không đổi (immutable). |
| `demands` | Danh sách luồng. Luồng `k` có `.src`, `.dst`, `.value` (lưu lượng). |
| `old_solution` | Lời giải trước sự kiện (`None` ở lần đầu). Thuật toán "từ đầu" có thể bỏ qua nó. |
| `time_limit` | Giới hạn thời gian (giây) cho lần gọi này. Thuật toán tìm kiếm phải tự dừng đúng hạn. |
| `params` | Trọng số mục tiêu (phạt bỏ luồng, phạt quá tải, λ). Thường chỉ cần truyền cho `evaluate`; `self.score` đã tự dùng. |
| `candidates` | Tập đường ứng viên **dùng chung** mọi thuật toán (Yen K = 10 đường rẻ nhất, cộng đường cũ nếu còn hợp lệ). `candidates.paths[k]` là danh sách đường của luồng `k`; `candidates.unit_cost[k][i]` là chi phí một đơn vị luồng trên đường `i`. |

### Đầu ra

`Solution(paths)`: `paths[k]` là một tuple các id cạnh (đường đi của luồng `k`), hoặc `None` nếu bỏ luồng đó (chịu phạt rất nặng).

### Có sẵn trong lớp

| Tên | Dùng để |
|---|---|
| `self.seed`, `self.rng` | Seed và bộ sinh ngẫu nhiên có seed (`numpy.random.Generator`). **Chỉ dùng `self.rng`**, không dùng `random` hay `np.random` toàn cục. |
| `self.config` | Dict tham số đọc từ `configs/<ten>.yaml` (rỗng nếu không có file đó). |
| `self.score(sol)` | Chấm điểm một lời giải (mục 5). |
| `self.status` | Gán chuỗi trạng thái, ví dụ `"optimal"`, `"time_limit"`, `"max_evals"`. Mặc định `"done"`. |
| `self.meta` | Dict thông tin thêm (tùy chọn). |

## 4. Đăng ký và khai báo chạy

1. Viết lớp có `@register("ten_thuat_toan")`.
2. (Tùy chọn) tạo `configs/ten_thuat_toan.yaml` chứa tham số; lớp tự nạp vào `self.config`.
3. Nếu thuật toán chỉ định tuyến **một phần** luồng (ví dụ chỉ sửa luồng bị hỏng) và muốn nhận tập đường dựng cho một phần, đặt `needs_full_candidates = False` ở đầu lớp. Mặc định là `True`: tập đường phải phủ mọi luồng.
4. Thêm tên vào danh sách `algorithms` trong `configs/experiments.yaml`:
   ```yaml
   algorithms: [greedy, ga_scratch, ten_thuat_toan]
   ```

## 5. Quy tắc bắt buộc

1. **Chỉ chọn đường trong `candidates`.** Mọi thuật toán chọn trong cùng tập đường để so sánh công bằng.
2. **Không tự tính cost, overload hay churn.** Chỉ có một hàm chấm điểm chung (`src/core/evaluate.py`). Muốn chấm một lời giải thì gọi `self.score(sol)`; nó trả về kết quả của `evaluate` (có `objective`, `cost`, `overload`, `n_dropped`, `feasible`...).
3. **Dùng `self.score` cho mọi lần đánh giá trong vòng tìm kiếm** (ví dụ mỗi lần GA tính fitness một cá thể). Lý do: nó đếm số lần gọi (`n_evals`, để so sánh cùng ngân sách) và ghi lại thời điểm lời giải tốt nhất cải thiện (để tính `t_feas`, `t_1pct`). Nếu bạn gọi `evaluate` trực tiếp thì hai thứ đó bị mất. Thuật toán chỉ cho một đáp án cuối (greedy, MILP) gọi `self.score` đúng một lần là đủ.
4. **Tôn trọng `time_limit`.** Thuật toán tìm kiếm kiểm tra thời gian (`time.perf_counter()`) và dừng đúng hạn; đặt `self.status = "time_limit"` khi dừng vì hết giờ.
5. **Ngẫu nhiên chỉ qua `self.rng`**, để chạy lại cùng seed cho cùng kết quả.
6. **Không viết cứng tham số.** Đặt vào `configs/<ten>.yaml`.
7. **Không sửa** `evaluate.py`, `candidates.py`, `base.py`, `run.py`, hay file kịch bản. Cần sửa gì ở đó thì báo người điều phối.
8. Code theo quy ước dự án: Python 3, type hint, PEP 8, comment đầu file, docstring cho mỗi lớp và hàm, code và comment bằng tiếng Anh.

Thời gian dựng tập đường **không** tính vào `runtime` của bạn; hệ thống ghi riêng ở cột `path_set_time`. Phần còn lại của `_solve` (kể cả dựng mô hình MILP, khởi tạo quần thể GA) thì tính.

## 6. Cách chạy thuật toán đã viết

Tất cả lệnh chạy từ thư mục gốc của project, bằng `uv run`.

### 6.1 Kiểm tra nhanh bằng test

Viết `tests/test_<ten>.py` với một mạng nhỏ (ví dụ abilene) để kiểm tra: lời giải có một phần tử cho mỗi luồng, không quá tải, `feasible` đúng. Cách gọi một thuật toán trong test:

```python
from src.algorithms.base import get_algorithm
from src.core.evaluate import default_params
from src.core.utils import load_config
from src.experiments.run import build_scenario_instance

net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
params = default_params(net, dem, factor=10.0)
res = get_algorithm("ten_thuat_toan", seed=0).solve(net, dem, None, 5.0, params)
print(res.runtime, res.status, res.n_evals, len(res.trace))
```

Chạy test:

```
uv run pytest tests/test_ten_thuat_toan.py -q
uv run pytest -q          # toàn bộ test, chạy trước khi báo xong
```

**Test hợp đồng (bắt buộc).** `tests/test_algorithm_contract.py` tự tìm mọi thuật toán đã đăng ký và chạy cùng một bộ kiểm tra trên mạng abilene: đường nằm trong `candidates`, đường hợp lệ, có gọi `self.score`, không thấp hơn cận dưới LP, đúng `time_limit`, cùng seed cùng kết quả, không dùng random toàn cục, không sửa đầu vào, luồng không có đường thì bỏ (`None`). Bạn không cần viết lại các test này. Thuật toán chưa qua thì CI (GitHub Actions, `.github/workflows/tests.yml`) báo đỏ và không được merge.

### 6.2 Chạy thử trên kịch bản thật (làm trước khi chạy lớn)

Luôn chạy thử với tham số nhỏ trước: một mạng, một mức, một seed, time limit ngắn.

```
uv run python scripts/run_experiment.py \
  --dataset sndlib --instances abilene --severities medium \
  --n-seeds 1 --time-limit 5 \
  --algorithms ten_thuat_toan --initial-algorithm ten_thuat_toan \
  --name thu_ten_thuat_toan
```

Giải thích các cờ:

| Cờ | Ý nghĩa |
|---|---|
| `--dataset` | `sndlib` hoặc `topology_zoo` |
| `--instances` | tên mạng (bỏ cờ này thì chạy mọi mạng của dataset). Có thể dùng `--split tuning`, `--split sensitivity` hoặc `--split test` để chạy cả một tập mạng |
| `--severities` | `light`, `medium`, `heavy` (bỏ thì chạy cả ba) |
| `--n-seeds`, `--first-seed` | chạy seed từ `first-seed` đến `first-seed + n - 1` (mặc định bắt đầu từ 0) |
| `--time-limit` | ghi đè `time_limit` trong `configs/experiments.yaml` (giây mỗi lần gọi) |
| `--algorithms` | ghi đè danh sách thuật toán, chỉ để chạy thử |
| `--initial-algorithm` | thuật toán dựng lời giải khởi đầu trên mạng ban đầu. Mặc định là `milp` (trong config); khi chưa có MILP thì chọn một thuật toán khác để thử, như trên |
| `--name` | tiền tố tên thư mục kết quả |

**Lưu ý về lời giải khởi đầu.** Trước sự kiện đầu tiên chưa có lời giải cũ, nên hệ thống nhờ `initial_algorithm` dựng một lời giải trên mạng ban đầu (G₀); mọi thuật toán cùng xuất phát từ lời giải đó. Khi chạy thật phải là `milp`. Chỉ dùng thuật toán khác khi thử.

Để so sánh nhiều thuật toán cùng lúc, liệt kê nhiều tên sau `--algorithms`:

```
--algorithms greedy ga_scratch ten_thuat_toan
```

### 6.3 Kết quả nằm ở đâu

Lệnh in ra `wrote <đường dẫn>`. Mỗi lần chạy tạo một thư mục **mới** (không ghi đè), mỗi kịch bản một file CSV:

```
results/<name>_<timestamp>/<dataset>/<instance>/<mức>_seed<k>.csv
```

Ví dụ: `results/thu_ten_thuat_toan_20261109_120000/sndlib/abilene/medium_seed0.csv`. Mỗi dòng là một cặp (sự kiện, thuật toán). Các cột chính:

| Cột | Ý nghĩa |
|---|---|
| `objective` | mục tiêu = chi phí + phạt bỏ luồng + phạt quá tải + λ·churn (càng nhỏ càng tốt) |
| `ratio` | `objective / lp_bound`; 1,0 nghĩa là bằng cận dưới LP (gap = ratio − 1) |
| `overload` | tổng tải vượt dung lượng; phải bằng 0 |
| `n_dropped` | số luồng bị bỏ |
| `n_invalid` | số luồng có đường sai |
| `feasible` | không đường sai và không quá tải |
| `churn`, `forced_churn`, `voluntary_churn` | số luồng đổi đường; buộc phải đổi (đường cũ hỏng); tự đổi |
| `runtime` | giây của `_solve` (không gồm dựng tập đường) |
| `t_feas`, `t_1pct` | giây đến lời giải khả thi đầu tiên, và đến khi gap ≤ 1% (trống nếu không đạt) |
| `n_evals`, `status` | số lần gọi `self.score`, trạng thái thuật toán tự đặt |

Danh sách đầy đủ ở `FIELDS` trong `src/experiments/run.py`.

### 6.4 Đọc kết quả thử

Cần thấy: `feasible = True`, `overload = 0`, `n_dropped = 0` (trừ khi mạng thật sự không đủ chỗ), `ratio` gần 1, `runtime` nhỏ hơn `time_limit`. Nếu `ratio` nhỏ hơn 1 rõ rệt (sai số làm tròn cỡ 1e-15 thì bỏ qua) thì có lỗi: không lời giải thật nào rẻ hơn cận dưới LP, hãy báo người điều phối.

## 7. Trước khi báo xong

- [ ] File có comment đầu file; mỗi lớp và hàm có docstring.
- [ ] Tham số nằm trong `configs/`, không viết cứng.
- [ ] Ngẫu nhiên chỉ qua `self.rng`.
- [ ] Mọi lần đánh giá trong vòng tìm kiếm đi qua `self.score`.
- [ ] Dừng đúng `time_limit`.
- [ ] `uv run pytest -q` đạt toàn bộ.
- [ ] Đã chạy thử lệnh ở mục 6.2 và xem kết quả như mục 6.4.
- [ ] Không thêm thư viện mới khi chưa hỏi (nếu cần, dùng `uv add` để cập nhật `pyproject.toml` và `uv.lock`).

Cấu trúc file kịch bản và file kết quả: `docs/guide/DATA_LAYOUT.md`.

Gặp chỗ chưa rõ về bài toán hoặc về cách hệ thống hoạt động, **hỏi người điều phối trước khi làm**, không tự đoán.
