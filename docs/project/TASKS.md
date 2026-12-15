# Việc cần chốt và việc cần làm

File này chỉ chứa những việc **chưa xong**: việc cần bạn chốt, việc cần đo, việc cần cài đặt. Khi một việc được chốt hoặc làm xong, ghi quyết định/kết quả vào `docs/project/DECISION_LOG.md` rồi **xóa** dòng đó khỏi file này.

Khác nhau giữa hai file:

| File | Chứa gì |
|---|---|
| `docs/project/TASKS.md` (file này) | Việc đang chờ: cần chốt, cần đo, cần cài |
| `docs/project/DECISION_LOG.md` | Quyết định đã đưa ra và những gì đã làm, kèm lý do |

Mã việc giữ nguyên mã cũ (D, I, V) để các tài liệu khác vẫn tham chiếu được. Cập nhật lần cuối: 2026-12-15 (đối chiếu với code và kết quả, xóa các dòng đã xong D11, D27, I14, I18, I22, I23, I24, I31; `DECISION_LOG.md` mục 76); trước đó 2026-11-30 (xong và xóa I33 và V15 ở mục 74; thêm I33–I37 từ đối chiếu Sheet giao việc, chưa làm; V15 chốt điều tra, phiên sau); trước đó 2026-11-28 (xong và xóa I28, I29 ở mục 68; trước đó cùng ngày I30 phần a code xong, I31 đã giao issue, mục 67); trước đó 2026-11-26 (I25 xong và xóa: runner độ nhạy, mục 62; I13: script thống kê và hình, mục 61); trước đó 2026-11-24 (I12 xong và xóa: chạy đủ lưới GA với 7 tiến trình, `configs/ga.yaml` đổi `pop_size` 100, mục 58); trước đó 2026-11-18 (V13 xong và xóa, V14(a) và V14(b) đo xong ở mục 55 và 56, V14 còn lõi/RAM 5 máy và quyết định D30); trước đó 2026-11-17 (I27 và V16 xong và xóa, S₀ tính lại trên Yen ∪ LP: mục 54); trước đó 2026-11-15 (I19 xong và xóa, I23 phần lớn xong, D11 chốt, I12 có script: mục 45; thêm D35: lựa chọn tự đặt của khung GA và B3, mục 44); trước đó 2026-11-14 (D9 đã chốt ở mục 39; D11, D15, I24 bỏ chi tiết GA, mục 40); trước đó 2026-11-11 (B1, B2 cài lại trên lớp `Algorithm`; sửa V12, I18; thêm V15; xem `DECISION_LOG.md` mục 34); trước đó 2026-11-08 (thêm D26, D27, I22, V14; bỏ I15; D15 mục 7 chốt; xem `DECISION_LOG.md` mục 30); trước đó 2026-11-05 (đã viết loader REPETITA và chọn 65 mạng Zoo; D9 và D11 chuyển sang "chốt sau"; D25: thay 6 mạng Zoo có nhiều link gần miễn phí).

## 1. Cần bạn chốt

D35, D36, D37 đã chốt 2026-11-17 (`DECISION_LOG.md` mục 44, 51, 52, 53). D10 và D20 đã chốt 2026-11-05 (`DECISION_LOG.md` mục 24, 25).

| # | Việc | Ghi chú |
|---|---|---|

Còn các việc "chốt sau" dưới đây.

**Chốt sau** (bạn quyết định 2026-11-05):

| # | Việc | Khi nào chốt |
|---|---|---|
| D26 | **Hạn nộp thật và phân công P1–P4** (đề xuất mới 2026-11-08, mỗi người một thuật toán: P1 WIR-GA + mã hóa GA, P2 B3 + tuning/độ nhạy, P3 B2 + B5 + vận hành máy, P4 MILP/B4/LP + hạ tầng, thống kê, phần chung bài báo) — `WORKS.md` (file cục bộ, không có trên git) giả định hạn 29/11/2026 và phân công như trên; chưa được xác nhận | Họp nhóm đầu tuần 1 |

