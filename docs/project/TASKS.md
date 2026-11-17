# Việc cần chốt và việc cần làm

File này chỉ chứa những việc **chưa xong**: việc cần bạn chốt, việc cần đo, việc cần cài đặt. Khi một việc được chốt hoặc làm xong, ghi quyết định/kết quả vào `docs/project/DECISION_LOG.md` rồi **xóa** dòng đó khỏi file này.

Khác nhau giữa hai file:

| File | Chứa gì |
|---|---|
| `docs/project/TASKS.md` (file này) | Việc đang chờ: cần chốt, cần đo, cần cài |
| `docs/project/DECISION_LOG.md` | Quyết định đã đưa ra và những gì đã làm, kèm lý do |

Mã việc giữ nguyên mã cũ (D, I, V) để các tài liệu khác vẫn tham chiếu được. Cập nhật lần cuối: 2026-11-15 (I19 xong và xóa, I23 phần lớn xong, D11 chốt, I12 có script: mục 45; thêm D35: lựa chọn tự đặt của khung GA và B3, mục 44); trước đó 2026-11-14 (D9 đã chốt ở mục 39; D11, D15, I24 bỏ chi tiết GA, mục 40); trước đó 2026-11-11 (B1, B2 cài lại trên lớp `Algorithm`; sửa V12, I18; thêm V15; xem `DECISION_LOG.md` mục 34); trước đó 2026-11-08 (thêm D26, D27, I22, V14; bỏ I15; D15 mục 7 chốt; xem `DECISION_LOG.md` mục 30); trước đó 2026-11-05 (đã viết loader REPETITA và chọn 65 mạng Zoo; D9 và D11 chuyển sang "chốt sau"; D25: thay 6 mạng Zoo có nhiều link gần miễn phí).

## 1. Cần bạn chốt

D35, D36, D37 đã chốt 2026-11-17 (`DECISION_LOG.md` mục 44, 51, 52, 53). D10 và D20 đã chốt 2026-11-05 (`DECISION_LOG.md` mục 24, 25).

| # | Việc | Ghi chú |
|---|---|---|
| D38 | **Thêm biến thể "Yen thuần" (`lp_paths: false`) vào thí nghiệm độ nhạy?** Hiện độ nhạy có 8 biến thể (gốc, ρ 0,6 và 0,8, λ 0 / 0,5 / 2, `k_paths` 5 / 20); thêm 1 là 9, tốn thêm khoảng 1/8 giờ máy của phần độ nhạy | Lợi: cho báo cáo một phép so Yen thuần với Yen ∪ LP trên cùng thuật toán. S₀ của biến thể này đã có sẵn ở `data/initial/rho0.4/` |

Còn các việc "chốt sau" dưới đây.

**Chốt sau** (bạn quyết định 2026-11-05):

| # | Việc | Khi nào chốt |
|---|---|---|
| D11 | ~~**Lưới chỉnh GA**~~ **Đã chốt 2026-11-15** (người code GA): 9 cấu hình, `pop_size` {20, 50, 100} × `mutation_genes` {1, 2, 4}, các tham số GA khác cố định (`configs/tuning.yaml`, `DECISION_LOG.md` mục 45) | Xong; xóa dòng này ở lần dọn sau |
| D15 | **Xác nhận các lựa chọn tôi tự đặt khi cài baseline**: (1) greedy và MILP từ chối luồng vừa khít dung lượng (`fit_tol`); (2) B4 chọn lời giải theo luật Deb (khả thi trước) thay vì tăng hệ số phạt; (3) B2 thử định tuyến lại luồng đã bị bỏ ở bước trước; (4) B2 không đổi đường của luồng còn hợp lệ; (5) B4 chỉ có một dạng: MILP phạt đổi đường (`DECISION_LOG.md` mục 30, 33); (6) B4 trả lời giải tốt hơn giữa MILP và B2. Chi tiết: `DECISION_LOG.md` mục 6, 7, 9, 10 | Sau khi cài và chạy thử từng thuật toán |
| D26 | **Hạn nộp thật và phân công P1–P4** (đề xuất mới 2026-11-08, mỗi người một thuật toán: P1 WIR-GA + mã hóa GA, P2 B3 + tuning/độ nhạy, P3 B2 + B5 + vận hành máy, P4 MILP/B4/LP + hạ tầng, thống kê, phần chung bài báo) | `WORKS.md` đang giả định hạn 29/11/2026 và phân công như trên; chưa được xác nhận | Họp nhóm đầu tuần 1 |
| D27 | ~~Thứ tự các bước tuning~~ **Đã chốt 2026-11-09** (`DECISION_LOG.md` mục 33): bỏ bước kiểm tra ρ; pha tuning còn hai bước: (1) lưới GA ở ρ = 0,4 và λ = 1 × c̄ (sau I19), (2) tham số riêng của WIR-GA và B5. Độ nhạy chạy sau, không chỉnh lại | Xong; xóa dòng này ở lần dọn sau |

