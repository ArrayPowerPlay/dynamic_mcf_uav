# Việc cần chốt và việc cần làm

File này chỉ chứa những việc **chưa xong**: việc cần bạn chốt, việc cần đo, việc cần cài đặt. Khi một việc được chốt hoặc làm xong, ghi quyết định/kết quả vào `docs/project/DECISION_LOG.md` rồi **xóa** dòng đó khỏi file này.

Khác nhau giữa hai file:

| File | Chứa gì |
|---|---|
| `docs/project/TASKS.md` (file này) | Việc đang chờ: cần chốt, cần đo, cần cài |
| `docs/project/DECISION_LOG.md` | Quyết định đã đưa ra và những gì đã làm, kèm lý do |

Mã việc giữ nguyên mã cũ (D, I, V) để các tài liệu khác vẫn tham chiếu được. Cập nhật lần cuối: 2026-11-26 (I25 xong và xóa: runner độ nhạy, mục 62; I13: script thống kê và hình, mục 61); trước đó 2026-11-24 (I12 xong và xóa: chạy đủ lưới GA với 7 tiến trình, `configs/ga.yaml` đổi `pop_size` 100, mục 58); trước đó 2026-11-18 (V13 xong và xóa, V14(a) và V14(b) đo xong ở mục 55 và 56, V14 còn lõi/RAM 5 máy và quyết định D30); trước đó 2026-11-17 (I27 và V16 xong và xóa, S₀ tính lại trên Yen ∪ LP: mục 54); trước đó 2026-11-15 (I19 xong và xóa, I23 phần lớn xong, D11 chốt, I12 có script: mục 45; thêm D35: lựa chọn tự đặt của khung GA và B3, mục 44); trước đó 2026-11-14 (D9 đã chốt ở mục 39; D11, D15, I24 bỏ chi tiết GA, mục 40); trước đó 2026-11-11 (B1, B2 cài lại trên lớp `Algorithm`; sửa V12, I18; thêm V15; xem `DECISION_LOG.md` mục 34); trước đó 2026-11-08 (thêm D26, D27, I22, V14; bỏ I15; D15 mục 7 chốt; xem `DECISION_LOG.md` mục 30); trước đó 2026-11-05 (đã viết loader REPETITA và chọn 65 mạng Zoo; D9 và D11 chuyển sang "chốt sau"; D25: thay 6 mạng Zoo có nhiều link gần miễn phí).

## 1. Cần bạn chốt

D35, D36, D37 đã chốt 2026-11-17 (`DECISION_LOG.md` mục 44, 51, 52, 53). D10 và D20 đã chốt 2026-11-05 (`DECISION_LOG.md` mục 24, 25).

| # | Việc | Ghi chú |
|---|---|---|

Còn các việc "chốt sau" dưới đây.

**Chốt sau** (bạn quyết định 2026-11-05):

| # | Việc | Khi nào chốt |
|---|---|---|
| D11 | ~~**Lưới chỉnh GA**~~ **Đã chốt 2026-11-15** (người code GA): 9 cấu hình, `pop_size` {20, 50, 100} × `mutation_genes` {1, 2, 4}, các tham số GA khác cố định (`configs/tuning.yaml`, `DECISION_LOG.md` mục 45) | Xong; xóa dòng này ở lần dọn sau |
| D26 | **Hạn nộp thật và phân công P1–P4** (đề xuất mới 2026-11-08, mỗi người một thuật toán: P1 WIR-GA + mã hóa GA, P2 B3 + tuning/độ nhạy, P3 B2 + B5 + vận hành máy, P4 MILP/B4/LP + hạ tầng, thống kê, phần chung bài báo) — `WORKS.md` đang giả định hạn 29/11/2026 và phân công như trên; chưa được xác nhận | Họp nhóm đầu tuần 1 |
| D27 | ~~Thứ tự các bước tuning~~ **Đã chốt 2026-11-09** (`DECISION_LOG.md` mục 33): bỏ bước kiểm tra ρ; pha tuning còn hai bước: (1) lưới GA ở ρ = 0,4 và λ = 1 × c̄ (sau I19), (2) tham số riêng của WIR-GA và B5. Độ nhạy chạy sau, không chỉnh lại | Xong; xóa dòng này ở lần dọn sau |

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
| V15 | **`path_set_time` của sự kiện `congestion` lớn bất thường** | Thấy khi chạy thử B1, B2 2026-11-11 (abilene, medium, seed 0): khoảng 3,6–4,7 s với `congestion` so với khoảng 0,015 s với `link_failure`. Cột này đo `update_candidates` trong `run.py`, không thuộc thuật toán. Chưa điều tra |

