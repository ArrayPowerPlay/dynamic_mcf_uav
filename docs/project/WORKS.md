# Kế hoạch 3 tuần cho 4 thành viên

Cập nhật: 2026-11-09. Quyết định đã chốt: `DECISION_LOG.md` mục 29, 30, 31. Việc còn chờ: `TASKS.md` (mã D, I, V). Hướng dẫn kỹ thuật cho người code: `docs/guide/ALGORITHM_GUIDE.md` (cách viết và chạy một thuật toán) và `docs/guide/DATA_LAYOUT.md` (cấu trúc file kịch bản và kết quả).

**Giả định (chưa xác nhận, D26):** hạn nộp **29/11/2026**; 4 thành viên (P1–P4) cộng **người điều phối** (không nhận thuật toán hay phần bài báo); 5 máy (mỗi thành viên một máy, máy thứ 5 của người điều phối), mỗi máy chạy khoảng 7 tiến trình song song. Số lõi thật và thời gian thật chưa đo (V13, V14).

## 1. Phạm vi

| Hạng mục | Nội dung |
|---|---|
| Thí nghiệm chính | 68 mạng test × 3 mức sự kiện × 20 seed = **4080 kịch bản**, ρ = 0,4 |
| Bảng chính (6 thuật toán) | B2, B3, MILP từ đầu, B4 `churn`, B5, **WIR-GA** (thuật toán đề xuất) |
| Phụ lục | B1 (greedy). B4 `fix` không chạy. Cận dưới LP chỉ dùng để tính gap |
| Thí nghiệm phụ | Tuning (tập chỉnh, 11 mạng, 5 seed); độ nhạy ρ, λ, `k_paths` và tham số GA (tập độ nhạy, 11 mạng, 10 seed, mức vừa); ablation WIR-GA (tập độ nhạy); scalability (`brain`, K = 1000 … 14311) |
| Báo cáo | Dạng bài báo: Abstract, Introduction, Related Work, Proposed Method, Experiment Results, Discussion, Conclusion |

**Lưu ý nền tảng.** Code hạ tầng đã xong: lớp trừu tượng `Algorithm` (`src/algorithms/base.py`), bộ chạy, hàm chấm điểm, kịch bản (ρ = 0,4 / 0,6 / 0,8). **Các thuật toán chưa có trong code.**

## 2. Nguyên tắc chia việc

1. Mỗi thành viên **sở hữu** một nhóm thuật toán: tự cài, tự test, tự chỉnh tham số riêng, tự viết mục bài báo về nó (mô tả, độ phức tạp, kết quả riêng) và tự chạy phần thí nghiệm được giao.
2. Thuật toán chạy **rất nhanh** (B1, B2) thì người giữ nó nhận thêm một thuật toán nặng (P3: B5) hoặc thí nghiệm phụ. Thuật toán nặng nhất (WIR-GA) được **chia đôi theo seed** giữa hai máy.
3. Có **một chủ bài báo** (P3) chịu trách nhiệm tính nhất quán toàn bài: đọc, sửa, gộp, thống nhất ký hiệu và giọng văn. Các thành viên vẫn tự viết mục của mình.
4. Mỗi thuật toán có **một người kiểm chéo** (mục 4) đọc code và chạy lại test trước khi coi là xong.
5. Mọi thuật toán so sánh dưới cùng điều kiện (cùng tập đường, cùng lời giải ban đầu, cùng ngân sách, cùng hàm chấm điểm). Chỉ chạy thí nghiệm chính sau khi người điều phối chốt D9 (ngân sách mỗi sự kiện) và tham số đã đóng băng.

## 3. Vai trò

