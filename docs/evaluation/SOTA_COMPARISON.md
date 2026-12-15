# Đối chiếu SOTA và đánh giá độ mạnh của MILP / B4 (I29)

Tài liệu này tổng hợp kết quả tìm hiểu **I29** (việc này đã đóng, không còn trong `docs/project/TASKS.md`): (1) vị trí của bài toán và phương pháp đề xuất so với các hướng *state-of-the-art* (SOTA) trong tài liệu; (2) đánh giá định lượng xem `milp` và B4 (`milp_old`) hiện tại mạnh đến đâu; và (3) quyết định không cài thêm baseline mới cho toàn bộ 68 mạng kèm các giới hạn cần nêu trong báo cáo.

---

## 1. Phân biệt với bài báo tham khảo và SOTA trong tài liệu

### 1.1 Bài báo tham khảo của đề: Ni et al. (2026)

Bài báo [Ni et al. (2026)](../references/1-s2.0-S0360835226000458-main.pdf) (*"Optimizing emergency rescue operations: A computerized intelligent system for UAV communication relay planning"*, *Computers & Industrial Engineering* 213, 111844) giải một bài toán khác về bản chất:

| Khía cạnh | Ni et al. (2026) | Bài toán của dự án |
|---|---|---|
| **Bài toán lõi** | Nhận diện hỏng trạm gốc (DCNN + SDR + fuzzy logic) và lập lịch **bay tuần tra phủ vùng** (segment decomposition + TSP + cân bằng tải đa UAV) | **Định tuyến đa hàng hóa không tách luồng động** (dynamic unsplittable MCF) trên đồ thị relay có dung lượng link và phạt đổi đường ($\lambda \cdot$ churn) |
| **Mô hình truyền thông** | Delay-Tolerant Networking (store-carry-forward khi UAV bay qua) | Truyền đa chặng liên tục trên các liên kết đang hoạt động |
| **Thuật toán đối chứng** | *Random Patrol* và *Boustrophedon scan* | Greedy (B1), Repair (B2), Repair+LS (B5), GA từ đầu (B3), MILP từ đầu, MILP biết lời giải cũ (B4), cận dưới LP toàn đồ thị |

Do đó, Ni et al. (2026) đóng vai trò **bối cảnh ứng dụng và động lực thực tế** (mạng relay UAV sau thiên tai, phân loại trạng thái hỏng của trạm/UAV), **không** cung cấp thuật toán SOTA cho bài toán định tuyến luồng đa hàng hóa động.

### 1.2 Các nhánh SOTA thật cho Unsplittable / Dynamic MCF và Dynamic Traffic Engineering

Trong nghiên cứu vận trù học và kỹ thuật lưu lượng mạng (Traffic Engineering — TE), các hướng mạnh nhất hiện nay cho bài toán *Unsplittable Multi-Commodity Flow* (UMCF) và định tuyến động ít xáo trộn gồm ba nhóm:

1. **Tối ưu chính xác bằng phân rã (Column Generation & Branch-and-Price):**
   Thay vì cố định trước một tập đường nhỏ như $\Pi^+$, phương pháp sinh cột (*Column Generation*) giải bài toán con tìm đường ngắn nhất có trọng số đối ngẫu (*pricing subproblem*) ở mỗi bước nhánh cận (*Branch-and-Price*) trên toàn bộ đồ thị. Đây là chuẩn mực chính xác khi không cắt bớt không gian đường, nhưng chi phí tính toán tăng rất nhanh khi số luồng $K$ và độ dài chuỗi sự kiện lớn.
2. **Matheuristic và Metaheuristic chuyên sâu (CG-based heuristics, LNS-MILP / Fix-and-Optimize, Tabu / Memetic Search):**
   *Large Neighborhood Search* kết hợp MILP (giữ nguyên phần lớn mạng ổn định, chỉ giải MILP chính xác trên tập con luồng bị ảnh hưởng và hàng xóm) rất gần về mặt ý tưởng vùng tác động với cơ chế phân tầng $T_1, T_2, T_3$ của WIR-GA, nhưng đòi hỏi gọi bộ giải MILP lặp lại trong vòng lặp tìm kiếm.
3. **Học máy kết hợp định tuyến động (DOTE / DRL + Repair):**
   Các mô hình học sâu ánh xạ trực tiếp trạng thái tải thành cấu hình định tuyến có số hạng phạt đổi đường trong hàm mất mát (hạn chế *churn*). Tuy nhiên, các phương pháp này thường huấn luyện cho một topology cố định (hoặc lưu lượng chia tách được) và khó tổng quát hóa tức thời qua 68 topology khác nhau bị xóa nút/cạnh đột ngột.

