# Kế hoạch 3 tuần cho 4 người (tạm thời)

File tạm, sẽ xóa sau. Giả định: hạn nộp 29/11/2026 (chưa xác nhận), có 5 máy chạy. Vai trò: **A** thuật toán, **B** hạ tầng thí nghiệm, **C** chỉnh tham số và đo, **D** báo cáo và hình. Mã việc (D9, I12...) xem `TASKS.md`; quyết định đã chốt xem `DECISION_LOG.md` mục 29.

| Thời gian | A (thuật toán) | B (hạ tầng thí nghiệm) | C (chỉnh tham số, đo) | D (báo cáo, hình) |
|---|---|---|---|---|
| **Tuần 1** (9–15/11) | Thiết kế và cài WIR-GA v0 (sửa chỗ hỏng, khởi tạo quần thể từ lời giải cũ, GA cải thiện), có test | Hoàn thiện `run.py`: cột `path_set_time`, CSV không ghi đè, I19 ($\lambda$ theo $\bar c$); script chia việc cho 5 máy theo (mạng, seed) | V13 (chạy thử 1 mạng, 1 seed) rồi chốt D9; chạy V12 và V3 | Dựng khung báo cáo; viết Introduction, Related Work, mô hình bài toán |
| **Cuối tuần 1** | Họp nhóm: duyệt D9, D15 | | | |
| **Tuần 2** (16–22/11) | WIR-GA v1; cài B5 (I18); 3 biến thể ablation (bỏ repair, bỏ khởi tạo từ lời giải cũ, bỏ cả hai) | Chạy thử toàn bộ pipeline với 3 seed (B1–B5, MILP, WIR-GA); viết kiểm định thống kê và script vẽ hình; ước lượng giờ máy chạy full | Chạy lưới chỉnh GA 9 cấu hình trên 12 mạng chỉnh (D11/I12), khoảng 9 giờ trên 5 máy; đóng băng `configs/ga.yaml` | Viết Proposed Method (giả mã), phân tích độ phức tạp, Limitations (I8) |
| **Tuần 3** (23–29/11) | 23–25/11: sửa lỗi gấp nếu có. 25–27/11: đọc kết quả, giải thích vì sao WIR-GA thắng hoặc thua | 23–25/11: chạy full 20 seed, cộng sensitivity, scalability, ablation. 25–27/11: kiểm định, bảng tổng hợp, hình | 23–25/11: trông máy, chạy lại phần lỗi. 25–27/11: kiểm tra số liệu | 27–29/11: viết Experiment Results, Discussion, Conclusion, Abstract |
| **Cuối tuần 3** | Cả nhóm đọc chéo, sửa báo cáo; chốt 1 lệnh tái lập và README | | | |

**Mốc cứng:** 23/11 bắt đầu chạy full (trễ hơn là nguy hiểm).

**Cắt nếu thiếu thời gian (theo thứ tự cắt trước):** I15 và V5–V11; I20 và I16; lưới 27 cấu hình (giữ 9).
