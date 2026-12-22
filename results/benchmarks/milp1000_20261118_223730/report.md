# Benchmark V13/V14 — milp1000_20261118_223730

Đo giờ máy của MILP trên 3 mạng (polska, france, ta2),
1 seed. Mỗi lần chạy gọi `run_scenario` của `src/experiments/run.py` (Yen + đường LP của D37, đường cũ chỉ cho
thuật toán dùng lời giải cũ, D32) với `time_limit` ghi ở mục 1. Mọi số và nhận xét dưới đây được tính từ dữ liệu
của lần chạy này.

- **Từng sự kiện (có cột `note`):** [events.csv](events.csv) · **Tóm tắt theo nhóm:** [summary.csv](summary.csv)
- **Tổng thời gian chạy script:** 656 s

## 1. Thông số chạy

| Tham số | Giá trị |
|:---|:---|
| rho | 0.4 |
| severity | medium |
| seed | 0 |
| k_paths | 10 |
| lp_paths | True |
| time_limit (s) | 1000.0 |
| lam_mult | 1.0 |
| HiGHS threads | 1 |
| thuật toán | milp |
| chế độ chạy | alone, loaded |
| số bản sao song song | 7 |
| lượt khởi động (ngân sách, mạng) | 1.0 s, polska |
| git commit | 8d23a33ecb12bc2b2006ef68d43ae08f33068f29-dirty |
| lệnh | scripts/benchmark_v13_v14.py --name milp1000 --algorithms milp --time-limit 1000 --skip-ram |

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
| **france** *(medium)* | MILP | alone | 10 | 1.072 s | 0.886 s | 2.769 s | optimal=10 | tối ưu ở mọi mẫu |
| **france** *(medium)* | MILP | 7 bản sao | 10 | 1.796 s | 1.417 s | 4.438 s | optimal=70 | tối ưu ở mọi mẫu; runtime đầy tải/alone: trung vị ×1.64 [1.48–3.86] (chậm hơn) |
| **polska** *(small)* | MILP | alone | 5 | 51.27 ms | 33.57 ms | 0.116 s | optimal=5 | tối ưu ở mọi mẫu; chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | MILP | 7 bản sao | 5 | 78.28 ms | 55.38 ms | 0.191 s | optimal=35 | tối ưu ở mọi mẫu; chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1); runtime đầy tải/alone: trung vị ×1.56 [1.50–1.60] (chậm hơn) |
| **ta2** *(large)* | MILP | alone | 10 | 11.238 s | 7.254 s | 38.238 s | optimal=10 | tối ưu ở mọi mẫu |
| **ta2** *(large)* | MILP | 7 bản sao | 10 | 31.438 s | 24.135 s | 88.574 s | optimal=70 | tối ưu ở mọi mẫu; runtime đầy tải/alone: trung vị ×3.07 [2.31–3.45] (chậm hơn) |

## 3. V14(a): một mình so với đầy tải (7 tiến trình)

Tỉ lệ ghép theo cặp (mạng, thuật toán, sự kiện): giá trị đầy tải của một sự kiện là trung vị của 7 bản sao
chia cho giá trị alone của cùng sự kiện. B2 và MILP so thời gian giải. GA dùng hết `time_limit` nên `runtime` không
so được: so số lần gọi fitness (`n_evals`, chỉ là chỉ báo, phụ thuộc cache và nội dung sự kiện) và `objective`.

| Mạng | Thuật toán | Chỉ số | Alone (trung vị) | Đầy tải (trung vị, mọi bản sao) | Tỉ lệ theo cặp: trung vị [min–max] | Lệch giữa các bản sao (max/min) | Nhận xét |
|:---|:---|:---|---:|---:|:---:|:---:|:---|
| polska | MILP | runtime | 33.57 ms | 55.38 ms | ×1.56 [1.50–1.60] | ×1.28 | chậm hơn |
| france | MILP | runtime | 0.886 s | 1.417 s | ×1.64 [1.48–3.86] | ×1.03 | chậm hơn |
| ta2 | MILP | runtime | 7.254 s | 24.135 s | ×3.07 [2.31–3.45] | ×1.01 | chậm hơn |

## 4. Giờ máy của một kịch bản (trung vị theo bản sao)

Giây mỗi kịch bản (tổng các thuật toán của lần chạy). `Dựng đường Yen` và `Đường LP` là `path_set_time`, `lp_path_time`, nằm ngoài
`runtime` (D24). `Còn lại` = tổng thời gian trừ ba cột kia (evaluate, nạp S₀, dựng instance, phát lại sự kiện).
`RSS max` là đỉnh bộ nhớ (peak working set) lớn nhất của một tiến trình trong nhóm đó.

| Mạng | Chế độ | Σ solve | Dựng đường Yen | Đường LP | Còn lại | Tổng | RSS max (MiB) |
|:---|:---|---:|---:|---:|---:|---:|---:|
| polska | alone | 0.256 s | 45.93 ms | 25.85 ms | 57.50 ms | 0.386 s | 93 |
| polska | 7 bản sao | 0.396 s | 84.85 ms | 43.29 ms | 88.17 ms | 0.625 s | 94 |
| france | alone | 10.724 s | 2.987 s | 0.407 s | 0.453 s | 14.571 s | 119 |
| france | 7 bản sao | 17.980 s | 5.818 s | 0.744 s | 0.675 s | 25.239 s | 119 |
| ta2 | alone | 112.376 s | 52.273 s | 3.056 s | 13.562 s | 181.267 s | 305 |
| ta2 | 7 bản sao | 314.258 s | 77.083 s | 5.172 s | 24.548 s | 421.131 s | 307 |

## 5. V14(b): RAM trên mạng lớn

Mỗi thuật toán chạy trong một tiến trình mới, đủ số sự kiện và `time_limit`; số đo là peak working set của cả tiến
trình (gồm Python, thư viện, S₀, tập đường), không phải chỉ heap Python.

_Lần chạy này không đo RAM riêng (`--skip-ram`); đỉnh bộ nhớ của từng lần chạy nằm ở cột `RSS max` của mục 4._

## 6. Giới hạn của phép đo

- Một seed; mỗi chế độ của mỗi mạng chỉ chạy một lần trong thư mục này. Độ nhiễu giữa hai lần chạy alone nằm ở
  `comparison.md` (`scripts/compare_benchmark_runs.py`); cột "lệch giữa các bản sao" chỉ cho thấy độ nhiễu giữa
  7 bản sao chạy cùng lúc.
- 7 bản sao cùng một kịch bản có cùng mẫu truy cập bộ nhớ nên tranh chấp cache/băng thông có thể nặng hơn khi
  7 kịch bản khác nhau; số trên không tự suy ra được cho máy có CPU hay số lõi khác (xem bảng máy đo).
- Mọi tiến trình chạy một lượt khởi động (cùng `run_scenario`, ngân sách ngắn, mạng nhỏ nhất) trước khi đo, nên thời
  gian khởi động tiến trình và cache lạnh không nằm trong số đo.
- Mỗi tiến trình bị ép 1 luồng BLAS/OpenMP (D38); số luồng HiGHS lấy từ `configs/milp.yaml` (mục 1).