| | Thuật toán (code + chạy) | Việc nghiên cứu / chung | Phần bài báo |
|---|---|---|---|
| **P1** | **WIR-GA** (viết mới, nặng nhất). Ablation WIR-GA | Chốt cách biểu diễn đường đi và mã hóa cá thể GA trước khi cài WIR-GA v1; tham số riêng của WIR-GA (trên tập chỉnh); ý tưởng cải tiến (I14, I16) | Proposed Method (giả mã), **độ phức tạp của WIR-GA**, Discussion (vì sao thắng hoặc thua) |
| **P2** | **B3** (GA từ đầu; chuyển từ code cũ). Khung GA dùng chung với P1 | **Tuning** (lưới GA chung), **độ nhạy** (ρ, tham số GA), **kiểm định thống kê, bảng, hình (I13)** | Mục B3, Tuning, Sensitivity, phương pháp thống kê, bảng kết quả thống kê |
| **P3** | **B1**, **B2** (chuyển), **B5** (viết mới) | **Chủ bài báo.** Đo nền V12, V13, V14; hỗ trợ chốt D9. **Độ nhạy λ và `k_paths`** | Abstract, Introduction, Related Work, mô hình bài toán, Dataset và Experimental Setup, Conclusion, Limitations (I8), mục B1, B2, B5; **soát và gộp toàn bài** |
| **P4** | **MILP**, **B4 `churn`** (chuyển), cận dưới LP (đã có). Tùy chọn I20 (`highspy`, warm start thật) | **Hạ tầng:** MILP trước tiên (đang là `initial_algorithm`), I19 (λ theo c̄), I22 (chạy chia theo seed, chạy tiếp được), lưu lời giải ban đầu S₀ (mục 6), cấu trúc output tuning/độ nhạy/scalability, **scalability** (sinh kịch bản các mức K lồng nhau của `brain`, chạy) | Mục MILP, B4, LP, độ phức tạp các thuật toán chính xác, Results (bảng chính), Scalability |

**Ghi chú về khối lượng.**

| Người | Cài mới | Chuyển từ code cũ | Nghiên cứu | Máy chạy | Viết bài |
|---|---|---|---|---|---|
| P1 | Nặng (WIR-GA) | không | Nặng | Nặng (WIR-GA nửa seed + ablation) | Vừa |
| P2 | Nhẹ | B3 | Vừa | Nặng (lưới tuning, B3) | Vừa |
| P3 | Vừa (B5) | B1, B2 | Nhẹ | Vừa (B1, B2 trọn + độ nhạy) | Nặng (chủ bài báo) |
| P4 | Vừa (hạ tầng) | MILP, B4 | Nhẹ | Nặng (MILP, B4, scalability) | Vừa |

## 4. Kiểm chéo code

Người kiểm đọc code, chạy `uv run pytest -q` và chạy thử một kịch bản nhỏ (mục 6.2 của `ALGORITHM_GUIDE.md`) trước khi nhận kết quả.

| Thuật toán | Chủ | Kiểm chéo |
|---|---|---|
| MILP, B4 | P4 | P3 |
| B1, B2, B5 | P3 | P1 |
| B3 | P2 | P1 (cùng khung GA với WIR-GA) |
| WIR-GA | P1 | P2 |
| Hạ tầng (I19, I22, lưu S₀) | P4 | P2 |

## 5. Chia việc chạy máy

Đơn vị tải dưới đây là **ước lượng thô, chưa đo**: 1,0 đơn vị = một thuật toán nặng chạy trọn bảng chính (4080 kịch bản, tối đa 30 s mỗi sự kiện, trường hợp xấu nhất khoảng 340 giờ lõi). Số đo thật phải thay thế bảng này sau V13, V14.

| Thuật toán | Cỡ | Đơn vị | Ai chạy |
|---|---|---|---|
| B1, B2 | rất nhanh (mili giây) | 0,02 mỗi cái | P3 chạy trọn |
| MILP | vừa (dừng sớm ở mạng nhỏ) | khoảng 0,6 | P4 |
| B4 `churn` | vừa | khoảng 0,6 | P4 |
| B3 | nặng | 1,0 | P2 |
| B5 | nặng | 1,0 | P3 |
| WIR-GA | nặng | 1,0 | **chia đôi theo seed**: P1 chạy seed 0–9, máy điều phối chạy seed 10–19 |
| Ablation WIR-GA | 3 biến thể × 11 mạng × 10 seed, mức vừa | khoảng 0,7 tổng | P1 |
| Tuning, độ nhạy, scalability | xem mục 7 | | P2, P3, P4 như bảng vai trò |

Tổng bảng chính khoảng 4,2 đơn vị cộng ablation 0,7; chia đều cho 5 máy mỗi máy chừng 1 đơn vị. Máy của P3 nhẹ nhất ở bảng chính (B1, B2 trọn), nên P3 nhận thêm độ nhạy λ, `k_paths` và vai trò dự phòng chạy lại phần lỗi.

**Cách chia một lần chạy** (chạy từ thư mục gốc, xem `ALGORITHM_GUIDE.md` mục 6.2):

```
# WIR-GA nửa đầu (seed 0-9) trên tập test, ba mức
uv run python scripts/run_experiment.py --dataset sndlib --split test \
  --n-seeds 10 --first-seed 0 --algorithms wir_ga --name main_wir_ga_s0
```

