# Thuật toán đề xuất: WIR-GA

**Trạng thái:** Đề xuất viết ngày 2026-11-14 (thành viên 1). **Đã cài** trên khung GA chung `ga_base.py` (2026-11-17, `DECISION_LOG.md` mục 50); đã chỉnh tham số riêng (2026-11-25, `DECISION_LOG.md` mục 59), đã chạy ablation (mục 8) và thí nghiệm chính (`BASELINE.md`, mục "Kết quả thí nghiệm chính"). Code: `src/algorithms/wir_ga.py`, `configs/wir_ga.yaml`, test `tests/test_wir_ga.py`; vòng lặp, toán tử và tham số GA dùng chung với B3 nằm ở `src/algorithms/ga_base.py` và `configs/ga.yaml`. Các điểm ở mục 11 **đã chốt 2026-11-17** (D36, `DECISION_LOG.md` mục 51); mặc định đang cài đổi được bằng config.

**Tên gọi:** **WIR-GA = Warm-start, Impact-focused, Repair Genetic Algorithm.** Tên "WIR-GA" có từ đầu dự án nhưng chưa gắn nghĩa; cách đọc này đặt ngày 2026-11-14 để mỗi chữ cái ứng với một thành phần, mỗi thành phần tắt được riêng để làm ablation:

| Chữ | Thành phần | Một câu |
|---|---|---|
| **W** | Warm-start (khởi tạo ấm + bộ nhớ quần thể) | Quần thể đầu xây quanh lời giải đã sửa và quần thể cuối của sự kiện trước, không ngẫu nhiên |
| **I** | Impact-focused variation (biến dị tập trung vùng bị ảnh hưởng) | Đột biến dồn vào các luồng bị sự kiện làm hỏng và các luồng "hàng xóm" của chúng |
| **R** | Repair (sửa ràng buộc trong vòng lặp) | Mỗi con sinh ra được sửa hết quá tải trước khi chấm điểm, và ghi ngược kết quả sửa vào gen |

Không đổi mô hình bài toán (unsplittable, $K$ luồng, mục tiêu cost $+\lambda\cdot$churn, phạt bỏ luồng), không đổi tập đường (D2), không đổi `evaluate`.

---

## 1. Câu hỏi và giả thuyết

Câu hỏi của đề tài (`CLAUDE.md` mục 3): *xuất phát từ lời giải cũ, sửa chỗ hỏng rồi để GA cải thiện có nhanh hơn, gap nhỏ hơn, ít churn hơn giải lại từ đầu không?*

Tách thành các giả thuyết kiểm được (đo theo `docs/evaluation/EVAL_METHODS.md`, kiểm định theo `docs/evaluation/STATISTICAL_TESTING_PLAN.md`):

| # | Giả thuyết | So với | Độ đo |
|---|---|---|---|
| H1 | Có lời giải khả thi **ngay** (bằng thời gian của B2) | B3, MILP | $T_{\text{feas}}$ |
| H2 | Cùng ngân sách, gap nhỏ hơn GA từ đầu | B3 | Mean Gap |
| H3 | Không bao giờ tệ hơn sửa cục bộ, và tốt hơn có ý nghĩa | B2 (và B5) | Mean Gap, objective |
| H4 | Churn thấp hơn rõ so với các cách giải lại từ đầu, objective (có $\lambda$) tốt hơn | B1, B3, MILP | churn, objective |
| H5 | Cạnh tranh với B4, và mở rộng tốt hơn khi $K$ lớn | B4 | Mean Gap, $T_{\text{feas}}$ theo $K$ |

H3 phần "không tệ hơn" là **đảm bảo theo thiết kế** (mục 4, T1), không cần kiểm định; phần "tốt hơn" mới cần. H5 là giả thuyết khó nhất: ở mạng nhỏ B4 có thể thắng về chất lượng; điểm mạnh kỳ vọng của WIR-GA là tính anytime và mạng lớn.

**Đối chiếu với kết quả** (thí nghiệm chính, số và cách tính ở `BASELINE.md`, mục "Kết quả thí nghiệm chính"; scalability ở `results/scalability/`, 5 seed trên `brain`):

