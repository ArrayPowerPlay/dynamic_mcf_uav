# Phương pháp so sánh thuật toán

> **Cập nhật 2026-11-08 (`DECISION_LOG.md` mục 30):** bộ so sánh chính nay là WIR-GA với **5** baseline: B2, B3, MILP từ đầu, B4 `churn`, B5 (nên $m=5$ phép Holm). B1 chỉ ở phụ lục; B4 `fix` không chạy. Các chỗ trong file này còn ghi "sáu baseline", $m=6$, $m=7$ hoặc B4-fix là bản cũ, chưa sửa hết; đọc theo ghi chú này. Phạm vi chạy: 78 mạng × 20 seed × 3 mức.

Ngày soạn: 2026-11-07.

**Trạng thái:** tài liệu tổng hợp. Nó gom đề xuất so sánh của nhóm (tài liệu "Báo cáo tính toán tiến hóa", mục 1–7) và đối chiếu với các quyết định đã chốt của repo. Phần chi tiết không chép lại ở đây mà trỏ về file gốc. Cột "Trạng thái" ghi **Đã chốt** (nằm trong `DECISION_LOG.md`) hoặc **Đề xuất** (chờ bạn duyệt). Chưa có kết quả thực nghiệm nào trong tài liệu này; mọi con số chi phí tính toán đều là ước tính chưa đo.

## 1. Câu hỏi được trả lời

WIR-GA (sửa lời giải cũ rồi dùng GA cải thiện) có **nhanh hơn, gap nhỏ hơn, ít đổi đường hơn** so với giải lại từ đầu không? Để kết luận đáng tin, mọi thuật toán phải chạy trong cùng điều kiện, chỉ khác nhau ở thuật toán. Ví dụ đời thường: một cuộc thi nấu ăn chỉ công bằng khi mọi đội dùng cùng nguyên liệu, cùng bếp, cùng giờ; ban tổ chức không được đổi đề giữa chừng.

## 2. Nguyên tắc công bằng

| Điều kiện | Cách làm | Trạng thái |
|---|---|---|
| Cùng đầu vào | Cùng file dữ liệu, cùng cách dựng mạng UAV (độ dài link haversine, `docs/datasets/UAV_MODEL.md`), cùng $\rho$ | Đã chốt |
| Cùng tập đường | Mọi thuật toán chọn trong cùng tập Yen $K=10$ (cộng đường cũ nếu còn hợp lệ), tính một lần mỗi sự kiện (D2, D21) | Đã chốt |
| Cùng lời giải ban đầu $S_0$ | MILP giải trên $G_0$ với `initial_time_limit` $=60$ s, dùng chung cho mọi thuật toán của một kịch bản | Đã chốt |
| Cùng kịch bản sự kiện | Sinh trước từ nghiệm LP, lưu file, mọi thuật toán đọc cùng file (mục 4) | Đã chốt |
| Cùng hàm chấm điểm | Chỉ một hàm `evaluate`; cùng $M$ và $\lambda$ | Đã chốt |
| Chuỗi riêng mỗi thuật toán | Lời giải trả về ở sự kiện $t$ là `old_solution` của chính thuật toán đó ở $t+1$ (không cấp lại một lời giải chung) | Đã chốt 2026-11-04 |
| Cùng công sức chỉnh | Chỉ tham số nhóm C được chỉnh, trên tập chỉnh (mục 3). Mọi thuật toán có ngân sách chỉnh tương đương | Đã chốt phần tập chỉnh; trần số cấu hình xem mục 9 |
| Cùng máy, 1 luồng | Mỗi lần chạy 1 luồng CPU (`threads=1` cho HiGHS, `OMP_NUM_THREADS=1`), `PYTHONHASHSEED=0`; chạy song song tối đa 6 tiến trình; ghi cấu hình máy vào báo cáo; xáo thứ tự chạy thuật toán bằng seed đã ghi | Đề xuất |
| Cùng cách đo giờ | `time.perf_counter`; thời gian cập nhật tập đường ghi cột riêng `path_set_time`, **không** trừ vào giới hạn của thuật toán (D24) | Đã chốt |
| So theo số lần gọi fitness | Chỉ cho các biến thể GA dùng chung mã hóa và hàm fitness (B3, WIR-GA, ablation), như một phân tích riêng bên cạnh so theo giờ | Đề xuất |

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

Hệ quả cho đề xuất của nhóm: nhóm viết chỉnh tham số trên "polska và geant, seed 101–110" rồi báo cáo trên "seed 1–30". Cách đó **không đúng**, vì polska và geant cũng nằm trong 6 mạng báo cáo của nhóm, nên đổi seed không làm chúng thành dữ liệu mới. Theo quyết định của bạn (D10, sửa ở D31): năm trong sáu mạng SNDlib của nhóm (`polska`, `abilene`, `geant`, `germany50`, `ta2`) không thuộc tập test (nay chia vào tập chỉnh hoặc tập độ nhạy), chỉ `nobel-germany` thuộc tập test. Các mạng này vẫn dùng được cho phần chỉnh, độ nhạy, ablation và minh họa scalability, nhưng không vào bảng kết quả chính.

