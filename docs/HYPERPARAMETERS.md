# Siêu tham số

Trạng thái: **Bản nháp để bàn sau** (ghi ngày 2026-10-24). Mọi giá trị "đề xuất" dưới đây chưa được duyệt. Mục "Đã chốt" ghi những gì bạn đã đồng ý. Số liệu đo được ghi kèm nguồn đo và giới hạn.

Tài liệu này chỉ nêu **ý nghĩa và cách chọn** các siêu tham số. Cách chuyển dataset thành mạng UAV (làm sạch, hình học, dung lượng, sự kiện, giả định) nằm ở `DATASETS_TO_UAV.md`.

## 1. Siêu tham số là gì và có 4 cách chọn

Siêu tham số là con số ta phải tự đặt trước khi chạy thí nghiệm vì dữ liệu không cho sẵn. Mỗi tham số thuộc đúng một trong bốn cách chọn:

| Cách chọn | Ý nghĩa |
|---|---|
| **Cố định** | Đổi con số không đổi kết luận (chỉ đổi đơn vị). Chọn một giá trị hợp lý và ghi rõ. |
| **Tự hiệu chuẩn** | Không chọn trực tiếp mà chọn *mục tiêu* (vd. mức đông đúc), để máy tìm con số đạt mục tiêu. |
| **Quét** | Không có "giá trị đúng". Chạy vài mức và báo cáo kết quả theo từng mức (phân tích độ nhạy). |
| **Theo dự án** | Đề bài hoặc `CLAUDE.md` đã quy định. |

Mọi giá trị phải nằm trong `configs/*.yaml`, không viết cứng trong code (theo `CLAUDE.md`).

## 2. Đã chốt

- $\rho$ (mức tải) là siêu tham số duy nhất điều khiển độ khó của lưu lượng, thay cho cách đặt tải và cắt luồng trước đây. Các luồng giữ đúng tỉ lệ của dữ liệu gốc (chốt 2026-10-26); chỉ nhân cả ma trận với một hệ số để đạt $\rho$.
- Số sự kiện thích ứng theo từng mạng: dừng sớm khi mạng hết sự kiện an toàn hoặc khi sự kiện làm mạng không chở nổi hết lưu lượng (quy tắc chặn, chốt 2026-10-25); `n_events` là số tối đa. Kịch bản ngắn được giữ lại và báo cáo số sự kiện thực tế.
- Các mức $\rho$ quét: $\{0{,}4;\ 0{,}6;\ 0{,}8\}$ (chốt 2026-10-25). **Mức chính của thí nghiệm động là $\rho = 0{,}4$**; $0{,}6$ và $0{,}8$ dùng cho phân tích độ nhạy. $\rho = 0{,}95$ chỉ dành cho Pha 1 (bài tĩnh), vì ở bài động không còn chỗ cho sự kiện nào.
- $\rho$ là một con số cố định cho mỗi instance, áp dụng một lần khi dựng instance (`calibrate_demands` trong `src/core/uav.py`); thuật toán không đổi nó khi chạy. Đã cài đặt.
- Cận dưới là LP, baseline là MILP.
- Biểu diễn đường đi chốt 2026-10-27 (D2): danh sách Yen $K=10$ cộng đường cũ nếu còn hợp lệ, dùng chung cho mọi thuật toán (`configs/candidates.yaml`). $K$ vẫn quét được để làm độ nhạy.

## 3. $\rho$: Mức tải

### 3.1 $\rho$ để làm gì

Dữ liệu thô không cho biết bài toán khó đến đâu: cùng một bản đồ, lưu lượng nhân lên hay xuống thì độ khó thay đổi hẳn. $\rho$ là nút điều chỉnh độ khó đó, và là nút duy nhất của lưu lượng.

| | Hỏi gì | Hình dung (bản đồ đường và xe tải) |
|---|---|---|
| $\rho$ | Tổng thể mạng đông đến mức nào? | Đường đông nhất đã đầy bao nhiêu phần trăm khi ta xếp xe khéo nhất |