- H1: thời gian tới lời giải khả thi đầu tiên trung vị 0,018 s (B2: 0,001 s; MILP: 0,30 s; B3: 0,010 s), nên chưa "bằng B2"; theo kiểm định $T_{\text{feas}}$, WIR-GA nhanh hơn B3, không khác MILP có ý nghĩa.
- H2: **chưa được ủng hộ**: Gap không khác B3 có ý nghĩa (p sau Holm 0,097).
- H3: được ủng hộ: Gap thấp hơn B2 và B5 có ý nghĩa.
- H4: churn thấp hơn B3 và MILP có ý nghĩa; so với B1 cũng thấp hơn (10,7% so với 16,2%; B1 không thuộc họ kiểm định chính). Objective (gồm $\lambda$) chưa được kiểm định riêng.
- H5: **một phần**: Gap cao hơn B4 có ý nghĩa, churn không khác có ý nghĩa. Ở `brain` $K$ = 14.311, lời giải khả thi đầu tiên đến sau 0,22 s (B4: 5,2 s) nhưng Gap cuối cao hơn (0,79% so với 0,07%).

---

## 2. Ý tưởng tổng thể

Sơ đồ đầy đủ kèm giá trị tham số: `PIPELINES.md` mục 9.

B3 (GA từ đầu) phí phần lớn ngân sách để **tìm lại** những gì lời giải cũ đã biết: sau một sự kiện thường chỉ vài phần trăm số luồng bị hỏng, phần còn lại của lời giải cũ vẫn gần tối ưu. B2 thì ngược lại: giữ hết, sửa tham lam, **không tìm kiếm**, nên kẹt khi cần dời một luồng đang ổn để nhường chỗ.

WIR-GA nằm giữa: lấy lời giải B2 làm điểm tựa (có ngay lời giải khả thi), rồi dùng GA **tìm kiếm có trọng tâm** quanh vùng mạng bị sự kiện tác động, với mọi cá thể luôn được sửa về khả thi.

```
sự kiện t ──► tập đường Π (chung, D2/D21) ──► WIR-GA
                                               │
   lời giải cũ S_{t-1} ──► [R] B2: giữ + đuổi + vá ──► S_rep  (khả thi, trả ngay nếu hết giờ)
                                               │
   bộ nhớ quần thể M_{t-1} ──► [W] dịch sang Π mới ──┐
                                               ▼     ▼
                         quần thể đầu = {S_rep} ∪ nhiễu quanh S_rep ∪ M ∪ greedy ∪ ngẫu nhiên
                                               │
                     lặp: chọn → lai → [I] đột biến có trọng tâm → [R] sửa → evaluate
                                               │
                         ──► lời giải tốt nhất S_t,  bộ nhớ M_t (top cá thể) cho sự kiện t+1
```

---

## 3. Mô tả chi tiết

### 3.0 Mã hóa, so sánh, toán tử giữ nguyên của B3

WIR-GA là lớp con của `GeneticAlgorithm` (`ga_base.py`), nên các phần sau **dùng chung mã** với B3 (không thể lệch nhau):

- **Nhiễm sắc thể:** như B3 (`PATH_REPRESENTATION.md` mục 3): $g_k \in \{0,\dots,n_k-1\}$ là chỉ số đường trong $\Pi_k$, $g_k \ge n_k$ là bỏ luồng.
- **Fitness:** `objective` của `evaluate` chung (có $\lambda\cdot$churn ở Pha 2), chấm qua `self.score`, có cache như B3.
- **Mọi cá thể được sửa khả thi trước khi chấm** (D35, dùng chung cho mọi GA, mục 3.3), nên so sánh là so `objective` (không còn luật Deb).
- **Chọn lọc, lai, elitism, ngân sách:** giống hệt B3 (tournament 3, lai đều xác suất 0,9, giữ 2 elite), tham số lấy từ `configs/ga.yaml`; GA chỉ dừng theo `time_limit` (`DECISION_LOG.md` mục 47).

Cố ý giữ nguyên các phần này để mọi khác biệt so với B3 đến từ ba thành phần W, I, R (và việc WIR-GA nhận thêm đường cũ trong tập đường, D32). Hệ quả kiểm được: tắt cả W, I, R (`anchor: none`, `warm_start: false`, `impact_weight: [1, 1]`, `revert_prob: 0`, `prefer_changed: false`) thì WIR-GA có cùng quần thể đầu, cùng tỉ lệ đột biến và cùng chuỗi số ngẫu nhiên với B3 (có test). Vì GA bị cắt theo giờ nên hai lần chạy không trùng từng bit.

### 3.1 [R] Sửa ban đầu: lời giải neo $S_{\text{rep}}$

Chạy đúng B2 (`keep_old` + `route_unrouted` trong `src/algorithms/repair.py`):

