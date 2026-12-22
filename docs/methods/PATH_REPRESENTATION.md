# Biểu diễn đường đi (D2, D32)

Tài liệu này mô tả chi tiết cách project biểu diễn đường đi của mỗi luồng. Quyết định chốt ngày 2026-10-27 (D2, xem `docs/project/DECISION_LOG.md`), bổ sung ngày 2026-11-04 về cách chạy chuỗi sự kiện (mục 7). **Sửa ngày 2026-11-14 (D32):** đường cũ chỉ được chèn cho thuật toán *dùng* lời giải cũ (B2, B4, B5, WIR-GA); thuật toán giải từ đầu (B1, MILP từ đầu, B3) nhận danh sách Yen thuần.

> **Cập nhật 2026-11-17 (D37):** tập đường của thí nghiệm chính là **Yen ∪ đường LP** (mục 9, đã cài); các mục 1–8 mô tả phần Yen và đường cũ, vẫn đúng cho hai phần đó.
>
> **Điều cần nhớ nhất:** Mọi thuật toán chọn trong cùng một **nền Yen** (K=10 đường rẻ nhất, giống hệt nhau). Hàm dựng danh sách không biết tên thuật toán; nó chỉ nhận `old_solution` hay không. **Thuật toán dùng lời giải cũ** (B2, B4, B5, WIR-GA) nhận thêm đường cũ của chính mình; **thuật toán giải từ đầu** (B1, MILP từ đầu, B3) nhận danh sách không có đường cũ, không thấy lời giải cũ. Từ D37 danh sách còn có đường LP (mục 9). Chi tiết ở mục 4.

Code liên quan: `src/core/paths.py` (Yen), `src/core/candidates.py` (dựng và chèn đường cũ), cấu hình `configs/candidates.yaml`.

## 1. Những khái niệm cơ bản

| Khái niệm | Ý nghĩa | Trong code |
|---|---|---|
| Đường (path) | Dãy **chỉ số cạnh** nối nguồn $s_k$ tới đích $t_k$, không lặp nút. Không lưu dãy nút | `Path = tuple[int, ...]` (`core/network.py`) |
| Lời giải | Mỗi luồng một đường hoặc `None` (bỏ luồng); tuple độ dài $K$ | `Solution.paths` |
| Đường ứng viên | Một đường mà thuật toán được phép chọn cho luồng $k$ | `CandidateSet.paths[k][i]` |
| Tập đường ứng viên $\Pi_k$ | Danh sách các đường ứng viên của luồng $k$; $n_k = \lvert\Pi_k\rvert$ | `CandidateSet.paths[k]` |
| Chi phí đơn vị đường | Tổng $c_e$ của các cạnh trên đường (chi phí khi gửi 1 đơn vị lưu lượng) | `CandidateSet.unit_cost[k][i]` |

Ở đây $K$ là số **luồng** (demand). Không nhầm với $K=10$ của Yen là số **đường** mỗi luồng; để tránh nhầm, tài liệu này gọi số đường Yen là `k_paths`.

## 2. Tập đường ứng viên của một luồng

Với luồng $k$ sau một sự kiện, $\Pi_k$ gồm hai phần xếp nối tiếp:

1. **Phần Yen.** `k_paths` (mặc định 10) đường đơn rẻ nhất từ $s_k$ tới $t_k$ (ít hơn nếu mạng không đủ đường), xếp theo chi phí tăng dần. **Hòa ở hạng cuối thì lấy hết (2026-11-13):** mọi đường có chi phí bằng đường hạng $k$ đều được giữ, nên phần Yen có thể dài hơn `k_paths`. Hai chi phí coi là hòa khi sai khác tương đối dưới $10^{-9}$. Nhờ vậy danh sách không phụ thuộc việc Yen tình cờ xếp đường nào trước trong nhóm hòa. Tính bằng `networkx.shortest_simple_paths` (thuật toán Yen) trên đồ thị **còn dùng được** sau sự kiện, trọng số là chi phí cạnh. Một cạnh còn dùng được khi nó chưa bị xóa, hai đầu còn sống và dung lượng còn lớn hơn 0 (cạnh có dung lượng 0 coi như đã mất; `Network.usable_mask`). **Mức dung lượng so với tải không được xét** ở bước này (cạnh chỉ còn 40% dung lượng vẫn được giữ): một đường rẻ nhưng nghẽn vẫn có mặt trong danh sách; việc tránh nghẽn là việc của thuật toán chọn.
2. **Đường cũ chèn thêm** (khi `inject_old_path: true` **và** thuật toán dùng lời giải cũ, D32; thuật toán giải từ đầu không có phần này). Nếu lời giải cũ có đường cho luồng $k$, đường đó vẫn là đường đơn hợp lệ trên mạng mới, và Yen chưa liệt kê nó, thì nó được thêm vào **cuối** danh sách. Mục đích: lời giải cũ luôn biểu diễn được, nên thuật toán xuất phát từ lời giải cũ luôn giữ lại được đường cũ.

