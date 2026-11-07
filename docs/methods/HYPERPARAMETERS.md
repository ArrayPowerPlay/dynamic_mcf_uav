# Siêu tham số

Tài liệu này liệt kê mọi con số ta phải tự đặt trước khi chạy thí nghiệm, chia thành ba nhóm, và nêu cách chọn từng nhóm. Cột "Trạng thái" ghi **Đã chốt** (đã thống nhất) hoặc **Đề xuất** (chờ duyệt). Cách chuyển dataset thành mạng UAV nằm ở `docs/datasets/UAV_MODEL.md` (và `DATA_PREPARATION.md` cho phần xử lý dữ liệu); cách sinh sự kiện nằm ở `docs/events/EVENTS_GENERATION.md`.

Mọi giá trị nằm trong `configs/*.yaml`, không viết cứng trong code (theo `CLAUDE.md`).

## 1. Ba nhóm tham số

Hình dung một cuộc thi nấu ăn. Ban tổ chức ra **đề thi** (nguyên liệu, độ khó) và **luật thi** (mọi đội nấu bao lâu, dùng bếp nào). Mỗi đội có **công thức riêng**. Chỉ công thức là thứ được phép chỉnh cho ngon hơn; chỉnh đề thi để đội mình thắng là gian lận.

| Nhóm | Gồm | Có chỉnh để thuật toán tốt hơn không? |
|---|---|---|
| **A. Đề bài** | Tham số dựng instance, kịch bản sự kiện và hàm mục tiêu | **Không.** Cố định có lý do; một vài tham số được quét để làm phân tích độ nhạy |
| **B. Luật thi chung** | Tập đường ứng viên, ngân sách, dung sai số học. Giống hệt nhau cho mọi thuật toán | **Không.** Cố định chung |
| **C. Thuật toán** | Tham số riêng của từng thuật toán (GA, repair, ...) | **Có.** Chỉ nhóm này được chỉnh, theo quy trình ở mục 5 |

Các cách chọn dùng trong bảng:

| Cách chọn | Ý nghĩa |
|---|---|
| **Cố định** | Chọn một giá trị hợp lý, ghi lý do |
| **Hiệu chuẩn** | Không chọn trực tiếp con số mà chọn *mục tiêu*, để code tìm con số đạt mục tiêu (chỉ có $\rho$) |
| **Độ nhạy** | Không có "giá trị đúng". Chạy vài mức, **mỗi lần đổi một tham số** quanh mặc định (không quét tổ hợp), báo cáo kết quả theo từng mức |
| **Chỉnh** | Chọn giá trị tốt nhất trên tập chỉnh (mục 5). Chỉ dùng cho nhóm C |
| **Ablation** | Bật/tắt một thành phần để xem nó đóng góp bao nhiêu |
| **Theo dự án** | Đề bài hoặc `CLAUDE.md` đã quy định |

## 2. Nhóm A: Đề bài