1. giữ các đường cũ còn hợp lệ;
2. đuổi luồng khỏi cạnh quá tải theo `evict_rule`;
3. định tuyến tham lam các luồng chưa có đường trên phần dung lượng còn lại.

Kết quả $S_{\text{rep}}$ được chấm điểm đầu tiên và đưa vào quần thể như một cá thể. Đồng thời ghi lại **phân loại luồng** dùng cho thành phần I:

- $A_{\text{broken}}$: đường cũ đi qua cạnh/nút chết;
- $A_{\text{evict}}$: bị đuổi do quá tải;
- $A_{\text{drop}}$: chưa có đường (bị bỏ ở bước trước hoặc vá không được).

Nếu không có `old_solution` (sự kiện 0) thì $S_{\text{rep}} = $ B1 và mọi luồng coi như bị ảnh hưởng; WIR-GA khi đó gần như B3.

### 3.2 [I] Vùng bị ảnh hưởng và trọng số đột biến

**Ba tầng luồng.**

| Tầng | Định nghĩa | Ý nghĩa |
|---|---|---|
| $T_1$ | $A_{\text{broken}} \cup A_{\text{evict}} \cup A_{\text{drop}}$ | Luồng trực tiếp bị sự kiện làm hỏng |
| $T_2$ | Luồng ngoài $T_1$ có đường trong $S_{\text{rep}}$ đi qua ít nhất một **cạnh nóng** | Luồng có thể cần dời để nhường chỗ cho $T_1$ |
| $T_3$ | Còn lại | Ít khả năng cần đổi |

**Cạnh nóng** $E_{\text{hot}}$ = các cạnh nằm trên ít nhất một đường ứng viên của một luồng $T_1$ **và** có hệ số sử dụng trong $S_{\text{rep}}$ $\ge \tau$ (`hot_util`, mặc định 0,8), cộng các cạnh trên đường cũ của luồng bị đuổi mà trước khi đuổi đã bị quá tải. Nghĩa là: những cạnh mà luồng hỏng muốn dùng nhưng đang chật.

Ghi chú: `solve` không nhận thông tin sự kiện, nên mọi thứ suy ra từ `network`, `old_solution` và $\Pi$. Cạnh bị nghẽn được nhận ra gián tiếp qua $A_{\text{evict}}$ (luồng bị đuổi) và qua tiêu chí $\ge\tau$.

**Đột biến có trọng tâm.** Mỗi gen $k$ có trọng số $w_k = w_1, w_2, 1$ theo tầng $T_1, T_2, T_3$ (`impact_weight`, mặc định $w_1 = 16$, $w_2 = 4$). Xác suất đột biến gen $k$:

$$
p_k = \min\!\Big(1,\; m \cdot \frac{w_k}{\sum_j w_j}\Big),
$$

với $m$ = `mutation_genes` của B3. **Số gen đột biến kỳ vọng mỗi con vẫn bằng $m$** như B3, chỉ phân bố lại, nên không đổi "cường độ" đột biến mà chỉ đổi "chỗ".

**Giá trị mới của gen đột biến** (bốc một trong ba, xác suất cấu hình):

| Kiểu | Xác suất | Làm gì |
|---|---|---|
| Rẻ có thiên lệch | phần còn lại | Như B3: chỉ số hình học `cheap_bias` |
| Quay về đường cũ | `revert_prob` (0,2 khi $\lambda>0$; 0 khi $\lambda=0$) | Đặt $g_k$ = chỉ số đường cũ của $k$ trong $\Pi_k$ (nếu có). Toán tử giảm churn |
| Gỡ ra (rip-up) | `mutation_drop_prob` (như B3) | Đặt $g_k$ = bỏ luồng; bước R sẽ đặt lại nó vào đường rẻ nhất còn chỗ, tức là một nước "gỡ ra đặt lại" |

### 3.3 [R] Sửa ràng buộc trong vòng lặp (Lamarckian)

Mỗi con trước khi chấm điểm:

1. giải mã thành lời giải;
2. nếu có cạnh quá tải: đuổi luồng theo `evict_rule` (dùng lại `evict_overloaded(..., prefer=...)`), **ưu tiên đuổi luồng có gen khác cha thứ nhất** (hòa thì theo luật cũ), để không phá phần cha mẹ đã tốt;
3. đặt lại các luồng chưa có đường bằng `greedy_route(base=...)` trên dung lượng còn lại;
4. mã hóa lại và **ghi đè gen của con** (Lamarckian), rồi mới gọi `evaluate`.