$\rho$ cao làm bài toán **chật**: ít chỗ trống nên dễ phải bỏ luồng hoặc đi đường vòng. Đã đo ở cấu hình trước đây: luồng điển hình chỉ bằng khoảng 0,6% một link, và MILP chỉ cách cận LP khoảng 0,07%, nên ở tải thấp bài toán không tách luồng gần như giống bài toán tách luồng. Tải càng cao thì luồng càng to so với link nên ràng buộc không tách luồng càng có nghĩa.

### 3.2 Định nghĩa

Công thức dưới đây là bài toán **LP Min-Max Utilization** (cực tiểu hóa độ đầy của link kẹt nhất). Dự án dùng nó **chỉ để đo và hiệu chuẩn mức tải $\rho$** (mục 3.3).

Nó **khác** với **LP Min-Cost** (cực tiểu hóa tổng chi phí $\sum_k d_k \sum_{e\in P_k} c_e$ khi cho phép tách luồng), là bài toán dùng làm **cận dưới chi phí** của bài không tách luồng, và cũng là LP mà quy tắc chặn sự kiện giải trên mạng sau mỗi sự kiện (`EVENTS_GENERATION.md` mục 5.1). Hai LP có cùng ràng buộc dung lượng nhưng khác mục tiêu:

| | LP Min-Max Utilization (mục này) | LP Min-Cost |
|---|---|---|
| Biến cần tìm | Cách định tuyến $f$ và mức đầy $z$ | Cách định tuyến $f$ |
| Cực tiểu | $z$ (độ đầy của link đầy nhất) | Tổng chi phí (cộng phạt bỏ luồng, phạt quá tải) |
| Dùng để | Đo và hiệu chuẩn $\rho$ | Cận dưới chi phí; kiểm tra khả thi khi sinh sự kiện |

Xét phiên bản **cho phép tách luồng** của bài toán, tìm cách định tuyến làm cho link đầy nhất đầy ít nhất có thể. Gọi $f$ là một cách định tuyến (tách luồng được) và $\mathrm{load}_e(f)$ là tổng lưu lượng nó đặt lên link $e$:

$$
z^{\star} \;=\; \min_{f,\,z}\; z
\qquad \text{với} \qquad
\begin{cases}
\text{mọi luồng } k \text{ được chở hết (đủ } d_k\text{)}, \\[2pt]
\mathrm{load}_e(f) \le z\,u_e, & \forall e \in E.
\end{cases}
$$

Khi đó $z^{\star}$ là mức sử dụng của link đầy nhất ở lời giải tốt nhất. **$\rho$ là giá trị ta muốn $z^{\star}$ đạt được.** (Đây là cách đo của REPETITA; cách đo cụ thể ghi trong bản đề xuất.)

### 3.3 Cách hiệu chuẩn

Nếu nhân mọi lưu lượng $d_k$ lên $s$ lần thì $z^{\star}$ cũng nhân lên đúng $s$ lần (bài toán tuyến tính). Nên chỉ cần giải LP **một lần** với lưu lượng hiện có để được $z^{\star}_0$, rồi nhân mọi lưu lượng với

$$
s \;=\; \frac{\rho}{z^{\star}_0}, \qquad d_k \;\leftarrow\; s\,d_k .
$$

**Ví dụ.** Mọi link có dung lượng 100. LP cho thấy với lưu lượng hiện tại, link đầy nhất dùng 25, tức $z^{\star}_0 = 0{,}25$. Muốn $\rho = 0{,}8$ thì nhân mọi lưu lượng với $s = 0{,}8 / 0{,}25 = 3{,}2$. Sau đó, ở lời giải tách luồng tốt nhất, link đầy nhất dùng đúng 80.

### 3.4 Ý nghĩa các mức

Các mức quét đã chốt cho bài động: $\rho \in \{0{,}4;\ 0{,}6;\ 0{,}8\}$, mức chính $0{,}4$ (xem mục 2). Bảng dưới là số đo MILP trước đó ở các mức tĩnh $0{,}6 / 0{,}8 / 0{,}95$; $0{,}4$ chưa đo MILP.