| Tham số | Nghĩa đơn giản | Giá trị | Cách chọn | Lý do | Trạng thái |
|---|---|---|---|---|---|
| `area_km` (`uav.yaml`) | Cạnh vùng thảm họa (km) | $10$ | Cố định | Đổi số này nhân mọi chi phí với cùng một hệ số, không đổi thứ hạng thuật toán. $100$ km² cùng bậc với vùng 869 km² trong Ni et al. (2026) | Đã chốt (2026-11-05) |
| `cost_scale` $\kappa$ (`uav.yaml`) | Đơn giá theo bình phương khoảng cách | $1$ | Cố định | Cùng lý do. Hệ quả: $\lambda$ phải tính theo đơn vị chi phí | Đã chốt (2026-11-05) |
| `cost_epsilon` $\varepsilon$ (`uav.yaml`) | Chi phí cộng thêm cho mọi link, để link giữa hai nút trùng vị trí không miễn phí | $10^{-6}$ | Cố định | Đủ nhỏ để không đổi thứ hạng đường đi, đủ lớn để chi phí luôn dương | Đã chốt |
| $\rho$ `rho` (`uav.yaml`) | Mức tải ban đầu (mục 2.1) | $0{,}4$ | Hiệu chuẩn + độ nhạy | Mức chính $0{,}4$; độ nhạy $0{,}6$ và $0{,}8$; $0{,}95$ chỉ cho Pha 1 (bài tĩnh) | Đã chốt |
| `demand_scale` (`uav.yaml`) | Hệ số nhân lưu lượng đặt tay, thay cho $\rho$ | `null` | Cố định | `null` = dùng $\rho$. Chỉ để gỡ lỗi, không dùng trong thí nghiệm | Đã chốt (2026-11-05) |
| `num_demands` (`uav.yaml`) | Số luồng giữ lại | `null` (tất cả) | Cố định | Giữ mọi luồng của dữ liệu gốc | Đã chốt |
| `n_events` $T$ (`events.yaml`) | Số sự kiện tối đa trong một kịch bản | $10$ | Theo dự án | Dừng sớm khi mạng hết sự kiện an toàn; báo cáo số sự kiện thực tế | Đã chốt |
| Mức nhẹ / vừa / nặng (`events.yaml`) | Độ mạnh của kịch bản: trọng số ba loại sự kiện, số cạnh bị tác động, $\beta$ | 3 mức | Theo dự án | Thí nghiệm chính chạy cả ba mức | Đã chốt |
| Hệ số nghẽn $\beta$ `congestion_factor` | Link nghẽn còn bao nhiêu % dung lượng | nhẹ $0{,}6$–$0{,}8$; vừa $0{,}5$–$0{,}7$; nặng $0{,}4$–$0{,}6$ | Cố định theo mức | Số sự kiện thực tế đo được ở `EVENTS_GENERATION.md` mục 7.1 | Đã chốt |
| `flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac` | Mỗi sự kiện bốc trong top bao nhiêu % đối tượng an toàn, xếp theo tải LP | $0{,}5$ / $0{,}5$ / $0{,}25$ | Cố định | Đã đo (`EVENTS_GENERATION.md` mục 7.1). Đây là chi tiết của bộ sinh sự kiện, không phải câu hỏi nghiên cứu, nên không quét | Tạm chốt (2026-11-04) |
| `max_tries` (`events.yaml`) | Số lần bốc lại mỗi loại sự kiện khi quy tắc chặn từ chối | $5$ | Cố định | Chỉ ảnh hưởng bước sinh kịch bản (chạy một lần), không ảnh hưởng thuật toán. Nhỏ quá thì kịch bản dừng sớm hơn; lớn quá thì sinh kịch bản lâu hơn | Đã chốt (2026-11-05) |
| `feasibility_guard` (`events.yaml`) | Từ chối sự kiện làm mạng không chở nổi hết lưu lượng | `true` | Cố định | `EVENTS_GENERATION.md` mục 5.1 | Đã chốt |
| Hệ số phạt bỏ luồng $M$ `penalty_factor` | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | $10\times$ | Cố định + một lần kiểm tra | Kiểm tra một lần là kết luận không đổi khi lên $100\times$ (chưa chạy) | Đã chốt (2026-11-05); còn kiểm tra V3 |
| $\lambda$ `params.lam` | Phạt mỗi luồng bị đổi đường | $0$ ở Pha 1; Pha 2 mặc định $1\times\bar c$ | Độ nhạy | $\bar c$ = chi phí trung bình một luồng = tổng chi phí định tuyến của lời giải ban đầu ($t=0$) chia cho số luồng được chở, tính một lần cho mỗi kịch bản. Phạt cố định mỗi lần đổi, không nhân theo lưu lượng, như Lamothe et al. (2023). Độ nhạy Pha 2: $0 / 0{,}1 / 0{,}5 / 1 / 2$ lần $\bar c$. Lý do chọn $1\times$: `DECISION_LOG.md` mục 17 | Đã chốt (2026-11-05) |

