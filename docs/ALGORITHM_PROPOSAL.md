# Đề xuất: thuật toán WIR-GA

**Trạng thái:** Viết ngày 2026-11-14. **Đã cài 2026-11-16** theo mặc định của đề xuất (W, I, R đủ cả ba, `repair_mode = always`, có bộ nhớ giữa các sự kiện, **không** có delta evaluation); chỉ mới chạy thử nhỏ (mục 9 bước 1), chưa chỉnh, chưa ablation. Code: `src/algorithms/ga_core.py`, `src/algorithms/wir_ga.py`, `configs/wir_ga.yaml`, test `tests/test_wir_ga.py`. Các điểm ở mục 11 vẫn chờ bạn chốt; cài theo mặc định để có thể đổi bằng config. Nếu được duyệt sẽ ghi vào `docs/DECISION_LOG.md`, cập nhật `docs/TASKS.md` (I14) và `docs/HYPERPARAMETERS.md` (dòng WIR-GA ở mục 4).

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

Tách thành các giả thuyết kiểm được (đo theo `docs/EVAL_METHODS.md`, kiểm định theo `docs/STATISTICAL_TESTING_PLAN.md`):

| # | Giả thuyết | So với | Độ đo |
|---|---|---|---|
| H1 | Có lời giải khả thi **ngay** (bằng thời gian của B2) | B3, MILP | $T_{\text{feas}}$ |
| H2 | Cùng ngân sách, gap nhỏ hơn GA từ đầu | B3 | Mean Gap |
| H3 | Không bao giờ tệ hơn sửa cục bộ, và tốt hơn có ý nghĩa | B2 (và B5 nếu cài) | Mean Gap, objective |
| H4 | Churn thấp hơn rõ so với các cách giải lại từ đầu, objective (có $\lambda$) tốt hơn | B1, B3, MILP | churn, objective |
| H5 | Cạnh tranh với B4-fix/B4-churn, và mở rộng tốt hơn khi $K$ lớn | B4 | Mean Gap, $T_{\text{feas}}$ theo $K$ |

H3 phần "không tệ hơn" là **đảm bảo theo thiết kế** (mục 4, T1), không cần kiểm định; phần "tốt hơn" mới cần. H5 là giả thuyết khó nhất: ở mạng nhỏ B4 có thể thắng về chất lượng; điểm mạnh kỳ vọng của WIR-GA là tính anytime và mạng lớn.

---

## 2. Ý tưởng tổng thể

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

- **Nhiễm sắc thể:** như B3 (`PATH_REPRESENTATION.md` mục 3): $g_k \in \{0,\dots,n_k-1\}$ là chỉ số đường trong $\Pi_k$, $g_k \ge n_k$ là bỏ luồng.
- **Fitness:** `evaluate(network, demands, sol, old_solution, params)` (có $\lambda\cdot$churn ở Pha 2), đếm bằng `EvalCounter`, có cache như B3.
- **So sánh:** luật Deb (khả thi trước, rồi `objective`).
- **Chọn lọc, lai, elitism:** giống hệt B3 (tournament 3, lai đều xác suất 0,9, giữ 2 elite) và dùng lại tham số đã chỉnh cho B3 (`HYPERPARAMETERS.md` mục 5.3).

Cố ý giữ nguyên các phần này để mọi khác biệt so với B3 đến từ ba thành phần W, I, R. Hệ quả kiểm được: **tắt cả W, I, R thì WIR-GA cho kết quả trùng từng bit với B3** (cùng seed) — đây sẽ là một test.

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

**Cạnh nóng** $E_{\text{hot}}$ = các cạnh nằm trên ít nhất một đường ứng viên của một luồng $T_1$ **và** có hệ số sử dụng trong $S_{\text{rep}}$ $\ge \tau$ (`hot_util`, mặc định 0,8), cộng mọi cạnh vừa bị giảm dung lượng nếu nhận biết được (xem dưới). Nghĩa là: những cạnh mà luồng hỏng muốn dùng nhưng đang chật.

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
2. nếu có cạnh quá tải: đuổi luồng theo `evict_rule` (dùng lại `evict_overloaded`), **ưu tiên đuổi luồng vừa đột biến/lai đổi gen** (hòa thì theo luật cũ), để không phá phần cha mẹ đã tốt;
3. đặt lại các luồng chưa có đường bằng `greedy_route(base=...)` trên dung lượng còn lại;
4. mã hóa lại và **ghi đè gen của con** (Lamarckian), rồi mới gọi `evaluate`.