Trường hợp đặc biệt:
- Nguồn hoặc đích đã chết, hoặc không còn đường nối: $\Pi_k$ rỗng ($n_k = 0$). Luồng đó chỉ có thể bị bỏ.
- Có `subset` (mục 5): luồng ngoài `subset` có danh sách rỗng nhưng điều này **không** có nghĩa là không tới được.
- Đường cũ đã hỏng (đi qua cạnh chết) thì không được chèn.

Ví dụ hòa: Nếu đường hạng 10 và hạng 11 cùng chi phí thì cả hai vào danh sách, phần Yen có 11 đường (nếu hạng 12 cũng hòa thì 12, và tiếp tục như vậy).

Ví dụ: luồng $k$ có $s=A$, $t=D$; Yen cho 3 đường $P_1,P_2,P_3$ (rẻ → đắt). Đường cũ của nó là $P_7$, nằm ngoài top-10 nhưng vẫn hợp lệ. Khi đó $\Pi_k = (P_1,P_2,P_3,P_7)$ và $n_k = 4$. Nếu đường cũ chính là $P_2$ thì không chèn, $\Pi_k = (P_1,P_2,P_3)$.

## 3. Cách các thuật toán dùng danh sách này

Mọi thuật toán chỉ cần biết: luồng $k$ chọn chỉ số $i \in \{0,\dots,n_k-1\}$ hoặc bỏ luồng.

| Thuật toán | Cách chọn trong $\Pi_k$ |
|---|---|
| MILP từ đầu (không đường cũ), B4 (có đường cũ) | Biến nhị phân $x_{k,i}$: luồng $k$ dùng đường $i$. Ràng buộc: mỗi luồng chọn tối đa một đường; tải mỗi cạnh $\le u_e$ |
| Greedy (B1, không đường cũ) | Xếp luồng giảm dần theo $d_k$, lấy đường rẻ nhất còn đủ chỗ trên mọi cạnh |
| Repair (B2) | Giữ đường cũ còn hợp lệ, định tuyến lại luồng hỏng bằng luật greedy |
| GA từ đầu (B3, không đường cũ) | Nhiễm sắc thể $\mathbf g=(g_1,\dots,g_K)$, $g_k\in\{0,\dots,n_k-1\}$ là chỉ số đường; $g_k\ge n_k$ nghĩa là bỏ luồng |
| WIR-GA (có đường cũ; đã cài 2026-11-17, `DECISION_LOG.md` mục 50) | Cùng kiểu mã hóa GA với B3 (`WIR_GA.md`) |

Thuật toán GA cần hai phép đổi qua lại giữa nhiễm sắc thể và lời giải; chi tiết cài đặt do người cài GA chốt. Thuật toán dùng lời giải cũ (WIR-GA) có đường cũ trong danh sách nên đổi lời giải cũ thành nhiễm sắc thể không bao giờ không tìm thấy đường. GA từ đầu không dùng lời giải cũ.

## 4. Quy tắc dựng danh sách: hàm không biết tên thuật toán, chỉ biết có đường cũ hay không

Hàm `build_candidates(network, demands, k_paths, old_solution, inject_old_path, subset)` chỉ nhận **ba dữ kiện của bài toán** và hai tham số cấu hình dùng chung:

- `network`: mạng sau sự kiện.
- `demands`: danh sách luồng.
- `old_solution`: lời giải ngay trước sự kiện. Nơi gọi chỉ truyền nó cho thuật toán dùng lời giải cũ (`Algorithm.uses_old_solution = True`); thuật toán giải từ đầu gọi với `old_solution=None` (D32).
- `k_paths`, `inject_old_path`: đọc từ `configs/candidates.yaml`, không có bản riêng cho từng thuật toán.

