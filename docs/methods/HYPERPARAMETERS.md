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
| $\rho$ `rho` (`uav.yaml`) | Mức tải ban đầu (mục 2.1) | $0{,}4$ | Hiệu chuẩn + độ nhạy | Mức chính $0{,}4$; độ nhạy $0{,}6$ và $0{,}8$; $0{,}95$ chỉ cho Pha 1 (bài tĩnh); bảng tĩnh Pha 1 đã chạy thực tế ở $0{,}4$ (`configs/static.yaml`), chưa có lượt nào ở $0{,}95$ | Đã chốt |
| `demand_scale` (`uav.yaml`) | Hệ số nhân lưu lượng đặt tay, thay cho $\rho$ | `null` | Cố định | `null` = dùng $\rho$. Chỉ để gỡ lỗi, không dùng trong thí nghiệm | Đã chốt (2026-11-05) |
| `num_demands` (`uav.yaml`) | Số luồng giữ lại | `null` (tất cả) | Cố định | Giữ mọi luồng của dữ liệu gốc | Đã chốt |
| `n_events` $T$ (`events.yaml`) | Số sự kiện tối đa trong một kịch bản | $10$ | Theo dự án | Dừng sớm khi mạng hết sự kiện an toàn; báo cáo số sự kiện thực tế | Đã chốt |
| Mức nhẹ / vừa / nặng (`events.yaml`) | Độ mạnh của kịch bản: trọng số ba loại sự kiện, số cạnh bị tác động, $\beta$ | 3 mức | Theo dự án | Thí nghiệm chính chạy cả ba mức | Đã chốt |
| Hệ số nghẽn $\beta$ `congestion_factor` | Link nghẽn còn bao nhiêu % dung lượng | nhẹ $0{,}6$–$0{,}8$; vừa $0{,}5$–$0{,}7$; nặng $0{,}4$–$0{,}6$ | Cố định theo mức | Số sự kiện thực tế đo được ở `EVENTS_GENERATION.md` mục 7.1 | Đã chốt |
| `flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac` | Mỗi sự kiện bốc trong top bao nhiêu % đối tượng an toàn, xếp theo tải LP | $0{,}5$ / $0{,}5$ / $0{,}25$ | Cố định | Đã đo (`EVENTS_GENERATION.md` mục 7.1). Đây là chi tiết của bộ sinh sự kiện, không phải câu hỏi nghiên cứu, nên không quét | Tạm chốt (2026-11-04) |
| `max_tries` (`events.yaml`) | Số lần bốc lại mỗi loại sự kiện khi quy tắc chặn từ chối | $5$ | Cố định | Chỉ ảnh hưởng bước sinh kịch bản (chạy một lần), không ảnh hưởng thuật toán. Nhỏ quá thì kịch bản dừng sớm hơn; lớn quá thì sinh kịch bản lâu hơn | Đã chốt (2026-11-05) |
| `feasibility_guard` (`events.yaml`) | Từ chối sự kiện làm mạng không chở nổi hết lưu lượng | `true` | Cố định | `EVENTS_GENERATION.md` mục 5.1 | Đã chốt |
| Hệ số phạt bỏ luồng $M$ `penalty_factor` | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | $10\times$ | Cố định, không quét | Không có | Đã chốt (2026-11-05); bỏ bước kiểm tra $100\times$ (2026-11-08) |
| $\lambda$ `params.lam` | Phạt mỗi luồng bị đổi đường | $0$ ở Pha 1; Pha 2 mặc định $1\times\bar c$ | Độ nhạy | $\bar c$ = chi phí trung bình một luồng = tổng chi phí định tuyến của lời giải ban đầu ($t=0$) chia cho số luồng được chở, tính một lần cho mỗi kịch bản. Phạt cố định mỗi lần đổi, không nhân theo lưu lượng, như Lamothe et al. (2023). Độ nhạy Pha 2: $0 / 0{,}5 / 1 / 2$ lần $\bar c$ (khớp `EVAL_METHODS.md` mục 6). Lý do chọn $1\times$: `DECISION_LOG.md` mục 17 | Đã chốt (2026-11-05) |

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
- $\rho$ càng cao thì kịch bản càng ngắn, vì quy tắc chặn từ chối sớm hơn. Đó là lý do mức chính của bài động là $0{,}4$ và $0{,}95$ chỉ dùng cho bài tĩnh (bảng tĩnh đã có vẫn chạy ở $0{,}4$, xem mục 2).
- $\rho \ge 1$ nghĩa là ngay lúc đầu đã không chở hết được, kể cả khi tách luồng; không dùng.
- Luồng giữ tỉ lệ gốc nên một luồng có thể lớn hơn mọi link; khi đó nó bị bỏ và chịu phạt $M$.

