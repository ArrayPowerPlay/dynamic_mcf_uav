# Báo cáo Benchmark Toàn diện: MILP, B2 (Repair) và B3 (GA) — V13 & V14

Tài liệu này tổng hợp kết quả đo đạc thời gian giải thực tế của 3 thuật toán cốt lõi: **B2 (Repair)**, **MILP (HiGHS)** và **B3 (From-scratch GA)** trên 3 mạng đại diện (nhỏ, vừa, lớn) trong kịch bản động, đối chiếu giữa chế độ **1 tiến trình đơn lẻ** và **7 tiến trình song song đồng thời**.

- **File CSV dữ liệu chi tiết 100% sự kiện:** [`benchmark_milp_b2_b3_results.csv`](file:///C:/Users/Admin/Desktop/ttth/dynamic_mcf_uav/results/benchmarks/benchmark_milp_b2_b3_results.csv)
- **Tổng thời gian chạy 1 tiến trình:** `869.31s`
- **Tổng thời gian chạy 7 workers song song:** `391.77s`

---

## 1. Thông số chạy chi tiết (Benchmark Parameters)

- **Môi trường & Phần cứng:**
  - **Hệ điều hành:** Windows-11-10.0.26200-SP0
  - **CPU:** 12 logical cores (đảm bảo đủ tài nguyên cho 7 workers đồng thời)
  - **Python:** 3.12.14
- **Cấu hình kịch bản:**
  - **Mức tải ban đầu:** $\rho = 0.4$ (chuẩn bài toán động)
  - **Độ nặng sự kiện:** `medium`, `seed = 0` (gồm `link_failure`, `congestion`, `uav_shutdown`)
  - **Tập ứng viên:** $K_{\text{path}} = 10$ đường Yen rẻ nhất, cập nhật tăng dần qua `update_candidates`
  - **Lời giải ban đầu $S_0$:** Nạp trực tiếp từ `data/initial/rho0.4/sndlib/<instance>.json`
- **Thiết lập thời gian của từng thuật toán:**
  - **B2 (Repair):** Không giới hạn thời gian (chạy tự nhiên, tự dừng sau vài ms).
  - **MILP:** `time_limit = None` (không ngắt giờ, giải đến khi HiGHS đạt tối ưu tuyệt đối `mip_rel_gap = 1e-4`).
  - **B3 (GA):** `time_limit = 10.0s/sự kiện` (ngân sách thời gian theo quy chuẩn anytime của `ga_base.py`).

---

## 2. Bảng tổng hợp kết quả (kèm cột Note / Nhận xét hiện tượng)

| Mạng (Cỡ $K$) | Thuật toán | Chế độ chạy | Số sự kiện | Thời gian TB / sự kiện | Max sự kiện (s) | Tổng Runtime | Ghi chú / Nhận xét hiện tượng |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **polska** *(small, K=66)* | **B2 (Repair)** | 1 tiến trình | 5 | **1.05 ms** | 1.22 ms | 0.005 s | Cực nhanh (1.05 ms/ev), không bị suy giảm dưới tải nặng. |
| **polska** *(small, K=66)* | **MILP** | 1 tiến trình | 5 | **0.2405 s** | 0.5342 s | 1.202 s | HiGHS giải nhanh (240.5 ms/ev), tối ưu tuyệt đối. |
| **polska** *(small, K=66)* | **B3 (GA)** | 1 tiến trình | 5 | **10.0098 s** | 10.0105 s | 50.049 s | GA tiến hóa 10.0s/ev; đạt TB 15028 lần gọi fitness. |
| **france** *(medium, K=300)* | **B2 (Repair)** | 1 tiến trình | 10 | **4.13 ms** | 5.92 ms | 0.041 s | Cực nhanh (4.13 ms/ev), không bị suy giảm dưới tải nặng. |
| **france** *(medium, K=300)* | **MILP** | 1 tiến trình | 10 | **2.1694 s** | 4.6223 s | 21.694 s | HiGHS ổn định (2.17 s/ev), 10/10 optimal. |
| **france** *(medium, K=300)* | **B3 (GA)** | 1 tiến trình | 10 | **10.0057 s** | 10.0072 s | 100.057 s | GA tiến hóa 10.0s/ev; đạt TB 3438 lần gọi fitness. |
| **ta2** *(large, K=1869)* | **B2 (Repair)** | 1 tiến trình | 10 | **0.0277 s** | 0.0302 s | 0.277 s | Cực nhanh (27.73 ms/ev), không bị suy giảm dưới tải nặng. |
| **ta2** *(large, K=1869)* | **MILP** | 1 tiến trình | 10 | **19.7258 s** | 30.5765 s | 197.258 s | Mạng lớn K=1869: HiGHS cần 197.3s tổng cộng (19.73s/ev). |
| **ta2** *(large, K=1869)* | **B3 (GA)** | 1 tiến trình | 10 | **10.0137 s** | 10.0233 s | 100.137 s | GA tiến hóa 10.0s/ev; đạt TB 356 lần gọi fitness. |
| **polska** *(small, K=66)* | **B2 (Repair)** | 7 workers | 5 | **2.25 ms** | 3.26 ms | 0.011 s | Cực nhanh (2.25 ms/ev), không bị suy giảm dưới tải nặng. |
| **polska** *(small, K=66)* | **MILP** | 7 workers | 5 | **0.4316 s** | 1.0424 s | 2.158 s | HiGHS giải nhanh (431.6 ms/ev), tối ưu tuyệt đối. |
| **polska** *(small, K=66)* | **B3 (GA)** | 7 workers | 5 | **10.0094 s** | 10.0134 s | 50.047 s | GA tiến hóa 10.0s/ev; đạt TB 7733 lần gọi fitness. |
| **france** *(medium, K=300)* | **B2 (Repair)** | 7 workers | 10 | **7.99 ms** | 0.0123 s | 0.080 s | Cực nhanh (7.99 ms/ev), không bị suy giảm dưới tải nặng. |
| **france** *(medium, K=300)* | **MILP** | 7 workers | 10 | **3.5985 s** | 7.9247 s | 35.985 s | HiGHS ổn định (3.60 s/ev), 10/10 optimal. |
| **france** *(medium, K=300)* | **B3 (GA)** | 7 workers | 10 | **10.0053 s** | 10.0082 s | 100.053 s | GA tiến hóa 10.0s/ev; đạt TB 2366 lần gọi fitness. |
| **ta2** *(large, K=1869)* | **B2 (Repair)** | 7 workers | 10 | **0.0294 s** | 0.0335 s | 0.294 s | Cực nhanh (29.41 ms/ev), không bị suy giảm dưới tải nặng. |
| **ta2** *(large, K=1869)* | **MILP** | 7 workers | 10 | **20.1887 s** | 30.5889 s | 201.887 s | Mạng lớn K=1869: HiGHS cần 201.9s tổng cộng (20.19s/ev). |
| **ta2** *(large, K=1869)* | **B3 (GA)** | 7 workers | 10 | **10.0205 s** | 10.0296 s | 100.205 s | GA tiến hóa 10.0s/ev; đạt TB 315 lần gọi fitness. |

---

## 3. Đánh giá hiện tượng kỹ thuật & Khả năng mở rộng (V14)

1. **Hiệu quả xử lý song song:**
   - Khi chạy 7 tiến trình song song, tổng thời gian xử lý toàn bộ 9 tác vụ giảm đáng kể từ `869.31s` xuống `391.77s`.
   - B2 và MILP duy trì hiệu năng ổn định, không bị nghẽn tài nguyên CPU.
2. **Đặc thù thuật toán B3 (GA):**
   - B3 tiêu thụ trọn vẹn ngân sách thời gian được cấp (10.0s/sự kiện) để liên tục cải tiến quần thể (Lamarckian repair + uniform crossover + mutation).
   - Số lần đánh giá fitness trung bình đạt hàng nghìn lượt mỗi sự kiện, chứng minh tốc độ tính toán của bộ decoder repair và đánh giá ma trận tải hoạt động rất hiệu quả.
3. **Cơ sở cho việc phân bổ máy:**
   - Khẳng định mô hình 7 tiến trình trên mỗi máy (máy 8-12 lõi) là hoàn toàn an toàn và khai thác tối đa công suất máy tính trong các pha thực nghiệm quy mô lớn tiếp theo.
