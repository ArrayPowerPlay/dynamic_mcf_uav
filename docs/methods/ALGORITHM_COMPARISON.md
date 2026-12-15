# Phương pháp so sánh thuật toán

> **Cập nhật 2026-11-08 (`DECISION_LOG.md` mục 30):** bộ so sánh chính nay là WIR-GA với **5** baseline: B2, B3, MILP từ đầu, B4, B5 (nên $m=5$ phép Holm). B1 chỉ ở phụ lục. Phạm vi chạy: 68 mạng test × 20 seed × 3 mức (D31).

Ngày soạn: 2026-11-07.

**Trạng thái:** tài liệu tổng hợp. Nó gom đề xuất so sánh của nhóm (tài liệu "Báo cáo tính toán tiến hóa", mục 1–7) và đối chiếu với các quyết định đã chốt của repo. Phần chi tiết không chép lại ở đây mà trỏ về file gốc. Cột "Trạng thái" ghi **Đã chốt** (nằm trong `DECISION_LOG.md`) hoặc **Đề xuất** (chờ bạn duyệt). Tài liệu này không chép kết quả thực nghiệm (tóm tắt thí nghiệm chính ở `BASELINE.md`, mục "Kết quả thí nghiệm chính"); các con số ở mục 7 là ước tính lập trước khi chạy, trừ chỗ ghi "đo được".

## 1. Câu hỏi được trả lời

WIR-GA (sửa lời giải cũ rồi dùng GA cải thiện) có **nhanh hơn, gap nhỏ hơn, ít đổi đường hơn** so với giải lại từ đầu không? Để kết luận đáng tin, mọi thuật toán phải chạy trong cùng điều kiện, chỉ khác nhau ở thuật toán. Ví dụ đời thường: một cuộc thi nấu ăn chỉ công bằng khi mọi đội dùng cùng nguyên liệu, cùng bếp, cùng giờ; ban tổ chức không được đổi đề giữa chừng.

## 2. Nguyên tắc công bằng

| Điều kiện | Cách làm | Trạng thái |
|---|---|---|
| Cùng đầu vào | Cùng file dữ liệu, cùng cách dựng mạng UAV (độ dài link haversine, `docs/datasets/UAV_MODEL.md`), cùng $\rho$ | Đã chốt |
| Cùng nền Yen ∪ LP | Mọi thuật toán chọn trong cùng nền Yen $K=10$ cộng đường LP (D37), tính một lần mỗi sự kiện (D2, D21); thuật toán dùng lời giải cũ được cộng thêm đường cũ nếu còn hợp lệ, thuật toán giải từ đầu thì không (D32) | Đã chốt |
| Cùng lời giải ban đầu $S_0$ | MILP giải trên $G_0$ với `initial_time_limit` $=60$ s, dùng chung cho mọi thuật toán của một kịch bản | Đã chốt |
| Cùng kịch bản sự kiện | Sinh trước từ nghiệm LP, lưu file, mọi thuật toán đọc cùng file (mục 4) | Đã chốt |
| Cùng hàm chấm điểm | Chỉ một hàm `evaluate`; cùng $M$ và $\lambda$ | Đã chốt |
| Chuỗi riêng mỗi thuật toán | Lời giải trả về ở sự kiện $t$ là `old_solution` của chính thuật toán đó ở $t+1$ (không cấp lại một lời giải chung) | Đã chốt 2026-11-04 |
| Cùng công sức chỉnh | Chỉ tham số nhóm C được chỉnh, trên tập chỉnh (mục 3). Mọi thuật toán có ngân sách chỉnh tương đương | Đã chốt phần tập chỉnh; trần số cấu hình xem mục 8 |
| Cùng máy, 1 luồng | Mỗi lần chạy 1 luồng CPU (`OMP_NUM_THREADS=1`; HiGHS ép 1 luồng qua `highspy` và khóa `threads` của `configs/milp.yaml` từ 2026-11-27, I31; trước đó không ép được, `LIMITATIONS.md` E19), `PYTHONHASHSEED=0`; chạy song song tối đa 7 tiến trình mỗi máy (8 lõi − 1, D30); ghi cấu hình máy vào báo cáo; xáo thứ tự chạy thuật toán bằng seed đã ghi. Lý do 1 luồng: GA/B2 là Python đơn luồng nên MILP đa luồng sẽ có lợi thế phần cứng; tránh nhiễu thời gian thật; nhiều tiến trình 1 luồng cho nhiều giờ-lõi hơn | Đã chốt 2026-11-14 |
| Cùng cách đo giờ | `time.perf_counter`; thời gian cập nhật tập đường ghi cột riêng `path_set_time`, **không** trừ vào giới hạn của thuật toán (D24) | Đã chốt |
| Cùng ngân sách thời gian | Mọi thuật toán cùng `time_limit` = 30 s, cố định cho mọi mạng (không đổi theo cỡ mạng); số lần gọi fitness (`n_evals`) chỉ **ghi lại để thống kê**, không dùng làm điều kiện dừng hay thước so sánh | Đã chốt 2026-11-14 |

