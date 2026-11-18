# So sánh các lần chạy benchmark

Tạo bởi `scripts/compare_benchmark_runs.py`; mọi số được tính từ các `events.csv` dưới đây.

| Vai trò | Thư mục | time_limit |
|:---|:---|---:|
| baseline (alone + đầy tải) | [v13_v14_20261118_201436](../v13_v14_20261118_201436/report.md) | 30 s |
| alone lần hai (đo nhiễu nền) | [alone2_20261118_222111](../alone2_20261118_222111/report.md) | 30 s |
| ngân sách dài | [milp1000_20261118_223730](../milp1000_20261118_223730/report.md) | 1000 s |

## 1. Nhiễu nền giữa hai lần alone và hiệu ứng của 7 tiến trình

*Nhiễu nền* = tỉ lệ alone lần hai / alone lần một của cùng sự kiện: trung vị [p25–p75] (min–max). B2 và MILP so
`runtime`; GA dùng hết ngân sách nên so `n_evals`. *Đầy tải / alone* lấy lần alone thứ nhất rồi lần alone thứ hai làm
mốc. Hiệu ứng chỉ gọi là "rõ hơn nhiễu" khi vượt khoảng [p25, p75] của nhiễu ở **cả hai** mốc (và lệch khỏi 1).

| Mạng | Thuật toán | Chỉ số | Nhiễu nền (lần 2 / lần 1) | Đầy tải / alone 1 | Đầy tải / alone 2 | Kết luận |
|:---|:---|:---|:---:|:---:|:---:|:---|
| france | B3 (GA) | n_evals | ×0.97 [0.69–1.20] (0.47–1.24) | ×0.76 | ×0.65 | chưa phân biệt được với nhiễu |
| france | MILP | runtime | ×0.90 [0.81–1.10] (0.67–2.57) | ×1.32 | ×1.57 | tăng, rõ hơn nhiễu |
| france | B2 (repair) | runtime | ×1.04 [0.71–1.75] (0.49–5.34) | ×1.27 | ×1.15 | chưa phân biệt được với nhiễu |
| polska | B3 (GA) | n_evals | ×1.23 [1.18–1.36] (1.03–1.78) | ×0.80 | ×0.75 | giảm, rõ hơn nhiễu |
| polska | MILP | runtime | ×0.88 [0.79–0.91] (0.75–1.15) | ×1.18 | ×1.48 | tăng, rõ hơn nhiễu |
| polska | B2 (repair) | runtime | ×0.89 [0.84–0.90] (0.41–0.96) | ×0.88 | ×0.97 | chưa phân biệt được với nhiễu |
| ta2 | B3 (GA) | n_evals | ×0.91 [0.73–1.05] (0.39–1.16) | ×0.60 | ×0.66 | giảm, rõ hơn nhiễu |
| ta2 | MILP | runtime | ×1.04 [0.95–1.69] (0.85–2.35) | ×2.85 | ×2.60 | tăng, rõ hơn nhiễu |
| ta2 | B2 (repair) | runtime | ×1.38 [0.98–1.67] (0.58–1.84) | ×1.28 | ×1.33 | chưa phân biệt được với nhiễu |

## 2. Ngân sách dài so với ngân sách ngắn

Lần chạy dài: [milp1000_20261118_223730](../milp1000_20261118_223730/report.md), `time_limit` = 1000 s (baseline: 30 s).
Dưới đây là các mẫu **chạm time_limit ở các lần chạy 30 s** (baseline và alone lần hai) và kết quả của cùng sự kiện
và cùng chế độ ở lần chạy dài (trung vị theo bản sao).
Mỗi lần chạy là một mẫu độc lập (HiGHS không hoàn toàn lặp lại giữa hai lần), nên so cùng sự kiện chỉ mang tính tham khảo.
`Objective` là objective của `evaluate`, gồm cả phạt churn so với lời giải cũ của chính MILP mà MILP từ đầu không tối ưu:
chênh lệch nhỏ (vài %) có thể do churn; chỉ chênh lớn mới phản ánh chất lượng nghiệm bị cắt.

| Lần chạy 30 s | Mạng | Chế độ | Sự kiện | Mẫu bị cắt | Runtime 30 s | Runtime dài | Trạng thái dài | Objective 30 s | Objective dài | Objective 30 s cao hơn |
|:---|:---|:---|:---:|:---:|---:|---:|:---|---:|---:|---:|
| baseline | ta2 | loaded | 2 | 7/7 | 30.512 s | 88.275 s | optimal=7 | 2.9132e+08 | 1.63979e+08 | +77.656% |
| baseline | ta2 | loaded | 10 | 7/7 | 30.597 s | 30.110 s | optimal=7 | 1.57308e+08 | 1.55646e+08 | +1.068% |
| alone2 | ta2 | alone | 2 | 1/1 | 30.394 s | 38.238 s | optimal=1 | 1.61655e+08 | 1.63979e+08 | -1.417% |

**Thời gian MILP khi không bị cắt (ngân sách dài):**

| Thuật toán | Mạng | Chế độ | Số mẫu | Trung vị | Max | Trạng thái |
|:---|:---|:---|:---:|---:|---:|:---|
| MILP | france | alone | 10 | 0.886 s | 2.769 s | optimal=10 |
| MILP | france | loaded | 70 | 1.417 s | 4.438 s | optimal=70 |
| MILP | polska | alone | 5 | 33.57 ms | 0.116 s | optimal=5 |
| MILP | polska | loaded | 35 | 55.38 ms | 0.191 s | optimal=35 |
| MILP | ta2 | alone | 10 | 7.254 s | 38.238 s | optimal=10 |
| MILP | ta2 | loaded | 70 | 24.135 s | 88.574 s | optimal=70 |

**Đầy tải / alone ở ngân sách dài (ghép theo sự kiện):**

| Thuật toán | Mạng | Tỉ lệ trung vị [min–max] | Lệch giữa các bản sao |
|:---|:---|:---:|:---:|
| MILP | france | ×1.64 [1.48–3.86] | ×1.03 |
| MILP | polska | ×1.56 [1.50–1.60] | ×1.28 |
| MILP | ta2 | ×3.07 [2.31–3.45] | ×1.01 |

