# Benchmark V13/V14 — alone2_20261118_222111

Đo giờ máy của B2 (repair), MILP, B3 (GA) trên 3 mạng (polska, france, ta2),
1 seed. Mỗi lần chạy gọi `run_scenario` của `src/experiments/run.py` (Yen + đường LP của D37, đường cũ chỉ cho
thuật toán dùng lời giải cũ, D32) với `time_limit` ghi ở mục 1. Mọi số và nhận xét dưới đây được tính từ dữ liệu
của lần chạy này.

- **Từng sự kiện (có cột `note`):** [events.csv](events.csv) · **Tóm tắt theo nhóm:** [summary.csv](summary.csv)
- **Tổng thời gian chạy script:** 976 s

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
| chế độ chạy | alone |
| số bản sao song song | 7 |
| lượt khởi động (ngân sách, mạng) | 1.0 s, polska |
| git commit | 1a257c72780ce25ee6019f305cf391f211e2d6a2-dirty |
| lệnh | scripts/benchmark_v13_v14.py --name alone2 --modes alone --skip-ram |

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
| **france** *(medium)* | B3 (GA) | alone | 10 | 30.015 s | 30.015 s | 30.023 s | time_limit=10 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit) |
| **france** *(medium)* | MILP | alone | 10 | 1.161 s | 0.897 s | 2.633 s | optimal=10 | tối ưu ở mọi mẫu |
| **france** *(medium)* | B2 (repair) | alone | 10 | 3.71 ms | 2.16 ms | 12.67 ms | done=10 |  |
| **polska** *(small)* | B3 (GA) | alone | 5 | 30.035 s | 30.034 s | 30.043 s | time_limit=5 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit); chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | MILP | alone | 5 | 0.135 s | 86.50 ms | 0.315 s | optimal=5 | tối ưu ở mọi mẫu; chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **polska** *(small)* | B2 (repair) | alone | 5 | 0.53 ms | 0.42 ms | 0.91 ms | done=5 | chỉ 5/10 sự kiện (kịch bản dừng sớm, EVENTS_GENERATION mục 7.1) |
| **ta2** *(large)* | B3 (GA) | alone | 10 | 30.013 s | 30.011 s | 30.021 s | time_limit=10 | dùng hết ngân sách 30 s mỗi sự kiện (dừng theo time_limit) |
| **ta2** *(large)* | MILP | alone | 10 | 10.619 s | 7.594 s | 30.394 s | optimal=9;time_limit=1 | 1/10 mẫu chạm time_limit (chưa chứng minh tối ưu); max 30.39 s vượt time_limit 30 s |
| **ta2** *(large)* | B2 (repair) | alone | 10 | 17.65 ms | 19.42 ms | 22.85 ms | done=10 |  |

## 3. V14(a): một mình so với đầy tải (7 tiến trình)

Tỉ lệ ghép theo cặp (mạng, thuật toán, sự kiện): giá trị đầy tải của một sự kiện là trung vị của 7 bản sao
chia cho giá trị alone của cùng sự kiện. B2 và MILP so thời gian giải. GA dùng hết `time_limit` nên `runtime` không
so được: so số lần gọi fitness (`n_evals`, chỉ là chỉ báo, phụ thuộc cache và nội dung sự kiện) và `objective`.

_Lần chạy này không có chế độ đầy tải (xem `--modes`), nên không có so sánh ghép cặp._

## 4. Giờ máy của một kịch bản (trung vị theo bản sao)

Giây mỗi kịch bản (tổng các thuật toán của lần chạy). `Dựng đường Yen` và `Đường LP` là `path_set_time`, `lp_path_time`, nằm ngoài
`runtime` (D24). `Còn lại` = tổng thời gian trừ ba cột kia (evaluate, nạp S₀, dựng instance, phát lại sự kiện).
`RSS max` là đỉnh bộ nhớ (peak working set) lớn nhất của một tiến trình trong nhóm đó.

| Mạng | Chế độ | Σ solve | Dựng đường Yen | Đường LP | Còn lại | Tổng | RSS max (MiB) |
|:---|:---|---:|---:|---:|---:|---:|---:|
| polska | alone | 150.851 s | 0.171 s | 87.21 ms | 0.191 s | 151.300 s | 175 |
| france | alone | 311.804 s | 4.605 s | 0.490 s | 1.077 s | 317.975 s | 144 |
| ta2 | alone | 406.498 s | 55.797 s | 3.227 s | 19.152 s | 484.674 s | 307 |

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
