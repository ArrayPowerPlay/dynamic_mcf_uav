# Benchmark V13/V14 — v13_v14_20261118_201436

Đo giờ máy của B2 (repair), MILP, B3 (GA) trên 3 mạng (polska, france, ta2),
1 seed. Mỗi lần chạy gọi `run_scenario` của `src/experiments/run.py` (Yen + đường LP của D37, đường cũ chỉ cho
thuật toán dùng lời giải cũ, D32) với `time_limit` ghi ở mục 1. Mọi số và nhận xét dưới đây được tính từ dữ liệu
của lần chạy này.

- **Từng sự kiện (có cột `note`):** [events.csv](events.csv) · **Tóm tắt theo nhóm:** [summary.csv](summary.csv)
- **Tổng thời gian chạy script:** 2405 s

## 1. Thông số chạy

| Tham số | Giá trị |
|:---|:---|
| rho | 0.4 |
| severity | medium |
| seed | 0 |
| k_paths | 10 |
| lp_paths | True |
| time_limit (s) | 30.0 |
| lam_mult | 1.0 |
| HiGHS threads | 1 |
| thuật toán | repair, milp, ga_scratch |
| số bản sao song song | 7 |
| lượt khởi động (ngân sách, mạng) | 1.0 s, polska |
| git commit | 1a257c72780ce25ee6019f305cf391f211e2d6a2-dirty |
| lệnh | scripts/benchmark_v13_v14.py |

**Máy đo**

| | |
|:---|:---|
| Hệ điều hành | Windows-11-10.0.26200-SP0 |
| Python | 3.12.14 |
| CPU | 12th Gen Intel(R) Core(TM) i5-12450HX |
| Lõi logic | 12 |
| Lõi vật lý | 8 |
| RAM tổng (GiB) | 11.7 |

## 2. Kết quả theo (mạng, thuật toán, chế độ)

Chế độ *alone*: 1 tiến trình duy nhất. Chế độ *7 bản sao*: 7 tiến trình chạy **cùng một kịch bản**
cùng lúc (bắt đầu đồng thời, nên cả 7 đều bận suốt lúc đo); thống kê gộp mọi bản sao. Thời gian là `runtime`
của `solve()` (giây/sự kiện), chưa gồm thời gian dựng tập đường (xem mục 4).