Mỗi thuật toán và mỗi nửa seed ghi vào thư mục kết quả riêng. Gộp bằng cột `algorithm`, `seed` khi phân tích; tên thư mục kết quả cần ghi rõ thuật toán và nửa seed.

## 6. Việc phải xong sớm (chặn người khác)

| # | Việc | Chủ | Hạn | Vì sao chặn |
|---|---|---|---|---|
| 1 | **MILP** chuyển sang lớp `Algorithm`, đăng ký tên `milp` | P4 | **11/11** | `initial_algorithm` là `milp`; chưa có thì runner không chạy được cho cả nhóm (tạm dùng cờ `--initial-algorithm`) |
| 2 | **Lưu lời giải ban đầu S₀** cho từng (ρ, mạng) ra `data/initial/rho<ρ>/<dataset>/<instance>.json` và cho runner đọc lại | P4 | 13/11 | Nếu mỗi thuật toán chạy ở lần chạy riêng mà mỗi lần dựng lại S₀ bằng MILP có giới hạn thời gian, các lần có thể ra S₀ khác nhau và phá điều kiện "cùng lời giải ban đầu". Chưa có trong code |
| 3 | **B2** chuyển sang lớp `Algorithm` | P3 | 12/11 | B4 và B5 dùng lại các bước của B2 (`keep_old`, `route_unrouted`), B1 cho `greedy_route` |
| 4 | **Chạy tiếp được** (`--resume <thư mục run>`, bỏ qua kịch bản đã có file; ghi file qua tên tạm) trong `run_experiment` | P4 | 14/11 | Máy tắt giữa chừng không được mất cả đợt |
| 5 | Cài **cấu trúc output đã chốt** cho main, tuning, độ nhạy, scalability: đặc tả đầy đủ ở `docs/guide/DATA_LAYOUT.md` mục B.5 (thư mục `results/<thí nghiệm>/<run>/<biến thể>/...`, tên biến thể liệt kê đủ tham số như `rho0.6_lam1_k10`, ba cột `experiment`, `variant`, `variant_params`, `run_meta.yaml`) | P4 | 13/11 | Tuần 2 bắt đầu chạy các thí nghiệm này |
| 6 | **Đo thời gian thật** một mạng một seed (V13), rồi chốt D9 (ngân sách mỗi sự kiện) | P3 đo, người điều phối chốt | 14/11 | Quyết định lưới tuning và thời gian cả đợt |

## 7. Tiến độ

Mốc chung: **tuần 1** 9–15/11, **tuần 2** 16–22/11, **tuần 3** 23–29/11.

| | Tuần 1 (9–15/11): cài và chốt | Tuần 2 (16–22/11): chỉnh tham số và thí nghiệm phụ | Tuần 3 (23–29/11): chạy chính và viết |
|---|---|---|---|
| **P1** | Chốt biểu diễn đường đi và mã hóa cá thể (ghi lại vào D2); WIR-GA v0 (sửa chỗ hỏng, quần thể đầu có lời giải đã sửa + bản đột biến + vài cá thể ngẫu nhiên, đột biến tập trung vào luồng bị ảnh hưởng) cùng test | WIR-GA v1; ba biến thể ablation; tham số riêng của WIR-GA trên tập chỉnh (sau khi lưới GA chung đóng băng) | 23–26/11 chạy WIR-GA seed 0–9 và ablation; 25–27/11 đọc kết quả, giải thích; viết Proposed Method và Discussion |
| **P2** | Chuyển B3; tách khung GA dùng chung với P1; viết script lưới tuning (9 cấu hình × 11 mạng × 5 seed) | **Ưu tiên máy:** chạy lưới GA, đóng băng `configs/ga.yaml` (D11, I12). Sau đó độ nhạy ρ và tham số GA trên tập độ nhạy. Viết script kiểm định, bảng, hình thử trên kết quả thật | 23–26/11 chạy B3 trọn; 25–27/11 kiểm định (Friedman, Wilcoxon-Holm), bảng, hình; viết Tuning, Sensitivity, thống kê |
| **P3** | Chuyển B2, B1 (trước 12/11); V13, V14, V12; viết Introduction, Related Work, mô hình bài toán | Cài B5; tham số riêng của B5 (tập chỉnh); độ nhạy λ và `k_paths`; viết Dataset và Setup | 23–26/11 chạy B1, B2 trọn và B5; trông máy, chạy lại phần lỗi; 27–29/11 gộp bài, soát toàn bộ, Abstract, Conclusion |
| **P4** | MILP (11/11) rồi B4; lưu S₀, chạy tiếp được, I19, cấu trúc output (mục 6) | Tham số riêng của MILP, B4 (tập chỉnh); sinh kịch bản scalability (các mức K lồng nhau của `brain`) và chạy thử; viết mục MILP, B4, LP | 23–26/11 chạy MILP, B4 trọn; scalability; 25–27/11 gộp CSV, Results (bảng chính) |
| **Điều phối** | Họp cuối tuần 1: duyệt D9, D11, D15, D26, D27 | Duyệt các quyết định phát sinh; chạy dự phòng | Máy điều phối chạy WIR-GA seed 10–19; gộp CSV |