### 2.1 $\rho$: mức tải

**Để làm gì.** Dữ liệu thô không cho biết bài toán khó đến đâu: cùng một bản đồ, lưu lượng nhân lên thì bài khó hẳn. $\rho$ là nút điều chỉnh độ khó đó, và là nút duy nhất của lưu lượng. Các luồng giữ đúng tỉ lệ của dữ liệu gốc; chỉ nhân cả ma trận với một hệ số.

**Định nghĩa.** Xét bài toán **cho phép tách luồng**, tìm cách định tuyến $f$ để link đầy nhất đầy ít nhất (LP Min-Max Utilization):

$$
z^{\star} \;=\; \min_{f,\,z}\; z
\qquad \text{với} \qquad
\begin{cases}
\text{mọi luồng } k \text{ được chở hết (đủ } d_k\text{)}, \\[2pt]
\mathrm{load}_e(f) \le z\,u_e, & \forall e \in E.
\end{cases}
$$

$z^{\star}$ là mức đầy của link đầy nhất ở lời giải tốt nhất. **$\rho$ là giá trị ta muốn $z^{\star}$ đạt.** REPETITA đo độ tải theo cùng cách.

LP này **chỉ dùng để hiệu chuẩn $\rho$**. Nó khác LP Min-Cost (cực tiểu tổng chi phí khi cho tách luồng), là LP dùng làm cận dưới chi phí và trong quy tắc chặn sự kiện:

| | LP Min-Max Utilization | LP Min-Cost |
|---|---|---|
| Cực tiểu | $z$ (độ đầy của link đầy nhất) | Tổng chi phí (cộng phạt bỏ luồng, phạt quá tải) |
| Dùng để | Hiệu chuẩn $\rho$ | Cận dưới chi phí; quy tắc chặn sự kiện |

**Cách hiệu chuẩn** (`calibrate_demands` trong `src/core/uav.py`). Nhân mọi $d_k$ lên $s$ lần thì $z^{\star}$ cũng nhân $s$ lần (bài toán tuyến tính). Nên chỉ cần giải LP một lần để được $z^{\star}_0$, rồi đặt

$$
s \;=\; \frac{\rho}{z^{\star}_0}, \qquad d_k \;\leftarrow\; s\,d_k .
$$

Ví dụ: LP cho thấy link đầy nhất dùng 25% dung lượng ($z^{\star}_0 = 0{,}25$). Muốn $\rho = 0{,}4$ thì nhân mọi lưu lượng với $s = 0{,}4/0{,}25 = 1{,}6$.

$\rho$ được áp dụng một lần khi dựng instance; thuật toán không đổi nó khi chạy. Vì đo bằng LP theo từng cạnh, $\rho$ không phụ thuộc biểu diễn đường đi.

**Lưu ý.**
- $\rho$ chỉ mô tả mạng **ở thời điểm đầu**. Sự kiện cố ý nhắm vào link đông nhất, nên sau vài sự kiện mạng gần bão hòa ($z^{\star}_T$ thường trên $0{,}9$ ở mức vừa và nặng, `EVENTS_GENERATION.md` mục 7.1).
- $\rho$ càng cao thì kịch bản càng ngắn, vì quy tắc chặn từ chối sớm hơn. Đó là lý do mức chính của bài động là $0{,}4$ và $0{,}95$ chỉ dùng cho bài tĩnh.
- $\rho \ge 1$ nghĩa là ngay lúc đầu đã không chở hết được, kể cả khi tách luồng; không dùng.
- Luồng giữ tỉ lệ gốc nên một luồng có thể lớn hơn mọi link; khi đó nó bị bỏ và chịu phạt $M$.

## 3. Nhóm B: Luật thi chung