| $\rho$ | Hình dung | Đã đo (4 mạng SNDlib, 20 lộ trình/luồng, MILP 20 giây, một seed) |
|---|---|---|
| $0{,}6$ | Còn nhiều chỗ trống | Chưa đo |
| $0{,}8$ | Chặt vừa | MILP tối ưu trong 1,4–18,9 giây ở 3/4 mạng; mạng còn lại (`ta2`) hết giờ khi giữ nguyên tỉ lệ luồng |
| $0{,}95$ | Sắp kẹt | MILP hết giờ ở 3/4 mạng khi giữ nguyên tỉ lệ luồng, nhưng lời giải tìm được cách cận LP chỉ $\le 0{,}32\%$ |

### 3.5 Lưu ý quan trọng

- $\rho$ mô tả mạng ở **thời điểm đầu**. Sau các sự kiện dung lượng giảm và luồng dồn vào ít link còn lại nên mức đầy thực tế tăng rất nhanh. **Đã đo (2026-10-25, bộ sinh cũ chưa có quy tắc chặn, 4 mạng SNDlib):** mức đầy trung vị sau 10 sự kiện nhẹ / vừa / nặng là $3{,}7$ / $14$ / $255$ ở $\rho = 0{,}6$ và $1{,}8$ / $9{,}8$ / $188$ ở $\rho = 0{,}4$ (xem `docs/events/EVENTS_GENERATION.md` mục 7.1). Ước tính thô trước đây ($0{,}81$ / $0{,}94$ / $1{,}15$, giả sử dung lượng mất đều) **quá lạc quan** vì sự kiện cố ý nhắm vào link đông nhất.
- Vì vậy bộ sinh có quy tắc chặn (sự kiện làm mạng không chở nổi hết lưu lượng bị từ chối) và $\rho$ càng cao thì kịch bản càng ngắn: số sự kiện thực tế trung vị (nhẹ / vừa / nặng) là $10 / 6 / 4$ ở $\rho = 0{,}4$, $10 / 5 / 2$ ở $0{,}6$, $6 / 4 / 1$ ở $0{,}8$.
- $\rho \ge 1$ ở thời điểm đầu nghĩa là không chở hết được cả khi tách luồng; không nên dùng.
- Các luồng giữ đúng tỉ lệ của dữ liệu gốc, nên tăng $\rho$ cũng làm luồng lớn nhất to hơn theo. Luồng lớn hơn mọi link không có đường đi trọn vẹn, bị bỏ và chịu phạt như luồng mất đường sau sự kiện (hệ số $M$ ở mục 4).
- Vì tính $\rho$ bằng LP theo từng cạnh, cách đo không phụ thuộc vào biểu diễn đường đi (danh sách Yen hay mô hình theo cạnh). Điều này quan trọng vì biểu diễn đường đi chưa chốt.

## 4. Bảng siêu tham số

