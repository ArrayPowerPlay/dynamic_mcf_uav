# results/benchmarks: kết quả đo giờ máy (V13) và tải song song, RAM (V14)

Do `scripts/benchmark_v13_v14.py` và `scripts/compare_benchmark_runs.py` tạo ra. Mỗi lần chạy là một thư mục mới,
**không sửa tay và không ghi đè**. Thư mục `smoke_*` (nếu có) chỉ là lần thử script, không phải kết quả.

## Các thư mục hiện có

| Thư mục | Lệnh | Dùng để làm gì |
|:---|:---|:---|
| `v13_v14_20261118_201436/` | `python scripts/benchmark_v13_v14.py` | **Lần đo chính.** B2, MILP, B3 trên polska, france, ta2; `time_limit` 30 s; mỗi mạng 1 lần alone (1 tiến trình) và 7 bản sao cùng lúc; kèm đo RAM trên ta2 |
| `alone2_20261118_222111/` | `... --name alone2 --modes alone --skip-ram` | **Lần alone thứ hai**, cùng cấu hình lần đo chính, để biết nhiễu nền giữa hai lần chạy một mình |
| `milp1000_20261118_223730/` | `... --name milp1000 --algorithms milp --time-limit 1000 --skip-ram` | **MILP với ngân sách 1000 s** (alone và 7 bản sao, 3 mạng) để biết các mẫu bị cắt ở 30 s thật ra cần bao lâu để tối ưu |
| `comparison_20261118_224948/` | `python scripts/compare_benchmark_runs.py --baseline v13_v14_20261118_201436 --alone2 alone2_20261118_222111 --long milp1000_20261118_223730` | **Đối chiếu ba lần chạy trên**: nhiễu nền, hiệu ứng của 7 tiến trình so với nhiễu, và kết quả của các mẫu bị cắt khi cho 1000 s |

`time_limit` 1000 s chỉ dùng cho phép đo này; `configs/experiments.yaml` (cấu hình chạy thật) vẫn là 30 s (D9/D39).

## Mỗi thư mục chạy (`v13_v14_*`, `alone2_*`, `milp1000_*`) có gì

| File | Tác dụng |
|:---|:---|
| `events.csv` | **Số liệu thô**, mỗi dòng là một (sự kiện, thuật toán, bản sao). Cột chính: `instance`, `algorithm`, `t` (sự kiện), `event_kind`, `mode` (`alone` hoặc `loaded`), `copy` (1 với alone; 1–7 với đầy tải), `runtime` (**giây của `solve()`**, số cần tìm), `path_set_time` (giây dựng tập đường Yen, ngoài `runtime`, D24), `lp_path_time` (giây giải đường LP, ngoài `runtime`), `status` (`optimal`, `time_limit` hoặc `done`), `n_evals` (số lần gọi fitness), `objective`, `lp_bound`, `ratio`, `feasible`, `n_dropped`, `size_category`, và **`note`** (ghi chú tự sinh theo luật: chạm time_limit, vượt ngân sách, không khả thi hoàn toàn; để trống nếu bình thường) |
| `summary.csv` | Tóm tắt mỗi (mạng, thuật toán, chế độ) một dòng: số sự kiện, trung bình/trung vị/max `runtime`, đếm `status`, trung vị `n_evals`, hệ số đầy tải/alone (`ratio_*`), độ lệch giữa các bản sao (`copy_spread`) và `note` |
| `report.md` | **Bản đọc cho người**: 1 thông số chạy và máy đo; 2 bảng kết quả kèm cột Ghi chú; 3 so sánh alone với đầy tải theo cặp (V14a); 4 giờ máy của một kịch bản (giải, dựng đường Yen, đường LP, phần còn lại, RAM); 5 RAM trên mạng lớn (V14b, chỉ khi không dùng `--skip-ram`); 6 giới hạn của phép đo |
| `run_meta.yaml` | **Để tái lập**: lệnh đã chạy, git commit (có `-dirty` nếu code chưa commit), `time_limit`, cấu hình benchmark thực tế và bản chụp mọi `configs/*.yaml` |

## Thư mục `comparison_*`

| File | Tác dụng |
|:---|:---|
| `comparison.md` | Bản đọc: (1) nhiễu nền giữa hai lần alone và kết luận hiệu ứng 7 tiến trình có "rõ hơn nhiễu" không; (2) các mẫu bị cắt ở 30 s và kết quả của chúng khi cho 1000 s; thời gian MILP không bị cắt; tỉ lệ đầy tải/alone ở 1000 s |
| `noise.csv` | Số liệu của mục (1): trung vị, p25, p75, min, max của tỉ lệ alone lần hai / lần một; tỉ lệ đầy tải/alone theo từng lần alone; kết luận |
| `cut_cases.csv` | Số liệu của mục (2): từng (lần chạy 30 s, mạng, chế độ, sự kiện) có mẫu chạm `time_limit`, và `runtime`, `status`, `objective` của cùng sự kiện ở lần chạy 1000 s |

## Cách đọc nhanh
- Muốn biết "một sự kiện mất bao nhiêu giây": cột `runtime` của `events.csv`, hoặc bảng mục 2 của `report.md`.
- Muốn biết "chạy 7 tiến trình có chậm đi không": mục 3 của `report.md` (ghép theo cặp) và mục 1 của `comparison.md` (so với nhiễu).
- Muốn ước giờ máy một kịch bản: mục 4 của `report.md` (nhớ cộng cả cột dựng đường, vì nằm ngoài `runtime`).
- Mọi nhận xét trong `report.md` và `comparison.md` được tính từ dữ liệu, không viết sẵn; chỉ mục "Giới hạn" là chữ cố định, mô tả thiết kế phép đo.