## 2. Cần đo

| # | Việc | Ghi chú |
|---|---|---|
| V12 | **(Tùy chọn, làm nếu còn thời gian)** Đo lại luật đuổi của B2 (`evict_rule`) ở cấu hình sự kiện hiện tại | Đã chốt giữ `largest` (2026-11-09), không chặn việc nào. Bản so cũ chạy ở cấu hình sự kiện cũ nên đã xóa. `scripts/compare_evict_rules.py` đã bị xóa (commit `6107c45`); nếu làm thì viết lại trên lớp `Repair`, đổi luật bằng `get_algorithm("repair", config={"evict_rule": ...})`. Không làm thì báo cáo ghi rõ là chưa đo lại |
| V4 | Số sự kiện thực hiện được khi chỉ yêu cầu các đầu cuối liên thông | Đã đo số sự kiện thực tế của toàn bộ kịch bản hiện tại (`EVENTS_GENERATION.md` mục 7.2, chấp nhận ít sự kiện). Còn lại: chưa đo khi chỉ yêu cầu đầu cuối liên thông |
| V5 | Số cầu và nút lá thay đổi thế nào sau khi bỏ nút (0, 0) | |
| V6 | Đối chiếu sha256 các file SNDlib với bản chính thức | Hiện lấy từ bản sao GitHub vì trang chính thức lỗi chứng chỉ |
| V7 | Vì sao hai thư mục `inverseCapacity` và `unary` của REPETITA có ma trận lưu lượng khác nhau | Hai bộ tương đương về độ khó nên đang dùng `inverseCapacity`; chưa rõ cách REPETITA sinh lưu lượng |
| V8 | Đơn vị của `bw` và `delay` trong REPETITA | Hiện chỉ là suy luận |
| V9 | Giấy phép phần dữ liệu REPETITA bổ sung | Có thể hỏi tác giả nếu cần đăng lại dữ liệu đã chỉnh |
| V10 | Thí nghiệm riêng về "UAV tự ngắt" (nếu cần thêm bằng chứng) | Chỉ 5/26 mạng SNDlib và không mạng REPETITA nào có loại sự kiện này |
| V11 | Vì sao `Roedunet#2` ghi 1560 luồng trong `configs/network_split.yaml` nhưng chỉ còn 1524 sau `build_instance` | Chưa tìm hiểu (hoãn 2026-11-05). Có thể do bước làm sạch bỏ luồng; kiểm tra xem các mạng khác có lệch số luồng không |

## 3. Cần cài đặt