Số seed sự kiện:

| Thí nghiệm | Số seed | Trạng thái |
|---|---|---|
| Chính (tập test) | **20** | Đã chốt (D13) |
| Độ nhạy, ablation (tập độ nhạy) | 10 | Đã chốt (`DECISION_LOG.md` mục 25) |
| Chỉnh GA | 5 | Đã chốt |

Lý do chọn 20 thay vì 30 của nhóm: (1) đề bài yêu cầu 20–30, 20 là mức thấp nhất thỏa yêu cầu; (2) đơn vị thống kê là **mạng** (mục 6), nên thêm seed chỉ làm giá trị mỗi mạng ổn định hơn, không tăng số block, trong khi chi phí tăng theo tỉ lệ thuận (mục 7). Bảng power của nhóm (30 seed phát hiện 93% khác biệt lớn) tính cho một mạng đơn lẻ; sức mạnh của kiểm định chính đến từ 78 block mạng, không đến từ số seed.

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

Không đổi các quy tắc này vì file kịch bản đã sinh (`data/scenarios/`).

## 5. Ngân sách, cách dừng và log

- Mỗi lần gọi `solve` có giới hạn thời gian (hiện `time_limit: 30` s, `configs/experiments.yaml`), áp cho phần tìm lời giải; thời gian cập nhật tập đường tính riêng (D24).
- **Ghi log theo thời gian (anytime):** mỗi lần lời giải tốt nhất thay đổi, ghi (thời gian, objective, khả thi). Từ một lần chạy đọc ra kết quả ở các mốc (đề xuất 1 s, 5 s và giới hạn đầy đủ) cùng $T_{\text{full}}$ (thời gian đến lời giải khả thi đầy đủ đầu tiên) và thời gian đến gap $\le 1\%$, định nghĩa ở `STATISTICAL_TESTING_PLAN.md` mục 4.5. Trạng thái: đề xuất, **chưa cài** (code hiện chỉ ghi điểm cuối). GA, B1, B2 ghi log dễ. MILP: hoặc dùng callback của HiGHS (`highspy`), hoặc chạy riêng cho từng mốc; hai cách đều chưa làm.
- Thuật toán xong sớm (greedy, repair, MILP chứng minh tối ưu) thì dừng và ghi giờ thật; GA chạy đến hết ngân sách hoặc `max_evals`.
- Hết ngân sách mà chưa khả thi: lời giải dự phòng giữ đường cũ cho luồng còn đi được, bỏ luồng hỏng (chịu phạt $M$), ghi `NR`. `NR` vẫn nằm trong mẫu số tỉ lệ đạt; không đổi `NR` thành 30 s (`STATISTICAL_TESTING_PLAN.md` mục 4.5 và 7).
- Dùng cả hai điều kiện dừng (giờ và `max_evals`) thì phải áp nhất quán cho B3 và WIR-GA.

## 6. Thống kê

Chi tiết đầy đủ ở `docs/evaluation/STATISTICAL_TESTING_PLAN.md`. Tóm tắt:

| Bước | Nội dung | Trạng thái |
|---|---|---|
| Đơn vị thống kê | Một **block** = một mạng (hoặc một họ mạng). 20 seed của cùng một mạng **không** là 20 mẫu độc lập | Đã chốt |
| Metric chính | Mean Gap so với $LB_t$ (không tính churn): trung bình qua sự kiện, seed, ba mức, cho ra bảng block × thuật toán | Đã đề xuất trong kế hoạch |
| Kiểm định chính | **Friedman** trên bảng block × thuật toán, $p$ bằng hoán vị; $\alpha=0{,}05$ | Đề xuất (đã duyệt hướng) |
| So cặp | Nếu Friedman có ý nghĩa: **Wilcoxon** ghép cặp trên các block, WIR-GA với từng baseline, hiệu chỉnh **Holm** cho $m=6$ so sánh (B1, B2, B3, MILP, B4-fix, B4-churn) | Đề xuất |
| Mức độ khác biệt | Kèm effect size A12 và khoảng tin cậy bootstrap theo block | Đề xuất |
| Phân tích phụ | Wilcoxon ghép cặp **trong từng mạng** trên 20 seed, mỗi mạng một họ Holm riêng; chỉ để **mô tả** ("WIR-GA thắng ở bao nhiêu mạng"), không dùng làm kết luận chung | Đề xuất |

Đề xuất của nhóm dùng Holm cho 5 phép so sánh và coi mỗi seed là một mẫu. Repo có 6 baseline nên $m=6$ (nếu cài B5 thì $m=7$), và đơn vị là mạng. Với 78 block, kiểm định chính có đủ sức mạnh cho khác biệt vừa; trong từng mạng, 20 seed ở $\alpha=0{,}01$ chỉ phát hiện được khác biệt lớn (theo bảng mô phỏng của nhóm, khác biệt vừa chỉ đạt khoảng 27%), vì vậy phân tích phụ không được dùng để bác bỏ hay xác nhận.

Báo cáo kèm: không kết luận "tương đương" khi $p$ lớn, chỉ nói chưa đủ bằng chứng.