Hệ quả: mọi cá thể sau sửa đều không quá tải (cùng lập luận như B2: ngưỡng đuổi = dung lượng thật, đặt mới dùng `fit_tol`). Từ D35 bước sửa này có ở mọi GA kể cả B3; điểm riêng của WIR-GA chỉ là **ưu tiên đuổi luồng vừa đổi gen** (`prefer_changed`).

Bước sửa **không** tính cost/objective; nó chỉ cộng tải để kiểm dung lượng, giống `repair.py` hiện tại (dùng `load_in_demand_order`). Quy tắc "một hàm evaluate chung" giữ nguyên.


### 3.4 [W] Quần thể đầu và bộ nhớ giữa các sự kiện

Quần thể đầu kích thước $P$ (`pop_size` của B3) gồm, theo thứ tự ưu tiên khi đánh giá (vì ngân sách có thể hết giữa chừng):

| Nhóm | Số lượng | Cách tạo |
|---|---|---|
| Neo | 1 | $S_{\text{rep}}$ |
| Bộ nhớ | $\lfloor$`memory_frac`$\cdot P\rfloor$ (mặc định 0,6, chỉnh 2026-11-25) | Top cá thể của quần thể cuối ở sự kiện trước, **dịch** sang $\Pi$ mới (dưới đây), rồi sửa (R) |
| Nhiễu quanh neo | phần lớn còn lại | $S_{\text{rep}}$ đột biến $j$ gen theo trọng số I, $j$ trải đều từ 1 tới `perturb_max` (mặc định 8), rồi sửa |
| Greedy | 1 | B1, như B3 |
| Ngẫu nhiên | $\lfloor$`immigrant_frac`$\cdot P\rfloor$ (mặc định 0,1) | Như B3 (thiên rẻ), rồi sửa; giữ đa dạng |

**Dịch cá thể bộ nhớ sang tập đường mới.** Bộ nhớ lưu dưới dạng **đường** (không phải chỉ số, vì chỉ số đổi khi $\Pi$ đổi). Với mỗi luồng: nếu đường đó có trong $\Pi_k$ mới thì lấy chỉ số của nó; nếu không (đường chết, hoặc còn sống nhưng không có trong $\Pi_k$) thì đặt bỏ luồng và để bước sửa đặt lại. Không bao giờ thêm đường ngoài $\Pi$ (luật D2). Tra bằng `dict[Path, int]` cho mỗi luồng.

**Giao diện.** `solve(network, demands, old_solution, time_limit, params)` không đổi. Bộ nhớ nằm trên **chính đối tượng thuật toán**: bộ chạy giữ một đối tượng cho mỗi thuật toán suốt chuỗi sự kiện của một kịch bản (một chuỗi riêng mỗi thuật toán, `PATH_REPRESENTATION.md` mục 7), nên bộ nhớ của sự kiện $t$ tự dùng cho sự kiện $t+1$. Gọi không có `old_solution` (sự kiện 0) thì xóa bộ nhớ. Bộ nhớ rỗng (`memory_frac = 0` hoặc sự kiện đầu) thì nhóm bộ nhớ được thay bằng nhiễu quanh neo.

### 3.5 Vòng lặp và điều kiện dừng

```
S_rep, tiers ← REPAIR(old_solution)                         # 3.1
pop ← INIT(S_rep, memory, tiers)                              # 3.4; S_rep được chấm đầu tiên (quy tắc ân hạn)
while chưa hết time_limit:
    chọn cha mẹ (tournament), lai đều                         # như B3
    đột biến với p_k theo tầng, 3 kiểu giá trị                # 3.2
    với mỗi con: REPAIR_IND (đuổi + vá, ghi đè gen), rồi self.score
    giữ elite; ghi trace khi lời giải tốt nhất cải thiện
trả best; memory ← top memory_frac·P cá thể dưới dạng Solution
```

GA chỉ dừng khi hết `time_limit` (`DECISION_LOG.md` mục 47), như B3: không có điều kiện dừng khi trì trệ hay khi hết cá thể mới. "Nhanh hơn" đọc từ trace (thời gian đạt một mức chất lượng, $T_{\text{feas}}$).

---

## 4. Tính chất

**(T1) Không tệ hơn B2.** $S_{\text{rep}}$ = lời giải B2 được chấm đầu tiên và elitism giữ cá thể tốt nhất, nên lời giải trả về (so theo `objective`, mọi cá thể đã khả thi) không tệ hơn B2 (cùng `params`, cùng $\Pi$). Đúng cả khi ngân sách chỉ đủ một lần gọi fitness.

