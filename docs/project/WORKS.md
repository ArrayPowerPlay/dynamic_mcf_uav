# Kế hoạch 3 tuần cho 4 người (tạm thời)

File tạm, sẽ xóa sau. Quyết định đã chốt: `DECISION_LOG.md` mục 29, 30. Mã việc (D, I, V): `TASKS.md`.

**Giả định (chưa xác nhận: D26):** hạn nộp 29/11/2026; 4 người (P1–P4); 5 máy, giả sử 8 lõi mỗi máy, chạy 7 tiến trình mỗi máy.

**Phạm vi thí nghiệm (chốt 2026-11-08):** 68 mạng test × 20 seed × cả 3 mức sự kiện = 4080 kịch bản (D31: 10 mạng đã chuyển từ test sang tập chỉnh và tập độ nhạy). Bảng chính 6 thuật toán: B2, B3, MILP từ đầu, B4 `churn`, B5, WIR-GA. Phụ lục: B1. B4 `fix` không chạy.

**Chia máy khi chạy chính:** theo seed (máy $m$ lấy 4 seed của mình trên mọi mạng); mọi thuật toán của một kịch bản chạy cùng một máy. P1–P4 mỗi người trông một máy; máy thứ 5 là của người điều phối (không nhận phần thuật toán hay bài báo), chỉ điều phối chung và hỗ trợ chạy thí nghiệm.

**Thời gian chạy ước lượng (chưa đo, mỗi máy):** khoảng 53 giờ cận trên (giảm khoảng 13% so với bản 78 mạng, chưa tính lại chi tiết), thực tế khoảng 26 giờ. Gồm: chạy chính không dùng GA khoảng 22 giờ, B3 + B5 + WIR-GA khoảng 33 giờ, tuning, độ nhạy, ablation, scalability khoảng 6 giờ.

## 1. Nguyên tắc chia việc

1. **Mỗi người giữ một (nhóm) thuật toán:** tự cài, tự chỉnh tham số riêng, tự viết phần bài báo về thuật toán đó (mô tả, độ phức tạp, kết quả riêng).
2. **Một người lo thuật toán cuối cùng của nhóm (WIR-GA):** nghiên cứu cải tiến thêm, không chỉ cài theo mẫu có sẵn.
3. **Hai câu hỏi mở có người phụ trách riêng:** (a) tuning và độ nhạy; (b) cách biểu diễn đường đi và mã hóa cá thể GA.
4. **Các phần chung của bài báo** (Abstract, Introduction, Related Work, mô hình bài toán, Conclusion) do **một người** viết để giọng văn thống nhất.
5. **Việc chạy được chia theo loại thí nghiệm** (tuning, độ nhạy, ablation, scalability), mỗi loại một chủ, để không ai ôm hết.

**Các tập mạng (D31, 2026-11-08):** ba tập không trùng nhau, danh sách ở `configs/network_split.yaml`.

| Tập | Thư mục `data/scenarios/rho0.4/` | Số mạng | Dùng cho |
|---|---|---|---|
| Tập chỉnh | `tuning/` | 11 | Chọn tham số: trước hết lưới GA chung (`pop_size`, `mutation_genes`, tùy chọn `cheap_bias`, D11), rồi tham số riêng của từng thuật toán |
| Tập độ nhạy | `sensitivity/` | 11 | Độ nhạy tham số ($\rho$, $\lambda$, mức sự kiện, tham số GA) và ablation; không dùng để chọn tham số |
| Tập test | `test/` | 68 | Bảng kết quả chính |

Chỉ có **một** pha tuning (không chia `tuning_1`, `tuning_2`). Các bước trong pha chạy lần lượt trên cùng tập chỉnh: kiểm tra $\rho$ (D27, nếu bạn duyệt), lưới GA chung do P2 chạy, rồi mỗi chủ thuật toán chỉnh tham số riêng của mình sau khi lưới GA đã đóng băng.

## 2. Vai trò

| Người | Thuật toán (code + paper) | Câu hỏi nghiên cứu / việc chung | Chạy thí nghiệm do mình chủ trì | Phần bài báo |
|---|---|---|---|---|
| **P1** | **WIR-GA** (thuật toán cuối cùng): thiết kế, cài, tìm cải tiến thêm (I14, I16) | **Cách biểu diễn đường đi và mã hóa cá thể GA** (tập Yen $K=10$ so với biểu diễn khác; chỉ số đường hay đường đầy đủ; ảnh hưởng đến đột biến và repair). Kết luận phải chốt trước khi WIR-GA v1 | **Ablation** (bỏ repair, bỏ khởi tạo từ lời giải cũ, bỏ cả hai) trên tập độ nhạy; tham số riêng của WIR-GA trên tập chỉnh | Proposed Method (giả mã), độ phức tạp, mục biểu diễn đường đi và mã hóa, Discussion về vì sao WIR-GA thắng hoặc thua |
| **P2** | **B3** (GA từ đầu): bộ khung GA chung, `configs/ga.yaml` | **Tuning và độ nhạy:** pha tuning (lưới GA chung, kiểm tra $\rho$); độ nhạy với $\rho$ (mức tải đã chọn cho dataset) và với tham số GA (`pop_size`, `mutation_genes`) trên tập độ nhạy | **Lưới GA chung** (khoảng 41 giờ máy cho lưới 9 cấu hình × 11 mạng chỉnh, D11); **độ nhạy $\rho$ và tham số GA** | B3; mục Tuning và Sensitivity; Hyperparameters |
| **P3** | **B2** (chỉ sửa cục bộ) và **B5** (sửa rồi leo đồi, I18); B1 (phụ lục) | Đo nền: V12, V13, V14; chốt D9 (ngân sách mỗi sự kiện); vận hành và trông các máy | **Độ nhạy theo $\lambda$ và theo mức sự kiện** (nhẹ/vừa/nặng); tham số riêng của B5 (tập chỉnh) | B2, B5, B1; Dataset, Experimental Setup |
| **P4** | **MILP từ đầu**, **B4 `churn`** và **cận dưới LP** (đã cài; I20 `highspy` nếu còn thời gian) | **Hạ tầng và thống kê:** I19 ($\lambda$ theo $\bar c$), I22 (bộ chạy chia theo seed, chạy tiếp được), I13 (kiểm định, bảng, hình) | **Scalability** (tăng số nút và số luồng $K$); tham số riêng của MILP và B4 (tập chỉnh) | **Phần chung:** Abstract, Introduction, Related Work, mô hình bài toán, Results (khung), Conclusion, Limitations (I8); MILP, B4, LP |