Hàm **không nhận tên thuật toán, ngân sách, hạt giống ngẫu nhiên hay bất kỳ tham số nào của thuật toán**, và quy trình là tất định. Hệ quả:

1. **Cùng đầu vào thì cùng đầu ra.** Hai thuật toán gọi hàm với cùng ba dữ kiện nhận về hai danh sách giống hệt nhau, từng đường, từng thứ tự.
2. **Thuật toán giải từ đầu không nhận đường cũ (D32, 2026-11-14).** B1, MILP từ đầu và B3 chỉ nhận danh sách không có đường cũ (Yen, từ D37 cộng đường LP), đúng nghĩa "giải lại từ đầu": không dùng lời giải cũ, kể cả gián tiếp qua danh sách. Thuật toán dùng lời giải cũ (B2, B4, B5, WIR-GA) nhận thêm đường cũ của chính mình, vì việc được dùng lời giải cũ chính là thứ ta kiểm chứng. "Công bằng" nghĩa là cùng nền Yen, cùng ngân sách, cùng hàm chấm điểm; không có nghĩa thông tin đầu vào giống hệt nhau. Hệ quả cho churn: nếu đường cũ của một luồng còn hợp lệ nhưng nằm ngoài top-10 Yen thì thuật toán giải từ đầu không chọn được nó, và việc đổi đường đó vẫn được tính vào churn. Đây là hành vi thật của giải lại từ đầu.
3. **Thời gian dựng danh sách tính riêng, không trừ vào `time_limit`** (D24, chốt 2026-11-05, áp cho mọi thí nghiệm; ghi ở cột riêng như `path_set_time`). Phần Yen dùng chung cho mọi thuật toán nên chi phí dựng giống nhau. *Code đã theo (2026-11-07):* `solve` của mọi thuật toán không còn cộng `CandidateSet.build_time` vào `runtime` và `time_limit` (cả khi tập đường được truyền vào lẫn khi thuật toán tự dựng). Thời gian dựng vẫn có trong `meta["cand_time"]`; cột `path_set_time` trong CSV do `src/experiments/run.py` ghi (đã cài).

Hệ quả cho báo cáo: kết quả "tối ưu" của MILP là tối ưu **trong tập đường này** ($k$\_paths $=10$), không phải tối ưu thật của bài toán. Mạng đông có thể cần nhiều hơn 10 đường mỗi luồng. $K$ được quét ở thí nghiệm độ nhạy.

### Lưu ý: phụ thuộc gián tiếp qua `old_solution`

Phần Yen không phụ thuộc thuật toán. Phần đường cũ phụ thuộc hai điều: thuật toán có dùng lời giải cũ không (D32), và `old_solution` do chuỗi chạy riêng của từng thuật toán sinh ra (mục 7). Vì vậy:

- **Phần Yen** (10 đường cộng các đường hòa ở hạng 10): giống hệt nhau giữa mọi thuật toán, vì chỉ phụ thuộc mạng và luồng.
- **Phần đường cũ chèn thêm**: chỉ có ở thuật toán dùng lời giải cũ, và khác nhau giữa chúng từ sự kiện thứ hai trở đi vì mỗi thuật toán có lời giải cũ riêng. Chỉ có tác dụng khi đường cũ nằm **ngoài** top-10 Yen; nếu nó đã nằm trong top-10 thì chèn không đổi gì.

Đây là độ lệch có chủ ý (D32) và độ lệch nhỏ giữa các thuật toán dùng lời giải cũ (mục 7); báo cáo cần ghi lại. Có thể đo độ lệch bằng `CandidateSet.n_injected` (số đường cũ phải chèn thêm).

## 5. Danh sách cho một tập con luồng

Hình dung mỗi luồng là một xe cần chọn đường đi. Mỗi xe có một danh sách đường ứng viên (mục 2), và mỗi đường chở được số xe có hạn.

`subset` là tham số của `build_candidates`: danh sách chỉ số các xe (luồng) cần tính danh sách đường. Ví dụ `subset=[3, 17, 42]` thì chỉ tính cho luồng 3, 17, 42. Không truyền `subset` thì tính cho tất cả luồng. Mục đích là tiết kiệm thời gian khi chỉ vài luồng bị hỏng.