**(T2) Có lời giải khả thi sớm.** $T_{\text{feas}}$(WIR-GA) $\approx$ $T$(B2) + một lần `evaluate`; B2 luôn khả thi (không quá tải; có thể bỏ luồng). B3 phải đợi tìm được cá thể khả thi đầu tiên (thường là cá thể greedy, nhưng chỉ sau khi dựng và chấm quần thể).

**(T3) Mọi cá thể đã sửa đều không quá tải** . Lập luận giống B2: đuổi tới khi tải $\le$ dung lượng (cộng theo thứ tự luồng như `evaluate`), đặt mới với biên `fit_tol`.

**(T4) Cường độ đột biến bằng B3.** Kỳ vọng số gen đột biến bằng `mutation_genes` (khi không có $p_k$ nào bị cắt ở 1). Khác biệt so với B3 chỉ ở **vị trí**.

**(T5) Giống B3 khi tắt hết.** W, I, R tắt, `revert_prob = 0` và `prefer_changed = false` thì cùng quần thể đầu, cùng tỉ lệ đột biến và cùng chuỗi số ngẫu nhiên như B3 (nhờ chung `ga_base.py`; WIR-GA vẫn nhận đường cũ trong tập đường, D32).

**(T6) Không phụ thuộc thông tin ngoài.** Chỉ dùng `network`, `demands`, `old_solution`, $\Pi$ và bộ nhớ do chính nó sinh ra ở sự kiện trước. Không dùng LP, không biết sự kiện là gì.

Không có đảm bảo: WIR-GA tốt hơn B3 hay B4 (đó là việc của thí nghiệm); churn thấp hơn B2 (không thể, B2 là churn nhỏ nhất có thể gần đúng).

---

## 5. Độ phức tạp

Ký hiệu: $K$ số luồng, $L$ độ dài đường tối đa (số cạnh), $k_p$ = `k_paths` (10), $m=|E|$, $P$ quần thể, $G$ số thế hệ, $r$ số luồng phải đặt lại trong một lần sửa.

| Bước | Chi phí | Ghi chú |
|---|---|---|
| Sửa ban đầu (B2) | $O(KL + m + r\,k_p L)$ | B2 trong thí nghiệm chính: trung bình 0,003 s, lớn nhất 0,08 s |
| Phân tầng $T_1,T_2$ | $O(|T_1|\,k_p L + KL)$ | Một lần mỗi sự kiện |
| Dịch bộ nhớ | $O(|M|\,K)$ tra dict | $|M| \le 0{,}6P$ |
| Đột biến một con | $O(K)$ | Như B3 (bốc ngẫu nhiên vector hóa) |
| Sửa một con | $O(KL + m + r\,k_p L)$ | Cùng bậc với `evaluate` |
| `evaluate` một con | $O(KL + m)$ | Như B3 |
| **Tổng một sự kiện** | $O\big(G P (KL + m + \bar r\,k_p L)\big)$ | Cùng bậc với B3 mỗi thế hệ (B3 cũng sửa mọi cá thể, D35); $\bar r$ nhỏ vì chỉ vài gen đổi mỗi con |
| Bộ nhớ | $O(PK)$ | Như B3, cộng $|M|$ lời giải |

Cả B3 và WIR-GA đều tốn thời gian sửa (D35). Bảng chính so theo thời gian (`STATISTICAL_TESTING_PLAN.md`), nên cái giá của bước sửa được tính đủ. Số lần chấm trung bình mỗi sự kiện ở thí nghiệm chính: WIR-GA khoảng 26.500, B3 khoảng 35.200.

**Tăng tốc tùy chọn (chưa đưa vào đề xuất chính):** đánh giá chênh lệch (delta evaluation) — con chỉ khác cha vài gen nên có thể tính lại objective trong $O(\Delta L)$ thay vì $O(KL)$. Việc này chạm vào quy tắc "một hàm evaluate chung" và sai số làm tròn (thứ tự cộng khác `evaluate`), nên nếu làm thì phải: (a) nằm trong `src/core/evaluate.py`, (b) chỉ dùng để sàng lọc, lời giải được nhận vẫn chấm bằng `evaluate`, (c) **cho cả B3 dùng** để phần thắng không đến từ hạ tầng (giống lý do của D21). Cần bạn chốt riêng.

---

## 6. Tham số mới (nhóm C)

