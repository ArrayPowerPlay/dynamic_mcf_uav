# Đề xuất: bổ sung đường LP vào tập đường ứng viên (Yen ∪ LP)

**Trạng thái:** **Đã chốt 2026-11-17 làm tập đường chính** (D37, `DECISION_LOG.md` mục 52, 53): thay Yen thuần của D2; `lp_paths: false` giữ lại làm biến thể Yen thuần để so sánh. **Đã cài 2026-11-17** (I27, `DECISION_LOG.md` mục 54) và đã kiểm tra hợp lý (V16, `scripts/check_lp_paths.py`). Phương pháp chính thức: `PATH_REPRESENTATION.md` mục 9; file này giữ lập luận, độ phức tạp, danh sách code và kế hoạch đo (mục 8 nay là kiểm tra hợp lý sau khi cài, không còn là điều kiện quyết định). Đề xuất gốc viết ngày 2026-11-10 (thành viên 1).

Ban đầu đề xuất này chỉ thêm một biến thể (mặc định tắt, mục 52); từ 2026-11-17 (mục 53) nó là tập chính, nên thí nghiệm chính **không** còn dùng D2 thuần (Yen $K=10$ + đường cũ cho thuật toán dùng lời giải cũ, D32). Các mục 1–8 và 10 dưới đây giữ lời văn của đề xuất gốc: "tập hiện tại" $\Pi_k$ nghĩa là tập D2 trước D37.

## 1. Tóm tắt

Với mỗi luồng $k$, tập ứng viên hiện tại là $\Pi_k = \mathrm{Yen}_{10}(k) \cup \{\text{đường cũ}\}$. Đề xuất:

$$
\Pi_k^{+} = \mathrm{Yen}_{10}(k) \;\cup\; \mathrm{LP}(k) \;\cup\; \{\text{đường cũ}\}
$$

trong đó $\mathrm{LP}(k)$ là các đường mà nghiệm **LP tách luồng** (LP tham chiếu, `src/core/lp.py`) thực sự dùng để chở luồng $k$, lấy bằng phân rã luồng (flow decomposition).

Lợi ích chính:

1. Thêm đúng những đường **có xét dung lượng** mà Yen bỏ sót (Yen chỉ xét chi phí).
2. Nghiệm LP **biểu diễn được** trong tập, nên gap MILP so với LP chỉ còn phần do không tách luồng, không lẫn phần do tập đường thiếu.
3. Giữ mọi quy tắc của D2: tập chỉ phụ thuộc `(network, demands, old_solution)`, mọi thuật toán chọn trong cùng một tập, code thuật toán không phải sửa.

## 2. Vấn đề của tập hiện tại

| # | Vấn đề | Hệ quả |
|---|---|---|
| 1 | Yen xếp đường theo chi phí, **bỏ qua dung lượng** | Ở mạng chật, 10 đường rẻ nhất thường gần giống nhau và cùng đi qua một link đầy (`docs/project/LIMITATIONS.md` P1). Luồng có thể bị bỏ dù còn đường vừa dung lượng ngoài top-10 |
| 2 | "Tối ưu" của MILP chỉ là tối ưu **trong tập** | Gap so với cận dưới LP = (phần mất do không tách luồng) + (phần mất do tập đường thiếu). Báo cáo không tách được hai phần |
| 3 | Sự kiện `congestion` **không đổi** phần Yen (`PATH_REPRESENTATION.md` mục 6) | Sau nghẽn, thuật toán không có đường vòng mới nào; chỉ chọn lại trong 10 đường cũ |

## 3. Định nghĩa

Ở mỗi trạng thái mạng $G_t$:

1. Giải LP tham chiếu trên $G_t$ (cùng bài toán, cùng van xả, cùng hệ số phạt như `solve_lp_bound`).
2. Phân rã luồng LP thành các đường đơn $s \to t$ kèm lưu lượng $\delta > 0$ (mục 4).
3. $\mathrm{LP}(k)$ = các đường của cặp $(s_k, t_k)$ có lưu lượng vượt ngưỡng `lp_min_flow` (mục 7), bỏ các đường đã có trong $\mathrm{Yen}_{10}(k)$.
4. Thứ tự trong $\Pi_k^{+}$: **phần Yen** (như cũ) → **phần LP** (xếp theo chi phí tăng dần, hòa thì theo dãy chỉ số cạnh) → **đường cũ chèn thêm** (như D2, chỉ khi chưa có trong hai phần trước).

Các luồng trùng cặp $(s,t)$ dùng chung $\mathrm{LP}(k)$ (LP đã gộp chúng thành một cặp).

## 4. Cách dựng