**Ai dùng `subset`?**

- **B2 dùng.** B2 cho xe đang đi đường ổn tiếp tục đi, chỉ đổi đường cho xe bị chặn. Nên B2 chỉ cần danh sách của các xe bị chặn.
- **Greedy, GA, MILP, B4 không dùng.** Chúng xếp lại mọi xe từ đầu để tìm cách đi tốt nhất cho cả đội. Có thể xe A đang ổn, nhưng cho A đổi đường lại nhường chỗ được cho xe B và giảm tổng chi phí. Muốn thử vậy thì phải có danh sách đường của A, dù A không hỏng.

**Vì sao phải báo lỗi?** Luồng ngoài `subset` có danh sách rỗng, nghĩa là "chưa tính", không phải "không có đường". Nếu Greedy/GA/MILP/B4 nhận danh sách rỗng, chúng hiểu nhầm là luồng đó không có đường và bỏ luồng oan, kết quả sai mà không báo lỗi. Nên chúng từ chối `subset` (`require_full` trong `src/algorithms/base.py`, `CandidateSet.covers`).

Danh sách của luồng nằm trong `subset` **giống hệt** khi tính cho tất cả luồng, vì đường của luồng này không phụ thuộc luồng khác. Vì vậy dùng `subset` không làm B2 chọn trong tập đường khác với các thuật toán còn lại.

## 6. Khi nào sinh lại danh sách

Danh sách được sinh lại **sau mỗi sự kiện**, vì mạng đổi (cạnh chết, nút chết, dung lượng giảm về 0 làm cạnh không còn dùng được). Hai điều cần nhớ:

- Thời gian sinh lại được ghi riêng, không tính vào runtime của thuật toán (D24, xem mục 4).
- Sự kiện chỉ giảm dung lượng (nghẽn) mà vẫn dương không đổi tập cạnh dùng được, nên phần Yen không đổi; chi phí cạnh cũng không đổi. `build_candidates` luôn chạy Yen từ đầu. Để tái sử dụng kết quả của sự kiện trước có `update_candidates(prev, old_net, new_net, demands)` (D21, cài 2026-11-07): chỉ chạy lại Yen cho luồng có đường ứng viên đi qua cạnh vừa mất; kết quả giống hệt dựng lại từ đầu (đúng vì sự kiện chỉ xóa cạnh/hạ dung lượng, nên đồ thị mới là đồ thị con của đồ thị cũ). Chỉ cập nhật phần Yen (dựng với `inject_old_path=False`); đường cũ chèn sau bằng `add_old_paths` cho từng thuật toán. Nếu có cạnh "sống lại" hoặc chi phí đổi thì tự dựng lại toàn bộ. Đo trên Abilene (12 nút, 132 luồng, K=10): một cạnh đứt làm 130/132 luồng phải tính lại nên gần như không nhanh hơn; ở mạng lớn hơn, bản đo thử nhanh hơn 2,4–3 lần (mục 8).

## 7. Chuỗi sự kiện: mỗi thuật toán chạy chuỗi riêng (chốt 2026-11-04)

Mỗi kịch bản có tối đa 10 sự kiện lần lượt. **Mỗi thuật toán chạy chuỗi riêng của nó:** lời giải nó trả về ở sự kiện $t$ trở thành `old_solution` của chính nó ở sự kiện $t+1$. Các thuật toán không nhìn thấy kết quả của nhau (sự kiện 0 chung một lời giải khởi đầu).

```
Sự kiện 1:  B2 nhận S0 → S1(B2)       GA nhận S0 → S1(GA)
Sự kiện 2:  B2 nhận S1(B2) → S2(B2)   GA nhận S1(GA) → S2(GA)
...
```

Lý do chọn: câu hỏi của đề là sửa nhanh từ lời giải cũ có hơn giải lại từ đầu **trong một chuỗi liên tục** không. Chạy chuỗi riêng mô phỏng đúng hệ thống thật và cho thấy lỗi có tích lũy hay không. Cách còn lại (mọi thuật toán nhận chung một lời giải cũ ở mỗi bước) làm danh sách giống hệt nhau nhưng mất tính chuỗi, nên bị loại.