## 2. Cần đo

| # | Việc | Ghi chú |
|---|---|---|
| V12 | **(Tùy chọn, làm nếu còn thời gian)** Đo lại luật đuổi của B2 (`evict_rule`) ở cấu hình sự kiện hiện tại | Đã chốt giữ `largest` (2026-11-09), không chặn việc nào. Bản so cũ chạy ở cấu hình sự kiện cũ nên đã xóa. `scripts/compare_evict_rules.py` đã bị xóa (commit `6107c45`); nếu làm thì viết lại trên lớp `Repair`, đổi luật bằng `get_algorithm("repair", config={"evict_rule": ...})`. Không làm thì báo cáo ghi rõ là chưa đo lại |
| V13 | **Chạy thử 3 mạng của tập tuning (nhỏ, vừa, lớn), 1 seed** để đo thời gian thật trước khi chỉnh GA | Để biết thời gian chạy thật trước khi chạy lớn (ngân sách 30 s đã chốt, D39) |
| V4 | Số sự kiện thực hiện được khi chỉ yêu cầu các đầu cuối liên thông | Đã đo số sự kiện thực tế của toàn bộ kịch bản hiện tại (`EVENTS_GENERATION.md` mục 7.2, chấp nhận ít sự kiện). Còn lại: chưa đo khi chỉ yêu cầu đầu cuối liên thông |
| V5 | Số cầu và nút lá thay đổi thế nào sau khi bỏ nút (0, 0) | |
| V6 | Đối chiếu sha256 các file SNDlib với bản chính thức | Hiện lấy từ bản sao GitHub vì trang chính thức lỗi chứng chỉ |
| V7 | Vì sao hai thư mục `inverseCapacity` và `unary` của REPETITA có ma trận lưu lượng khác nhau | Hai bộ tương đương về độ khó nên đang dùng `inverseCapacity`; chưa rõ cách REPETITA sinh lưu lượng |
| V8 | Đơn vị của `bw` và `delay` trong REPETITA | Hiện chỉ là suy luận |
| V9 | Giấy phép phần dữ liệu REPETITA bổ sung | Có thể hỏi tác giả nếu cần đăng lại dữ liệu đã chỉnh |
| V10 | Thí nghiệm riêng về "UAV tự ngắt" (nếu cần thêm bằng chứng) | Chỉ 5/26 mạng SNDlib và không mạng REPETITA nào có loại sự kiện này |
| V11 | Vì sao `Roedunet#2` ghi 1560 luồng trong `configs/network_split.yaml` nhưng chỉ còn 1524 sau `build_instance` | Chưa tìm hiểu (hoãn 2026-11-05). Có thể do bước làm sạch bỏ luồng; kiểm tra xem các mạng khác có lệch số luồng không |
| V14 | **Đo khi chạy 7 tiến trình mỗi máy (giả định 8 lõi):** (a) thời gian một kịch bản chạy một mình so với lúc đầy tải, có lệch không; (b) RAM trên mạng lớn ($K \ge 1000$). Số lõi thật của 5 máy khác nhau | Cần trước khi chạy full; kèm V13 |
| V16 | **Kiểm tra hợp lý tập Yen ∪ LP sau khi cài** (`PATH_REPRESENTATION.md` mục 9): trên 2–3 mạng SNDlib chật (ρ cao), 1–3 seed, mọi sự kiện: số đường LP thêm cho mỗi luồng, thời gian LP + phân rã so với Yen (kể cả mạng lớn), LP theo đường trên tập mới bằng cận dưới LP; chạy thử MILP, B2, B3, WIR-GA xem GA có chậm rõ rệt không | Không còn là điều kiện quyết định; nếu số đo bất thường thì mở lại D37 |
| V15 | **`path_set_time` của sự kiện `congestion` lớn bất thường** | Thấy khi chạy thử B1, B2 2026-11-11 (abilene, medium, seed 0): khoảng 3,6–4,7 s với `congestion` so với khoảng 0,015 s với `link_failure`. Cột này đo `update_candidates` trong `run.py`, không thuộc thuật toán. Chưa điều tra |