Hệ quả: mọi cá thể sau sửa đều không quá tải (cùng lập luận như B2: ngưỡng đuổi = dung lượng thật, đặt mới dùng `fit_tol`), nên luật Deb chủ yếu so `objective`; ngân sách không bị phí vào cá thể quá tải như ở B3.

Bước sửa **không** tính cost/objective; nó chỉ cộng tải để kiểm dung lượng, giống `repair.py` hiện tại (dùng `load_in_demand_order`). Quy tắc "một hàm evaluate chung" giữ nguyên.

Tùy chọn `repair_mode`: `always` (mặc định), `off` (để ablation; khi đó như B3, dựa vào luật Deb).

### 3.4 [W] Quần thể đầu và bộ nhớ giữa các sự kiện

Quần thể đầu kích thước $P$ (`pop_size` của B3) gồm, theo thứ tự ưu tiên khi đánh giá (vì ngân sách có thể hết giữa chừng):

| Nhóm | Số lượng | Cách tạo |
|---|---|---|
| Neo | 1 | $S_{\text{rep}}$ |
| Bộ nhớ | $\lfloor$`memory_frac`$\cdot P\rfloor$ (mặc định 0,3) | Top cá thể của quần thể cuối ở sự kiện trước, **dịch** sang $\Pi$ mới (dưới đây), rồi sửa (R) |
| Nhiễu quanh neo | phần lớn còn lại | $S_{\text{rep}}$ đột biến $j$ gen theo trọng số I, $j$ trải đều từ 1 tới `perturb_max` (mặc định 8), rồi sửa |
| Greedy | 1 (nếu `seed_greedy`) | B1, như B3 |
| Ngẫu nhiên | $\lfloor$`immigrant_frac`$\cdot P\rfloor$ (mặc định 0,1) | Như B3 (thiên rẻ), rồi sửa; giữ đa dạng |

**Dịch cá thể bộ nhớ sang tập đường mới.** Bộ nhớ lưu dưới dạng **đường** (không phải chỉ số, vì chỉ số đổi khi $\Pi$ đổi). Với mỗi luồng: nếu đường đó có trong $\Pi_k$ mới thì lấy chỉ số của nó; nếu không (đường chết, hoặc còn sống nhưng không có trong $\Pi_k$) thì đặt bỏ luồng và để bước sửa đặt lại. Không bao giờ thêm đường ngoài $\Pi$ (luật D2). Tra bằng `dict[Path, int]` cho mỗi luồng.

**Giao diện.** `solve(network, demands, old_solution, time_limit, params, ..., memory=None)`: tham số thêm `memory: list[Solution] | None`; trả bộ nhớ mới ở `SolveResult.meta["memory"]`. Bộ chạy thí nghiệm (I13) chuyển `meta["memory"]` của sự kiện $t$ vào sự kiện $t+1$, giống cách chuyển `old_solution` theo chuỗi riêng của từng thuật toán (`PATH_REPRESENTATION.md` mục 7). `memory=None` thì nhóm bộ nhớ được thay bằng nhiễu quanh neo.

### 3.5 Vòng lặp và điều kiện dừng

```
S_rep, tiers ← REPAIR(old_solution)                         # 3.1
evaluate(S_rep); best ← S_rep                                 # có lời giải khả thi tại đây
pop ← INIT(S_rep, memory, tiers)                              # 3.4, mỗi cá thể qua REPAIR_IND
while còn ngân sách:
    chọn cha mẹ (tournament), lai đều                         # như B3
    đột biến với p_k theo tầng, 3 kiểu giá trị                # 3.2
    với mỗi con: REPAIR_IND (đuổi + vá, ghi đè gen)           # 3.3
                 evaluate (qua cache, đếm ngân sách)
    giữ elite; cập nhật best (luật Deb), ghi trace
    nếu cả thế hệ không có con mới: dừng ("converged")
trả best; meta["memory"] ← top memory_frac·P cá thể dưới dạng Solution
```

Dừng như B3: `max_evals`, `time_limit` (không tính thời gian dựng tập đường, D24), hoặc hội tụ. Tùy chọn `stall_gens` (dừng khi $G$ thế hệ không cải thiện; mặc định `null` = tắt) chỉ bật nếu bạn muốn đo "thời gian thật" khi chạy hệ thống; khi so cùng ngân sách thì tắt cho công bằng với B3, còn "nhanh hơn" đọc từ trace (thời gian đạt một mức chất lượng).

---

## 4. Tính chất