Nằm ở `configs/wir_ga.yaml`; các tham số GA chung (quần thể, tournament, lai, đột biến, `cheap_bias`) lấy đúng giá trị của B3 ở `configs/ga.yaml`.

| Tham số | Nghĩa | Mặc định | Cách chọn |
|---|---|---|---|
| `impact_weight` $(w_1, w_2)$ | Trọng số đột biến tầng 1, 2 (tầng 3 = 1) | $(16, 4)$ | **Chỉnh**: $\{(1,1), (4,2), (16,4)\}$; $(1,1)$ = tắt I |
| `memory_frac` | Tỉ lệ quần thể lấy từ bộ nhớ (và cỡ bộ nhớ giữ lại) | 0,6 (đã chỉnh) | **Chỉnh**: $\{0;\ 0{,}3;\ 0{,}6\}$ |
| `hot_util` $\tau$ | Ngưỡng hệ số sử dụng để coi cạnh là nóng | 0,8 | Cố định |
| `perturb_max` | Số gen tối đa đột biến khi tạo nhiễu quanh neo | 8 | Cố định |
| `immigrant_frac` | Tỉ lệ cá thể ngẫu nhiên trong quần thể đầu | 0,1 | Cố định |
| `revert_prob` | Xác suất gen đột biến quay về đường cũ (chỉ khi $\lambda>0$) | 0,2 | Cố định; 0 = ablation |
| `anchor` | `repair`: neo $S_{\text{rep}}$ là cá thể đầu; `none`: không đưa neo vào quần thể | `repair` | Ablation |
| `warm_start` | Quần thể đầu ấm (W) hay như B3 (cộng neo) | `true` | Ablation |
| `prefer_changed` | Sửa ưu tiên đuổi luồng vừa đổi gen | `true` | Ablation |

Lưới chỉnh riêng của WIR-GA: $3 \times 3 = 9$ cấu hình (`impact_weight` × `memory_frac`), chạy **sau** khi đã chỉnh B3 (D11), trên cùng tập chỉnh, cùng quy trình xếp hạng (`HYPERPARAMETERS.md` mục 5.2–5.3).

---

## 7. Code

| File | Nội dung |
|---|---|
| `src/algorithms/ga_base.py` | Vòng lặp GA chung; thêm các móc không đổi hành vi B3: `mutation_rates`, `fresh_genes`, `finish_population`, cờ `prefer_changed`, `self.params` |
| `src/algorithms/wir_ga.py` | `WIRGA(GeneticAlgorithm)`, `uses_old_solution = True`: neo $S_{\text{rep}}$, phân tầng, quần thể đầu, bộ nhớ, đột biến theo tầng và quay về đường cũ |
| `src/algorithms/repair.py` | `evict_overloaded(..., prefer=None)`: thêm tùy chọn ưu tiên đuổi; B2 không đổi hành vi |
| `configs/wir_ga.yaml` | Các tham số mục 6 |
| `tests/test_wir_ga.py` | Không tệ hơn B2 (T1), mọi cá thể không quá tải (T3), giống B3 khi tắt hết (T5), bộ nhớ qua chuỗi sự kiện và dịch bộ nhớ, từng ablation chạy được, kỳ vọng số gen đột biến (T4) |

Không sửa: `evaluate`, tập đường, bộ sinh sự kiện, các baseline khác.

---

## 8. Ablation

Mỗi biến thể chỉ khác bản đầy đủ đúng một thành phần (riêng "như B3" tắt tất cả). Có hai lần chạy: lần 1 đủ 8 biến thể trên tập độ nhạy (11 mạng, `DECISION_LOG.md` mục 72), lần 2 gồm 5 biến thể trên 42 mạng test.

| Biến thể | Tắt gì | Trả lời câu hỏi |
|---|---|---|
| WIR-GA (đầy đủ) | — | |
| −anchor | `anchor = none`: neo không vào quần thể (vẫn dùng để phân tầng); vòng lặp vẫn sửa | Có neo S_rep trong quần thể có ích không ("WIR-GA bỏ bước sửa", `BASELINE.md`) |
| −prefer | `prefer_changed = false` | Ưu tiên đuổi luồng vừa đổi gen có ích không (sửa khả thi của mọi cá thể là chung với B3, D35, nên không còn biến thể "bỏ sửa") |
| −I | `impact_weight = (1,1)` | Đột biến tập trung có ích không |
| −W_mem | `memory_frac = 0` | Bộ nhớ giữa các sự kiện có ích không |
| −W (không khởi tạo ấm) | Quần thể đầu như B3, nhưng giữ $S_{\text{rep}}$ làm 1 cá thể | Phần lợi đến từ quần thể quanh neo hay chỉ từ việc có neo |
| −revert | `revert_prob = 0` (chỉ ý nghĩa khi $\lambda>0$) | Toán tử quay về đường cũ có giảm churn không |
| như B3 (`b3_like`) | Tắt tất cả | Mốc dưới (trùng T5) |