| Tham số | Nghĩa đơn giản | Hiện tại | Cách chọn | Giá trị đề xuất và lý do | Trạng thái |
|---|---|---|---|---|---|
| `area_km` | Cạnh vùng thảm họa (km) | $10$ | Cố định | Giữ $10$. Đổi số này nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. $10\times10$ km $=100$ km², cùng bậc với vùng thảm họa 869 km² trong Ni et al. (2026). | Đề xuất |
| `cost_scale` ($\kappa$) | Đơn giá theo khoảng cách bình phương | $1$ | Cố định | Giữ $1$, cùng lý do. Hệ quả: $\lambda$ phải tính theo đơn vị chi phí (vd. một nửa chi phí trung bình của một luồng). | Đề xuất |
| `cost_epsilon` ($\varepsilon$) | Chi phí cộng thêm cho mọi link, để link giữa hai nút trùng vị trí không miễn phí | $10^{-6}$ | Cố định | Giữ $10^{-6}$: đủ nhỏ để không đổi thứ hạng đường đi ở link có chiều dài thật, đủ lớn để chi phí luôn dương. Đặt trong `configs/uav.yaml` (trước đây viết cứng trong code). | Đã chốt (R4-a) |
| $\rho$ | Mức tải: link đầy nhất dùng bao nhiêu % dung lượng ở lời giải LP | cách đặt tải cũ (tải trung bình $0{,}3$) | Tự hiệu chuẩn + quét | Quét $0{,}4 / 0{,}6 / 0{,}8$, mức chính $0{,}4$ ($0{,}95$ chỉ cho Pha 1). Đã đo: tải thấp quá dễ, tải cao làm MILP hết giờ. REPETITA dùng $0{,}9$. Chi tiết: mục 3 | Đã chốt |
| `num_demands` ($K$) | Số luồng | tất cả | Tự hiệu chuẩn | Được điều chỉnh để đạt $\rho$; không chọn tay. | Đề xuất |
| `k_paths` ($K$) | Số lộ trình Yen mỗi luồng (`configs/candidates.yaml`) | $10$ | Cố định + quét | Giữ $10$; quét $5 / 10 / 20$ ở phần độ nhạy. Đo cũ: $k=10$ kém $k=30$ tới $39\%$ ở `germany50` tải $0{,}8$. | Đã chốt (D2) |
| `inject_old_path` | Thêm đường cũ vào tập đường nếu còn hợp lệ | `true` | Cố định | Để lời giải cũ luôn biểu diễn được; tập đường không phụ thuộc thuật toán. | Đã chốt (D2) |
| `n_events` ($T$) | Số sự cố tối đa trong một kịch bản | $10$ | Theo dự án | $10$, dừng sớm nếu mạng hết sự kiện an toàn. | Đã chốt (U4) |
| Hệ số nghẽn ($\beta$) | Đường nghẽn còn bao nhiêu % | nhẹ $0{,}6$–$0{,}8$; vừa $0{,}5$–$0{,}7$; nặng $0{,}4$–$0{,}6$ | Theo mức | Đã nới thêm $0{,}1$ cho cả ba mức (2026-10-27; trước đây $0{,}5$–$0{,}7$ / $0{,}4$–$0{,}6$ / $0{,}3$–$0{,}5$, tức $0{,}3$–$0{,}7$ theo yêu cầu dự án) vì kịch bản quá ngắn trên mạng nhỏ. Hợp cả ba mức là $0{,}4$–$0{,}8$. Đặt trong `configs/events.yaml`. | Đã chốt (2026-10-27) |
| Mức nhẹ / vừa / nặng | Độ mạnh của kịch bản | 3 mức | Theo dự án | Giữ 3 mức. Nên định nghĩa theo kết quả: đo được dung lượng mất sau 10 sự kiện khoảng $26\%$ / $36\%$ / $48\%$. Ni et al. dùng tỉ lệ hỏng $30$–$70\%$. | Đề xuất |
| `flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac` | Mỗi sự kiện bốc trong top bao nhiêu % ứng viên an toàn xếp theo tải LP (đứt: cạnh theo khối lượng; nghẽn: cạnh theo độ đầy; tự ngắt: UAV trung chuyển theo khối lượng đi qua) | đứt cạnh $0{,}5$; nghẽn $0{,}5$; tự ngắt $0{,}25$ | Quét | Đã nâng đứt cạnh và nghẽn từ $0{,}25$ lên $0{,}5$ (2026-10-27) vì $0{,}25$ làm kịch bản quá ngắn trên mạng nhỏ. Tự ngắt giữ $0{,}25$: đổi sang $0{,}5$ gần như không khác vì chỉ 5/26 mạng có UAV trung chuyển và mỗi mạng chỉ có 3–33 cái. Nâng lên $1{,}0$ thì sự kiện gần như vô hại. Quét $0{,}1 / 0{,}25 / 0{,}5$ trong phần độ nhạy. Đã cài đặt (không chọn cầu, không tăng số mảnh). | Đã chốt giá trị mặc định; quét còn mở |
| `max_tries` | Số lần bốc lại tối đa cho mỗi loại sự kiện khi quy tắc chặn từ chối (đặt trong `configs/events.yaml`) | $5$ | Cố định | Giữ $5$ (đo thử 10 seed trên `abilene`, `polska`, `germany50`: từ 4 trở lên số sự kiện gần như không tăng, ít hơn 4 thì kịch bản dừng sớm nhiều hơn). Mỗi lần thử tốn một lần giải LP Min-Cost (kể cả lần bị từ chối), nên một kịch bản tốn từ $T+1$ đến $1+3\,T\times$`max_tries` lần giải (ba loại, mỗi loại tối đa `max_tries` lần mỗi lượt). Nhỏ quá: kịch bản dừng sớm nhiều hơn và tỷ lệ các loại sự kiện lệch xa trọng số. Lớn quá: sinh kịch bản lâu hơn. Chỉ ảnh hưởng bước sinh kịch bản (chạy một lần, `make_scenarios.py`), không ảnh hưởng thuật toán. Hết `max_tries` lần mà vẫn bị từ chối thì thử loại sự kiện tiếp theo của cùng lượt; hết cả ba loại thì kịch bản dừng. Lần bốc trùng hệt lần trước bị bỏ qua (không giải LP nhưng vẫn mất một lượt thử). Chi tiết: `EVENTS_GENERATION.md` mục 5.1. | Đề xuất |
| Hệ số phạt bỏ luồng ($M$) | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | $10\times$ | Quét | Kiểm tra kết quả không đổi khi lên $100\times$. Chưa chạy kiểm tra này. | Đề xuất |
| $\lambda$ | Phạt mỗi lần đổi đường | $0$ ở Pha 1 | Quét | Sau Pha 1: $0{,}1 / 0{,}5 / 1 / 2$ lần chi phí trung bình của một luồng. | Đề xuất |