---

## 2. Đánh giá định lượng độ mạnh của MILP và B4 (`milp_old`)

### 2.1 Cách gọi tên chính xác để tránh ngộ nhận khoa học

**Không gọi B4 (`milp_old`) là "SOTA từ paper".** Chưa có công trình công bố nào đặt tên B4 hay chuẩn hóa đúng công thức của B4 làm SOTA. Thay vào đó, trong báo cáo B4 được định vị chính xác là:

> **Exact Path-based MILP Reference (có nhận thức churn)** trên tập đường ứng viên chung $\Pi^+$, được đối chiếu với **LP Lower Bound toàn đồ thị** (sàn lý thuyết không cắt đường).

### 2.2 Tỉ lệ chứng minh tối ưu và Gap trên dữ liệu chạy thật (HiGHS 1 luồng, 30 s)

Tổng hợp từ kết quả của máy 5 sau bản sửa ép HiGHS 1 luồng (`scripts/audit_sota_milp.py`, `results/sota_audit/summary.json`):

- **Thí nghiệm chính (`results/main/main_m5_milp_*`, 6.681 sự kiện trên 68 mạng test × 3 mức × 4 seed):**
  - `milp` (từ đầu): chứng minh **`optimal` ở 6.602 / 6.681 (98,82%)** sự kiện; chỉ 79 lượt chạm `time_limit` (tập trung ở vài mạng lớn như `Geant2001#4`, `BtNorthAmerica#3`, `Garr201007#1`). Trên 6.449 sự kiện không bỏ luồng (`n_dropped = 0`), Gap so với **cận dưới LP toàn đồ thị** đạt **trung vị `0,000%`** (trung bình `0,411%`, P90 `0,147%`).
  - `milp_old` (B4): chứng minh **`optimal` ở 6.570 / 6.681 (98,34%)** sự kiện; 111 lượt `time_limit`. Trên 6.407 sự kiện không bỏ luồng, Gap đạt **trung vị `0,028%`** (trung bình `0,812%`, P90 `1,590%`).
  - Các sự kiện có Gap cao (~26,5–27,0% khi gộp chung) xuất phát từ ~3,5–4,1% sự kiện có luồng bị bỏ (chịu phạt $M = 10$), không phải do bộ giải yếu.
  - **Kiểm lại trên cả 5 máy (2026-12-15, mọi lượt trong `results/main/` theo luật gộp của `configs/stats.yaml`, 33.815 sự kiện):** `milp` `optimal` 33.313 (98,5%), B4 33.138 (98,0%); trên các sự kiện không bỏ luồng, Gap trung vị 0,000% / 0,051%, trung bình 0,42% / 0,85%, P90 0,17% / 1,70% (`milp` / B4). Kết luận không đổi.
- **Độ nhạy `k_paths` (`results/sensitivity/sens_20261128_025053/`, $\rho=0{,}4$, $\lambda=1\cdot\bar c$, seed 8–9, 174 sự kiện/mức):**
  - B4 đạt **`optimal` 174/174 (100%)** và **0 sự kiện bỏ luồng** ở cả ba mức $k_{\text{paths}} \in \{5, 10, 20\}$; Gap trung bình không bỏ luồng ổn định quanh `0,434%` ($k=5$), `0,488%` ($k=10$), `0,513%` ($k=20$).
  - Cả 5 máy (896 sự kiện mỗi mức): B4 vẫn `optimal` 896/896, không bỏ luồng; Gap trung bình `0,34%` / `0,36%` / `0,37%`.
- **Scalability (`results/scalability/scal_20261128_014848/`, `brain@K1000..14311`, seed 4):**
  - Cả `milp` và `milp_old` đều đạt **`optimal` 10/10** ở mọi mức đến $K = 14.311$ (thời gian tối đa `23,86 s` và `9,65 s`).
  - Cả 5 seed (250 lượt giải mỗi thuật toán): `milp` `optimal` 248/250 (2 lượt `time_limit`), `milp_old` 250/250; thời gian lớn nhất 30,2 s và 24,5 s.

Vì **LP Lower Bound** được giải trên **toàn đồ thị** (không giới hạn bởi $\Pi^+$), việc B4 đạt tối ưu trong $\Pi^+$ ở khoảng 98% sự kiện với trung vị Gap chỉ khoảng **0,05%** chứng tỏ trên bộ dữ liệu chính, **dư địa để một thuật toán exact toàn đồ thị (như Branch-and-Price) hạ chi phí xuống thấp hơn nữa là cực nhỏ**.