Không dùng mô hình pin. Dataset không có dữ liệu pin (`CLAUDE.md` mục 1): "UAV hết pin" chỉ là sự kiện `uav_shutdown`, chọn một UAV **chỉ làm relay** (không phải nguồn hay đích của luồng nào); không có sự kiện này ở mạng mà mọi nút đều là nguồn hoặc đích.

## 3. Dữ liệu: tập chỉnh và tập test

Tách **theo mạng**, không theo seed (quyết định 2026-11-04 và D10). Danh sách nằm ở `configs/network_split.yaml`.

| Tập | Gồm | Dùng cho |
|---|---|---|
| Tập chỉnh (11 mạng) | 4 SNDlib: `polska`, `france`, `geant`, `ta2`; 7 Topology Zoo | Chọn tham số GA và tham số riêng của từng thuật toán. **Không bao giờ** vào bảng kết quả chính |
| Tập độ nhạy (11 mạng) | 4 SNDlib: `abilene`, `nobel-eu`, `germany50`, `sun`; 7 Topology Zoo | Độ nhạy tham số và ablation. Tách khỏi tập chỉnh. **Không bao giờ** vào bảng kết quả chính |
| Tập test (68 mạng) | 17 SNDlib + 51 Topology Zoo (sau D25, D31) | Bảng kết quả chính |
| Ngoài tất cả | `brain` | Chỉ cho thí nghiệm scalability (D22, D23) |

Danh sách đầy đủ và cách bốc: `HYPERPARAMETERS.md` mục 5.1, `configs/network_split.yaml` (D31, 2026-11-08).

**Số seed sự kiện:**

| Thí nghiệm | Số seed | Trạng thái |
|---|---|---|
| Chính (tập test) | **20** | Đã chốt (D13) |
| Độ nhạy, ablation (tập độ nhạy) | 10 | Đã chốt (`DECISION_LOG.md` mục 25) |
| Chỉnh GA | 5 | Đã chốt |

Lý do chọn 20 thay vì 30 của nhóm: (1) đề bài yêu cầu 20–30, 20 là mức thấp nhất thỏa yêu cầu; (2) đơn vị thống kê là **mạng** (mục 6), nên thêm seed chỉ làm giá trị mỗi mạng ổn định hơn, không tăng số block, trong khi chi phí tăng theo tỉ lệ thuận (mục 7). Bảng power của nhóm (30 seed phát hiện 93% khác biệt lớn) tính cho một mạng đơn lẻ; sức mạnh của kiểm định chính đến từ 68 block mạng, không đến từ số seed.

Mỗi kịch bản (mạng × mức × chỉ số seed $k$) chạy mỗi thuật toán đúng một lần, seed thuật toán $=k$ (`DECISION_LOG.md` mục 25).

## 4. Kịch bản sự kiện

Sinh trước, lưu file JSON, mọi thuật toán đọc chung: `src/events/`, `docs/events/EVENTS_GENERATION.md`. Tải dùng để chọn đối tượng lấy từ nghiệm LP tách luồng (cũng là LP tính $LB_t$), nên sự kiện không phụ thuộc thuật toán nào. Quy tắc đã cài (an toàn, không làm mạng chia cắt, không tắt nút nguồn/đích) khác đề xuất của nhóm ở chi tiết:

| Mục | Đề xuất của nhóm | Repo (giữ nguyên) |
|---|---|---|
| Đứt link | 1 cạnh trong 25% tải cao nhất | 1–3 cạnh theo mức, trong top 50% tải LP (`flow_top_frac`) |
| Nghẽn | 1–3 cạnh, còn 30–70% | Còn 40–80% (nhẹ 60–80, vừa 50–70, nặng 40–60) |
| UAV tắt | Theo mô hình pin | Chọn ngẫu nhiên trong UAV chỉ-relay, theo tải qua nút |
| Cạnh cầu | Cần quy tắc dự phòng | Đã có: lọc an toàn "số mảnh liên thông không tăng" trước khi xếp hạng |
| Giải lại LP sau mỗi sự kiện | Câu hỏi mở | Có: $LP_t$ được giữ để chọn sự kiện kế và làm $LB_t$ |

