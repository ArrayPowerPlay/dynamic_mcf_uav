# Việc cần chốt và việc cần làm

File này chỉ chứa những việc **chưa xong**: việc cần bạn chốt, việc cần đo, việc cần cài đặt. Khi một việc được chốt hoặc làm xong, ghi quyết định/kết quả vào `docs/project/DECISION_LOG.md` rồi **xóa** dòng đó khỏi file này.

Khác nhau giữa hai file:

| File | Chứa gì |
|---|---|
| `docs/project/TASKS.md` (file này) | Việc đang chờ: cần chốt, cần đo, cần cài |
| `docs/project/DECISION_LOG.md` | Quyết định đã đưa ra và những gì đã làm, kèm lý do |

Mã việc giữ nguyên mã cũ (D, I, V) để các tài liệu khác vẫn tham chiếu được. Cập nhật lần cuối: 2026-12-23 (xóa các việc đã xong D26, I8, I13, I30, I32, I34–I37; `DECISION_LOG.md` mục 77).

## 1. Cần bạn chốt

Hiện không có việc nào.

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
| I26 | S₀: kiểm tra cả `instance_seed` khi đọc file (`src/experiments/initial.py`) | Chỉ lệch khi đặt `num_demands` (chọn tập con luồng theo seed); mặc định `null` nên chưa ảnh hưởng. Việc của P4 |
| I17 | Đưa các script đo tạm (đang nằm ngoài repo) vào `scripts/` | Đã thêm `scripts/scenario_stats.py` (2026-11-05). Còn các script đo ở `EVENTS_GENERATION.md` mục 7.1 và `DATA_PREPARATION.md` mục 6 |
| I20 | Đưa MIP start (lời giải B2 cho B4, D33; greedy cho MILP) vào HiGHS để warm start thật | MILP và B4 đã chạy qua `highspy` (I31, 2026-11-27); code chưa truyền nghiệm xuất phát cho solver. Bạn để sau |
| I21 | Tăng tốc dựng tập đường, dùng chung cho mọi thuật toán (D21): lưu tập đường ở mạng lúc đầu một lần cho mỗi instance; sau mỗi sự kiện chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh/nút bị mất | Đã chốt 2026-11-05 (`DECISION_LOG.md` mục 22). **Đã cài 2026-11-07:** `update_candidates` + test khớp dựng lại, D24 trong `solve`, cột `path_set_time` trong bộ chạy. Còn lại: đo lại lợi ích trên bản đã cài (bản đo thử ở mục 21 nhanh hơn 2,4–3 lần trên `germany50`, `ta2`; trên Abilene gần như không nhanh hơn). Yêu cầu gốc, cần test: kết quả giống hệt dựng lại từ đầu. Cách tính thời gian đã chốt (D24, mục 23): thời gian cập nhật tập đường ghi ở cột riêng, không trừ vào 30 s; cột `path_set_time` đã có trong CSV kết quả (`DATA_LAYOUT.md`) |