### 4.1 Lấy luồng theo cạnh từ LP

`solve_lp_bound` hiện chỉ trả `edge_load`/`node_load` tổng, không trả luồng chi tiết. Hơn nữa LP **gộp các luồng cùng nguồn** thành một commodity (biến $f[s, \text{arc}]$), nên không có luồng riêng cho từng cặp $(s,t)$. Cần:

- Trả thêm ma trận $f$ (kích thước `n_src × 2·mu`, theo đơn vị gốc), danh sách nguồn, và lượng bỏ của từng cặp (`drop[pair]`), ví dụ trong một trường mới của `LpResult` hoặc một hàm riêng dùng chung `_flow_system`. Hàm `solve_lp_bound` giữ nguyên giá trị trả về cũ để không ảnh hưởng bộ sinh sự kiện và test.

### 4.2 Phân rã luồng một nguồn

Với mỗi nguồn $s$: luồng $f_s$ trên các cung, mỗi đích $t$ cần nhận $r(t) = \mathrm{vol}(s,t) - \mathrm{drop}(s,t)$.

```
lặp khi còn đích t với r(t) > tol:
    đi từ s theo các cung có f > tol (chọn tất định: cung có chỉ số nhỏ nhất)
    nếu gặp lại một nút đã đi qua: có chu trình
        trừ lưu lượng nhỏ nhất trên chu trình khỏi mọi cung của nó, đi lại từ s
    nếu tới một nút t với r(t) > tol: được đường P
        δ = min(min f trên P, r(t))
        trừ δ khỏi f trên P và khỏi r(t); ghi (s, t, P, δ)
```

- **Chu trình:** chi phí cạnh $\ge 0$ nên LP tối ưu chỉ có thể có chu trình chi phí 0 (cạnh gần miễn phí, hoặc cặp $u\to v$, $v\to u$ trên cạnh chi phí 0). Bỏ chu trình không tăng chi phí, không tăng tải, nên nghiệm sau khi bỏ vẫn tối ưu và hợp lệ.
- **Đường đơn:** sau khi bỏ chu trình, mỗi đường không lặp nút; đổi cung sang chỉ số cạnh `eid[a mod mu]` để có `Path` như phần Yen.
- **Van xả quá tải:** nếu LP dùng van quá tải trên một cạnh, đường qua cạnh đó vẫn được lấy (thuật toán chọn sẽ tránh nghẽn, giống như với đường Yen nghẽn).
- **Tất định:** HiGHS cho cùng kết quả với cùng đầu vào và cùng phiên bản (`uv.lock` đã ghim); thứ tự chọn cung cố định. Không dùng số ngẫu nhiên.

## 5. Tính chất

**(T1) Tập lớn hơn.** $\Pi_k \subseteq \Pi_k^{+}$, nên MILP trên $\Pi^{+}$ (nếu giải tối ưu) không tệ hơn trên $\Pi$. Không có đảm bảo như vậy cho GA/greedy (không gian lớn hơn có thể làm GA hội tụ chậm hơn); cần đo.

**(T2) LP biểu diễn được.** Phân rã ở mục 4.2 cho một nghiệm theo đường dùng toàn đường trong $\Pi^{+}$ với cùng chi phí, cùng tải, cùng lượng bỏ như nghiệm LP. Vì vậy LP tách luồng **giới hạn trên $\Pi^{+}$** có cùng giá trị với cận dưới LP. Hệ quả: gap MILP($\Pi^{+}$) so với LP chỉ còn do ràng buộc không tách luồng (và do time limit nếu MILP không giải xong). Với tập D2 hiện tại thì không có tính chất này.

**(T3) Thứ tự chi phí được giữ.** Một đường đơn không nằm trong $\mathrm{Yen}_{10}(k)$ có chi phí $\ge$ đường thứ 10 của Yen (Yen trả đúng 10 đường đơn rẻ nhất). Nên nối phần LP (đã xếp theo chi phí) sau phần Yen thì cả danh sách vẫn xếp theo chi phí tăng dần (trừ đường cũ ở cuối và các ca hòa chi phí). Điều này quan trọng vì GA bốc chỉ số theo phân phối hình học (`cheap_bias`, hàm `random_genes` trong `src/algorithms/ga_base.py`), ngầm coi chỉ số nhỏ là đường rẻ. Khi luồng có ít hơn 10 đường Yen (Yen đã liệt kê hết đường đơn) thì phần LP chắc chắn rỗng.