Cột "Đề xuất của nhóm" ghi lại ý kiến ban đầu của nhóm; "Câu hỏi mở" nghĩa là nhóm chưa có đáp án. Cả năm hàng đều đã được repo quyết định và cài xong. Không đổi các quy tắc này vì file kịch bản đã sinh (`data/scenarios/`).

## 5. Ngân sách, cách dừng và log

- Mỗi lần gọi `solve` có giới hạn thời gian (hiện `time_limit: 30` s, `configs/experiments.yaml`), áp cho phần tìm lời giải; thời gian cập nhật tập đường tính riêng (D24).
- **Ghi log theo thời gian (anytime):** mỗi lần lời giải tốt nhất thay đổi, ghi (thời gian, objective, khả thi). Vì đã ghi hết, từ một lần chạy đọc ra được kết quả ở **bất kỳ** mốc thời gian nào (ví dụ 1 s, 5 s, 30 s; chọn mốc lúc phân tích, không cần chốt trước) cùng $T_{\text{feas}}$ (thời gian đến lời giải khả thi đầy đủ đầu tiên) và thời gian đến gap $\le 1\%$, định nghĩa ở `EVAL_METHODS.md` mục 2. Trạng thái: **đã cài ở lớp `Algorithm`** (2026-11-14): `self.score` ghi `trace` mỗi khi lời giải tốt nhất cải thiện; runner lưu toàn bộ trace ra file kèm `<mức>_seed<k>_trace.csv` và tính `t_feas`, `t_1pct`. Thuật toán không gọi `self.score` trong vòng tìm kiếm (greedy, repair, MILP) chỉ có một điểm cuối. MILP muốn có trace thật thì cần callback của HiGHS (`highspy`) hoặc chạy riêng cho từng mốc; chưa làm.
- Thuật toán xong sớm (greedy, repair, MILP chứng minh tối ưu) thì dừng và ghi giờ thật; GA chạy đến hết ngân sách thời gian.
- Mỗi thuật toán luôn có lời giải để trả khi hết giờ: greedy (MILP từ đầu, B3) hoặc B2 (B4, B5, WIR-GA). Nếu không lúc nào đạt khả thi đầy đủ (không bỏ luồng) thì `t_feas` để trống, tức `NR`. `NR` vẫn nằm trong mẫu số tỉ lệ đạt và giữ nguyên là `NR` (trống) trong dữ liệu thô. Riêng chỉ số kiểm định thời gian là một metric định nghĩa riêng, "$T_{\text{feas}}$ chặn ở 30 s", trong đó lượt `NR` được gán 30 s (`STATISTICAL_TESTING_PLAN.md` mục 1).

## 6. Thống kê

Chi tiết đầy đủ ở `docs/evaluation/STATISTICAL_TESTING_PLAN.md`. Tóm tắt:

| Bước | Nội dung | Trạng thái |
|---|---|---|
| Đơn vị thống kê | Một **block** = một mạng. 20 seed của cùng một mạng **không** là 20 mẫu độc lập | Đã chốt |
| Chỉ số kiểm định | **Ba chỉ số, mỗi chỉ số một nhóm Holm riêng** (D34): Mean Gap so với $LB_t$ (không tính churn); churn rate (churn tổng); $T_{\text{feas}}$ chặn ở 30 s (lượt `NR` tính 30 s). Mỗi chỉ số: trung bình qua sự kiện, seed, ba mức, cho ra bảng block × thuật toán | Đã chốt (D34) |
| Kiểm định chính | **Friedman** trên bảng block × thuật toán của từng chỉ số, $p$ bằng hoán vị; $\alpha=0{,}05$ | Đề xuất (đã duyệt hướng); đã cài 2026-11-26 (`src/experiments/stat_tests.py`, `DECISION_LOG.md` mục 61) |
| So cặp | Nếu Friedman có ý nghĩa: **Wilcoxon** ghép cặp trên các block, WIR-GA với từng baseline, hiệu chỉnh **Holm** cho $m=5$ so sánh (B2, B3, MILP, B4, B5), riêng trong từng chỉ số | Đề xuất; đã cài 2026-11-26 (mục 61) |
| Mức độ khác biệt | Kèm median chênh lệch (điểm % Gap, điểm % churn, giây), rank-biserial và khoảng tin cậy bootstrap theo block (chi tiết ở `STATISTICAL_TESTING_PLAN.md` mục 4.5) | Đề xuất; đã cài 2026-11-26 (mục 61) |