**(T1) Không tệ hơn B2.** $S_{\text{rep}}$ = lời giải B2 được chấm đầu tiên và elitism giữ cá thể tốt nhất, nên theo luật Deb lời giải trả về không tệ hơn B2 (cùng `params`, cùng $\Pi$). Đúng cả khi ngân sách chỉ đủ một lần gọi fitness.

**(T2) Có lời giải khả thi sớm.** $T_{\text{feas}}$(WIR-GA) $\approx$ $T$(B2) + một lần `evaluate`; B2 luôn khả thi (không quá tải; có thể bỏ luồng). B3 phải đợi tìm được cá thể khả thi đầu tiên (thường là cá thể greedy, nhưng chỉ sau khi dựng và chấm quần thể).

**(T3) Mọi cá thể đã sửa đều không quá tải** (khi `repair_mode = always`). Lập luận giống B2: đuổi tới khi tải $\le$ dung lượng (cộng theo thứ tự luồng như `evaluate`), đặt mới với biên `fit_tol`.

**(T4) Cường độ đột biến bằng B3.** Kỳ vọng số gen đột biến bằng `mutation_genes` (khi không có $p_k$ nào bị cắt ở 1). Khác biệt so với B3 chỉ ở **vị trí**.

**(T5) Trùng B3 khi tắt hết.** W, I, R tắt và `revert_prob = 0` thì cùng seed cho cùng chuỗi số ngẫu nhiên và cùng kết quả như B3. Muốn có tính chất này, phần dùng chung phải được tách ra khỏi `ga_scratch.py` mà không đổi thứ tự bốc số ngẫu nhiên của B3 (mục 7).

**(T6) Không phụ thuộc thông tin ngoài.** Chỉ dùng `network`, `demands`, `old_solution`, $\Pi$ và bộ nhớ do chính nó sinh ra ở sự kiện trước. Không dùng LP, không biết sự kiện là gì.

Không có đảm bảo: WIR-GA tốt hơn B3 hay B4 (đó là việc của thí nghiệm); churn thấp hơn B2 (không thể, B2 là churn nhỏ nhất có thể gần đúng).

---

## 5. Độ phức tạp

Ký hiệu: $K$ số luồng, $L$ độ dài đường tối đa (số cạnh), $k_p$ = `k_paths` (10), $m=|E|$, $P$ quần thể, $G$ số thế hệ, $r$ số luồng phải đặt lại trong một lần sửa.

| Bước | Chi phí | Ghi chú |
|---|---|---|
| Sửa ban đầu (B2) | $O(KL + m + r\,k_p L)$ | Đã đo: $\le 0{,}04$ s (`BASELINE.md`) |
| Phân tầng $T_1,T_2$ | $O(|T_1|\,k_p L + KL)$ | Một lần mỗi sự kiện |
| Dịch bộ nhớ | $O(|M|\,K)$ tra dict | $|M| \le 0{,}3P$ |
| Đột biến một con | $O(K)$ | Như B3 (bốc ngẫu nhiên vector hóa) |
| Sửa một con | $O(KL + m + r\,k_p L)$ | Cùng bậc với `evaluate` |
| `evaluate` một con | $O(KL + m)$ | Như B3 |
| **Tổng một sự kiện** | $O\big(G P (KL + m + \bar r\,k_p L)\big)$ | Gấp khoảng 2 lần B3 mỗi thế hệ (thêm sửa); $\bar r$ nhỏ vì chỉ vài gen đổi mỗi con |
| Bộ nhớ | $O(PK)$ | Như B3, cộng $|M|$ lời giải |

Cùng **thời gian**, WIR-GA chấm ít con hơn B3 (vì sửa tốn thời gian). Cùng **số lần fitness**, WIR-GA được "làm thêm" phần sửa miễn phí. Bảng chính so theo thời gian (`STATISTICAL_TESTING_PLAN.md`), nên cái giá của bước sửa được tính đủ.

**Tăng tốc tùy chọn (chưa đưa vào đề xuất chính):** đánh giá chênh lệch (delta evaluation) — con chỉ khác cha vài gen nên có thể tính lại objective trong $O(\Delta L)$ thay vì $O(KL)$. Việc này chạm vào quy tắc "một hàm evaluate chung" và sai số làm tròn (thứ tự cộng khác `evaluate`), nên nếu làm thì phải: (a) nằm trong `src/core/evaluate.py`, (b) chỉ dùng để sàng lọc, lời giải được nhận vẫn chấm bằng `evaluate`, (c) **cho cả B3 dùng** để phần thắng không đến từ hạ tầng (giống lý do của D21). Cần bạn chốt riêng.

---

## 6. Tham số mới (nhóm C)