Đánh đổi đã chấp nhận: phần đường cũ chèn thêm có thể khác nhau giữa các thuật toán dùng lời giải cũ (mục 4). Báo cáo cần ghi điều này. Lưu ý khi so sánh: ở sự kiện thứ hai trở đi, điểm xuất phát của mỗi thuật toán khác nhau, nên cần phân tích theo chuỗi (tích lũy qua 10 sự kiện) chứ không chỉ theo từng sự kiện rời.

## 8. Hạn chế đã biết

- $K$\_paths cố định làm kết quả MILP chỉ là tối ưu trong tập.
- Lấy hết các đường hòa ở hạng $K$ làm danh sách có thể dài hơn $K$. Chi phí cạnh tỷ lệ với bình phương khoảng cách haversine nên hòa hiếm (đo trên abilene: 0 luồng có quá 10 đường). Nếu mạng có chi phí cạnh bằng nhau hàng loạt thì danh sách có thể phình to; khi đó cần xem lại (đo bằng `CandidateSet.counts()`).
- Mạng rất đông luồng sinh danh sách chậm: `brain` (14.311 luồng) mất 92 s mỗi lần dựng từ đầu (đo 2026-11-04). Vì vậy thí nghiệm chính không dùng `brain` (D22); `brain` chỉ dùng ở scalability (D23), nơi cập nhật tăng dần sau một lần đứt link mất trung vị khoảng 31 s, lớn nhất 67 s ở $K$ = 14.311 (`results/scalability/`).
- Cập nhật tăng dần (D21) đã cài ở `update_candidates` và bộ chạy (`src/experiments/run.py`) đang dùng. Bản đo thử trước khi cài nhanh hơn dựng lại từ đầu 2,4 lần (`germany50`) và 3,0 lần (`ta2`), `DECISION_LOG.md` mục 21; chưa đo lại trên bản đã cài.
- Danh sách đầy đủ các hạn chế: `docs/project/LIMITATIONS.md` mục 4.

## 9. Tập đường chính: Yen ∪ đường LP (D37, chốt và cài 2026-11-17)

**Vì sao.** Yen xếp đường chỉ theo chi phí, bỏ qua dung lượng. Ở mạng chật, 10 đường rẻ nhất của một luồng thường cùng đi qua một cạnh đã đầy, nên luồng bị bỏ dù còn đường vòng nằm ngoài top-10. Sự kiện `congestion` (giảm dung lượng) cũng **không đổi** phần Yen (mục 6), nên sau nghẽn thuật toán không có đường vòng mới. Lời giải LP (bản cho phép tách luồng, đã dùng làm cận dưới) thì biết dung lượng và đổi theo sự kiện.

**Tập mới $\Pi_k^{+}$.** Ở mỗi trạng thái mạng $G_t$:

1. Giải LP tham chiếu trên $G_t$ (cùng bài toán, cùng van xả và hệ số phạt như `solve_lp_bound`), lấy **luồng theo cạnh** của từng nguồn $s$ (LP gộp các luồng cùng nguồn thành một commodity).
2. **Phân rã** luồng của mỗi nguồn thành các đường đơn $s \to t$ kèm lưu lượng $\delta > 0$. Với mỗi nguồn $s$, mỗi đích $t$ cần nhận $r(t)$ = lưu lượng cặp $(s,t)$ trừ phần LP bỏ. Lặp khi còn đích có $r(t) > 0$: đi từ $s$ theo các cung còn luồng dương (chọn tất định cung có chỉ số nhỏ nhất); gặp lại một nút đã đi qua thì có chu trình, trừ lưu lượng nhỏ nhất trên chu trình khỏi mọi cung của nó rồi đi lại; tới đích $t$ có $r(t) > 0$ thì được một đường $P$, ghi $(s, t, P, \delta)$ với $\delta = \min(\text{luồng nhỏ nhất trên } P,\ r(t))$ và trừ $\delta$ khỏi luồng trên $P$ và khỏi $r(t)$. Chu trình chi phí 0 bỏ đi không đổi chi phí hay tải, nên các đường ra đều là đường đơn.
3. $\mathrm{LP}(k)$ = các đường của cặp $(s_k, t_k)$ có lưu lượng vượt `lp_min_flow` (0 = lấy hết), **bỏ các đường đã có trong $\mathrm{Yen}_{10}(k)$**. Các luồng trùng cặp $(s,t)$ dùng chung $\mathrm{LP}(k)$.
4. **Thứ tự trong danh sách:** phần Yen (như mục 2) → phần LP (xếp theo chi phí tăng dần, hòa theo dãy chỉ số cạnh) → đường cũ chèn thêm (mục 2, chỉ cho thuật toán dùng lời giải cũ, D32, chỉ khi chưa có ở hai phần trước). Vì một đường đơn ngoài top-10 Yen đắt hơn đường hạng 10, cả danh sách vẫn xếp theo chi phí tăng dần (trừ đường cũ ở cuối).