**(T4) Không phụ thuộc thuật toán.** LP chỉ phụ thuộc mạng và luồng; không nhận tên thuật toán, ngân sách hay seed. Quy tắc "mọi thuật toán chọn trong cùng một tập" (D2) và lưu ý về phụ thuộc gián tiếp qua đường cũ (`PATH_REPRESENTATION.md` mục 4) giữ nguyên.

**(T5) Phản ứng với nghẽn.** Sự kiện `congestion` đổi dung lượng nên đổi nghiệm LP, do đó phần LP có thể có đường vòng mới, trong khi phần Yen không đổi. Đây là điểm cộng cho bài toán động (mục 2, vấn đề 3).

**Về số đường thêm:** trong câu trả lời trước tôi nói tổng số đường dương "không quá $K + |E|$". Cận đó đúng với nghiệm cơ sở của **LP theo đường**, nhưng LP của project **theo cạnh, gộp theo nguồn**, nên phân rã có thể cho nhiều đường hơn. Cận đúng thô hơn: mỗi bước phân rã làm về 0 ít nhất một cung hoặc một đích, nên mỗi nguồn cho không quá (số cung có luồng dương + số đích) đường. Kỳ vọng thực tế vẫn là ít (phần lớn luồng LP đi đường rẻ nhất, vốn đã có trong Yen), nhưng **phải đo** (mục 8).

## 6. Độ phức tạp

Ký hiệu $n=|V|$, $m=|E|$, $S$ = số nguồn khác nhau, $Q$ = số cặp $(s,t)$.