| Mạng (cỡ) | Thuật toán | Chế độ | Số sự kiện | TB/sự kiện | Trung vị | Max | Trạng thái | Ghi chú |
|:---|:---|:---|:---:|---:|---:|---:|:---|:---|
| **france** *(medium)* | B3 (GA) | alone | 10 | 30.017 s | 30.016 s | 30.034 s | time_limit=10 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit) |
| **france** *(medium)* | B3 (GA) | 7 bản sao | 10 | 30.015 s | 30.015 s | 30.028 s | time_limit=70 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit); n_evals đầy tải/alone: trung vị ×0.76 [0.41–1.27] (ít lần gọi fitness hơn) |
| **france** *(medium)* | MILP | alone | 10 | 1.242 s | 1.258 s | 2.954 s | optimal=10 | tối ưu ở mọi mẫu |
| **france** *(medium)* | MILP | 7 bản sao | 10 | 1.699 s | 1.472 s | 4.492 s | optimal=70 | tối ưu ở mọi mẫu; runtime đầy tải/alone: trung vị ×1.32 [0.65–3.54] (chậm hơn) |
| **france** *(medium)* | B2 (repair) | alone | 10 | 2.96 ms | 2.18 ms | 8.39 ms | done=10 |  |
| **france** *(medium)* | B2 (repair) | 7 bản sao | 10 | 3.53 ms | 3.69 ms | 9.37 ms | done=70 | runtime đầy tải/alone: trung vị ×1.27 [0.62–3.61] (chậm hơn) |
| **polska** *(small)* | B3 (GA) | alone | 5 | 30.029 s | 30.029 s | 30.035 s | time_limit=5 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit); chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | B3 (GA) | 7 bản sao | 5 | 30.036 s | 30.034 s | 30.055 s | time_limit=35 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit); chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1); n_evals đầy tải/alone: trung vị ×0.80 [0.77–1.48] (ít lần gọi fitness hơn) |
| **polska** *(small)* | MILP | alone | 5 | 0.162 s | 78.95 ms | 0.397 s | optimal=5 | tối ưu ở mọi mẫu; chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | MILP | 7 bản sao | 5 | 0.197 s | 0.140 s | 0.481 s | optimal=35 | tối ưu ở mọi mẫu; chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1); runtime đầy tải/alone: trung vị ×1.18 [0.81–1.84] (chậm hơn) |
| **polska** *(small)* | B2 (repair) | alone | 5 | 0.83 ms | 0.51 ms | 2.23 ms | done=5 | chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | B2 (repair) | 7 bản sao | 5 | 0.87 ms | 0.46 ms | 3.57 ms | done=35 | chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1); runtime đầy tải/alone: trung vị ×0.88 [0.24–0.99] (nhanh hơn) |
| **ta2** *(large)* | B3 (GA) | alone | 10 | 30.016 s | 30.017 s | 30.022 s | time_limit=10 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit) |
| **ta2** *(large)* | B3 (GA) | 7 bản sao | 10 | 30.023 s | 30.021 s | 30.092 s | time_limit=70 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit); n_evals đầy tải/alone: trung vị ×0.60 [0.20–1.49] (ít lần gọi fitness hơn) |
| **ta2** *(large)* | MILP | alone | 10 | 8.638 s | 7.719 s | 16.906 s | optimal=10 | tối ưu ở mọi mẫu |
| **ta2** *(large)* | MILP | 7 bản sao | 10 | 20.083 s | 17.281 s | 30.627 s | optimal=56;time_limit=14 | 14/70 mẫu chạm time_limit (chưa chứng minh tối ưu); max 30.63 s vượt time_limit 30 s; runtime đầy tải/alone: trung vị ×2.85 [1.08–7.28] (chậm hơn) |
| **ta2** *(large)* | B2 (repair) | alone | 10 | 14.83 ms | 14.48 ms | 23.76 ms | done=10 |  |
| **ta2** *(large)* | B2 (repair) | 7 bản sao | 10 | 26.26 ms | 25.47 ms | 0.161 s | done=70 | runtime đầy tải/alone: trung vị ×1.28 [0.73–3.78] (chậm hơn) |

## 3. V14(a): một mình so với đầy tải (7 tiến trình)

Tỉ lệ ghép theo cặp (mạng, thuật toán, sự kiện): giá trị đầy tải của một sự kiện là trung vị của 7 bản sao
chia cho giá trị alone của cùng sự kiện. B2 và MILP so thời gian giải. GA dùng hết `time_limit` nên `runtime` không
so được: so số lần gọi fitness (`n_evals`, chỉ là chỉ báo, phụ thuộc cache và nội dung sự kiện) và `objective`.

| Mạng | Thuật toán | Chỉ số | Alone (trung vị) | Đầy tải (trung vị, mọi bản sao) | Tỉ lệ theo cặp: trung vị [min–max] | Lệch giữa các bản sao (max/min) | Nhận xét |
|:---|:---|:---|---:|---:|:---:|:---:|:---|
| polska | B2 (repair) | runtime | 0.51 ms | 0.46 ms | ×0.88 [0.24–0.99] | ×6.83 | nhanh hơn |
| polska | MILP | runtime | 78.95 ms | 0.140 s | ×1.18 [0.81–1.84] | ×1.06 | chậm hơn |
| polska | B3 (GA) | n_evals | 58,859.0 | 51,675.0 | ×0.80 [0.77–1.48] | ×1.03 | ít lần gọi fitness hơn |
| polska | B3 (GA) | objective | 12,356.6 | 12,356.6 | ×1.00 [1.00–1.00] | ×1.01 | tương đương |
| france | B2 (repair) | runtime | 2.18 ms | 3.69 ms | ×1.27 [0.62–3.61] | ×1.89 | chậm hơn |
| france | MILP | runtime | 1.258 s | 1.472 s | ×1.32 [0.65–3.54] | ×1.05 | chậm hơn |
| france | B3 (GA) | n_evals | 19,118.5 | 11,342.5 | ×0.76 [0.41–1.27] | ×1.02 | ít lần gọi fitness hơn |
| france | B3 (GA) | objective | 714,254.5 | 710,573.2 | ×1.00 [0.99–1.01] | ×1.02 | tương đương |
| ta2 | B2 (repair) | runtime | 14.48 ms | 25.47 ms | ×1.28 [0.73–3.78] | ×1.49 | chậm hơn |
| ta2 | MILP | runtime | 7.719 s | 17.281 s | ×2.85 [1.08–7.28] | ×1.03 | chậm hơn |
| ta2 | B3 (GA) | n_evals | 2,261.0 | 1,350.5 | ×0.60 [0.20–1.49] | ×1.03 | ít lần gọi fitness hơn |
| ta2 | B3 (GA) | objective | 196,483,541.1 | 194,766,175.1 | ×1.01 [0.94–1.10] | ×1.06 | tương đương |