Các tham số này giống hệt nhau cho mọi thuật toán được so sánh, và phải chốt **trước** khi chỉnh nhóm C (giá trị tốt nhất của nhóm C phụ thuộc vào ngân sách).

| Tham số | Nghĩa | Giá trị | Lý do | Trạng thái |
|---|---|---|---|---|
| `k_paths` (`candidates.yaml`) | Số đường Yen rẻ nhất mỗi luồng | $10$ | Quyết định D2. Độ nhạy: $5 / 10 / 20$ | Đã chốt |
| `inject_old_path` (`candidates.yaml`) | Thêm đường cũ vào tập đường nếu còn hợp lệ | `true` | Lời giải cũ luôn biểu diễn được; tập đường không phụ thuộc thuật toán (D2) | Đã chốt |
| Ngân sách mỗi sự kiện: `time_limit` (`milp.yaml`, `ga.yaml`) | Thời gian tối đa (giây), tính cả dựng tập đường | $30$ | Mọi thuật toán cùng giới hạn | **Chưa chốt** |
| Ngân sách mỗi sự kiện: `max_evals` (`ga.yaml`) | Số lần gọi fitness tối đa | $5000$ | Mọi thuật toán tiến hóa cùng giá trị. Có thể quá ít khi có nhiều luồng (mỗi lần fitness tốn thời gian tỉ lệ với số luồng); chưa đo ở code hiện tại | **Chưa chốt** |
| `mip_rel_gap` (`milp.yaml`) | Khoảng cách tương đối để HiGHS dừng và coi là tối ưu | $10^{-4}$ | Mặc định của HiGHS. "Tối ưu" của MILP là tối ưu trong tập đường chung | Đã chốt |
| `fit_tol` (`greedy.yaml`, `milp.yaml`) | Biên an toàn: một đường chỉ được nhận nếu `tải + d <= dung lượng·(1 − fit_tol)` | $10^{-9}$ | Chống sai số làm tròn so với phép kiểm `overload == 0` của `evaluate`. B2 dùng cùng giá trị khi đặt luồng mới | Đã chốt |

## 4. Nhóm C: Tham số thuật toán

| Thuật toán | Tham số | Nghĩa | Giá trị | Cách chọn | Trạng thái |
|---|---|---|---|---|---|
| B2 repair (`repair.yaml`) | `evict_rule` | Luồng nào bị đuổi khỏi cạnh quá tải | `largest` | Bản so bốn luật chạy ở cấu hình sự kiện cũ nên đã xóa; cần đo lại (`TASKS.md` V12). B4 `fix` dùng cùng luật | Chờ đo lại |
| B4 (`milp_old.yaml`) | `mode` | `fix`: giữ đường cũ hợp lệ, giải phần còn lại; `churn`: giải lại tất cả với $\lambda\cdot$churn | `fix` | Ablation: hai chế độ là hai baseline riêng, thí nghiệm chạy cả hai | Đã chốt |
| B3 GA (`ga.yaml`) | `pop_size` | Kích thước quần thể | $50$ | **Chỉnh** | Đề xuất |
| | `mutation_genes` | Số gen đột biến kỳ vọng mỗi con (xác suất mỗi gen $=$ giá trị này $/K$) | $2$ | **Chỉnh** | Đề xuất |
| | `cheap_bias` | Tham số hình học $p$ khi bốc chỉ số đường (cao = ưu tiên đường rẻ) | $0{,}5$ | **Chỉnh** (tùy chọn) | Đề xuất |
| | `n_elite` | Số cá thể tốt nhất giữ nguyên | $2$ | Cố định (giá trị quen dùng) | Đã chốt (2026-11-05) |
| | `tournament` | Cỡ giải đấu chọn bố mẹ | $3$ | Cố định (giá trị quen dùng) | Đã chốt (2026-11-05) |
| | `crossover_prob` | Xác suất lai đều | $0{,}9$ | Cố định (giá trị quen dùng) | Đã chốt (2026-11-05) |
| | `mutation_drop_prob` | Xác suất gen đột biến chọn bỏ luồng | $0{,}02$ | Cố định | Đã chốt (2026-11-05) |
| | `seed_greedy` | Đưa lời giải greedy vào quần thể đầu | `true` | Ablation | Đã chốt |
| WIR-GA | (chưa có) | Tham số riêng của thuật toán đề xuất | | Chỉnh theo mục 5.3 | |