| Tham số | Nghĩa | Mặc định | Cách chọn |
|---|---|---|---|
| `impact_weight` $(w_1, w_2)$ | Trọng số đột biến tầng 1, 2 (tầng 3 = 1) | $(16, 4)$ | **Chỉnh**: $\{(1,1), (4,2), (16,4)\}$ — $(1,1)$ = tắt I |
| `memory_frac` | Tỉ lệ quần thể lấy từ bộ nhớ | 0,3 | **Chỉnh**: $\{0;\ 0{,}3;\ 0{,}6\}$ |
| `hot_util` $\tau$ | Ngưỡng hệ số sử dụng để coi cạnh là nóng | 0,8 | Cố định |
| `perturb_max` | Số gen tối đa đột biến khi tạo nhiễu quanh neo | 8 | Cố định |
| `immigrant_frac` | Tỉ lệ cá thể ngẫu nhiên trong quần thể đầu | 0,1 | Cố định |
| `revert_prob` | Xác suất gen đột biến quay về đường cũ | 0,2 nếu $\lambda>0$, 0 nếu $\lambda=0$ | Cố định |
| `repair_mode` | `always` / `off` | `always` | Ablation |
| `stall_gens` | Dừng sớm khi không cải thiện | `null` | Cố định (tắt khi so sánh) |

Lưới chỉnh riêng của WIR-GA: $3 \times 3 = 9$ cấu hình, chạy **sau** khi đã chỉnh B3 (D11), trên cùng tập chỉnh 12 mạng, cùng quy trình xếp hạng (`HYPERPARAMETERS.md` mục 5.2–5.3). Các tham số GA chung lấy đúng giá trị của B3.

---

## 7. Thay đổi code dự kiến

| File | Thay đổi |
|---|---|
| `src/algorithms/ga_core.py` (mới) | Tách vòng lặp GA của B3 (chọn lọc, lai, elitism, cache, trace, dừng) thành hàm dùng chung có "móc" cho: khởi tạo, xác suất đột biến theo gen, kiểu giá trị đột biến, sửa cá thể |
| `src/algorithms/ga_scratch.py` | Gọi `ga_core` với móc mặc định. **Kết quả B3 không đổi từng bit** (test hiện có + test mới so với bản trước khi tách) |
| `src/algorithms/wir_ga.py` (mới) | `solve(..., memory=None)`: sửa ban đầu, phân tầng, dịch bộ nhớ, móc W/I/R |
| `src/algorithms/repair.py` | Tách hàm sửa một cá thể (`repair_individual`) dùng `evict_overloaded` + `greedy_route(base=...)`; thêm tùy chọn ưu tiên đuổi luồng vừa đổi gen. B2 không đổi hành vi |
| `configs/wir_ga.yaml` (mới) | Các tham số mục 6 |
| `tests/test_wir_ga.py` (mới) | (1) không tệ hơn B2 (T1), kể cả `max_evals=1`; (2) tắt hết thì trùng B3 (T5); (3) mọi cá thể sau sửa không quá tải (T3); (4) tất định theo seed; (5) dịch bộ nhớ đúng (đường có trong $\Pi$ giữ chỉ số đúng, đường không có thành bỏ luồng); (6) tôn trọng `max_evals`, `time_limit`; (7) kỳ vọng số gen đột biến = `mutation_genes` (T4, kiểm bằng thống kê nhiều lần bốc) |

Không sửa: `evaluate`, tập đường, bộ sinh sự kiện, các baseline khác (trừ phần tách hàm không đổi hành vi ở B2, B3).

---

## 8. Ablation

Mỗi biến thể chỉ khác bản đầy đủ đúng một thành phần (`STATISTICAL_TESTING_PLAN.md` mục ablation), chạy trên tập chỉnh:

| Biến thể | Tắt gì | Trả lời câu hỏi |
|---|---|---|
| WIR-GA (đầy đủ) | — | |
| −R₀ (không sửa ban đầu) | Neo = lời giải cũ mã hóa thẳng, luồng hỏng thành bỏ luồng; vẫn có R trong vòng lặp | Bước sửa ban đầu có cần không ("WIR-GA bỏ bước sửa", `BASELINE.md`) |
| −R (không sửa trong vòng lặp) | `repair_mode = off` | Sửa ràng buộc có hơn luật Deb thuần không |
| −I | `impact_weight = (1,1)` | Đột biến tập trung có ích không |
| −W_mem | `memory_frac = 0` | Bộ nhớ giữa các sự kiện có ích không |
| −W (không khởi tạo ấm) | Quần thể đầu như B3, nhưng giữ $S_{\text{rep}}$ làm 1 cá thể | Phần lợi đến từ quần thể quanh neo hay chỉ từ việc có neo |
| −revert | `revert_prob = 0` (chỉ ý nghĩa khi $\lambda>0$) | Toán tử quay về đường cũ có giảm churn không |
| B3 | Tắt tất cả | Mốc dưới (trùng T5) |

