# Biểu diễn đường đi (D2)

Tài liệu này mô tả chi tiết cách project biểu diễn đường đi của mỗi luồng. Quyết định chốt ngày 2026-10-27 (D2, xem `docs/project/DECISION_LOG.md`), bổ sung ngày 2026-11-04 về cách chạy chuỗi sự kiện (mục 7).

> **Điều cần nhớ nhất:** việc dựng danh sách đường **không phụ thuộc thuật toán**. Hàm dựng danh sách không biết thuật toán nào đang gọi; mọi thuật toán nhận danh sách từ cùng một hàm và chỉ được *chọn* trong danh sách đó, không được thêm hay bớt đường. Chi tiết ở mục 4.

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

1. **Phần Yen.** Tối đa `k_paths` (mặc định 10) đường đơn rẻ nhất từ $s_k$ tới $t_k$, xếp theo chi phí tăng dần. Tính bằng `networkx.shortest_simple_paths` (thuật toán Yen) trên đồ thị **còn dùng được** sau sự kiện, trọng số là chi phí cạnh. Một cạnh còn dùng được khi nó chưa bị xóa, hai đầu còn sống và dung lượng còn lớn hơn 0 (cạnh có dung lượng 0 coi như đã mất; `Network.usable_mask`). **Mức dung lượng so với tải không được xét** ở bước này (cạnh chỉ còn 40% dung lượng vẫn được giữ): một đường rẻ nhưng nghẽn vẫn có mặt trong danh sách; việc tránh nghẽn là việc của thuật toán chọn.
2. **Đường cũ chèn thêm** (khi `inject_old_path: true`). Nếu lời giải cũ có đường cho luồng $k$, đường đó vẫn là đường đơn hợp lệ trên mạng mới, và Yen chưa liệt kê nó, thì nó được thêm vào **cuối** danh sách. Mục đích: lời giải cũ luôn biểu diễn được, nên thuật toán sửa lời giải cũ và số đo churn luôn có nghĩa.

Trường hợp đặc biệt:
- Nguồn hoặc đích đã chết, hoặc không còn đường nối: $\Pi_k$ rỗng ($n_k = 0$). Luồng đó chỉ có thể bị bỏ.
- Có `subset` (mục 5): luồng ngoài `subset` có danh sách rỗng nhưng điều này **không** có nghĩa là không tới được.
- Đường cũ đã hỏng (đi qua cạnh chết) thì không được chèn.

Ví dụ: luồng $k$ có $s=A$, $t=D$; Yen cho 3 đường $P_1,P_2,P_3$ (rẻ → đắt). Đường cũ của nó là $P_7$, nằm ngoài top-10 nhưng vẫn hợp lệ. Khi đó $\Pi_k = (P_1,P_2,P_3,P_7)$ và $n_k = 4$. Nếu đường cũ chính là $P_2$ thì không chèn, $\Pi_k = (P_1,P_2,P_3)$.

## 3. Cách các thuật toán dùng danh sách này

Mọi thuật toán chỉ cần biết: luồng $k$ chọn chỉ số $i \in \{0,\dots,n_k-1\}$ hoặc bỏ luồng.

| Thuật toán | Cách chọn trong $\Pi_k$ |
|---|---|
| MILP từ đầu, B4 | Biến nhị phân $x_{k,i}$: luồng $k$ dùng đường $i$. Ràng buộc: mỗi luồng chọn tối đa một đường; tải mỗi cạnh $\le u_e$ |
| Greedy (B1) | Xếp luồng giảm dần theo $d_k$, lấy đường rẻ nhất còn đủ chỗ trên mọi cạnh |
| Repair (B2) | Giữ đường cũ còn hợp lệ, định tuyến lại luồng hỏng bằng luật greedy |
| GA (B3) | Nhiễm sắc thể $\mathbf g=(g_1,\dots,g_K)$, $g_k\in\{0,\dots,n_k-1\}$ là chỉ số đường; $g_k\ge n_k$ nghĩa là bỏ luồng |
| WIR-GA (đề xuất, chưa làm) | Cùng kiểu mã hóa GA, dự kiến |