## 3. Nhóm B: Luật thi chung

Các tham số này giống hệt nhau cho mọi thuật toán được so sánh, và phải chốt **trước** khi chỉnh nhóm C (giá trị tốt nhất của nhóm C phụ thuộc vào ngân sách).

| Tham số | Nghĩa | Giá trị | Lý do | Trạng thái |
|---|---|---|---|---|
| `k_paths` (`candidates.yaml`) | Số đường Yen rẻ nhất mỗi luồng (phần Yen của tập đường) | $10$ | Quyết định D2; từ D37 tập đường còn thêm đường LP. Độ nhạy: $5 / 10 / 20$ | Đã chốt |
| `inject_old_path` (`candidates.yaml`) | Thêm đường cũ vào tập đường nếu còn hợp lệ | `true` | Lời giải cũ biểu diễn được cho thuật toán dùng nó (B2, B4, B5, WIR-GA); thuật toán giải từ đầu không nhận đường cũ (D2, D32) | Đã chốt |
| `lp_paths` (`candidates.yaml`) | Thêm các đường mà lời giải LP dùng vào tập đường ($\Pi^{+}$ = Yen ∪ LP) | `true` | D37 (chốt 2026-11-17): tập đường chính; `false` = Yen thuần của D2, dùng làm biến thể so sánh | Đã chốt, đã cài |
| `lp_min_flow` (`candidates.yaml`) | Tỉ lệ tối thiểu của lưu lượng LP chở cho cặp (nguồn, đích) mà một đường LP phải chở mới được lấy | $0$ (lấy hết) | Giữ tính chất "nghiệm LP biểu diễn được". Tăng lên chỉ để thu nhỏ tập nếu GA chậm, đổi lại mất tính chất đó | Đã chốt, đã cài |
| Ngân sách mỗi sự kiện: `time_limit` (`experiments.yaml`) | Thời gian tối đa (giây) cho `_solve`, **không** tính dựng tập đường (D24, cột `path_set_time`) | $30$ | Mọi thuật toán cùng giới hạn, cố định cho mọi mạng (`DECISION_LOG.md` mục 39) | Đã chốt (2026-11-14) |
| `fit_tol` (`greedy.yaml`, `milp.yaml`) | Biên an toàn: một đường chỉ được nhận nếu `tải + d <= dung lượng·(1 − fit_tol)` | $10^{-9}$ | Chống sai số làm tròn so với phép kiểm `overload == 0` của `evaluate`. B2 dùng cùng giá trị khi đặt luồng mới | Đã chốt |

## 4. Nhóm C: Tham số thuật toán

