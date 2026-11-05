# Việc cần chốt và việc cần làm

File này chỉ chứa những việc **chưa xong**: việc cần bạn chốt, việc cần đo, việc cần cài đặt. Khi một việc được chốt hoặc làm xong, ghi quyết định/kết quả vào `docs/DECISION_LOG.md` rồi **xóa** dòng đó khỏi file này.

Khác nhau giữa hai file:

| File | Chứa gì |
|---|---|
| `docs/TASKS.md` (file này) | Việc đang chờ: cần chốt, cần đo, cần cài |
| `docs/DECISION_LOG.md` | Quyết định đã đưa ra và những gì đã làm, kèm lý do |

Mã việc giữ nguyên mã cũ (D, I, V) để các tài liệu khác vẫn tham chiếu được. Cập nhật lần cuối: 2026-11-05.

## 1. Cần bạn chốt

| # | Việc | Bối cảnh | Đề xuất của tôi |
|---|---|---|---|
| D9 | **Ngân sách mỗi sự kiện** (`time_limit`, `max_evals`) | Phải chốt trước khi chỉnh GA (`HYPERPARAMETERS.md` mục 3) | Chưa có; cần chạy thử V13 trước |
| D10 | **Danh sách tập chỉnh / tập test** | 7 mạng chỉnh, 18 mạng test (`HYPERPARAMETERS.md` mục 5.1). Cách tách theo mạng đã chốt | Như danh sách trong file |
| D11 | **Lưới chỉnh GA** (phần còn lại của D11; các tham số cố định đã chốt 2026-11-05) | `pop_size` $\{20, 50, 100\}$ × `mutation_genes` $\{1, 2, 4\}$, tùy chọn `cheap_bias` $\{0{,}3;\ 0{,}5;\ 0{,}7\}$ (`HYPERPARAMETERS.md` mục 5.2) | Như trong file |
| D20 | **Lọc mạng REPETITA: mạng quá lớn và số mạng mỗi cỡ** | Đã chốt: 1 ma trận ngẫu nhiên mỗi mạng (`make_rng(seed, 5)`); bỏ bản chụp trùng theo phương án (b); lọc bằng script khi tải (`DATA_PREPARATION.md` mục 4). Đã chốt 2026-11-05 (a): xử lý mạng quá lớn cỡ `brain` = trần 2000 luồng cho thí nghiệm chính (D22) và thí nghiệm scalability riêng trên `brain` (D23, `DECISION_LOG.md` mục 23); còn chưa chốt cách bốc 2000 luồng và luồng ngẫu nhiên dùng. Còn chờ: (b) số mạng mỗi cỡ (đề xuất 10 / 10 / 10); (c) cỡ thí nghiệm độ nhạy/ablation (đề xuất mức "vừa", khoảng 6 mạng test) | Xem trả lời 2026-11-05 |

**Chốt sau** (bạn quyết định 2026-11-05):

| # | Việc | Khi nào chốt |
|---|---|---|
| D15 | **Xác nhận các lựa chọn tôi tự đặt khi cài baseline**: (1) GA có lời giải greedy trong quần thể đầu; (2) greedy và MILP từ chối luồng vừa khít dung lượng (`fit_tol`); (3) GA tự cài bằng NumPy, không dùng DEAP; (4) GA và B4 chọn lời giải theo luật Deb (khả thi trước) thay vì tăng hệ số phạt; (5) B2 thử định tuyến lại luồng đã bị bỏ ở bước trước; (6) B2 không đổi đường của luồng còn hợp lệ; (7) B4 làm cả hai chế độ `fix` và `churn`; (8) B4 trả lời giải tốt hơn giữa MILP và B2. Chi tiết: `DECISION_LOG.md` mục 6, 7, 9, 10 | Sau khi cài và chạy thử từng thuật toán |

## 2. Cần đo

