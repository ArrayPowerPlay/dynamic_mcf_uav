# Định tuyến lại nhanh cho mạng relay UAV sau thiên tai

[![tests](https://github.com/ArrayPowerPlay/dynamic_mcf_uav/actions/workflows/tests.yml/badge.svg)](https://github.com/ArrayPowerPlay/dynamic_mcf_uav/actions/workflows/tests.yml)

Sau thiên tai, một đội UAV làm trạm chuyển tiếp (relay) để chuyền dữ liệu qua nhiều chặng, từ đội cứu hộ, camera, cảm biến về trung tâm chỉ huy. Mạng này thay đổi liên tục: link đứt, link nghẽn, UAV tự ngắt. Mỗi lần như vậy phải tìm lại đường cho các luồng dữ liệu thật nhanh mà ít xáo trộn những luồng đang chạy tốt.

Repo này so sánh hai hướng: **giải lại từ đầu** và **sửa từ lời giải cũ**. Thuật toán đề xuất là **WIR-GA** (*Warm-start, Impact-focused, Repair Genetic Algorithm*): sửa chỗ hỏng của lời giải cũ rồi dùng giải thuật di truyền cải thiện tiếp. Đây là project môn Tính toán tiến hóa.

> **In English.** Dynamic unsplittable multi-commodity min-cost flow for UAV relay networks under link failures, congestion and UAV shutdowns. We propose WIR-GA, a genetic algorithm that starts from the repaired previous solution, and compare it with greedy, repair, local search, a from-scratch GA and two MILP baselines on 68 test networks from SNDlib and Topology Zoo. The code is commented in English; the documentation is in Vietnamese.

![Ba loại sự kiện: đứt link, nghẽn, UAV tự ngắt](figures/slides/events_three_types.png)

## 1. Kết quả chính

68 mạng test × 3 mức sự kiện × 20 seed, 33.815 sự kiện cho mỗi thuật toán, tối đa 30 giây mỗi sự kiện:

| Thuật toán | Dùng lời giải cũ? | Gap, trung vị (%) | Gap, trung bình (%) | Churn (%) | Khả thi đầy đủ (%) | Thời gian chạy TB (s) |
|---|---|---:|---:|---:|---:|---:|
| B2: chỉ sửa cục bộ | Có | 27,15 | 70,0 | **10,2** | 59,0 | 0,003 |
| B5: sửa rồi leo đồi | Có | 13,43 | 44,9 | 10,6 | 71,0 | 0,57 |
| MILP từ đầu | Không | **0,01** | **24,1** | 15,4 | **96,4** | 1,97 |
| B4: MILP biết lời giải cũ | Có | 0,39 | 24,5 | 10,7 | 95,9 | 1,82 |
| B3: GA từ đầu | Không | 1,50 | 31,2 | 16,1 | 88,5 | 30,0 |
| **WIR-GA (đề xuất)** | Có | 1,52 | 28,6 | 10,7 | 90,0 | 30,0 |

- **Gap**: chi phí (gồm phạt bỏ luồng) cao hơn cận dưới LP bao nhiêu phần trăm. **Churn**: phần trăm luồng bị đổi đường sau mỗi sự kiện. **Khả thi đầy đủ**: tỉ lệ sự kiện mà mọi luồng đều có đường và không link nào quá tải. Hai cột Gap và cột churn tính theo mạng, mạng nào cũng nặng bằng nhau.
- Gap trung bình cao hơn trung vị nhiều vì vài mạng buộc phải bỏ luồng và bị phạt rất nặng; riêng một mạng có Gap khoảng 1500% ở mọi thuật toán.

**Rút ra được gì** (Friedman, rồi Wilcoxon ghép theo mạng, hiệu chỉnh Holm):

1. WIR-GA có Gap thấp hơn B2 và B5: tìm kiếm tiếp sau khi sửa là có ích.
2. So với GA giải từ đầu (B3), WIR-GA đổi đường ít hơn hẳn; Gap chưa thấy khác biệt có ý nghĩa.
3. **MILP mạnh hơn WIR-GA về Gap** ở cỡ mạng này. B4 vừa có Gap thấp hơn vừa có churn không khác WIR-GA, nên là lựa chọn tốt nhất khi dùng được bộ giải.
4. Ablation: khởi tạo ấm giúp giảm churn; ưu tiên đuổi luồng vừa đổi giúp giảm Gap; đột biến tập trung chưa thấy tác dụng rõ.

Chi tiết: [kết quả và kiểm định](docs/methods/BASELINE.md#kết-quả-thí-nghiệm-chính), [ablation](docs/methods/WIR_GA.md#8-ablation), [hạn chế](docs/project/LIMITATIONS.md).

![Case study trên mạng nobel-eu: đường của hai luồng sau khi đứt hai link](figures/case_study/nobel-eu_medium_seed8_t8_map.png)

*Ví dụ trên mạng `nobel-eu` sau khi hai link bị đứt (đỏ): B2 bỏ hai luồng, B5 bỏ một, còn B3, WIR-GA và B4 tìm được đường cho cả hai.*

## 2. Bài toán

### 2.1 Bài toán tĩnh: unsplittable multi-commodity min-cost flow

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

### 2.2 Bài toán động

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

## 3. Dữ liệu

Hai nguồn: **SNDlib** (26 mạng) và **Topology Zoo** lấy qua bộ **REPETITA** (260 mạng, 251 dùng được, chọn 65). Mạng `brain` chỉ dùng cho thí nghiệm mở rộng quy mô; 90 mạng còn lại chia thành ba tập không trùng nhau: 11 để chỉnh tham số, 11 để phân tích độ nhạy, 68 để test.

- **UAV và link.** Mỗi nút là một UAV; chi phí link tính từ khoảng cách haversine giữa hai nút (kinh độ, vĩ độ), thu sao cho hai nút xa nhất cách $10$ km. Mỗi link là một đường điểm–điểm, hai chiều dùng chung dung lượng.
- **Chi phí.** $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, với $\mathrm{dist}$ tính bằng km và $\kappa$ là `cost_scale`. Dạng bình phương lấy từ suy hao không gian tự do (công suất cần tỉ lệ $d^2$); đây là suy luận của nhóm.
- **Dung lượng.** SNDlib: module đầu tiên, link song song được gộp và cộng dung lượng. REPETITA: dung lượng một chiều làm dung lượng chung của link vô hướng.
- **Làm sạch REPETITA.** Bỏ các nút ở tọa độ $(0,0)$ (chưa biết vị trí) cùng link của chúng; giữ nguyên mọi thứ còn lại. Luồng có hai đầu ở hai mảnh không nối nhau không đưa vào bài toán.
- **Lưu lượng.** Hiệu chuẩn bằng một siêu tham số $\rho$; cỡ luồng giữ tỉ lệ dữ liệu gốc (xem `docs/methods/HYPERPARAMETERS.md`).
- **Instance.** 1 instance mỗi mạng. REPETITA có 5 ma trận lưu lượng mỗi mạng, ta bốc ngẫu nhiên có seed 1 ma trận (D20). Kiểm định thống kê gom theo mạng.
- **Pin.** Các dataset không có dữ liệu pin, nên không mô phỏng pin: "UAV hết pin" được mô hình hóa là sự kiện một UAV trung chuyển tự ngắt.

Chi tiết: [xử lý dữ liệu](docs/datasets/DATA_PREPARATION.md), [mô hình UAV](docs/datasets/UAV_MODEL.md), [cách sinh sự kiện](docs/events/EVENTS_GENERATION.md).

## 4. Thuật toán

Mọi thuật toán kế thừa lớp `Algorithm` ([`src/algorithms/base.py`](src/algorithms/base.py)), được chấm bằng cùng một hàm `evaluate`, và chọn đường trong cùng một nền ứng viên: 10 đường rẻ nhất của mỗi luồng (thuật toán Yen) cộng các đường mà lời giải LP dùng. Thuật toán dùng lời giải cũ được thêm đường cũ của chính nó.

| Tên trong code | Thuật toán | File |
|---|---|---|
| `greedy` | B1: xếp tham lam, luồng lớn trước (chỉ là mốc tham chiếu) | `greedy.py` |
| `repair` | B2: giữ đường còn tốt, chỉ vá chỗ hỏng | `repair.py` |
| `milp` | MILP giải từ đầu (HiGHS) | `milp.py` |
| `ga_scratch` | B3: GA giải từ đầu | `ga_scratch.py`, `ga_base.py` |
| `milp_old` | B4: MILP có phạt đổi đường | `milp_old.py` |
| `repair_ls` | B5: B2 rồi leo đồi | `repair_ls.py` |
| `wir_ga` | **WIR-GA (đề xuất)** | `wir_ga.py`, `ga_base.py` |

Sơ đồ từng bước kèm toán tử và giá trị tham số: [PIPELINES.md](docs/methods/PIPELINES.md). Muốn thêm thuật toán của riêng bạn: [ALGORITHM_GUIDE.md](docs/guide/ALGORITHM_GUIDE.md).

## 5. Cách chạy

Cần Python 3.12 và [uv](https://docs.astral.sh/uv/). Repo chứa cả kết quả thô nên khá nặng (khoảng 0,6 GB sau khi tải); `--depth 1` bỏ lịch sử cho nhẹ bớt.

```bash
git clone --depth 1 https://github.com/ArrayPowerPlay/dynamic_mcf_uav.git
cd dynamic_mcf_uav
uv sync
uv run pytest        # khoảng 2 phút
```

Dữ liệu, kịch bản sự kiện và lời giải ban đầu đã có sẵn trong `data/`. **Chạy thử** (một mạng nhỏ, một kịch bản, 2 giây mỗi sự kiện, xong trong khoảng một phút):

```bash
uv run python scripts/run_experiment.py --dataset sndlib --instances abilene \
    --severities medium --n-seeds 1 --time-limit 2 --name demo
```

Kết quả nằm ở `results/main/demo_<giờ>/`. Xem xong nên xóa thư mục này, vì script thống kê gộp mọi lần chạy trong `results/main/`.

**Tính lại bảng, kiểm định và hình** từ kết quả thô có sẵn (mỗi lệnh dưới một phút):

```bash
uv run python scripts/analyze_results.py --experiment main
uv run python scripts/analyze_results.py --experiment ablation --config configs/ablation_v2.yaml
uv run python scripts/analyze_results.py --experiment scalability
```

Script này đọc lịch sử git để biết bản chạy nào mới hơn, nên cần bản clone đầy đủ (không có `--depth 1`). Chạy lại riêng thí nghiệm chính đã mất khoảng 600 giờ CPU; lệnh cho từng thí nghiệm ở [RUN_NOTES.md](docs/guide/RUN_NOTES.md), ý nghĩa từng cột CSV ở [DATA_LAYOUT.md](docs/guide/DATA_LAYOUT.md).

## 6. Cấu trúc repo

```
configs/          mọi tham số (.yaml): mạng UAV, sự kiện, từng thuật toán, từng thí nghiệm
data/             raw/ (dataset gốc), scenarios/ (kịch bản sự kiện), initial/ (lời giải ban đầu)
src/core/         mô hình mạng, tập đường ứng viên, LP, hàm evaluate
src/events/       sinh và áp dụng sự kiện
src/algorithms/   các thuật toán
src/experiments/  bộ chạy, gộp kết quả, kiểm định, bảng, hình
scripts/          các lệnh chạy
results/          kết quả thô (CSV) và bảng tổng hợp
figures/          hình
docs/             tài liệu
tests/            pytest
```

Nên đọc theo thứ tự: [BASELINE.md](docs/methods/BASELINE.md) → [WIR_GA.md](docs/methods/WIR_GA.md) → [EVAL_METHODS.md](docs/evaluation/EVAL_METHODS.md). Mục lục đầy đủ: [docs/README.md](docs/README.md). Lý do của từng quyết định: [DECISION_LOG.md](docs/project/DECISION_LOG.md).

## 7. Nguồn dữ liệu và trích dẫn

- **SNDlib**: S. Orlowski, M. Pióro, A. Tomaszewski, R. Wessäly, *SNDlib 1.0—Survivable Network Design Library*, Networks 55(3), 2010.
- **Topology Zoo** (CC BY 4.0): S. Knight, H. X. Nguyen, N. Falkner, R. Bowden, M. Roughan, *The Internet Topology Zoo*, IEEE JSAC 29(9), 2011.
- **REPETITA**: S. Gay, P. Schaus, S. Vissicchio, *REPETITA: Repeatable Experiments for Performance Evaluation of Traffic-Engineering Algorithms*, arXiv:1710.08665, 2017.
- **Bối cảnh ứng dụng**: Ni et al., *Optimizing emergency rescue operations: A computerized intelligent system for UAV communication relay planning*, Computers & Industrial Engineering 213, 111844, 2026, [doi:10.1016/j.cie.2026.111844](https://doi.org/10.1016/j.cie.2026.111844).

Dữ liệu đã được chỉnh để thành bài toán UAV: bỏ nút không rõ vị trí, gộp cạnh hai chiều, co lưu lượng, đổi chi phí theo khoảng cách (mục 3).