### Tham số MILP (`configs/milp.yaml`)

| Tham số | Nghĩa | Hiện tại | Cách chọn | Ghi chú |
|---|---|---|---|---|
| `time_limit` | Ngân sách thời gian tổng (giây): dựng tập đường + dựng mô hình + HiGHS | $30$ | Theo dự án | Hết giờ mà chưa có nghiệm thì dùng greedy (`meta["fallback"]`). |
| `mip_rel_gap` | Khoảng cách tương đối HiGHS dừng và coi là tối ưu | $10^{-4}$ | Cố định | Mặc định của HiGHS; "tối ưu" của MILP nghĩa là trong khoảng này và trong tập đường chung. |
| `fit_tol` | Biên an toàn dung lượng: vế phải $u_e(1-\text{fit\_tol})$ | $10^{-9}$ | Cố định | Cùng ý nghĩa với `fit_tol` của greedy. |

### Tham số B4 (`configs/milp_old.yaml`)

| Tham số | Nghĩa | Hiện tại | Cách chọn | Ghi chú |
|---|---|---|---|---|
| `mode` | `fix`: giữ đường cũ hợp lệ, giải phần còn lại; `churn`: giải lại tất cả với $\lambda\cdot$churn | `fix` | Ablation | Hai chế độ là hai baseline riêng; thí nghiệm chạy cả hai. |
| $\lambda$ | Phạt mỗi luồng đổi đường (`params.lam`, không phải khóa của file này) | $0$ | Quét | Chỉ chế độ `churn` dùng. Đề xuất quét $0{,}1 / 0{,}5 / 1 / 2$ lần cost trung bình một luồng (mục $\lambda$ ở bảng trên). |
| `time_limit`, `mip_rel_gap`, `fit_tol` | Dùng chung `configs/milp.yaml` | | | |

### Tham số thuật toán (baseline B1, B3)

Giá trị khởi đầu của tôi, **chưa chỉnh và chưa duyệt** (số đo thử ở `DECISION_LOG.md` mục 6 cho thấy ngân sách GA hiện quá nhỏ cho $K$ lớn). Nằm trong `configs/greedy.yaml`, `configs/ga.yaml`.