| # | Việc | Ghi chú |
|---|---|---|
| I13 | Lưu bản phân tích đầy đủ (bảng, hình) của thí nghiệm chính, độ nhạy, ablation, scalability vào `results/` | Dữ liệu thô của cả bốn đã đủ (kiểm 2026-12-15: thí nghiệm chính 68 mạng × 3 mức × 20 seed không thiếu kịch bản). Script đã có (`scripts/analyze_results.py`, `DECISION_LOG.md` mục 61); còn: chạy và đưa kết quả vào git. Trong `results/main/` hiện chỉ có bản kiểm độ phủ và bản thử một máy |
| I26 | S₀: kiểm tra cả `instance_seed` khi đọc file (`src/experiments/initial.py`) | Chỉ lệch khi đặt `num_demands` (chọn tập con luồng theo seed); mặc định `null` nên chưa ảnh hưởng. Việc của P4 |
| I30 | **Bảng tĩnh cho Pha 1:** còn viết đoạn Pha 1 trong mục Results của bài | Thiết kế: `DECISION_LOG.md` mục 66. Code, chạy trên máy 5 (`results/static/static_20261128_062403`) và làm bảng (`results/static/static_table_20261129_011022/summary/`) đã xong (mục 67, 70). Còn (d): đoạn Pha 1 (thành viên 4) |
| I32 | **Ablation WIR-GA:** phân tích và ghi vào bài | Bộ chạy, phân tích đã cài (`DECISION_LOG.md` mục 72, 73); các máy đã chạy đủ (8 biến thể × 11 mạng × 10 seed). Tóm tắt số ở `WIR_GA.md` mục 8; còn: lưu bảng vào `results/ablation/` (I13) và viết phần ablation trong bài (mục 5 của Sheet) |
| I34 | **Bài báo: mục Case study** (code và hình đã xong ở I28: `figures/case_study/`, `DECISION_LOG.md` mục 68) | **Đã chốt 2026-11-30: bạn tự viết trong LaTeX** (sheet không có mục nào nhận). Chưa làm |
| I35 | **Bài báo: mục so sánh với SOTA.** `docs/evaluation/SOTA_COMPARISON.md` (I29) đã có, nhưng sheet chỉ giao Related Work (mục 12, thành viên 3), không giao phần so sánh số liệu với SOTA trong bài | **Cần có, chưa giao ai** (bạn xác nhận thiếu 2026-11-30). Cần chọn người và chỗ đặt (mục riêng hay trong Related Work / Results) |
| I36 | **Bài báo: mô tả ablation** (8 biến thể của `configs/wir_ga.yaml`, thiết kế chạy: tập độ nhạy, mức vừa, λ = 1 × c̄, 10 seed, kiểm định Wilcoxon ghép theo mạng + Holm trên Gap và churn). Mục 5 (thành viên 1) chỉ phân tích kết quả ablation; sheet không có mục nào mô tả thiết kế | **Cần có, chưa giao ai** (bạn xác nhận thiếu 2026-11-30). Nguồn: `WIR_GA.md` mục 8, `DECISION_LOG.md` mục 72–73. Chỗ đặt: Experimental Setup hoặc Proposed Method |
| I37 | **Bài báo: phân tích độ phức tạp** (đề bắt buộc). Có: WIR-GA (mục 3, thành viên 1), MILP/B4/LP (mục 18, thành viên 4). Chưa có rõ: B1, B2, B5 (mục 12, thành viên 3) và B3 (mục 9, thành viên 2), các mục đó chỉ ghi "mô tả" | **Đã chốt 2026-11-30: bạn giao thêm cho thành viên 3 (B1, B2, B5) và thành viên 2 (B3)**; chưa giao, chưa làm. Thời gian và bộ nhớ theo $K$, $|E|$, số đường ứng viên $\kappa_p$ |
| I17 | Đưa các script đo tạm (đang nằm ngoài repo) vào `scripts/` | Đã thêm `scripts/scenario_stats.py` (2026-11-05). Còn các script đo ở `EVENTS_GENERATION.md` mục 7.1 và `DATA_PREPARATION.md` mục 6 |
| I20 | Đưa MIP start (lời giải B2 cho B4, D33; greedy cho MILP) vào HiGHS để warm start thật | MILP và B4 đã chạy qua `highspy` (I31, 2026-11-27); code chưa truyền nghiệm xuất phát cho solver. Bạn để sau |
| I21 | Tăng tốc dựng tập đường, dùng chung cho mọi thuật toán (D21): lưu tập đường ở mạng lúc đầu một lần cho mỗi instance; sau mỗi sự kiện chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh/nút bị mất | Đã chốt 2026-11-05 (`DECISION_LOG.md` mục 22). **Đã cài 2026-11-07:** `update_candidates` + test khớp dựng lại, D24 trong `solve`, cột `path_set_time` trong bộ chạy. Còn lại: đo lợi ích trên mạng lớn (trên Abilene gần như không nhanh hơn). Yêu cầu gốc, cần test: kết quả giống hệt dựng lại từ đầu. Cách tính thời gian đã chốt (D24, mục 23): thời gian cập nhật tập đường ghi ở cột riêng, không trừ vào 30 s; cột `path_set_time` đã có trong CSV kết quả (`DATA_LAYOUT.md`) |
| I8 | Viết các giả định và hạn chế vào báo cáo (U7) | Danh sách ở `docs/project/LIMITATIONS.md` và `docs/datasets/DATA_PREPARATION.md` mục 7 |