| Bước | Chi phí | Ghi chú |
|---|---|---|
| Giải LP | Một LP có $2mS$ biến luồng (HiGHS, đa thức với điểm trong; simplex thực tế nhanh) | Đã đo: 0,00 s (`polska`) tới 0,13 s (`ta2`) mỗi lần (`EVENTS_GENERATION.md` mục 3) |
| Phân rã | $O(S \cdot (m' + Q_s) \cdot n)$, $m'$ = số cung có luồng dương | Mỗi đường đi tối đa $n$ bước; mỗi bước phân rã xóa ít nhất một cung hoặc một đích |
| Khử trùng với Yen | $O(\sum_k |\mathrm{LP}(k)| \cdot 10)$ so sánh tuple | Không đáng kể |
| So sánh: Yen | $O(K_{\text{paths}} \cdot n (m + n\log n))$ **mỗi luồng** | 6–9 ms mỗi luồng (`docs/project/LIMITATIONS.md` P4) |

Phần thêm (LP + phân rã) dự kiến nhỏ hơn nhiều so với Yen ở mạng nhiều luồng. Theo D24, thời gian dựng tập đường ghi ở cột riêng, không trừ vào `time_limit`; phần LP ghi ở một cột riêng nữa (`lp_path_time`) để báo cáo được chi phí thật.

## 7. Thay đổi code dự kiến

| File | Thay đổi |
|---|---|
| `src/core/lp.py` | Hàm/trường mới trả luồng theo cung của từng nguồn và lượng bỏ của từng cặp. `solve_lp_bound` giữ nguyên giá trị cũ |
| `src/core/lp_paths.py` (mới) | `decompose_flows`, `lp_path_decomposition(network, flows, min_flow) -> {(src, dst): paths}` theo mục 4.2, `build_lp_paths` (giải LP + phân rã, có thời gian), `path_lp_objective` (LP theo đường trên một tập, kiểm tra T2). Bản cài khác mục này ở một điểm: phần LP thêm bằng hàm riêng `add_lp_paths`, để runner giải LP một lần mỗi sự kiện và dùng chung cho mọi thuật toán |
| `src/core/candidates.py` | `build_candidates(..., lp_paths=None)`: chèn phần LP giữa phần Yen và đường cũ. `CandidateSet` thêm `n_lp` (số đường LP thêm vào) và thời gian riêng của phần LP. `add_old_paths` không đổi (vẫn kiểm tra trùng với cả danh sách) |
| `configs/candidates.yaml` | `lp_paths: true` (mặc định bật từ D37; `false` = D2 cũ), `lp_min_flow: 0.0` (tỉ lệ tối thiểu của lượng LP giao cho cặp (nguồn, đích) mà một đường LP phải chở mới được lấy; 0 = lấy hết, để giữ tính chất T2) |
| `tests/test_lp_paths.py` (mới) | (1) phân rã khôi phục đúng tải từng cạnh và lượng giao từng cặp; (2) chi phí phân rã = chi phí LP; (3) có chu trình chi phí 0 thì bị khử, đường ra là đường đơn; (4) tất định; (5) thứ tự chi phí của $\Pi^{+}$ (T3); (6) `lp_paths: false` cho đúng tập D2 cũ từng bit; (7) LP theo đường trên $\Pi^{+}$ bằng cận dưới LP (T2) trên vài mạng nhỏ |

Không sửa: `evaluate`, các thuật toán trong `src/algorithms/`, bộ sinh sự kiện, file kịch bản.

**Tương tác với I21 (cập nhật Yen tăng dần, D21):** phần Yen vẫn cập nhật tăng dần như đã chốt. Phần LP phải tính lại **ở mọi sự kiện**, kể cả `congestion` (T5). File kịch bản chỉ lưu `lp_bounds` (giá trị), không lưu luồng, nên phải giải lại LP lúc dựng tập; không sửa file kịch bản đã sinh.

**Tập con (`subset`):** phần LP luôn giải LP cho toàn mạng (LP không tách theo luồng được), rồi chỉ lấy đường cho các luồng trong `subset`. Kết quả của mỗi luồng vẫn giống bản đầy đủ, nên quy tắc tập con (`PATH_REPRESENTATION.md` mục 5) giữ nguyên.

## 8. Thí nghiệm kiểm chứng (thử nhỏ trước)

**Bước 1. Thống kê tập (không cần thuật toán).** 2–3 mạng SNDlib, $\rho$ cao (mạng chật), 1–3 seed, cả 10 sự kiện. Đo:
- $|\mathrm{LP}(k)|$: trung bình, max, tỉ lệ luồng có ít nhất 1 đường LP mới;
- thời gian LP + phân rã so với thời gian Yen;
- kiểm tra T2 bằng số (LP theo đường trên $\Pi^{+}$ = cận dưới LP).

**Bước 2. So sánh thuật toán.** Cùng các kịch bản đó, chạy MILP, B1, B2, B3 trên $\Pi$ và trên $\Pi^{+}$. Đo: objective, gap so với LP, số luồng bị bỏ, overload, churn, runtime (`docs/evaluation/EVAL_METHODS.md`).

**Tiêu chí để cân nhắc nâng $\Pi^{+}$ thành tập chính** (gợi ý, bạn chốt):
- gap MILP hoặc số luồng bị bỏ giảm rõ ở mạng chật;
- thời gian thêm nhỏ so với Yen;
- GA không tệ hơn rõ rệt cùng ngân sách.

Nếu không đạt thì giữ D2 và dùng kết quả làm phân tích độ nhạy của tập đường trong báo cáo (cùng chỗ với quét `k_paths` 5/10/20).

## 9. Rủi ro và hạn chế

| Rủi ro | Mức | Cách xử lý |
|---|---|---|
| Phần LP rỗng ở mạng thưa (LP chỉ dùng đường rẻ nhất) | Không hại | Khi đó $\Pi^{+} = \Pi$; ghi vào kết quả |
| Phần LP lớn, làm GA chậm hội tụ | Trung bình | Đo ở bước 1; nếu cần thì dùng `lp_min_flow > 0`, đánh đổi mất T2 |
| Nghiệm LP không duy nhất, đường lấy ra phụ thuộc đỉnh tối ưu HiGHS chọn | Thấp | Tất định với phiên bản đã ghim; ghi vào báo cáo |
| Dùng LP cho tập đường trong khi LP cũng là cận dưới | Thấp | Công bằng vì mọi thuật toán nhận cùng tập; cần ghi rõ trong báo cáo (giống ghi chú ở `EVENTS_GENERATION.md` mục 8) |
| Hệ thống thật phải trả thêm thời gian giải LP mỗi sự kiện | Thấp | Ghi cột `lp_path_time` riêng; báo cáo cả hai |
| Ràng buộc gộp theo nguồn của LP làm việc gán đường cho từng cặp phụ thuộc thứ tự phân rã | Thấp | Mọi phân rã đều hợp lệ (T2 vẫn đúng); thứ tự cố định nên tất định |

## 10. Cần bạn chốt (đã xong: D37 chốt ở `DECISION_LOG.md` mục 52, 53; bước 1 đo ở mục 54 (V16) với `lp_min_flow = 0`; danh sách dưới đây giữ làm lịch sử)

1. Có làm đề xuất này không, và làm ở mức nào: (a) chỉ bước 1 thống kê; (b) bước 1 + 2; (c) để sau.
2. Vị trí trong báo cáo: biến thể của thí nghiệm độ nhạy/ablation (gợi ý), hay ứng viên thay tập chính.
3. Chọn mạng cho thử nhỏ (gợi ý: một mạng nhỏ như `abilene`, một mạng vừa và chật như `germany50`, một mạng nhiều luồng như `ta2`).
4. Mặc định `lp_min_flow = 0` (giữ T2) có được không.
