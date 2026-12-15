# Dynamic multi-commodity flow cho mạng relay UAV

Sau thiên tai, một đội UAV làm trạm chuyển tiếp (relay) để chuyền dữ liệu đa chặng từ đội cứu hộ, camera, cảm biến về trung tâm chỉ huy. Mạng thay đổi theo thời gian (đứt link, nghẽn, UAV tự ngắt); cần tính lại đường đi nhanh và ít xáo trộn.

## 1. Bài toán tĩnh: Unsplittable multi-commodity min-cost flow

**Input**

- Đồ thị vô hướng $G=(V,E)$: $V$ là các UAV, $E$ là các link. Mỗi cạnh $e\in E$ có dung lượng $u_e>0$ (dùng chung cho hai chiều) và chi phí $c_e\ge 0$ cho mỗi đơn vị lưu lượng.
- Tập $K$ luồng (commodity). Luồng $k$ gồm nguồn $s_k$, đích $t_k$ và lưu lượng $d_k>0$.

**Output**: Với mỗi luồng $k$, một đường đơn $P_k$ từ $s_k$ tới $t_k$ (tập cạnh), hoặc "bỏ luồng".

**Biến quyết định**: Chọn $P_k \in \Pi_k$, với $\Pi_k$ là tập các đường đơn từ $s_k$ tới $t_k$ trong $G$.

**Mô hình**: Với một cách chọn đường $P=(P_1,\dots,P_K)$, tải trên cạnh $e$ là

$$
\mathrm{load}_e(P) = \sum_{k:\ e \in P_k} d_k
$$

Bài toán:

$$
\min_{P_1 \in \Pi_1,\ \dots,\ P_K \in \Pi_K} \sum_{k=1}^{K} d_k \sum_{e \in P_k} c_e
$$

$$
\text{sao cho} \qquad \mathrm{load}_e(P) \le u_e \qquad \forall e \in E
$$

1. **Không tách luồng**: Mỗi luồng đi trọn trên đúng một đường đơn $P_k \in \Pi_k$.
2. **Dung lượng**: Tải mỗi cạnh không vượt $u_e$.

Lượng vi phạm dung lượng (dùng trong `evaluate`); lời giải thỏa ràng buộc khi và chỉ khi nó bằng 0:

$$
\mathrm{overload}(P) = \sum_{e \in E} \max\left(0, \mathrm{load}_e(P) - u_e\right)
$$

Bài toán là NP-hard. Bản cho phép tách luồng là một LP giải được trong thời gian đa thức, chỉ dùng làm cận dưới.

## 2. Bài toán động

Mạng $G_t=(V_t,E_t)$ đổi theo chuỗi $T$ sự kiện $\varepsilon_1,\dots,\varepsilon_T$, trong đó $G_t$ là $G_{t-1}$ sau khi áp dụng $\varepsilon_t$:

| Sự kiện | Tác động lên $G_t$ |
|---|---|
| `link_failure` | Xóa 1–3 cạnh, chọn trong các cạnh đang chở nhiều lưu lượng theo LP tham chiếu, trừ cạnh cầu (xóa nó sẽ cắt đứt mạng) |
| `congestion` | 1–3 cạnh giảm dung lượng, $u_e \leftarrow \beta u_e$ với $\beta \in [0.4, 0.8]$ (khoảng cụ thể theo mức, xem `configs/events.yaml`), chọn trong các cạnh đầy nhất theo LP tham chiếu |
| `uav_shutdown` | Một UAV **trung chuyển** tự ngắt: xóa UAV đó cùng mọi cạnh nối với nó. Chỉ chọn UAV không phải nguồn hoặc đích của luồng nào và không phải điểm khớp. Mạng không có UAV như vậy thì không có loại sự kiện này |

Mỗi kịch bản có tối đa $T=10$ sự kiện, dừng sớm nếu mạng không còn sự kiện nào an toàn, với ba mức nhẹ / vừa / nặng. Kịch bản được sinh một lần và lưu thành file, mọi thuật toán dùng chung (xem `docs/events/`).

Sau mỗi sự kiện, từ lời giải cũ $S_{t-1}$ cần lời giải mới $S_t$ cho $G_t$:

$$
\min_{S_t} \; \mathrm{cost}(S_t) + \lambda \cdot \mathrm{churn}(S_t, S_{t-1}) + M \sum_{k \in \mathrm{Drop}(S_t)} d_k + M' \cdot \mathrm{overload}(S_t)
$$

Trong đó:

- $\mathrm{churn}(S_t,S_{t-1})$ = số luồng $k$ có $P_k^{t} \ne P_k^{t-1}$, tức là số luồng bị đổi đường; $\lambda \ge 0$ (với Pha 1, $\lambda = 0$).
- $\mathrm{Drop}(S_t)$ là tập luồng bị bỏ, $M$ là hệ số phạt rất lớn cho mỗi đơn vị lưu lượng bị bỏ. $M'$ là hệ số phạt cho mỗi đơn vị vượt dung lượng (`drop_penalty` và `overload_penalty` trong code, hiện bằng nhau). Cả hai đủ lớn để lời giải cuối cùng vẫn phải hợp lệ ($\mathrm{overload}=0$) bất cứ khi nào có thể. Sự kiện không bao giờ làm chết nguồn hoặc đích và không làm mất liên thông một cặp nút còn liên thông, nên mọi luồng luôn còn ít nhất một đường; việc bỏ luồng chỉ là lối thoát khi thuật toán không tìm được lời giải thỏa dung lượng.
- $S_t$ **hợp lệ** (feasible) khi mọi $P_k$ là đường đơn chỉ đi qua cạnh còn dùng được và $\mathrm{overload}=0$.
- Biểu thức trên chính là `objective` do hàm `evaluate` tính, **càng nhỏ càng tốt**. Các thuật toán di truyền (B3, WIR-GA) dùng nó làm fitness. Cận dưới LP cũng là cận dưới của giá trị này.

## 3. Chuyển dataset thành mạng UAV

Hai dataset: **SNDlib** (26 mạng) và **Topology Zoo** lấy qua bộ **REPETITA** (260 mạng, 251 sau khi xóa 9 mạng không còn UAV nào). 

Mô tả dữ liệu: `docs/datasets/sndlib.md`, `docs/datasets/topology_zoo.md`. 

Cách chuyển dataset thành mô hình uav và các giả định: `docs/datasets/DATA_PREPARATION.md` (xử lý dữ liệu) và `docs/datasets/UAV_MODEL.md` (mô hình UAV); giả định và hạn chế: `docs/project/LIMITATIONS.md`. 

Chi tiết siêu tham số: `docs/methods/HYPERPARAMETERS.md`.

> **Baseline.** Mọi thuật toán kế thừa lớp `Algorithm` (`src/algorithms/base.py`) và chọn đường trong một tập đường chung (từ D37 là Yen ∪ đường LP, đã cài, `docs/methods/PATH_REPRESENTATION.md` mục 9) (nền Yen $K=10$ giống nhau; thuật toán dùng lời giải cũ nhận thêm đường cũ, thuật toán giải từ đầu thì không; quyết định D2, D32). Đã cài lại trên lớp này: greedy (B1), repair-only (B2) (2026-11-11), MILP từ đầu (2026-11-13) GA từ đầu (B3, 2026-11-15, trên khung GA chung `ga_base.py`) MILP biết lời giải cũ (B4, 2026-11-17), repair + leo đồi (B5, `repair_ls`, 2026-11-23) và thuật toán đề xuất WIR-GA (2026-11-17, `docs/methods/WIR_GA.md`). Chi tiết: `docs/project/PROJECT_ARCHITECTURE.md` mục 3, `docs/project/DECISION_LOG.md` mục 32, 34, 41, 42.
>
> **Trạng thái.** Đã cài đủ các baseline, WIR-GA, bộ chạy và script thống kê; thí nghiệm chính, bảng tĩnh, độ nhạy, ablation và scalability đã chạy xong (số liệu chính: `docs/methods/BASELINE.md`, mục "Kết quả thí nghiệm chính"). Bộ đọc REPETITA (`src/core/loaders/repetita.py`) và script chọn mạng (`scripts/select_repetita.py`) đã cài; hiệu chuẩn $\rho$ dùng chung code với SNDlib. Số mạng REPETITA mỗi cỡ đã chốt (25 / 30 / 10, D20b) và `SELECTION.json` đã có 65 mạng. Bộ sinh sự kiện mới (chọn theo tải LP, an toàn liên thông, lưu file kịch bản) đã cài đặt và chạy trên SNDlib (`docs/events/`); bảng đối chiếu code với thiết kế ở `docs/project/PROJECT_ARCHITECTURE.md` mục 3 và 7.