| Thuật toán | Tham số | Nghĩa | Giá trị | Cách chọn | Trạng thái |
|---|---|---|---|---|---|
| B2 repair (`repair.yaml`) | `evict_rule` | Luồng nào bị đuổi khỏi cạnh quá tải | `largest` | Đã chốt giữ `largest` (2026-11-09). Bản so bốn luật chạy ở cấu hình sự kiện cũ nên đã xóa; đo lại là việc tùy chọn (`TASKS.md` V12). | Đã chốt, đo lại tùy chọn |
| MILP, B4 (`milp.yaml`) | `mip_rel_gap` | Khoảng cách tương đối để HiGHS dừng và coi là tối ưu | $10^{-4}$ | Cố định (mặc định của HiGHS). Chỉ MILP và B4 dùng, nên thuộc nhóm C. "Tối ưu" của MILP là tối ưu trong tập đường chung | Đã chốt |
| B3 GA, WIR-GA (`ga.yaml`, dùng chung) | `pop_size` | Số cá thể mỗi thế hệ | $100$ | **Đã chỉnh** trong lưới {20, 50, 100} (D11); trước khi chỉnh là 50 | Đã chỉnh (2026-11-24, `DECISION_LOG.md` mục 58) |
| | `n_elite` | Số cá thể tốt nhất chép nguyên sang thế hệ sau | $2$ | Cố định | Đề xuất |
| | `tournament` | Số cá thể bốc ra để chọn một cha/mẹ | $3$ | Cố định | Đề xuất |
| | `crossover_prob` | Xác suất con lai đều từ cha và mẹ (ngược lại chép cha) | $0{,}9$ | Cố định | Đề xuất |
| | `mutation_genes` | Số gen đột biến kỳ vọng mỗi con (tỉ lệ mỗi gen = giá trị / $K$) | $2$ | **Đã chỉnh** trong lưới {1, 2, 4} (D11); giữ 2 | Đã chỉnh (2026-11-24, mục 58) |
| | `cheap_bias` | Tham số phân phối hình học khi rút chỉ số đường (lớn = thiên về đường rẻ hơn) | $0{,}5$ | Cố định (không trong lưới D11) | Đề xuất |
| | `mutation_drop_prob` | Xác suất gen đột biến thành "bỏ luồng" | $0{,}02$ | Cố định | Đề xuất |
| WIR-GA (`wir_ga.yaml`) | `impact_weight`, `memory_frac` | Trọng số đột biến tầng T1, T2; tỉ lệ quần thể lấy từ bộ nhớ | $(16, 4)$; $0{,}6$ | **Đã chỉnh** trong lưới riêng 3 × 3 = 9 cấu hình, sau khi chỉnh B3 (mục 5.3); `memory_frac` 0,3 → 0,6, `impact_weight` giữ $(16, 4)$ (Friedman p = 0,43: các cấu hình không khác nhau có ý nghĩa) | Đã chỉnh (2026-11-25, `DECISION_LOG.md` mục 59) |
| | `hot_util`, `perturb_max`, `immigrant_frac`, `revert_prob` | Cạnh nóng, cỡ nhiễu quanh neo, tỉ lệ ngẫu nhiên, xác suất về đường cũ | $0{,}8$; $8$; $0{,}1$; $0{,}2$ | Cố định | Đề xuất (2026-11-17); chi tiết `WIR_GA.md` mục 6 |
| B5 repair + leo đồi (`repair_ls.yaml`) | `order` | Thứ tự thử luồng trong một vòng: `largest` ($d_k$ giảm dần) hoặc `random` (xáo lại mỗi vòng bằng `self.rng`) | `largest` | **Chỉnh** {`largest`, `random`} trên tập chỉnh theo mục 5.2 (`configs/tuning_repair_ls.yaml`): `largest` hạng trung bình 1,445, `random` 1,555; hai bên không phân biệt được (Wilcoxon p = 0,68), `DECISION_LOG.md` mục 60 | Đã chốt (2026-11-24) |
| | `make_room` | Bật bước nhường chỗ cho luồng đang bị bỏ (đặt vào, đuổi luồng chắn, xếp lại bằng greedy) | `true` | Cố định; `false` = chỉ dời một luồng, dùng để so sánh (`BASELINE.md` mục 7) | Đã chốt (2026-11-23) |
| | `improve_tol` | Chỉ giữ bước làm `objective` giảm hơn `improve_tol` $\cdot \max(1, \lvert\text{objective}\rvert)$ | $10^{-9}$ | Cố định; chống nhiễu làm tròn, bảo đảm dừng | Đề xuất (2026-11-23) |

Greedy (B1) không có tham số thuộc nhóm C. MILP chỉ có `mip_rel_gap` (cố định, không chỉnh).

## 5. Quy trình chỉnh nhóm C

### 5.1 Tách theo mạng (đã chốt 2026-11-04)

Chia các mạng thành ba tập **không trùng nhau** (D10, sửa lại ở D31, 2026-11-08):

- **Tập chỉnh** (thư mục `data/scenarios/rho0.4/tuning/`, 11 mạng): chỉ dùng để chọn tham số nhóm C (mục 5.2, 5.3). Kết quả trên tập này **không** vào bảng kết quả chính.
- **Tập độ nhạy** (thư mục `data/scenarios/rho0.4/sensitivity/` (và `rho0.6/`, `rho0.8/` cho độ nhạy theo ρ), 11 mạng): dùng để chạy phân tích độ nhạy tham số (mục 6) và ablation. Tách khỏi tập chỉnh nên tham số đang được phân tích **chưa từng được chọn** trên các mạng này. Kết quả để ở phụ lục hoặc mục phân tích, không vào bảng chính.
- **Tập test** (68 mạng): chỉ dùng để báo cáo kết quả chính. Không được nhìn vào tập này khi chọn tham số hay khi quyết định giữ/bỏ một thành phần sau ablation. Ngoại lệ đã ghi nhận: ablation lần 2 chạy trên 42 mạng của tập này (`WIR_GA.md` mục 8); tham số đã chốt từ trước và không đổi sau đó.