**Tính chất.** (T1) $\Pi_k \subseteq \Pi_k^{+}$ nên MILP trên $\Pi^{+}$ không tệ hơn trên $\Pi$ (GA và greedy không có đảm bảo này). (T2) Nghiệm LP biểu diễn được trong $\Pi^{+}$ với cùng chi phí và tải, nên gap của MILP so với cận dưới LP chỉ còn do ràng buộc không tách luồng (và giới hạn thời gian), không lẫn với phần "thiếu đường". (T3) LP chỉ phụ thuộc mạng và luồng, không phụ thuộc tên thuật toán, ngân sách hay seed, nên mọi thuật toán vẫn chọn trong cùng một nền (D2); phần LP được dựng lại ở **mọi** sự kiện, kể cả `congestion`, trong khi phần Yen vẫn cập nhật tăng dần (D21). Tất định với phiên bản HiGHS đã ghim ở `uv.lock`.

**Cách dùng trong dự án (chốt 2026-11-17: đây là tập đường của thí nghiệm chính, thay cho Yen thuần của D2).**
- **Cấu hình:** `configs/candidates.yaml: lp_paths: true` là mặc định. Đặt `false` thì ra đúng tập D2 cũ (Yen + đường cũ), từng bit giống (có test); đó là biến thể "Yen thuần" để so sánh (đưa vào độ nhạy thì đã chốt không làm, D38, `DECISION_LOG.md` mục 64).
- **Kiểm tra hợp lý V16 (đã chạy 2026-11-17, `DECISION_LOG.md` mục 54):** số đường LP thêm rất ít (trung bình 0,05–0,3 đường mỗi luồng ở mạng chật, tối đa 3), LP + phân rã chỉ 0,01–0,4 s mỗi sự kiện (Yen cập nhật tới 9 s ở `ta2`), tính chất T2 đúng (sai số tương đối $\le 3\cdot 10^{-15}$), và GA không chậm rõ rệt cùng ngân sách. Không có số đo bất thường nên quyết định D37 giữ nguyên.
- **Cả pipeline phải làm lại trên tập mới:** lời giải ban đầu S₀ (**đã tính lại 2026-11-17** trên $\Pi^{+}$ cho đủ 113 file, lưu ở `data/initial/rho<ρ>_lp/`), tuning GA và mọi thí nghiệm sau đó đều chạy trên tập mới. File kịch bản (sự kiện, `lp_bounds`) **không đổi**: sự kiện chọn theo tải LP, không phụ thuộc tập đường. Kết quả cũ trên Yen thuần không dùng được cho bảng chính.
- **Thời gian:** dựng phần LP ghi ở cột riêng `lp_path_time`, không trừ vào `time_limit` (như D24). Phần Yen vẫn cập nhật tăng dần (D21); phần LP tính lại ở mọi sự kiện.
- **Rủi ro cần theo dõi:** đã đo LP + phân rã ở `brain` ($K$ = 14.311, mạng gốc): 0,4 s + 0,2 s; trên chuỗi sự kiện của các mức scalability, phần LP mất trung vị 0,14 s (K = 1000) đến 0,41 s (K = 14.311) mỗi sự kiện. Tập lớn hơn có thể làm GA hội tụ chậm hơn và MILP có nhiều biến hơn; ở V16 chưa thấy.
- **Báo cáo phải ghi:** LP vừa là cận dưới vừa là nguồn đường, nên gap trên $\Pi^{+}$ nhìn nhỏ hơn một phần do cách dựng tập (`LIMITATIONS.md` P6).

Chi tiết lập luận, độ phức tạp, danh sách file code cần sửa và kế hoạch đo: `PATH_PROPOSAL.md`. Việc cài và đo: `DECISION_LOG.md` mục 54 (I27, V16).