Greedy (B1) và MILP không có tham số thuộc nhóm C.

## 5. Quy trình chỉnh nhóm C

### 5.1 Tách theo mạng (đã chốt 2026-11-04)

Chia các mạng thành hai tập **không trùng nhau**:

- **Tập chỉnh** (vai trò "val"): dùng để chọn tham số nhóm C, **và** để chạy phân tích độ nhạy (mục 6) và ablation (chốt gộp chung 2026-11-05, `DECISION_LOG.md` mục 25). Kết quả trên tập này **không** vào bảng kết quả chính (để ở phụ lục hoặc mục phân tích).
- **Tập test**: chỉ dùng để báo cáo kết quả chính. Không được nhìn vào tập này khi chọn tham số hay khi quyết định giữ/bỏ một thành phần sau ablation.

Không cần tập "train" như khi huấn luyện mô hình AI: GA không học trọng số, nên việc chỉnh tham số đã gánh vai trò của cả train lẫn val.

Tách theo **mạng** (không phải theo seed) nghĩa là các mạng ở tập test **chưa từng xuất hiện** khi chỉnh. Nếu thuật toán vẫn tốt trên những mạng này thì tham số đã chọn không chỉ "hợp" với vài bản đồ quen thuộc.

**Tập chỉnh (Chốt 2026-11-05, 12 mạng = 7 SNDlib + 5 Topology Zoo).** Phần SNDlib là các mạng ta đã nhìn kết quả khi ra quyết định thiết kế: 6 mạng dùng để so luật đuổi của B2 (`DECISION_LOG.md` mục 11) và các mạng dùng khi đo thử GA, MILP (`abilene`, `germany50`, `ta2`; mục 8). Đưa chúng vào tập chỉnh giữ cho tập test hoàn toàn "chưa bị nhìn":

| Cỡ (số luồng $K$) | Tập chỉnh | Tập test |
|---|---|---|
| Nhỏ ($K < 200$) | `polska` (66), `abilene` (132) | `di-yuan` (22), `pdh` (24), `sun` (67), `dfn-bwin` (90), `nobel-us` (91), `dfn-gwin` (110), `nobel-germany` (121) |
| Vừa ($200 \le K < 1000$) | `france` (300), `nobel-eu` (378), `geant` (462), `germany50` (662) | `atlanta` (210), `newyork` (240), `ta1` (396), `india35` (595), `janos-us` (650), `norway` (702), `pioro40` (780) |
| Lớn ($K \ge 1000$) | `ta2` (1869) | `cost266` (1332), `giul39` (1471), `janos-us-ca` (1482), `zib54` (1501) |

**Phần Topology Zoo (REPETITA).** Trong 65 mạng đã chọn (`data/raw/repetita/SELECTION.json`), 5 mạng vào tập chỉnh: bốc ngẫu nhiên có phân tầng (2 nhỏ, 2 vừa, 1 lớn; `make_rng(0, 6)`, bốc từ danh sách 65 mạng): `Globalcenter#2` (72 luồng), `Telecomserbia#0` (30), `Belnet2010#2` (342), `Sunet#4` (600), `Roedunet#2` (1560). 60 mạng còn lại vào tập test.

| Nguồn | Tập chỉnh | Tập test |
|---|---|---|
| SNDlib | 7 | 18 |
| Topology Zoo | 5 | 60 |
| Tổng | 12 | 78 |