## 3. Cần cài đặt

| # | Việc | Ghi chú |
|---|---|---|
| I13 | `src/experiments/`: chạy 20 seed (D13), kiểm định thống kê, lưu CSV, vẽ hình | **Một phần cài 2026-11-07:** bộ chạy `src/experiments/run.py` + `scripts/run_experiment.py` + `configs/experiments.yaml` (chuỗi riêng mỗi thuật toán, tập đường cập nhật tăng dần, CSV có `path_set_time`, 1 test); chỉ mới chạy thử Abilene 1 seed (time_limit 3 s). **Kiểm định thống kê và vẽ hình: script đã có 2026-11-26 (cả % khối lượng bị bỏ tính ngược từ CSV)** (`scripts/analyze_results.py`, `DECISION_LOG.md` mục 61). Còn: chạy đủ 20 seed cho mọi thuật toán rồi chạy script trên dữ liệu đủ. Ghi chú cũ: Mỗi thuật toán chạy chuỗi sự kiện của riêng nó (`PATH_REPRESENTATION.md` mục 7). Mỗi kịch bản chạy mỗi thuật toán một lần, seed thuật toán = chỉ số seed kịch bản (`DECISION_LOG.md` mục 25) |
| I22 | Bộ chạy chia việc cho 5 máy **theo seed** (máy $m$ lấy các seed của mình trên mọi mạng, chia theo số tiến trình nếu máy khác nhau), mọi thuật toán của một kịch bản chạy cùng một máy, mỗi máy ghi CSV riêng rồi gộp, bỏ qua khóa (mạng, mức, seed, thuật toán) đã có để chạy tiếp được | Quyết định 2026-11-08 (`DECISION_LOG.md` mục 30); **chuyển sang P4 ở tuần 2** (hạn 17/11, mục 33). *(2026-11-26: đã có trong code: `configs/machines.yaml`, `src/experiments/machines.py`, cờ `--machine` và `--resume` của `run_experiment.py`; dòng này chờ xóa khi nhóm xác nhận.)* |
| I23 | **Phần còn lại của cấu trúc output** (`DATA_LAYOUT.md` mục B.5) | Cấu trúc thư mục, `run_meta.yaml`, ba cột `experiment`/`variant`/`variant_params` đã cài 2026-11-15 (P2, `DECISION_LOG.md` mục 45); S₀ đã cài (P4, nhánh `feat/milp-on-algorithm`). `--resume` và ghi file qua tên tạm đã cài 2026-11-17 (P3, `DECISION_LOG.md` mục 49). I23 xong, xóa dòng này ở lần dọn sau |
| I26 | S₀: kiểm tra cả `instance_seed` khi đọc file (`src/experiments/initial.py`) | Chỉ lệch khi đặt `num_demands` (chọn tập con luồng theo seed); mặc định `null` nên chưa ảnh hưởng. Việc của P4 |
| I28 | **Case study** (yêu cầu tuần 7–9 của đề môn học): một kịch bản minh họa, vẽ mạng UAV trước và sau một sự kiện, đường đi của vài luồng bị ảnh hưởng ở lời giải cũ, B2 và WIR-GA; kèm vài số (churn, Gap, thời gian). Hình vào `figures/` | Đã đồng ý 2026-11-26 (`DECISION_LOG.md` mục 64). Chưa làm; đề xuất dùng một mạng nhỏ đã có kết quả (ví dụ trong tập độ nhạy) |
| I29 | **Tìm hiểu so sánh với SOTA** (yêu cầu tuần 7–9 của đề môn học): (1) có thuật toán nào mạnh hơn B4 / MILP cho multi-commodity unsplittable flow động không (đọc bài tham khảo Ni et al. 2026 và các bài cùng chủ đề); (2) MILP / B4 có đủ mạnh để coi là SOTA không: nghiệm của MILP có chứng minh tối ưu trong 30 s không, Gap của B4 so với cận dưới LP ra sao; (3) quyết định có cài thêm một baseline mới hay chỉ ghi giới hạn trong báo cáo | Ghi 2026-11-26 theo yêu cầu của bạn; chưa làm. Hiện coi B4 là baseline mạnh nhất (`BASELINE.md` mục 6) |
| I30 | **Bảng tĩnh cho Pha 1** (đề môn học: Pha 1 bắt buộc có kết quả baseline trên benchmark công bố): bài toán lúc t = 0 (chưa có sự kiện, không có churn), mỗi mạng test (68) một dòng. **Thiết kế đã chốt 2026-11-27** (`DECISION_LOG.md` mục 66): (1) MILP chạy lại 30 s, 1 luồng (cùng ngân sách với B1, B3 và với Pha 2; không đọc S₀ vì S₀ không ghi thời gian và chạy bằng code đa luồng cũ); (2) B3 30 s × 5 seed, báo trung bình ± độ lệch (GA có ngẫu nhiên; LP, MILP, B1 chạy 1 lần); B2, B4, B5, WIR-GA không có (cần lời giải cũ); (3) cận dưới LP đọc `lp_bounds[0]` của file kịch bản (cùng `lp.py`, cùng số Gap Pha 2 dùng), kèm test tính lại khớp số đã lưu. Chỉ bảng mô tả, không kiểm định. Toàn bộ chạy trên **một máy (máy 5)** để công bằng. CSV ở `results/static/` | **Phân việc (chốt 2026-11-27), code ở phiên sau:** (a) code `scripts/run_static.py` + `configs/static.yaml` + test: bạn; (b) code phần làm bảng từ CSV tĩnh (Gap trung bình theo nhóm mạng, bảng LaTeX), thêm vào script thống kê: HuyA; (c) chạy trên máy 5: bạn; (d) viết đoạn Pha 1 trong mục Results: Nhẫn |
| I31 | **Ép HiGHS dùng 1 luồng: code xong 2026-11-27** (nhánh `feat/highs-one-thread`, `DECISION_LOG.md` mục 65; đo: CPU/thời gian thật 1,22 → 1,04, chậm hơn khoảng 13%). **Còn: chạy lại `milp` và `milp_old` trên mọi máy** (thí nghiệm chính, scalability; độ nhạy có `milp_old`) bằng thư mục chạy mới, không `--resume` thư mục cũ | **Chốt 2026-11-27: mỗi máy tự chạy lại seed của mình** (giữ quy tắc I22: mọi thuật toán của một kịch bản chạy cùng một máy, để so thời gian công bằng; khoảng 1–1,5 giờ mỗi máy cho phần chính). **Phiên sau: giao thẳng cho từng máy bằng GitHub issue** (một issue mỗi máy: lệnh chạy, thư mục mới, gửi kết quả cho HuyA). Chờ PR #28 nhập `main` |
| I32 | **Ablation WIR-GA: bộ chạy và thiết kế chạy.** Các biến thể đã có trong `configs/wir_ga.yaml` (mục `variants`: `full`, `no_anchor`, `no_prefer`, `no_impact`, `no_memory`, `no_warm`, `no_revert`, `b3_like`). **Bộ chạy `--experiment ablation` chưa viết**: `WORKS.md` mục 16 giao cho Nhẫn cùng với bộ chạy độ nhạy, nhưng PR #21 chỉ giao phần độ nhạy. Mục 1 của `WORKS.md` (Huy) mới định 3 biến thể, khác 7 + B3 trong config; `WIR_GA.md` mục 8 ghi chạy trên tập chỉnh (đã lỗi thời, nay là tập độ nhạy, D31); `STATISTICAL_TESTING_PLAN.md` chưa có mục ablation. Đề xuất thiết kế: tập độ nhạy (11 mạng), mức vừa, λ = 1 × c̄, 10 seed (2 mỗi máy, `configs/machines.yaml` thêm `ablation: 2`), 30 s, chạy sau thí nghiệm chính; chỉ chạy WIR-GA với từng biến thể (cận trên khoảng 8 × 11 × 10 × 6 × 30 s ≈ 44 giờ CPU, khoảng 1–2 giờ trên 5 máy); so từng biến thể với `full` bằng Wilcoxon ghép theo mạng, Holm trên các cặp, chỉ số Gap và churn | **Giao Nhẫn** (bạn đồng ý 2026-11-26, vì Nhẫn đã viết `run_sensitivity.py`, bộ chạy ablation gần giống; bạn tự báo cho Nhẫn). **Đã xác nhận:** kiểm định (Wilcoxon ghép theo mạng, Holm, Gap và churn). **Cũng đã xác nhận 2026-11-26:** chạy trên tập độ nhạy (vì tập chỉnh đã dùng để chọn tham số, D31) và chỉ chạy WIR-GA với từng biến thể. Chưa làm; làm ở phiên code sau |
| I24 | Khi cài MILP từ đầu, B3 (giữ mặc định `uses_old_solution = False`) và B4, B5, WIR-GA (đặt `uses_old_solution = True`) theo D32 | Đã chốt 2026-11-14 (`DECISION_LOG.md` mục 36). Cờ, `solve()` và bộ chạy đã sửa; B1 (không dùng), B2 (dùng) và B3 (`ga_scratch`, không dùng, 2026-11-15) và B4 (`milp_old`, dùng, 2026-11-17) đã đúng. Chưa chạy lại thí nghiệm cũ |
| I14 | Thuật toán đề xuất WIR-GA: còn ablation, thí nghiệm chính | **Đã cài 2026-11-17** (`wir_ga.py`, `WIR_GA.md`, `DECISION_LOG.md` mục 50); lưới riêng 3 × 3 đã chỉnh xong 2026-11-25 (mục 59) |
| I17 | Đưa các script đo tạm (đang nằm ngoài repo) vào `scripts/` | Đã thêm `scripts/scenario_stats.py` (2026-11-05). Còn các script đo ở `EVENTS_GENERATION.md` mục 7.1 và `DATA_PREPARATION.md` mục 6 |
| I18 | Cài baseline B5 (sửa rồi leo đồi), mô tả ở `docs/methods/BASELINE.md` mục 7 | **Đã cài 2026-11-23** (`repair_ls.py`, `configs/repair_ls.yaml`, `tests/test_repair_ls.py`, `DECISION_LOG.md` mục 57). Bước đặt lại một luồng tự chọn đường theo $d_k c(P) + \lambda [P \ne$ đường cũ$]$ thay cho `greedy_route(order=[k])` (greedy không biết churn). Có thêm bước "nhường chỗ" cho luồng bị bỏ (`make_room`, chốt cùng ngày). **Đã chỉnh 2026-11-24:** `order` giữ `largest` (`DECISION_LOG.md` mục 60); còn thí nghiệm chính |
| I20 | Chuyển MILP và B4 sang `highspy` để warm start thật (đưa lời giải B2 (D33) cho solver) | `highspy` đã thêm 2026-11-05 (D18); bạn để sau |
| I21 | Tăng tốc dựng tập đường, dùng chung cho mọi thuật toán (D21): lưu tập đường ở mạng lúc đầu một lần cho mỗi instance; sau mỗi sự kiện chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh/nút bị mất | Đã chốt 2026-11-05 (`DECISION_LOG.md` mục 22). **Đã cài 2026-11-07:** `update_candidates` + test khớp dựng lại, D24 trong `solve`, cột `path_set_time` trong bộ chạy. Còn lại: đo lợi ích trên mạng lớn (trên Abilene gần như không nhanh hơn). Yêu cầu gốc, cần test: kết quả giống hệt dựng lại từ đầu. Cách tính thời gian đã chốt (D24, mục 23): thời gian cập nhật tập đường ghi ở cột riêng, không trừ vào 30 s; cột `path_set_time` đã có trong CSV kết quả (`DATA_LAYOUT.md`) |
| I8 | Viết các giả định và hạn chế vào báo cáo (U7) | Danh sách ở `docs/project/LIMITATIONS.md` và `docs/datasets/DATA_PREPARATION.md` mục 7 |