So sánh ngoài (baseline): B2 (phần tìm kiếm), B5 nếu cài (tìm kiếm tiến hóa so với leo đồi), B4-fix/B4-churn (so với tối ưu chính xác).

---

## 9. Thí nghiệm kiểm chứng (thử nhỏ trước)

1. **Chạy thử:** `abilene`, `germany50`, `ta2` (đều thuộc tập chỉnh), 1 seed, mức vừa, $\lambda \in \{0, 1\times\bar c\}$. Kiểm tra T1–T5 bằng số; đo thời gian một thế hệ so với B3; xem $|T_1|, |T_2|$ trung bình mỗi sự kiện (nếu $T_2$ gần bằng $K$ thì `hot_util` quá thấp).
2. **Chỉnh** lưới 9 cấu hình (mục 6) sau khi B3 đã chỉnh xong (D9, D11).
3. **Ablation** (mục 8) và độ nhạy trên tập chỉnh.
4. **Thí nghiệm chính** trên tập test: WIR-GA với B1, B2, B3, MILP, B4-fix, B4-churn (± B5), 20 seed, 3 mức sự kiện, theo `STATISTICAL_TESTING_PLAN.md`.

Hình nên có trong báo cáo: đường cong anytime (objective theo thời gian) của WIR-GA, B3, B2, B4 trên một sự kiện điển hình; objective tích lũy qua 10 sự kiện; mặt cost–churn khi quét $\lambda$.

---

## 10. Rủi ro

| Rủi ro | Mức | Cách xử lý |
|---|---|---|
| Bước sửa trong vòng lặp tốn thời gian ở $K$ lớn, GA chạy ít thế hệ | Trung bình | Đo ở bước thử; nếu cần: chỉ sửa các cạnh bị gen mới chạm vào (sửa cục bộ), hoặc delta evaluation (mục 5, cần chốt) |
| Quần thể quanh neo kém đa dạng, GA kẹt gần B2 (thành B5 "đắt tiền") | Trung bình | `immigrant_frac`, cá thể greedy, lai với bộ nhớ; ablation −W cho biết |
| $T_1$ quá nhỏ (sự kiện nhẹ), đột biến dồn vào vài gen, cache trùng nhiều, dừng "converged" sớm | Thấp | Tầng 3 vẫn có trọng số 1; dừng sớm khi không còn gì để tìm là kết quả chấp nhận được (ghi `status`) |
| Bộ nhớ giữa các sự kiện bị cho là lợi thế không công bằng | Thấp | Đó là thông tin chính thuật toán tự sinh (như `old_solution`); B4 cũng dùng lời giải cũ. Ghi rõ trong báo cáo; ablation −W_mem tách phần đóng góp |
| Thua B4-fix ở mạng nhỏ | Cao (dự kiến) | Không che: báo cáo theo cỡ mạng; luận điểm của WIR-GA là anytime + mạng lớn + kiểm soát churn mềm qua $\lambda$ |
| Tách `ga_core` làm đổi hành vi B3 | Thấp | Test trùng từng bit với bản trước khi tách, chạy trước mọi thay đổi khác |

---

## 11. Cần bạn chốt

1. ~~Tên gọi~~ — đã chốt 2026-11-14: Warm-start, Impact-focused, Repair.
2. **Ba thành phần W, I, R** như trên có được không; có muốn bỏ bớt (ví dụ bỏ bộ nhớ giữa các sự kiện để giữ giao diện `solve` không đổi) không.
3. **Sửa trong vòng lặp** (`repair_mode = always`) làm mặc định: đồng ý không (nó thay luật Deb thuần của B3 bằng ràng buộc cứng).
4. **Delta evaluation** (mục 5): làm hay không, và nếu làm thì có đồng ý cho cả B3 dùng.
5. **Lưới chỉnh riêng** 9 cấu hình (`impact_weight` × `memory_frac`) có được không.
6. **Thứ tự cài:** đề xuất (a) tách `ga_core` + test trùng B3 → (b) WIR-GA với R → (c) thêm I → (d) thêm W → (e) chạy thử mục 9 bước 1. Mỗi bước có test riêng.