**Mốc cứng.**
- **11/11:** MILP xong (mục 6, việc 1).
- **15/11:** họp nhóm; D9 chốt; tất cả thuật toán đã chuyển/cài đạt `pytest` và chạy thử được trên abilene.
- **22/11:** **đóng băng tham số** (lưới GA chung và tham số riêng của từng thuật toán). Trễ hơn là nguy hiểm vì chạy chính cần khoảng 1 đơn vị tải mỗi máy.
- **26/11:** hết hạn chạy chính. Còn lại chỉ phân tích và viết.
- **27/11:** mọi mục bài báo của thành viên đã nộp cho P3. **29/11:** nộp.

Cuối tuần 3: mỗi người đọc chéo một mục của người khác; chốt lệnh tái lập một dòng và README.

## 8. Phân công bài báo

| Mục | Người viết chính | Người soát |
|---|---|---|
| Abstract, Introduction, Related Work | P3 | P2 |
| Mô hình bài toán, Dataset, Experimental Setup | P3 | P4 |
| Proposed Method (WIR-GA), độ phức tạp WIR-GA | P1 | P3 |
| Mô tả baseline: B1, B2, B5 | P3 | P1 |
| Mô tả baseline: B3 | P2 | P1 |
| Mô tả baseline: MILP, B4, LP; độ phức tạp các thuật toán chính xác | P4 | P3 |
| Tuning, Sensitivity, phương pháp thống kê | P2 | P4 |
| Experiment Results (bảng chính, scalability) | P4 | P2 |
| Discussion | P1 (nhiều ý) + P3 (gộp) | P4 |
| Conclusion, Limitations | P3 | cả nhóm |

**Chủ bài báo (P3)** soát mọi mục trước 28/11: cùng ký hiệu toán học, cùng cách gọi tên thuật toán, đủ tài liệu tham khảo, tuân theo cấu trúc đề yêu cầu, số liệu trong lời văn khớp bảng.

## 9. Quy tắc phối hợp (đề xuất, người điều phối sửa nếu khác)

- Mỗi người làm trên nhánh riêng `feat/<tên-thuật-toán>`, gộp vào `main` sau khi người kiểm chéo duyệt.
- Không sửa `src/core/evaluate.py`, `src/core/candidates.py`, `src/algorithms/base.py`, `src/experiments/run.py` hay file kịch bản; cần sửa thì báo người điều phối.
- Không commit `results/` mà chưa hỏi. Không ghi đè, không xóa kết quả của người khác.
- Thêm thư viện mới phải hỏi trước (`uv add`).
- Gặp chỗ chưa rõ về bài toán hoặc cách hệ thống chạy thì **hỏi trước**, không tự đoán.

## 10. Rủi ro và cách cắt

| Rủi ro | Xử lý |
|---|---|
| WIR-GA trễ (P1) | P3 hỗ trợ sau khi xong B5 (hai thuật toán cùng dựa trên bước sửa của B2) |
| Tải máy lớn hơn ước lượng | Cắt theo thứ tự: I16 và V5–V11; I20 (`highspy`); lưới tuning 27 cấu hình (giữ 9); số mạng test (lấy mẫu phân tầng theo cỡ và nguồn). **Không** cắt số seed (đề yêu cầu 20–30) |
| MILP trễ | Chạy thử bằng `--initial-algorithm` với thuật toán khác, nhưng **kết quả chính phải dùng `milp`** |
| Máy hỏng | Chạy tiếp được (mục 6, việc 4) cho phép máy khác nhận nốt phần còn lại |
| Ước lượng sai | Đo thật ở V13, V14 trước khi chạy chính và sửa lại mục 5 |