Hai hàm đổi qua lại giữa nhiễm sắc thể và lời giải: `_decode` và `_encode` trong `src/algorithms/ga_scratch.py`. Vì đường cũ luôn có trong danh sách, `_encode` (đổi lời giải cũ thành nhiễm sắc thể) không bao giờ không tìm thấy đường.

## 4. Vì sao việc dựng danh sách các luồng không phụ thuộc thuật toán

Hàm `build_candidates(network, demands, k_paths, old_solution, inject_old_path, subset)` chỉ nhận **ba dữ kiện của bài toán** và hai tham số cấu hình dùng chung:

- `network`: mạng sau sự kiện.
- `demands`: danh sách luồng.
- `old_solution`: lời giải ngay trước sự kiện.
- `k_paths`, `inject_old_path`: đọc từ `configs/candidates.yaml`, không có bản riêng cho từng thuật toán.

Hàm **không nhận tên thuật toán, ngân sách, hạt giống ngẫu nhiên hay bất kỳ tham số nào của thuật toán**, và quy trình là tất định. Hệ quả:

1. **Cùng đầu vào thì cùng đầu ra.** Hai thuật toán gọi hàm với cùng ba dữ kiện nhận về hai danh sách giống hệt nhau, từng đường, từng thứ tự.
2. **Thuật toán không được sửa danh sách.** Thuật toán chỉ chọn chỉ số; không thêm đường (kể cả đường "tốt hơn" nó tự tìm ra), không bớt đường.
3. **Thuật toán giải từ đầu cũng nhận đường cũ.** MILP và GA từ đầu cũng có đường cũ trong danh sách; chúng chỉ không *ưu tiên* nó. Nhờ vậy so sánh công bằng và churn đo trên cùng một tập.
4. **Thời gian dựng danh sách tính riêng, không trừ vào `time_limit`** (D24, chốt 2026-11-05, áp cho mọi thí nghiệm; ghi ở cột riêng như `path_set_time`). Thuật toán nào cũng dùng chung danh sách nên chi phí dựng giống nhau. *Code đã theo (2026-11-07):* `solve` của mọi thuật toán không còn cộng `CandidateSet.build_time` vào `runtime` và `time_limit` (cả khi tập đường được truyền vào lẫn khi thuật toán tự dựng). Thời gian dựng vẫn có trong `meta["cand_time"]`; cột `path_set_time` trong CSV sẽ do `src/experiments/` ghi (chưa làm).

Hệ quả cho báo cáo: kết quả "tối ưu" của MILP là tối ưu **trong tập đường này** ($k$\_paths $=10$), không phải tối ưu thật của bài toán. Mạng đông có thể cần nhiều hơn 10 đường mỗi luồng. $K$ được quét ở thí nghiệm độ nhạy.

### Lưu ý: phụ thuộc gián tiếp qua `old_solution`

Quy tắc "không phụ thuộc thuật toán" nói về **cách dựng**. Giá trị `old_solution` đưa vào lại do chuỗi chạy của từng thuật toán sinh ra (mục 7). Vì vậy ở sự kiện thứ hai trở đi:

- **Phần Yen** (đến 10 đường): giống hệt nhau giữa mọi thuật toán, vì chỉ phụ thuộc mạng và luồng.
- **Phần đường cũ chèn thêm**: có thể khác nhau, vì mỗi thuật toán có lời giải cũ riêng. Chỉ có tác dụng khi đường cũ nằm **ngoài** top-10 Yen; nếu nó đã nằm trong top-10 thì chèn không đổi gì.

Đây là độ lệch nhỏ và đã chấp nhận (mục 7); báo cáo cần ghi lại. Có thể đo độ lệch bằng `CandidateSet.n_injected` (số đường cũ phải chèn thêm).

## 5. Danh sách cho một tập con luồng

Đường Yen của một luồng không phụ thuộc luồng khác. Vì vậy `build_candidates(..., subset=...)` chỉ chạy Yen cho các luồng trong `subset`, và các đường nhận được **giống hệt** bản đầy đủ. Dùng cho thuật toán chỉ định tuyến một phần luồng (B2, B4 chế độ `fix`) để tiết kiệm thời gian.