So sánh ngoài (baseline): B2 (phần tìm kiếm), B5 (tìm kiếm tiến hóa so với leo đồi), B4 (so với tối ưu chính xác).

**Kết quả lần 1** (mức vừa, 11 mạng × 10 seed, 30 s; bảng đầy đủ ở `results/ablation/analysis_20261223_000919/summary/`; tính lại bằng `uv run python scripts/analyze_results.py --experiment ablation`). Gap và churn là trung bình trên 896 sự kiện:

| Biến thể | Gap (%) | Churn (% số luồng) |
|---|---|---|
| đầy đủ | 2,26 | 11,18 |
| −anchor | 2,31 | 11,18 |
| −prefer | 3,11 | 11,20 |
| −I | 2,55 | 11,18 |
| −W_mem | 2,45 | 11,19 |
| −W | 1,17 | 11,49 |
| −revert | 2,69 | 11,18 |
| như B3 | 2,57 | 16,13 |

Friedman trên 8 biến thể có ý nghĩa ở mức 0,05 (Gap p = 0,022; churn p = 0,024), nhưng **không cặp nào** (đầy đủ so với từng biến thể) còn có ý nghĩa sau hiệu chỉnh Holm (nhỏ nhất 0,109: churn so với "như B3"). Vì vậy lần 1 chưa khẳng định được thành phần nào riêng lẻ có ích; đáng chú ý là −W có Gap trung bình thấp hơn bản đầy đủ. Một lý do là thiết kế yếu: 3 trong 11 mạng cho kết quả hòa ở mọi biến thể, nên chỉ còn 8 mạng có thông tin; p nhỏ nhất có thể đạt là 2/2⁸ ≈ 0,0078, đã lớn hơn ngưỡng 0,05/7 ≈ 0,0071 của phép so chặt nhất trong 7 phép so.

**Kết quả lần 2** (`configs/ablation_v2.yaml`, thiết kế cố định trước khi chạy: 42 mạng test có K ≥ 200, mức vừa, 5 seed, **5 s** mỗi sự kiện, 4 phép so). Bảng đầy đủ ở `results/ablation_v2/ablation/t5_20261219_101840/summary/`. Trung bình theo mạng; $\tilde d$ là trung vị của (biến thể − đầy đủ), dương nghĩa là bỏ thành phần đó thì kém đi; T/H/B là số mạng biến thể tốt hơn / hòa / kém hơn bản đầy đủ:

| Biến thể | Gap (%) | $\tilde d$ Gap | T/H/B | p Holm | Churn (%) | $\tilde d$ churn | T/H/B | p Holm |
|---|---|---|---|---|---|---|---|---|
| đầy đủ | 42,72 | | | | 11,15 | | | |
| −W | 45,85 | 0,00 | 20/5/17 | 0,917 | 13,31 | +0,77 | 5/5/32 | **< 0,001** |
| −I | 42,75 | +0,02 | 14/5/23 | 0,402 | 11,20 | 0,00 | 14/7/21 | 0,169 |
| −prefer | 46,31 | +0,10 | 10/5/27 | **0,003** | 11,25 | 0,00 | 15/6/21 | 0,169 |
| như B3 | 56,48 | +0,53 | 11/5/26 | **0,001** | 25,85 | +8,38 | 0/5/37 | **< 0,001** |

Đọc kết quả lần 2:

- **Khởi tạo ấm (W)** làm giảm churn; chưa thấy tác dụng rõ lên Gap.
- **Ưu tiên đuổi luồng vừa đổi (−prefer)** làm giảm Gap.
- **Đột biến tập trung (I)** chưa cho thấy tác dụng rõ ở cả hai chỉ số.
- Cả bộ cơ chế gộp lại (so với "như B3") tốt hơn ở cả Gap và churn.
- Gap trung bình lớn vì vài mạng phải bỏ luồng (chịu phạt nặng); trung vị theo mạng của bản đầy đủ là 3,23%.