| # | Việc | Ghi chú |
|---|---|---|
| V12 | **Đo lại luật đuổi của B2** (`evict_rule`) ở cấu hình sự kiện hiện tại | Bản so cũ chạy ở cấu hình sự kiện cũ nên đã xóa. Chạy lại bằng `scripts/compare_evict_rules.py` |
| V13 | **Chạy thử 1 mạng, 1 seed** để đo thời gian thật trước khi chỉnh GA | Cần cho D9 |
| V3 | Kiểm tra hệ số phạt bỏ luồng $M$: $10\times$ so với $100\times$ | Kết luận có đổi không |
| V4 | Số sự kiện thực hiện được khi chỉ yêu cầu các đầu cuối liên thông | Hiện chỉ đo khi yêu cầu mọi nút liên thông |
| V5 | Số cầu và nút lá thay đổi thế nào sau khi bỏ nút (0, 0) | |
| V6 | Đối chiếu sha256 các file SNDlib với bản chính thức | Hiện lấy từ bản sao GitHub vì trang chính thức lỗi chứng chỉ |
| V7 | Vì sao hai thư mục `inverseCapacity` và `unary` của REPETITA có ma trận lưu lượng khác nhau | Hai bộ tương đương về độ khó nên đang dùng `inverseCapacity`; chưa rõ cách REPETITA sinh lưu lượng |
| V8 | Đơn vị của `bw` và `delay` trong REPETITA | Hiện chỉ là suy luận |
| V9 | Giấy phép phần dữ liệu REPETITA bổ sung | Có thể hỏi tác giả nếu cần đăng lại dữ liệu đã chỉnh |
| V10 | Thí nghiệm riêng về "UAV tự ngắt" (nếu cần thêm bằng chứng) | Chỉ 5/26 mạng SNDlib và không mạng REPETITA nào có loại sự kiện này |

## 3. Cần cài đặt

| # | Việc | Ghi chú |
|---|---|---|
| I1 | Tải REPETITA vào `data/raw/`, ghi sha256 vào `MANIFEST.json` | D1 đã duyệt 2026-11-05. Ghim commit `9426854a948663a363b8afaad1417e95b188ec4d`, chỉ lấy `2016TopologyZooUCL_inverseCapacity` (khoảng 62 MB) |
| I2 | Loader REPETITA (`src/core/loaders/`) | D1 đã duyệt 2026-11-05. Bỏ nút (0, 0), gộp cạnh có hướng, xóa 9 mạng trống, bỏ luồng giữa hai mảnh, 1 instance mỗi mạng được chọn (`DATA_PREPARATION.md` mục 4) |
| I6 | Thêm nguồn dữ liệu REPETITA và các ma trận lưu lượng vào `configs/` | Sau I2 |
| I7 | Test cho loader REPETITA | Bỏ nút (0, 0), gộp cạnh, bỏ luồng giữa các mảnh, tên instance, script lọc chọn đúng và tái lập được |
| I12 | Chỉnh tham số GA theo `HYPERPARAMETERS.md` mục 5 | Sau D9, D10 |
| I19 | Tính $\lambda$ theo $\bar c$ (chi phí trung bình một luồng của lời giải ban đầu) cho mỗi kịch bản | D12 chốt 2026-11-05 (`HYPERPARAMETERS.md` mục 2); cần trước thí nghiệm Pha 2 |
| I13 | `src/experiments/`: chạy 20 seed (D13), kiểm định thống kê, lưu CSV, vẽ hình | Mỗi thuật toán chạy chuỗi sự kiện của riêng nó (`PATH_REPRESENTATION.md` mục 7) |
| I14 | Thuật toán đề xuất WIR-GA | Pha 2 |
| I15 | Mở rộng "vùng lân cận" của B4 `fix` (thả thêm luồng dùng chung cạnh với luồng hỏng) | Tùy chọn |
| I16 | Cập nhật tập đường tăng dần giữa hai sự kiện (chỉ tính lại luồng bị ảnh hưởng) | Ý tưởng cho Pha 2, có thể là một phần của WIR-GA (`DECISION_LOG.md` mục 7) |
| I17 | Đưa các script đo tạm (đang nằm ngoài repo) vào `scripts/` | Để tái lập được theo `CLAUDE.md` |
| I18 | Cài baseline B5 (sửa rồi leo đồi), mô tả ở `docs/BASELINE.md` mục 7 | Bạn đồng ý 2026-11-05 (D17); cài ở phiên khác |
| I20 | Chuyển MILP và B4 sang `highspy` để warm start thật (đưa lời giải greedy / B2 cho solver) | `highspy` đã thêm 2026-11-05 (D18); bạn để sau |
| I21 | Tăng tốc dựng tập đường, dùng chung cho mọi thuật toán (D21): lưu tập đường ở mạng lúc đầu một lần cho mỗi instance; sau mỗi sự kiện chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh/nút bị mất | Đã chốt 2026-11-05 (`DECISION_LOG.md` mục 22). Cần test: kết quả giống hệt dựng lại từ đầu. Cách tính thời gian đã chốt (D24, mục 23): thời gian cập nhật tập đường ghi ở cột riêng, không trừ vào 30 s; cần thêm cột này vào CSV kết quả |
| I8 | Viết các giả định và hạn chế vào báo cáo (U7) | Danh sách ở `docs/LIMITATION.md` và `docs/datasets/DATA_PREPARATION.md` mục 7 |