| Tham số | Nghĩa | Hiện tại | Cách chọn | Ghi chú |
|---|---|---|---|---|
| `fit_tol` (greedy, repair) | Biên an toàn: đường chỉ nhận nếu `tải + d <= dung lượng·(1 − fit_tol)` | $10^{-9}$ | Cố định | Chống lệch làm tròn với phép kiểm `overload == 0` của `evaluate`; luồng vừa khít dung lượng bị từ chối. Repair-only (B2) dùng chung giá trị này cho việc đặt luồng mới; ngưỡng đuổi luồng của B2 là chính dung lượng. |
| `evict_rule` (repair, `configs/repair.yaml`) | Luồng nào bị đuổi khỏi cạnh quá tải: `largest`, `smallest_sufficient`, `most_edges`, `most_edges_sufficient` | `largest` | Đã đo, ablation | So trên 84 kịch bản (`DECISION_LOG.md` mục 11): không luật nào khác biệt có ý nghĩa thống kê; giữ `largest`. B4 chế độ `fix` dùng cùng luật. |
| `pop_size` | Kích thước quần thể | $50$ | Quét | Cùng ngân sách số lần fitness thì quần thể lớn = ít thế hệ. |
| `n_elite` | Số cá thể giữ nguyên | $2$ | Cố định | |
| `tournament` | Cỡ giải đấu chọn bố mẹ | $3$ | Cố định | |
| `crossover_prob` | Xác suất lai đều | $0{,}9$ | Cố định | Không lai thì con sao chép bố mẹ A. |
| `mutation_genes` | Số gen đột biến kỳ vọng mỗi con (xác suất mỗi gen $=$ giá trị này $/K$) | $2$ | Quét | Tỉ lệ theo $K$ để các mạng khác cỡ so sánh được. |
| `cheap_bias` | Tham số hình học $p$ khi bốc chỉ số đường (cao = lệch về đường rẻ) | $0{,}5$ | Quét | |
| `mutation_drop_prob` | Xác suất gen đột biến chọn bỏ luồng | $0{,}02$ | Cố định | |
| `seed_greedy` | Đưa lời giải greedy vào quần thể đầu | `true` | Ablation | Tắt để xem GA thuần túy. |
| `max_evals` | Ngân sách số lần fitness | $5000$ | Theo dự án (cùng ngân sách) | Phải bằng nhau giữa các thuật toán tiến hóa khi so sánh. |
| `time_limit` | Ngân sách thời gian (giây), gồm dựng tập đường | $30$ | Theo dự án | |

## 5. Quy trình chốt các mức (sau khi duyệt)

1. **Thử nhỏ (pilot):** với 5–6 mạng đại diện và mỗi mức $\rho$, đo khoảng cách LP–MILP và thời gian MILP.
2. **Gắn nhãn dễ / vừa / khó:** khoảng cách gần $0\%$ là dễ, khoảng $1\%$ là vừa, vài $\%$ hoặc MILP hết giờ là khó.
3. **Ghi các mức vào `configs/*.yaml`.**
4. **Báo cáo kết quả theo từng mức**, không chọn một mức duy nhất.

## 6. Số liệu đã đo làm căn cứ

Tất cả đo trên SNDlib bằng code của repo, seed 0, trừ khi ghi khác. Script nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`. Số đo về dữ liệu thô và sự kiện nằm ở `DATASETS_TO_UAV.md` mục 8.

- **Độ lớn luồng sau khi co theo cách đặt tải cũ (tải trung bình $0{,}3$):** luồng điển hình bằng $0{,}57\%$ link trung vị; phân vị 90 là $1{,}9\%$; luồng lớn nhất (trung vị các mạng) là $15{,}7\%$; chỉ 5/26 mạng có luồng lớn nhất từ $25\%$ link trở lên.
- **Độ khó ở $0{,}3$:** 8/25 mạng (trừ `brain`) không bị quá tải khi đi đường rẻ nhất. 17/25 mạng còn lại cần tối ưu nhưng MILP (HiGHS, giới hạn 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong $0{,}0$–$3{,}4$ giây; khoảng cách so với cận LP từ $0\%$ đến $1{,}6\%$.
- **Độ khó ở $0{,}8$ (4 mạng):** MILP hết 60 giây vẫn chưa chứng minh được tối ưu; lời giải tốt nhất cách cận LP $\le 1{,}14\%$.
- **Số lộ trình $k$:** ở tải đông, $k=10$ kém $k=30$ tới $39\%$ (`germany50`, tải $0{,}8$; phần chênh gồm cả phạt bỏ luồng, chưa tách riêng).

## 7. Giới hạn và điều chưa kiểm chứng

- Mọi phép đo chạy một seed và trong phạm vi 10 lộ trình mỗi luồng.
- Mức $\rho$ đã đo trên kịch bản sau sự kiện chỉ với 4 mạng SNDlib và 10 seed (mục 3.5); chưa đo trên REPETITA và chưa đo MILP ở $\rho = 0{,}4$.
- Hệ số phạt bỏ luồng $10\times \to 100\times$ chưa kiểm tra.