### Cách chuyển

- **UAV và link.** Mỗi nút là một UAV; chi phí link tính từ khoảng cách haversine giữa hai nút (kinh độ, vĩ độ), thu sao cho hai nút xa nhất cách $10$ km. Mỗi link là một đường điểm–điểm, hai chiều dùng chung dung lượng.
- **Chi phí.** $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, với $\mathrm{dist}$ tính bằng km và $\kappa$ là `cost_scale`. Dạng bình phương lấy từ suy hao không gian tự do (công suất cần tỉ lệ $d^2$); đây là suy luận của nhóm.
- **Dung lượng.** SNDlib: module đầu tiên, link song song được gộp và cộng dung lượng. REPETITA: dung lượng một chiều làm dung lượng chung của link vô hướng.
- **Làm sạch REPETITA.** Bỏ các nút ở tọa độ $(0,0)$ (chưa biết vị trí) cùng link của chúng; giữ nguyên mọi thứ còn lại. Luồng có hai đầu ở hai mảnh không nối nhau không đưa vào bài toán.
- **Lưu lượng.** Hiệu chuẩn bằng một siêu tham số $\rho$; cỡ luồng giữ tỉ lệ dữ liệu gốc (xem `docs/methods/HYPERPARAMETERS.md`).
- **Instance.** 1 instance mỗi mạng. REPETITA có 5 ma trận lưu lượng mỗi mạng, ta bốc ngẫu nhiên có seed 1 ma trận (D20). Kiểm định thống kê gom theo mạng.
- **Pin.** Các dataset không có dữ liệu pin, nên không mô phỏng pin: "UAV hết pin" được mô hình hóa là sự kiện một UAV trung chuyển tự ngắt.

## 4. Cấu trúc

```
configs/        uav, events, candidates, experiments, machines, network_split, repetita; một file cho mỗi thuật toán
                (greedy, repair, milp, milp_old, repair_ls, ga, wir_ga); một file cho mỗi thí nghiệm
                (static, sensitivity, ablation, scalability, stats, tuning*, benchmark) (đuôi .yaml)
scripts/        tải và mô tả dữ liệu, sinh kịch bản và S₀, chạy thí nghiệm (run_experiment, run_static, run_sensitivity,
                run_ablation), chỉnh tham số (tune_ga), thống kê (analyze_results), case study, đo tốc độ, slide
data/           raw/ (dataset gốc, MANIFEST.json có sha256), scenarios/, initial/, DATASETS.md
docs/           project/, methods/, evaluation/, datasets/, events/, guide/, references/ (mục lục: docs/README.md)
src/core/       network.py  loaders/  uav.py  paths.py  lp_paths.py  candidates.py  evaluate.py  lp.py  split.py  utils.py
src/events/     generator.py (sinh và áp dụng sự kiện), store.py (file kịch bản)
src/algorithms/ base.py  example_cheapest_fit.py  greedy.py  repair.py  milp.py  ga_base.py  ga_scratch.py  milp_old.py  repair_ls.py  wir_ga.py
src/experiments/ bộ chạy (run.py, instances.py, initial.py, static.py, sensitivity.py, ablation.py, tuning.py),
                thống kê, bảng, hình (aggregate.py, stat_tests.py, report.py, latex_tables.py, plots.py, ...)
results/        kết quả thô (CSV) và bảng tóm tắt, theo thí nghiệm
figures/        hình
tests/          pytest
```

## 5. Cách chạy

```
uv sync
uv run python scripts/download_data.py      # tải dataset
uv run python scripts/describe_data.py      # tạo data/DATASETS.md
uv run pytest
```

Lệnh chạy thí nghiệm: `docs/guide/RUN_NOTES.md`; thống kê: `uv run python scripts/analyze_results.py --experiment <tên>`.