`brain` (14311 luồng) không dùng ở thí nghiệm chính (D8, D22; `DECISION_LOG.md` mục 19, 23); chỉ dùng ở thí nghiệm scalability (D23). Danh sách nằm ở `configs/network_split.yaml`.

**Hệ quả của việc gộp chung.** Tham số GA được chỉnh trên đúng các mạng này, nên con số tuyệt đối ở độ nhạy và ablation hơi lạc quan; cái cần đọc là xu hướng giữa các mức. B3 và WIR-GA dùng cùng tham số (mục 5.3) nên so sánh giữa chúng vẫn công bằng. Kết luận chính (ví dụ "WIR-GA tốt hơn B3") chỉ dựa trên tập test. Hạn chế: `LIMITATIONS.md` E8.

### 5.2 Các bước

1. **Chốt nhóm B trước**, nhất là ngân sách mỗi sự kiện. Tập chỉnh và tập test dùng cùng ngân sách.
2. **Lưới nhỏ:** `pop_size` $\in \{20, 50, 100\}$ × `mutation_genes` $\in \{1, 2, 4\}$ = 9 cấu hình. Nếu chỉnh cả `cheap_bias` $\in \{0{,}3;\ 0{,}5;\ 0{,}7\}$ thì 27 cấu hình. Các tham số khác giữ giá trị ở mục 4.
3. **Chạy** mỗi cấu hình trên tập chỉnh ở mức chính ($\rho = 0{,}4$, mức vừa), 5 seed mỗi mạng.
4. **Chấm điểm** bằng **thứ hạng trung bình**: với mỗi kịch bản, tính khoảng cách trung bình tới cận LP qua các sự kiện, xếp hạng các cấu hình, rồi lấy trung bình hạng trên mọi kịch bản. Dùng hạng chứ không dùng chi phí thô, vì mạng lớn có chi phí lớn hơn hẳn và sẽ lấn át mạng nhỏ.
5. **Chọn** cấu hình có hạng trung bình tốt nhất; nếu hòa, chọn cấu hình gần giá trị hiện tại hơn.
6. **Ghi** giá trị đã chọn vào `configs/ga.yaml`, lưu kết quả thô vào `results/` (không ghi đè). Script chỉnh sẽ nằm trong `scripts/` để chạy lại được bằng một lệnh.

Trước khi chạy lưới đầy đủ, chạy thử một mạng, một seed để đo thời gian thật.

### 5.3 Công bằng giữa B3 và WIR-GA

WIR-GA **dùng lại** tham số GA đã chỉnh cho B3, và chỉ chỉnh thêm tham số riêng của nó (nếu có) theo đúng quy trình 5.2, trên cùng tập chỉnh. Cách này hơi thiệt cho phương pháp đề xuất, nên nếu WIR-GA vẫn thắng thì kết luận càng đáng tin.

## 6. Phân tích độ nhạy

Chạy trên **tập chỉnh** (12 mạng, mục 5.1; gộp chung với ablation), mỗi lần đổi **một** tham số, các tham số khác giữ mặc định:

| Tham số | Các mức | Mặc định |
|---|---|---|
| $\rho$ | $0{,}4 / 0{,}6 / 0{,}8$ | $0{,}4$ |
| $\lambda$ (Pha 2) | $0 / 0{,}1 / 0{,}5 / 1 / 2$ lần chi phí trung bình một luồng | $1$ lần |
| `k_paths` | $5 / 10 / 20$ | $10$ |
| $M$ | $10\times$ và $100\times$ (một lần kiểm tra) | $10\times$ |

## 7. Còn mở

Các việc còn chờ về siêu tham số (ngân sách, danh sách tập chỉnh/test, các giá trị "Đề xuất", $\lambda$, kiểm tra $M$, đo lại `evict_rule`) nằm ở `docs/project/TASKS.md`.