**Cân bằng khối lượng (ước lượng thô, chưa đo):**

| Người | Cài đặt mới | Nghiên cứu | Chạy máy | Viết bài |
|---|---|---|---|---|
| P1 | Nặng (WIR-GA) | Nặng (mã hóa, cải tiến) | Vừa (ablation) | Vừa |
| P2 | Nhẹ (B3 đã có) | Vừa (tuning, độ nhạy) | Nặng (lưới GA, độ nhạy) | Vừa |
| P3 | Vừa (B5 mới; B2 đã có) | Nhẹ | Vừa (độ nhạy, vận hành máy) | Vừa |
| P4 | Vừa (bộ chạy, thống kê) | Nhẹ | Vừa (scalability) | Nặng (phần chung) |

Nếu P1 trễ, P3 hỗ trợ cài WIR-GA sau khi xong B5 (B5 và WIR-GA cùng dựa trên bước sửa của B2). Nếu P4 quá tải ở phần viết, P3 nhận Dataset và Setup (đã gán).

## 3. Tiến độ

| Thời gian | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| **Tuần 1** (9–15/11) | Chốt biểu diễn đường đi và mã hóa cá thể (ghi lại D2); cài WIR-GA v0 (sửa chỗ hỏng, quần thể đầu gồm lời giải đã sửa + bản đột biến + vài cá thể ngẫu nhiên, đột biến tập trung vào luồng bị ảnh hưởng), có test | Tách rõ khung GA dùng chung với B3; chuẩn bị pha tuning (kiểm tra $\rho$ bằng LP, B1, B2 theo D27 nếu bạn duyệt) | V13 rồi chốt D9; V14; V12; cài B5 (I18) | I19 ($\lambda$ theo $\bar c$) trước tiên; I22 (bộ chạy chia theo seed, CSV riêng mỗi máy); khung báo cáo, Introduction, Related Work, mô hình bài toán |
| **Cuối tuần 1** | Họp nhóm: duyệt D9, D15, D26, D27; xem kết quả thử đầu tiên | | | |
| **Tuần 2** (16–22/11) | WIR-GA v1; 3 biến thể ablation; tham số riêng của WIR-GA sau khi lưới GA chung đóng băng | **Ưu tiên máy:** lưới GA 9 cấu hình trên 11 mạng chỉnh (D11, I12), đóng băng `configs/ga.yaml`; sau đó độ nhạy $\rho$ trên tập độ nhạy | B5 xong và tham số riêng của B5 (tập chỉnh); chuẩn bị chạy độ nhạy $\lambda$ và mức sự kiện; viết Dataset, Setup | Kiểm định thống kê và script vẽ hình thử trên kết quả thật; tham số riêng của MILP và B4 (tập chỉnh); chạy chính các thuật toán không dùng GA (MILP, B4, B2, B1) cùng các máy còn lại; viết phần MILP, B4, LP |
| **Tuần 3** (23–29/11) | 23–25/11: sửa lỗi gấp. 25–27/11: đọc kết quả, giải thích vì sao WIR-GA thắng hoặc thua | 23–26/11: chạy full B3 và độ nhạy tham số GA; viết mục Tuning và Sensitivity | 23–26/11: chạy full B5, độ nhạy $\lambda$ và mức sự kiện; trông máy, chạy lại phần lỗi | 23–26/11: gộp CSV, scalability; 25–27/11: kiểm định, bảng, hình; 27–29/11: Results, Conclusion, Abstract (P4 chủ trì, các bạn cung cấp số liệu) |
| **Cuối tuần 3** | Cả nhóm đọc chéo báo cáo (mỗi người đọc một mục của người khác); chốt 1 lệnh tái lập và README | | | |

**Mốc cứng:** hết tuần 2 phải đóng băng tham số GA chung và tham số riêng của từng thuật toán (pha tuning xong) để bắt đầu chạy full B3, B5, WIR-GA đầu tuần 3. Trễ hơn là nguy hiểm, vì phần này khoảng 33 giờ mỗi máy ở cận trên.

**Cắt nếu thiếu thời gian (theo thứ tự cắt trước):** I16 và V5–V11; I20 (`highspy`); lưới 27 cấu hình (giữ 9); số mạng test (lấy mẫu phân tầng theo cỡ và nguồn). **Không** cắt số seed (đề yêu cầu 20–30).