Không cần tập "train" như khi huấn luyện mô hình AI: GA không học trọng số, nên việc chỉnh tham số đã gánh vai trò của cả train lẫn val.

Tách theo **mạng** (không phải theo seed) nghĩa là các mạng ở tập test **chưa từng xuất hiện** khi chỉnh. Nếu thuật toán vẫn tốt trên những mạng này thì tham số đã chọn không chỉ "hợp" với vài bản đồ quen thuộc.

**Cách tách (D31).** Bước 1: 12 mạng của D10 (7 SNDlib + 5 Zoo) chia đôi theo cỡ, mỗi nửa 2 nhỏ + 3 vừa + 1 lớn. Bước 2: bốc thêm 10 mạng từ tập test cũ bằng `make_rng(0, 9)`, phân tầng (mỗi tập 2 nhỏ + 2 vừa + 1 lớn). Phần SNDlib của D10 là các mạng ta đã nhìn kết quả khi ra quyết định thiết kế (`DECISION_LOG.md` mục 8, 11), nên được đưa ra khỏi tập test.

| Cỡ (số luồng $K$) | Tập chỉnh (11) | Tập độ nhạy (11) |
|---|---|---|
| Nhỏ ($K < 200$) | `polska` (66), `Globalcenter#2` (72), `Sanren#0` (42), `Renam#3` (6) | `abilene` (132), `Telecomserbia#0` (30), `sun` (67), `Epoch#3` (30) |
| Vừa ($200 \le K < 1000$) | `france` (300), `geant` (462), `Belnet2010#2` (342), `Peer1#0` (240), `Rnp#2` (756) | `nobel-eu` (378), `germany50` (662), `Sunet#4` (600), `HurricaneElectric#3` (552), `HiberniaNireland#1` (210) |
| Lớn ($K \ge 1000$) | `ta2` (1869), `Arnes#2` (1122) | `Roedunet#2` (1560), `Cesnet201006#4` (1980) |

| Nguồn | Tập chỉnh | Tập độ nhạy | Tập test |
|---|---|---|---|
| SNDlib | 4 | 4 | 17 |
| Topology Zoo | 7 | 7 | 51 |
| Tổng | 11 | 11 | 68 |

`brain` (14311 luồng) không dùng ở thí nghiệm chính (D8, D22; `DECISION_LOG.md` mục 19, 23); chỉ dùng ở thí nghiệm scalability (D23). Danh sách nằm ở `configs/network_split.yaml`.

**Hệ quả của việc tách.** Độ nhạy và ablation chạy trên mạng chưa dùng để chọn tham số, nên không bị lạc quan vì chọn tham số trên chính chúng. Cái giá: mỗi tập chỉ có 11 mạng (ít hơn 12 mạng dùng chung trước đây), và tập test nhỏ đi còn 68 mạng.

### 5.2 Các bước

1. **Chốt nhóm B trước**, nhất là ngân sách mỗi sự kiện. Tập chỉnh và tập test dùng cùng ngân sách.
2. **Lưới nhỏ:** người cài đặt GA chọn 2–3 tham số GA quan trọng nhất và dựng lưới nhỏ (nên khoảng 9 cấu hình; lưới lớn hơn thì tính lại giờ máy). Các tham số khác giữ giá trị cố định do người cài đặt chốt.
3. **Chạy** mỗi cấu hình trên tập chỉnh ở mức chính ($\rho = 0{,}4$, mức vừa), 5 seed mỗi mạng.
4. **Chấm điểm** bằng **thứ hạng trung bình**: với mỗi kịch bản, tính khoảng cách trung bình tới cận LP qua các sự kiện (từ cột `ratio` của CSV, tức là theo **mục tiêu đầy đủ có phạt churn** λ·churn, đúng thứ thuật toán tối ưu; khác Gap báo cáo ở kết quả cuối vốn không có phần phạt, chốt 2026-11-26, `LIMITATIONS.md` mục E14), xếp hạng các cấu hình, rồi lấy trung bình hạng trên mọi kịch bản. Dùng hạng chứ không dùng chi phí thô, vì mạng lớn có chi phí lớn hơn hẳn và sẽ lấn át mạng nhỏ.
5. **Chọn** cấu hình có hạng trung bình tốt nhất; nếu hòa, chọn cấu hình gần giá trị hiện tại hơn.
6. **Ghi** giá trị đã chọn vào `configs/ga.yaml`, lưu kết quả thô vào `results/` (không ghi đè). Script: `scripts/tune_ga.py` (lưới ở `configs/tuning.yaml`; `--dry-run` in kế hoạch và ngân sách giờ GA, `--workers N` chạy song song, mỗi tiến trình một luồng (`DECISION_LOG.md` mục 38), `--score <run>` chấm lại bằng config đã lưu trong `run_meta.yaml` của lần chạy). Kịch bản thiếu biến thể hoặc thiếu sự kiện không được xếp hạng; không còn kịch bản nào đủ thì báo lỗi. Bảng hạng ghi vào `results/tuning/<run>/summary/`; script không tự sửa `configs/ga.yaml`. Thuật toán khác dùng cùng script với `--config configs/tuning_<thuật toán>.yaml` (khóa `algorithm_config` chỉ file config của thuật toán, dùng cho quy tắc hòa và là nơi chép giá trị thắng); B5: `configs/tuning_repair_ls.yaml`.