Đề xuất của nhóm dùng Holm cho 5 phép so sánh và coi mỗi seed là một mẫu. Repo có 5 baseline nên $m=5$, và đơn vị là mạng. Với 68 block, kiểm định chính có đủ sức mạnh cho khác biệt vừa; trong từng mạng, 20 seed ở $\alpha=0{,}01$ chỉ phát hiện được khác biệt lớn (theo bảng mô phỏng của nhóm, khác biệt vừa chỉ đạt khoảng 27%), vì vậy repo không làm kiểm định riêng trong từng mạng; chỉ báo cáo W/T/L theo mạng để mô tả.

Báo cáo kèm: không kết luận "tương đương" khi $p$ lớn, chỉ nói chưa đủ bằng chứng.

## 7. Chi phí tính toán (ước tính trước khi chạy)

Trường hợp xấu nhất: mọi thuật toán dùng hết 30 s ở mọi sự kiện. Với 6 thuật toán của bảng chính (5 baseline và WIR-GA; B1 ở phụ lục chạy mili giây nên bỏ qua):

$$68 \text{ mạng} \times 3 \text{ mức} \times 10 \text{ sự kiện} \times 30\ \text{s} = 61\,200\ \text{s} \approx 17\ \text{giờ CPU mỗi thuật toán mỗi seed}.$$

$6 \times 17 = 102$ giờ CPU mỗi seed; với 20 seed khoảng 2040 giờ CPU, tức khoảng 291 giờ ($\approx 12$ ngày) khi chạy 7 tiến trình song song trên một máy. Ước tính thật sẽ thấp hơn nhiều (greedy và repair xong trong mili giây; MILP trên mạng nhỏ dừng sớm; kịch bản có thể dừng sớm), nhưng con số trên chưa tính lại theo số đo (V13 đã đo 2026-11-18, `DECISION_LOG.md` mục 55, 56). **Đo được** trên `results/main/` (các dòng được giữ sau luật gộp): tổng thời gian chạy của 6 thuật toán khoảng 605 giờ, chủ yếu do B3 và WIR-GA (mỗi cái khoảng 282 giờ; MILP 18, B4 17, B5 5, B2 dưới 0,1), không tính dựng tập đường. Con số ước tính này chưa gồm chỉnh GA (33,4 giờ CPU cho lưới 9 cấu hình, `HYPERPARAMETERS.md` mục 5.2), độ nhạy, ablation và các lần chạy lại MILP theo mốc.

So với ước tính 154 giờ của nhóm (6 mạng): con số đó đúng với phạm vi 6 mạng SNDlib, nhưng phạm vi của repo là 68 mạng test nên cỡ thí nghiệm lớn gấp nhiều lần.

Cách cắt giảm đã nêu trước khi chạy, xếp theo mức ảnh hưởng đến kết luận từ ít đến nhiều (cuối cùng không cần dùng cách nào). Ngân sách giữ cố định 30 s cho mọi mạng (chốt 2026-11-14), nên **không** cắt bằng cách giảm ngân sách:

1. Chỉ chạy một phần mức hoặc mạng lớn nhất ở một số seed.
2. Giảm số seed của thí nghiệm chính từ 20 xuống 10 (độ tin cậy mỗi mạng giảm; số block giữ nguyên). Thấp hơn mức 20–30 của đề bài, phải nêu ở `LIMITATIONS.md`.
3. Bốc một tập con của 68 mạng test (giảm số block).

## 8. Việc còn mở

- **Cỡ thí nghiệm:** V13 đã đo (`DECISION_LOG.md` mục 55, 56); thí nghiệm chính đã chạy xong đủ 68 mạng × 3 mức × 20 seed (5 máy × 4 seed), không dùng cách cắt nào ở mục 7.
- **Trần số cấu hình chỉnh:** nhóm đề xuất tối đa 20 cấu hình cho mỗi phương pháp; lưới GA do người cài đặt GA chọn (ví dụ 9 hoặc 27 cấu hình). Cần thống nhất con số chung để mọi thuật toán có công sức chỉnh tương đương. Thực tế đã chỉnh: GA chung 9 cấu hình, WIR-GA thêm 9, B5 2 (`HYPERPARAMETERS.md` mục 4).
- **Log anytime cho MILP** (callback HiGHS): chưa làm; lớp `Algorithm`, runner và cột `t_feas`, `path_set_time` đã có.