## 3. Cần cài đặt

| # | Việc | Ghi chú |
|---|---|---|
| I12 | Chỉnh tham số GA theo `HYPERPARAMETERS.md` mục 5 | **Script đã có 2026-11-15** (`scripts/tune_ga.py`, lưới ở `configs/tuning.yaml`: `pop_size` {20, 50, 100} × `mutation_genes` {1, 2, 4}, D11 chốt 9 cấu hình). Còn: chạy đủ lưới (tối đa 33,4 giờ CPU, khoảng 4,8 giờ với 7 tiến trình), chép cấu hình thắng vào `configs/ga.yaml`, ghi vào `DECISION_LOG.md` |
| I13 | `src/experiments/`: chạy 20 seed (D13), kiểm định thống kê, lưu CSV, vẽ hình | **Một phần cài 2026-11-07:** bộ chạy `src/experiments/run.py` + `scripts/run_experiment.py` + `configs/experiments.yaml` (chuỗi riêng mỗi thuật toán, tập đường cập nhật tăng dần, CSV có `path_set_time`, 1 test); chỉ mới chạy thử Abilene 1 seed (time_limit 3 s). Còn: kiểm định thống kê, vẽ hình, WIR-GA, B5, chạy đủ 20 seed. Ghi chú cũ: Mỗi thuật toán chạy chuỗi sự kiện của riêng nó (`PATH_REPRESENTATION.md` mục 7). Mỗi kịch bản chạy mỗi thuật toán một lần, seed thuật toán = chỉ số seed kịch bản (`DECISION_LOG.md` mục 25) |
| I22 | Bộ chạy chia việc cho 5 máy **theo seed** (máy $m$ lấy các seed của mình trên mọi mạng, chia theo số tiến trình nếu máy khác nhau), mọi thuật toán của một kịch bản chạy cùng một máy, mỗi máy ghi CSV riêng rồi gộp, bỏ qua khóa (mạng, mức, seed, thuật toán) đã có để chạy tiếp được | Quyết định 2026-11-08 (`DECISION_LOG.md` mục 30); **chuyển sang P4 ở tuần 2** (hạn 17/11, mục 33) |
| I23 | **Phần còn lại của cấu trúc output** (`DATA_LAYOUT.md` mục B.5) | Cấu trúc thư mục, `run_meta.yaml`, ba cột `experiment`/`variant`/`variant_params` đã cài 2026-11-15 (P2, `DECISION_LOG.md` mục 45); S₀ đã cài (P4, nhánh `feat/milp-on-algorithm`). `--resume` và ghi file qua tên tạm đã cài 2026-11-17 (P3, `DECISION_LOG.md` mục 49). I23 xong, xóa dòng này ở lần dọn sau |
| I25 | **Runner cho thí nghiệm độ nhạy** (ρ, `lam_mult`, `k_paths`): mỗi biến thể phải áp đúng tham số của nó rồi mới ghi nhãn `variant`/`variant_params` | CLI `run_experiment.py` cố ý chưa nhận biến thể (`DECISION_LOG.md` mục 45); `run_experiment()` đã có sẵn tầng biến thể và `k_paths` dùng chung cho S₀ và tập đường |
| I26 | S₀: kiểm tra cả `instance_seed` khi đọc file (`src/experiments/initial.py`) | Chỉ lệch khi đặt `num_demands` (chọn tập con luồng theo seed); mặc định `null` nên chưa ảnh hưởng. Việc của P4 |
| I24 | Khi cài MILP từ đầu, B3 (giữ mặc định `uses_old_solution = False`) và B4, B5, WIR-GA (đặt `uses_old_solution = True`) theo D32 | Đã chốt 2026-11-14 (`DECISION_LOG.md` mục 36). Cờ, `solve()` và bộ chạy đã sửa; B1 (không dùng), B2 (dùng) và B3 (`ga_scratch`, không dùng, 2026-11-15) và B4 (`milp_old`, dùng, 2026-11-17) đã đúng. Chưa chạy lại thí nghiệm cũ |
| I27 | **Cài tập đường Yen ∪ LP làm tập chính** (D37, chốt 2026-11-17): `src/core/lp.py` trả luồng theo cạnh, `src/core/lp_paths.py` phân rã, `build_candidates(..., lp_paths=...)`, `configs/candidates.yaml: lp_paths: true`, S₀ lưu ở `rho<ρ>_lp`, cột `lp_path_time`, test (kể cả `lp_paths: false` cho đúng tập D2 cũ) | **Chặn mọi thứ phía sau:** S₀ phải tính lại trên tập mới, rồi tuning GA, rồi thí nghiệm chính. Danh sách file và test: `PATH_PROPOSAL.md` mục 7. Chạm `candidates.py`, `lp.py` nên cần người điều phối duyệt |
| I14 | Thuật toán đề xuất WIR-GA: còn chỉnh lưới riêng 3 × 3, ablation, thí nghiệm chính | **Đã cài 2026-11-17** (`wir_ga.py`, `WIR_GA.md`, `DECISION_LOG.md` mục 50); chưa chạy thí nghiệm nào ngoài chạy thử nhỏ |
| I16 | Cập nhật tập đường tăng dần giữa hai sự kiện (chỉ tính lại luồng bị ảnh hưởng) | Ý tưởng cho Pha 2, có thể là một phần của WIR-GA (`DECISION_LOG.md` mục 7) |
| I17 | Đưa các script đo tạm (đang nằm ngoài repo) vào `scripts/` | Đã thêm `scripts/scenario_stats.py` (2026-11-05). Còn các script đo ở `EVENTS_GENERATION.md` mục 7.1 và `DATA_PREPARATION.md` mục 6 |
| I18 | Cài baseline B5 (sửa rồi leo đồi), mô tả ở `docs/methods/BASELINE.md` mục 7 | Bạn đồng ý 2026-11-05 (D17); cài ở phiên khác. Điểm xuất phát (nghiệm B2) dựng bằng `repair.keep_old` + `repair.route_unrouted`; bước gỡ rồi đặt lại một luồng dùng `greedy.greedy_route(order=[k], base=...)` |
| I20 | Chuyển MILP và B4 sang `highspy` để warm start thật (đưa lời giải B2 (D33) cho solver) | `highspy` đã thêm 2026-11-05 (D18); bạn để sau |
| I21 | Tăng tốc dựng tập đường, dùng chung cho mọi thuật toán (D21): lưu tập đường ở mạng lúc đầu một lần cho mỗi instance; sau mỗi sự kiện chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh/nút bị mất | Đã chốt 2026-11-05 (`DECISION_LOG.md` mục 22). **Đã cài 2026-11-07:** `update_candidates` + test khớp dựng lại, D24 trong `solve`, cột `path_set_time` trong bộ chạy. Còn lại: đo lợi ích trên mạng lớn (trên Abilene gần như không nhanh hơn). Yêu cầu gốc, cần test: kết quả giống hệt dựng lại từ đầu. Cách tính thời gian đã chốt (D24, mục 23): thời gian cập nhật tập đường ghi ở cột riêng, không trừ vào 30 s; cần thêm cột này vào CSV kết quả |
| I8 | Viết các giả định và hạn chế vào báo cáo (U7) | Danh sách ở `docs/project/LIMITATIONS.md` và `docs/datasets/DATA_PREPARATION.md` mục 7 |