### 2.3 Kiểm chứng bổ sung: Edge-based MILP toàn đồ thị vs MILP/B4 trên $\Pi^+$

Để đo trực tiếp phần chênh lệch do giới hạn không gian tìm kiếm về $\Pi^+$, ta cài solver đối chứng `src/experiments/edge_milp.py` (giải bài toán trên toàn bộ cung có hướng của đồ thị, không cắt theo danh sách đường, có số hạng churn khớp `evaluate`) và chạy đối chiếu trên cùng trạng thái $(G_t, S_{t-1})$ của 5 mạng nhỏ/vừa (`Telecomserbia#0`, `abilene`, `sun`, `HiberniaNireland#1`, `nobel-eu`, seed 8, mức vừa, $\rho \in \{0{,}4;\ 0{,}8\}$, giới hạn 60 s, 1 luồng; `results/sota_audit/edge_vs_pi_plus.csv`):

| Mức tải | Số sự kiện | Số lần Edge-MILP bỏ ít luồng hơn $\Pi^+$ | Chênh lệch tối đa (`milp` / B4) | Trung vị thời gian (`milp` trên $\Pi^+$ vs Edge) | Trung vị thời gian (B4 trên $\Pi^+$ vs Edge) |
|---|---:|---:|---|---|---|
| $\rho = 0{,}4$ (chính) | 36 | **0 / 36** | `0,12%` / `1,00%` (4/5 mạng bằng `0,00%`) | `0,074 s` vs `0,506 s` (max `3,92 s`) | `0,052 s` vs `0,408 s` (max `12,96 s`) |
| $\rho = 0{,}8$ (chật) | 27 | **0 / 27** | `1,88%` / `2,83%` (chỉ ở `sun`, `nobel-eu` $\le 0{,}45\%$) | `0,880 s` vs `7,102 s` (max `14,55 s`) | `0,253 s` vs `2,772 s` (**5/27 lượt chạm `60 s`**) |

Kết quả xác nhận hai điểm:
1. Tập $\Pi^+$ (Yen $K=10$ $\cup$ đường LP) **không làm rơi thêm bất kỳ luồng nào** (0/63 sự kiện) và gần như khớp tuyệt đối với tối ưu toàn đồ thị ở $\rho = 0{,}4$ (chênh 0% trên 4/5 mạng, tối đa 1% trên `sun`); ngay cả khi nghẽn nặng $\rho = 0{,}8$, mức mất mát tối đa chỉ 1,9–2,8%.
2. Ngược lại, **Edge-based MILP toàn đồ thị không mở rộng nổi** cho thí nghiệm chính: dù chỉ ở $N=28, K=378$ (`nobel-eu`, $\rho=0{,}8$), bản toàn đồ thị đã chậm hơn ~10 lần và nhiều lượt chạm ngưỡng 60 s mà chưa chứng minh được tối ưu.

---

## 3. Quyết định cho I29

1. **Không cài thêm baseline mới để chạy lại toàn bộ 68 mạng × 20 seed.** Dựa trên (i) tỉ lệ chứng minh tối ưu khoảng 98% trở lên của `milp` và `milp_old`, (ii) trung vị Gap không bỏ luồng 0,000%–0,051% so với sàn LP toàn đồ thị, và (iii) bằng chứng đối chiếu Edge-based MILP toàn đồ thị trên 5 mạng, B4 trên $\Pi^+$ đã đóng vai trò **mốc trần thực nghiệm đủ chặt** cho bài toán này.
2. **Cách trình bày trong báo cáo:**
   - Gọi B4 là **Exact Path-based MILP Baseline (churn-aware)**, không gọi là "SOTA từ paper".
   - Đặt phần phân tích Ni et al. (2026) và SOTA của UMCF / Dynamic TE (Column Generation / Branch-and-Price, LNS-MILP, DOTE/DRL) vào mục **Related Work**.
   - Đưa tóm tắt số liệu mục 2.2–2.3 vào **Experiment Results / Discussion** và ghi rõ giới hạn ở `docs/project/LIMITATIONS.md` (B8): chưa cài Branch-and-Price / LNS-MILP / DRL-TE, và `milp_old` hiện dùng bước chọn `min(B2, MILP)` thay cho MIP-start gốc của `highspy` (I20).