Quy tắc an toàn: thuật toán có thể định tuyến bất kỳ luồng nào (greedy, GA, MILP, B4 chế độ `churn`) phải từ chối tập con. Đó là việc của `require_full` trong `src/algorithms/base.py` và `CandidateSet.covers`. Điều này không phá quy tắc "mọi thuật toán chọn trong cùng một tập đường": tập con chỉ là bản cắt của tập đầy đủ.

## 6. Khi nào sinh lại danh sách

Danh sách được sinh lại **sau mỗi sự kiện**, vì mạng đổi (cạnh chết, nút chết, dung lượng giảm về 0 làm cạnh không còn dùng được). Hai điều cần nhớ:

- Thời gian sinh lại được ghi riêng, không tính vào runtime của thuật toán (D24, xem mục 4).
- Sự kiện chỉ giảm dung lượng (nghẽn) mà vẫn dương không đổi tập cạnh dùng được, nên phần Yen không đổi; chi phí cạnh cũng không đổi. `build_candidates` luôn chạy Yen từ đầu. Để tái sử dụng kết quả của sự kiện trước có `update_candidates(prev, old_net, new_net, demands)` (D21, cài 2026-11-07): chỉ chạy lại Yen cho luồng có đường ứng viên đi qua cạnh vừa mất; kết quả giống hệt dựng lại từ đầu (đúng vì sự kiện chỉ xóa cạnh/hạ dung lượng, nên đồ thị mới là đồ thị con của đồ thị cũ). Chỉ cập nhật phần Yen (dựng với `inject_old_path=False`); đường cũ chèn sau bằng `add_old_paths` cho từng thuật toán. Nếu có cạnh "sống lại" hoặc chi phí đổi thì tự dựng lại toàn bộ. Đo trên Abilene (12 nút, 132 luồng, K=10): một cạnh đứt làm 130/132 luồng phải tính lại nên gần như không nhanh hơn; lợi ích chỉ kỳ vọng ở mạng lớn, thưa (chưa đo).

## 7. Chuỗi sự kiện: mỗi thuật toán chạy chuỗi riêng (chốt 2026-11-04)

Mỗi kịch bản có 10 sự kiện lần lượt. **Mỗi thuật toán chạy chuỗi riêng của nó:** lời giải nó trả về ở sự kiện $t$ trở thành `old_solution` của chính nó ở sự kiện $t+1$. Các thuật toán không nhìn thấy kết quả của nhau (sự kiện 0 chung một lời giải khởi đầu).

```
Sự kiện 1:  B2 nhận S0 → S1(B2)       GA nhận S0 → S1(GA)
Sự kiện 2:  B2 nhận S1(B2) → S2(B2)   GA nhận S1(GA) → S2(GA)
...
```

Lý do chọn: câu hỏi của đề là sửa nhanh từ lời giải cũ có hơn giải lại từ đầu **trong một chuỗi liên tục** không. Chạy chuỗi riêng mô phỏng đúng hệ thống thật và cho thấy lỗi có tích lũy hay không. Cách còn lại (mọi thuật toán nhận chung một lời giải cũ ở mỗi bước) làm danh sách giống hệt nhau nhưng mất tính chuỗi, nên bị loại.

Đánh đổi đã chấp nhận: phần đường cũ chèn thêm có thể khác nhau giữa các thuật toán (mục 4). Báo cáo cần ghi điều này. Lưu ý khi so sánh: ở sự kiện thứ hai trở đi, điểm xuất phát của mỗi thuật toán khác nhau, nên cần phân tích theo chuỗi (tích lũy qua 10 sự kiện) chứ không chỉ theo từng sự kiện rời.

## 8. Hạn chế đã biết

- $K$\_paths cố định làm kết quả MILP chỉ là tối ưu trong tập.
- Mạng rất đông luồng sinh danh sách chậm: `brain` (14.311 luồng) mất 92 s mỗi lần (đo 2026-11-04). Không dùng `brain` (D8, `DECISION_LOG.md` mục 19).
- Cập nhật tăng dần (D21) đã cài ở `update_candidates` nhưng chưa được nối vào chương trình chạy thí nghiệm (chưa có), và chưa đo lợi ích trên mạng lớn.
- Danh sách đầy đủ các hạn chế: `docs/project/LIMITATIONS.md` mục 4.