## 4. Giờ máy của một kịch bản (trung vị theo bản sao)

Giây mỗi kịch bản (cả 3 thuật toán). `Dựng đường Yen` và `Đường LP` là `path_set_time`, `lp_path_time`, nằm ngoài
`runtime` (D24). `Còn lại` = tổng thời gian trừ ba cột kia (evaluate, nạp S₀, dựng instance, phát lại sự kiện).
`RSS max` là đỉnh bộ nhớ (peak working set) lớn nhất của một tiến trình trong nhóm đó.

| Mạng | Chế độ | Σ solve | Dựng đường Yen | Đường LP | Còn lại | Tổng | RSS max (MiB) |
|:---|:---|---:|---:|---:|---:|---:|---:|
| polska | alone | 150.960 s | 0.205 s | 87.39 ms | 0.260 s | 151.512 s | 139 |
| polska | 7 bản sao | 151.171 s | 0.182 s | 98.31 ms | 0.257 s | 151.711 s | 155 |
| france | alone | 312.619 s | 3.532 s | 0.538 s | 1.304 s | 317.993 s | 200 |
| france | 7 bản sao | 317.125 s | 4.736 s | 0.689 s | 0.828 s | 323.406 s | 165 |
| ta2 | alone | 386.693 s | 54.098 s | 2.924 s | 19.832 s | 463.547 s | 306 |
| ta2 | 7 bản sao | 501.066 s | 62.167 s | 4.261 s | 13.201 s | 581.333 s | 288 |

## 5. V14(b): RAM trên mạng lớn

Mỗi thuật toán chạy trong một tiến trình mới, đủ số sự kiện và `time_limit`; số đo là peak working set của cả tiến
trình (gồm Python, thư viện, S₀, tập đường), không phải chỉ heap Python.

| Thuật toán | Mạng | K (số luồng) | RAM peak của 1 tiến trình (MiB) | 7 × peak (GiB) | RAM máy (GiB) | Ghi chú |
|:---|:---|---:|---:|---:|---:|:---|
| B2 (repair) | ta2 | 1869 | 107 | 0.73 | 11.7 |  |
| MILP | ta2 | 1869 | 307 | 2.10 | 11.7 |  |
| B3 (GA) | ta2 | 1869 | 153 | 1.05 | 11.7 |  |

## 6. Giới hạn của phép đo

- Một seed, một lần chạy alone cho mỗi mạng; độ nhiễu giữa các lần alone chưa đo. Cột "lệch giữa các bản sao" chỉ
  cho thấy độ nhiễu giữa 7 bản sao chạy cùng lúc.
- 7 bản sao cùng một kịch bản có cùng mẫu truy cập bộ nhớ nên tranh chấp cache/băng thông có thể nặng hơn khi
  7 kịch bản khác nhau; số trên không tự suy ra được cho máy có CPU hay số lõi khác (xem bảng máy đo).
- Mọi tiến trình chạy một lượt khởi động (cùng `run_scenario`, ngân sách ngắn, mạng nhỏ nhất) trước khi đo, nên thời
  gian khởi động tiến trình và cache lạnh không nằm trong số đo.
- Mỗi tiến trình bị ép 1 luồng BLAS/OpenMP (D38); số luồng HiGHS lấy từ `configs/milp.yaml` (mục 1).