## 7. Chi phí tính toán (ước tính chưa đo)

Trường hợp xấu nhất: mọi thuật toán dùng hết 30 s ở mọi sự kiện. Với 7 thuật toán (6 baseline đã cài và WIR-GA):

$$68 \text{ mạng} \times 3 \text{ mức} \times 10 \text{ sự kiện} \times 30\ \text{s} = 61\,200\ \text{s} \approx 17\ \text{giờ CPU mỗi thuật toán mỗi seed}.$$

$7 \times 17 = 119$ giờ CPU mỗi seed; với 20 seed khoảng 2380 giờ CPU, tức khoảng 397 giờ ($\approx 17$ ngày) khi chạy 6 tiến trình song song. Ước tính thật sẽ thấp hơn nhiều (greedy và repair xong trong mili giây; MILP trên mạng nhỏ dừng sớm; kịch bản có thể dừng sớm), nhưng **chưa có số đo** (V13). Con số này chưa gồm chỉnh GA (mục 25 của `DECISION_LOG.md`: khoảng 45 giờ cho 9 cấu hình, chặn trên), độ nhạy, ablation và các lần chạy lại MILP theo mốc.

So với ước tính 154 giờ của nhóm (6 mạng): con số đó đúng với phạm vi 6 mạng SNDlib, nhưng phạm vi của repo là 68 mạng test nên cỡ thí nghiệm lớn gấp nhiều lần. Phải đo thật trước khi chạy full.

Cách cắt giảm, xếp theo mức ảnh hưởng đến kết luận từ ít đến nhiều (cần bạn duyệt trước khi áp dụng, chưa chọn cách nào):

1. **Ngân sách theo cỡ mạng** (ý của nhóm): ví dụ 5 s cho mạng nhỏ, 10 s cho vừa, 30 s cho lớn. Hiện repo dùng 30 s cho mọi mạng. Ngân sách ngắn hơn ở mạng nhỏ cắt chi phí nhiều nhất mà không đổi thiết kế thống kê. Cần đo để chọn mốc (D9).
2. Chỉ chạy một phần mức hoặc mạng lớn nhất ở một số seed.
3. Giảm số seed của thí nghiệm chính từ 20 xuống 10 (độ tin cậy mỗi mạng giảm; số block giữ nguyên). Thấp hơn mức 20–30 của đề bài, phải nêu ở `LIMITATIONS.md`.
4. Bốc một tập con của 68 mạng test (giảm số block).

## 8. Khác với đề xuất của nhóm

| Mục | Đề xuất của nhóm | Quyết định ở repo | Lý do |
|---|---|---|---|
| Tập chỉnh tham số | polska + geant, seed 101–110 | 11 mạng tập chỉnh, 11 mạng tập độ nhạy, đều tách khỏi tập test (D10, D31) | Đổi seed không làm mạng mới; quyết định 2026-11-04 |
| Số seed | 30 | 20 (D13); 10 cho độ nhạy/ablation | Đề bài 20–30; thống kê theo mạng; chi phí |
| Số phép Holm | 5 | 6 (7 nếu thêm B5) | Có sáu baseline đã đăng ký |
| Đơn vị thống kê | Mỗi seed một mẫu (Wilcoxon theo cặp) | Mỗi mạng một block (Friedman, rồi Wilcoxon trên block) | 20 seed của một mạng không độc lập |
| Mô hình pin | Pin giảm theo tải LP, drone pin thấp nhất bị loại | Không mô phỏng pin; tắt ngẫu nhiên một UAV chỉ-relay | Dataset không có pin (`CLAUDE.md`) |
| Cách tính giờ | Gồm cả tính lại đường ứng viên | Tập đường tính riêng, không trừ giới hạn (D24) | Ở mạng lớn, dựng tập đường vượt cả ngân sách |
| Ngân sách | 5 / 10 / 30 s theo cỡ mạng | Đang 30 s cho tất cả | **Chưa quyết** (mục 9) |
| Công cụ MILP | PuLP/CBC | HiGHS | Đã cài; có callback để ghi log |
| Quy tắc sự kiện | 25% top tải, nghẽn 30–70% | Xem mục 4 | File kịch bản đã sinh |

## 9. Việc còn mở

- **Cỡ thí nghiệm và ngân sách theo cỡ mạng:** cần đo thật (V13) rồi chọn cách cắt ở mục 7.
- **Trần số cấu hình chỉnh:** nhóm đề xuất tối đa 20 cấu hình cho mỗi phương pháp; repo hiện có lưới GA 9 hoặc 27 cấu hình. Cần thống nhất con số chung để mọi thuật toán có công sức chỉnh tương đương.
- **Ghi log anytime** (GA, greedy, repair, MILP) và các cột `T_full`, `path_set_time`: chưa cài.
- **B5** (sửa rồi leo đồi): nếu cài thì đưa vào trước khi khóa thiết kế và đổi $m$ thành 7.
- **Tên thuật toán:** tài liệu nhóm dùng D1–D6 ("PathFinder", "WIR-GA"); repo dùng B1–B5, MILP, B4-fix, B4-churn, WIR-GA. Cần một bảng đối chiếu trong báo cáo.