Hai điều cần nhớ: (1) lần 2 dùng lại mạng của tập test, là ngoại lệ so với luật chia tập (`HYPERPARAMETERS.md` mục 5.1); kết quả chỉ để giải thích thuật toán, không dùng để đổi tham số hay bỏ thành phần. (2) Hai lần khác nhau cả về mạng, số seed và thời gian chạy, nên không thể nói khác biệt giữa chúng là do ngân sách 5 s.

---

## 9. Thí nghiệm kiểm chứng (thử nhỏ trước)

1. **Chạy thử:** `abilene`, `germany50` (tập độ nhạy), `ta2` (tập chỉnh), 1 seed, mức vừa, $\lambda \in \{0, 1\times\bar c\}$. Kiểm tra T1–T5 bằng số; đo thời gian một thế hệ so với B3; xem $|T_1|, |T_2|$ trung bình mỗi sự kiện (nếu $T_2$ gần bằng $K$ thì `hot_util` quá thấp).
2. **Chỉnh** lưới 9 cấu hình (mục 6) sau khi B3 đã chỉnh xong (D9, D11).
3. **Ablation** (mục 8) và độ nhạy trên tập độ nhạy (D31).
4. **Thí nghiệm chính** trên tập test: WIR-GA với B1, B2, B3, MILP, B4 (± B5), 20 seed, 3 mức sự kiện, theo `STATISTICAL_TESTING_PLAN.md`.

Hình nên có trong báo cáo: đường cong anytime (objective theo thời gian) của WIR-GA, B3, B2, B4 trên một sự kiện điển hình; objective tích lũy qua 10 sự kiện; mặt cost–churn khi quét $\lambda$.

---

## 10. Rủi ro

| Rủi ro | Mức | Cách xử lý |
|---|---|---|
| Bước sửa trong vòng lặp tốn thời gian ở $K$ lớn, GA chạy ít thế hệ | Trung bình | Đo ở bước thử; nếu cần: chỉ sửa các cạnh bị gen mới chạm vào (sửa cục bộ), hoặc delta evaluation (mục 5, cần chốt) |
| Quần thể quanh neo kém đa dạng, GA kẹt gần B2 (thành B5 "đắt tiền") | Trung bình | `immigrant_frac`, cá thể greedy, lai với bộ nhớ; ablation −W cho biết |
| $T_1$ quá nhỏ (sự kiện nhẹ), đột biến dồn vào vài gen, cache trùng nhiều | Thấp | Tầng 3 vẫn có trọng số 1; con trùng cá thể đã thấy lấy điểm từ bộ nhớ đệm (rẻ), GA vẫn chạy đến hết `time_limit` |
| Bộ nhớ giữa các sự kiện bị cho là lợi thế không công bằng | Thấp | Đó là thông tin chính thuật toán tự sinh (như `old_solution`); B4 cũng dùng lời giải cũ. Ghi rõ trong báo cáo; ablation −W_mem tách phần đóng góp |
| Thua B4 ở mạng nhỏ | Cao (dự kiến) | Không che: báo cáo theo cỡ mạng; luận điểm của WIR-GA là anytime + mạng lớn + kiểm soát churn mềm qua $\lambda$ |
| Móc mới trong `ga_base.py` làm đổi hành vi B3 | Thấp | Các móc mặc định giữ nguyên B3; `test_all_components_off_is_b3` và các test của B3 kiểm tra |

---

## 11. Đã chốt (D36, 2026-11-17)

1. ~~Tên gọi~~ — Warm-start, Impact-focused, Repair.
2. **Giữ cả ba thành phần W, I, R** và bộ nhớ giữa các sự kiện (lưu trên đối tượng thuật toán, mục 3.4). B3 và WIR-GA khác nhau ở quần thể đầu sau mỗi sự kiện, tập đường (D32) và các cơ chế I, `prefer_changed`; mọi thuật toán xuất phát từ cùng S₀. Phần nào có ích đọc từ ablation (mục 8). Xem `BASELINE.md` mục 5.6.
3. **Sửa khả thi từng cá thể** là quy tắc chung của mọi GA (D35, đã chốt); phần riêng của WIR-GA là `prefer_changed`.
4. **Delta evaluation** (mục 5): không làm. Nó chạm `evaluate` chung và phải cho cả B3 dùng; mở lại nếu thiếu thời gian chạy.
5. **Lưới chỉnh riêng** 9 cấu hình (`impact_weight` × `memory_frac`), chạy sau khi chỉnh B3.