**Lưới đã chốt (D11, 2026-11-15):** `pop_size` {20, 50, 100} × `mutation_genes` {1, 2, 4} = 9 cấu hình. Hai tham số này điều khiển trực tiếp cân bằng khai phá/khai thác: quần thể lớn thì đa dạng hơn nhưng ít thế hệ hơn trong cùng thời gian; số gen đột biến là "bước nhảy" của tìm kiếm. Trên 11 mạng × 5 seed × mức vừa có 445 sự kiện mỗi cấu hình; ngân sách giờ GA 33,4 giờ CPU (khoảng 4,8 giờ với 7 tiến trình nếu chia đều). Mỗi lần giải dùng hết ngân sách (GA chỉ dừng theo `time_limit`, `DECISION_LOG.md` mục 47); con số này chưa gồm dựng S₀ và tập đường (Yen ∪ LP sau mỗi sự kiện), ghi file, job không đều.

Trước khi chạy lưới đầy đủ, chạy thử một mạng, một seed để đo thời gian thật.

**Kết quả (2026-11-24, `DECISION_LOG.md` mục 58):** chạy đủ lưới với 7 tiến trình, 55/55 kịch bản được xếp hạng; thắng `pop100_mut2` (`pop_size` 100, `mutation_genes` 2), hạng trung bình 4,20, kế đến `pop100_mut1` (4,64); cấu hình cũ `pop50_mut2` đứng thứ năm (4,91). Friedman p = 0,0071, nhưng Wilcoxon chỉ tách được `pop100_mut2` khỏi `pop50_mut1` và `pop20_mut1`. Lượt chạy trước với 6 tiến trình (2026-11-22) cũng chọn `pop100_mut2`. Bảng hạng: `results/tuning/tune_ga_w7_20261124_051256/summary/`.

### 5.3 Công bằng giữa B3 và WIR-GA

WIR-GA **dùng lại** tham số GA đã chỉnh cho B3, và chỉ chỉnh thêm tham số riêng của nó (nếu có) theo đúng quy trình 5.2, trên cùng tập chỉnh. Cách này hơi thiệt cho phương pháp đề xuất, nên nếu WIR-GA vẫn thắng thì kết luận càng đáng tin.

## 6. Phân tích độ nhạy

Chạy trên **tập độ nhạy** (11 mạng, mục 5.1; gộp chung với ablation), mỗi lần đổi **một** tham số, các tham số khác giữ mặc định:

| Tham số | Các mức | Mặc định |
|---|---|---|
| $\rho$ | $0{,}4 / 0{,}6 / 0{,}8$ | $0{,}4$ |
| $\lambda$ (Pha 2) | $0 / 0{,}5 / 1 / 2$ lần chi phí trung bình một luồng | $1$ lần |
| `k_paths` | $5 / 10 / 20$ | $10$ |

Ghi chú: $M$ không có trong bảng này vì cố định bằng $10\times$ ở mọi thí nghiệm (bảng tham số ở trên, bỏ kiểm tra $100\times$ từ 2026-11-08).

## 7. Còn mở

Các việc còn chờ về siêu tham số (các giá trị "Đề xuất"; đo lại `evict_rule` là tùy chọn) nằm ở `docs/project/TASKS.md`. Ngân sách (30 s), tập chỉnh/độ nhạy/test (11/11/68, D31) và $\lambda$ (theo S₀, mục 45 của `DECISION_LOG.md`) đã chốt.
