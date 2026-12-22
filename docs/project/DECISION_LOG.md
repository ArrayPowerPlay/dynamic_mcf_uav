# Nhật ký quyết định

Ghi lại những quyết định đã đưa ra và những gì đã làm, kèm lý do. Việc còn chờ (cần chốt, cần đo, cần cài) nằm ở `docs/project/TASKS.md`. Cập nhật lần cuối: 2026-12-23 (viết lại lịch sử git — mục 78); trước đó 2026-12-15 (đồng bộ tài liệu với code và kết quả — mục 76); trước đó 2026-11-26 (script thống kê — mục 61; runner độ nhạy — mục 62; kịch bản và S₀ scalability — mục 63; các mục 55–60 ghi ngày 2026-11-18 đến 2026-11-25); trước đó 2026-11-17 (I27: tập đường Yen ∪ LP đã cài, V16 đã đo, S₀ tính lại 113 file — mục 54); trước đó 2026-11-15 (λ theo S₀, cấu trúc output, script tuning — mục 45; khung GA chung và B3 — mục 44); trước đó 2026-11-14 (D32: đường cũ chỉ cho thuật toán dùng lời giải cũ; trước đó 2026-11-08 (bảng thuật toán chính, chạy đầy đủ 78 mạng × 3 mức, chia máy theo seed — mục 30); 2026-11-07 (giữ mô hình, chỉ làm WIR-GA, có 5 máy, bỏ NSGA-II — mục 29; lớp `Algorithm` chung — mục 28; haversine — mục 27); trước đó 2026-11-05 (quy tắc seed thuật toán, tập mạng dùng chung cho chỉnh GA / độ nhạy / ablation — mục 25; loại mạng trên 2000 luồng, thí nghiệm scalability, D22–D24 — mục 23; bỏ bản trùng, D21 — mục 22; lọc REPETITA, bản chụp trùng lặp, tăng tốc tập đường — mục 21; D18, D20, đo GA — mục 20; D8 — mục 19; D6b, D16 — mục 18; D1, D6a, D11, D12, D13 — mục 17; D14, D17, D19 — mục 16; siêu tham số và dọn số liệu cũ — mục 15; chốt D2, thêm baseline B1 greedy và B3 GA từ đầu, sửa lỗi sau review — mục 7, sửa MILP — mục 8; B2 repair-only — mục 9; B4 MILP biết lời giải cũ — mục 10; luật đuổi của B2 và đính chính số đo — mục 11; tập đường theo tập con — mục 12; sửa lỗi B2/B4 — mục 13).

Tài liệu liên quan: `README.md` (phát biểu bài toán), `docs/datasets/` (mô tả dataset và cách chuyển), `docs/methods/HYPERPARAMETERS.md` (siêu tham số), `docs/project/PROJECT_ARCHITECTURE.md` (kiến trúc code), `docs/project/TASKS.md` (việc còn chờ), `docs/project/LIMITATIONS.md` (hạn chế của các quyết định).

Quy ước trạng thái: **Chốt** = bạn đã đồng ý; **Đề xuất** = tôi đề xuất, chưa được duyệt; **Mở** = chưa quyết; **Chưa kiểm chứng** = còn cần đo hoặc đối chiếu.

## 1. Lưu ý cho phần thống kê

- REPETITA dùng 1 ma trận mỗi mạng (2026-11-05). Các bản chụp của cùng một mạng ở các năm khác nhau và 5 ma trận của cùng một mạng chung bản đồ nên **không độc lập**. Kiểm định phải ghép cặp trên từng mạng hoặc gom theo mạng.
- Tổng số lần chạy = số instance × số seed sự kiện × số mức độ nặng nhẹ; khi chạy thử cần chọn tập con mạng.
- Kết quả "UAV tự ngắt" phải báo cáo tách theo loại sự kiện, vì các mạng khác nhau có tập loại sự kiện khác nhau.

## 2. Quyết định đã chốt (2026-10-24)

### Bài toán và mô hình

| Quyết định | Lý do ngắn |
|---|---|
| Bài toán nhiều luồng, mỗi luồng có nguồn và đích riêng, **không tách luồng** | Khớp SNDlib (`SINGLE_PATH`) và bài toán động của Lamothe et al. |
| LP làm cận dưới; MILP làm baseline (U8) | Đo được chất lượng lời giải so với cận |
| Ghi rõ giả định trong báo cáo (U7) | Nhiều lựa chọn là của nhóm, không có nguồn |

### Chuyển dataset

| Quyết định | Lý do ngắn |
|---|---|
| Siêu tham số $\rho$ (mức tải) điều khiển độ khó của lưu lượng (U1) | Dữ liệu thô không cho biết bài toán khó đến đâu; đo độ tải theo cách của REPETITA |
| **Bỏ hẳn $\gamma$ (cỡ luồng) (2026-10-26)**: chỉ giữ $\rho$; không có quy tắc nén/giãn luồng (dạng $d^p$), không đo hay ghi $\gamma$ khi chạy. Thay quyết định 2026-10-24 (cả hai là siêu tham số) | (1) Nhân luồng để đạt $\rho$ làm $\gamma = c\cdot\rho$ ($c$ là hằng số của instance), nên hai tham số không độc lập; muốn tách phải thêm quy tắc nén/giãn phức tạp, không có nguồn, và không điều khiển được mọi mạng (`pioro40` gần như không đổi theo $p$). (2) REPETITA chỉ co lưu lượng theo mức tải ([Gay et al.](https://arxiv.org/pdf/1710.08665)). Các bộ sinh unsplittable flow độc lập hai thứ vì tự sinh luồng từ dưới lên, chặn cỡ luồng bằng $\hat D_{\max}$ rồi xếp đến khi đầy ([Lamothe et al.](https://arxiv.org/pdf/2303.15558)); ta dùng dữ liệu thật nên không đi hướng đó. Không paper nào tìm được đặt cả hai rồi gỡ sự phụ thuộc. (3) Đo thử 4 mạng SNDlib ở $\rho = 0{,}95$: luồng lớn nhất bằng $0{,}33$–$0{,}43$ link trung vị ở 3/4 mạng; REPETITA ($\rho = 0{,}9$) có trung vị khoảng $0{,}27$; ở $\rho = 0{,}4$ ước tính (chưa đo) khoảng $0{,}12$. Hệ quả cần ghi trong báo cáo: quét $\rho$ cũng làm luồng lớn nhất to hơn nên không tách riêng được hai tác động; luồng lớn hơn mọi link bị bỏ và chịu phạt. |
| Topology Zoo lấy qua **REPETITA**, thư mục `inverseCapacity` | Có sẵn dung lượng và lưu lượng đã công bố nên ít phải tự đặt |
| Chỉ bỏ nút ở tọa độ (0, 0), **không thêm bộ lọc nào khác** | (0, 0) là chỗ giữ chỗ cho "chưa biết vị trí"; giữ nó làm link thật ngắn đi trung vị 5,4 lần. Không giữ riêng mảnh lớn nhất, không loại mạng nhỏ |
| ~~Chiếu tọa độ bằng azimuthal equidistant thay cho equirectangular (2026-10-26)~~ **Bị thay bằng haversine thẳng (2026-11-07, mục 27)** | Chi phí tỉ lệ $d^2$ nên cần độ dài link đúng. Đo trên 244 mạng REPETITA: sai lệch trung vị 1,2% xuống 0,0%; mạng sai lệch >5% từ 19 xuống 6. Chi tiết: `UAV_MODEL.md` mục 2; cách tính: `PROJECTION.md` |
| Xóa 9 mạng mà mọi nút ở (0, 0) | Không còn nút nào. Còn 251 mạng |
| R1-a: giữ mọi nút; luồng giữa hai mảnh không nối nhau không đưa vào bài toán | Luồng không có đường thì thuật toán nào cũng không giải được |
| R2-a: dùng cả 5 ma trận lưu lượng; mỗi (mạng, ma trận) là một instance riêng | Năm ma trận khác nhau thật (tương quan trung vị 0,42); hỗ trợ yêu cầu 20–30 lần chạy |
| R3-a: giữ mô hình vô hướng, dung lượng một chiều làm dung lượng chung | Không đổi mô hình bài toán; hệ số nhân bị triệt tiêu nhờ hiệu chuẩn theo $\rho$. Đã kiểm tra 2026-10-26: hai chiều có `bw` bằng nhau ở 11.645/11.645 link; xác nhận lại lựa chọn này (dùng chung dung lượng cho hai chiều) |
| R4-a: giữ nguyên nút trùng vị trí | Không thêm bước chỉnh sửa; hệ quả: 91/251 mạng có link gần miễn phí (đo bằng haversine; nguyên nhân là tọa độ chỉ chính xác đến mức thành phố) |

### Sự kiện

| Quyết định | Lý do ngắn |
|---|---|
| Sự kiện **không bao giờ** làm chết nguồn hoặc đích của luồng (U3) | Luồng mất đầu mút thì thuật toán nào cũng không cứu được, chỉ gây nhiễu so sánh |
| Câu 3, phương án B: chỉ mạng có UAV chỉ trung chuyển mới bật `uav_shutdown`; mạng khác giữ nguyên | Không đổi dữ liệu, không có tham số $\tau$ mới. Cái giá: chỉ 5/26 mạng SNDlib và không mạng REPETITA nào thử được loại sự kiện này |
| Sự kiện không cắt đứt mạng; số sự kiện thích ứng theo mạng (U4) | Mạng Zoo rất thưa: sau 10 sự kiện ngẫu nhiên trung vị 55% số cặp nút mất liên thông (SNDlib: 6%) |
| **Quy tắc chặn** (2026-10-25): sự kiện làm LP phải bỏ thêm luồng hoặc quá tải thêm thì bị từ chối và bốc lại; kịch bản ngắn được **giữ và báo cáo số sự kiện thực tế** | Không có quy tắc thì sau vài sự kiện mạng không chở nổi hết lưu lượng, chi phí chủ yếu là tiền phạt nên gap mất nghĩa. Với quy tắc, mọi $G_t$ chở được hết lưu lượng khi cho tách luồng |
| `congestion` không nghẽn lại cạnh đã nghẽn (2026-10-25) | Tránh $\beta$ nhân dồn vào cùng một cạnh |
| Các mức $\rho$ quét $\{0{,}4;\,0{,}6;\,0{,}8\}$, **mức chính của thí nghiệm động $\rho = 0{,}4$**; $\rho = 0{,}95$ chỉ cho Pha 1 (2026-10-25) | $\rho$ càng cao thì quy tắc chặn từ chối càng sớm và kịch bản càng ngắn; $0{,}4$ cho kịch bản đủ dài để thấy lợi ích của việc sửa lời giải cũ |
| $\rho$ cố định cho mỗi instance, áp dụng một lần lúc dựng instance, thuật toán không đổi nó (2026-10-25) | $\rho$ chỉ là nhãn "độ chật lúc đầu" |

### Không làm

| Mục | Ghi chú |
|---|---|
| U6: sự kiện hư hại một phần theo UAV | Chưa cần |
| Cách chia đầu cuối / trung chuyển bằng $\tau$ | Đã thay bằng phương án B |

### Biểu diễn đường đi (2026-10-27)

| Quyết định | Lý do ngắn |
|---|---|
| **D2 chốt: biểu diễn theo danh sách đường.** Tập đường ứng viên của mỗi luồng = Yen $K=10$ cheapest trên mạng còn dùng được (sinh lại sau mỗi sự kiện, tính vào runtime), **cộng đường cũ của luồng nếu nó còn hợp lệ mà Yen chưa liệt kê**. Mọi thuật toán (MILP, greedy, GA, và các thuật toán sau) chọn trong đúng tập này | Theo `CLAUDE.md`: nếu chọn Yen thì mọi thuật toán phải chọn trong cùng tập đường. Chèn đường cũ để lời giải cũ luôn biểu diễn được (nếu không, thuật toán sửa lời giải cũ và churn không tính đúng). Mô hình theo cạnh bị loại vì MILP và GA khi đó khác hẳn nhau về không gian tìm kiếm |
| Tập đường chỉ phụ thuộc `(network, demands, old_solution)`, không phụ thuộc tên thuật toán. ~~Thuật toán giải từ đầu cũng nhận tập có đường cũ (chỉ không ưu tiên nó)~~ **Đã sửa ở D32 (mục 36):** thuật toán giải từ đầu nhận danh sách Yen thuần, không có đường cũ | Cùng nền Yen thì so sánh công bằng |
| Tập đường có thể dựng cho **một tập con** luồng (2026-10-28): thuật toán chỉ định tuyến một phần luồng (chỉ B2) chỉ chạy Yen cho phần đó | Đường của một luồng không phụ thuộc luồng khác, nên các đường dựng ra giống hệt bản đầy đủ: quy tắc "mọi thuật toán chọn trong cùng tập đường" vẫn giữ. Thuật toán có thể định tuyến mọi luồng thì từ chối tập con. Chi tiết mục 12 |

Hệ quả cần ghi trong báo cáo: $K=10$ là giới hạn của biểu diễn, nên "tối ưu" của MILP là tối ưu trong tập này, không phải tối ưu thật. Số $K$ nằm ở `configs/candidates.yaml`, quét được để làm độ nhạy.

## 3. Tóm tắt phát hiện số liệu (làm căn cứ)

Tất cả đo bằng code của repo hoặc script thử nghiệm ngoài repo, thường với một seed. Chi tiết và giới hạn: `docs/datasets/DATA_PREPARATION.md` mục 6–7.

- Dữ liệu thô SNDlib không dùng thẳng được: chỉ 6/25 mạng (trừ `brain`) chở được hết lưu lượng; 15/26 mạng có luồng lớn hơn link lớn nhất.
- Topology Zoo mỏng manh hơn SNDlib: trung vị 22,7% nút là lá và 28,6% cạnh là cầu (bản TopoHub).
- Dựng tập Yen $K=10$ ở $G_0$ (đo 2026-11-04, seed 0, $\rho=0{,}4$): `ta2` (1869 luồng) 8,6 s; `brain` (14.311 luồng) 92 s, trong khi LP của `brain` chỉ 3 s. Ở mạng lớn, dựng tập đường là phần tốn thời gian nhất.

## 4. Trạng thái các công cụ

- Phiên Lavish đã được bạn kết thúc; không mở lại trừ khi bạn yêu cầu. Các trang nằm trong `.lavish/` (chưa nằm trong `.gitignore`).
- Mã thử nghiệm dùng cho các số đo nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`. Nếu cần tái lập, phải đưa chúng vào `scripts/` theo quy ước của dự án.

## 5. Cập nhật 2026-10-25: bộ sinh sự kiện theo tải LP

Đã chốt với bạn và đã cài đặt (chi tiết: `docs/events/EVENTS_GENERATION.md`, `docs/events/EVENTS.md`):

- Cả ba loại sự kiện chọn đối tượng theo **tải của LP tham chiếu** (cho phép tách luồng, không thuộc thuật toán nào được so sánh), không còn dùng đường rẻ nhất: đứt cạnh theo khối lượng qua cạnh; nghẽn theo độ đầy; tự ngắt theo khối lượng đi qua UAV trung chuyển.
- Lọc an toàn trước, lấy top (`flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac`; giá trị ở `configs/events.yaml`) sau, rồi bốc đều trong top. An toàn = số thành phần liên thông không tăng (bao luôn quy tắc "không đứt cầu" và "không tắt điểm khớp").
- Loại đã bốc không làm được thì thử loại kế tiếp **cho cùng lượt**; chỉ dừng sớm khi không loại nào làm được. File ghi cả loại đã bốc và loại thực sự xảy ra.
- LP có hai van xả (bỏ luồng, quá tải) với đúng hệ số phạt của `evaluate`, nên luôn giải được và là cận dưới thật sự của `objective`.
- Kịch bản sinh một lần, lưu `data/scenarios/rho<rho>/<split>/<dataset>/<instance>/<mức>_seed<k>.json`, không ghi đè; mọi thuật toán đọc cùng file.
- "Bước" $t$ là số thứ tự sự kiện; sự kiện đến sau khi thuật toán trả lời xong ở lượt trước (giả định, cần ghi vào báo cáo).

Còn mở: (a) kịch bản cho REPETITA chờ loader; (b) `--n-seeds` chưa có giá trị chốt.

## 6. Cập nhật 2026-10-27: tập đường chung, B1 greedy, B3 GA từ đầu

**Đã làm** (50 test qua):

- `core/candidates.py` + `configs/candidates.yaml`: tập đường chung (quyết định D2 ở mục 2). `evaluate.py` đổi tên hàm nội bộ `_valid` thành `is_valid_path` (công khai) để tập đường dùng lại, không viết lại logic.
- `algorithms/base.py`: `SolveResult` (solution, runtime gồm thời gian dựng tập đường, status, trace anytime, n_evals, meta). Mọi thuật toán trả kiểu này; MILP đã chuyển theo (`k_paths` chuyển từ `milp.yaml` sang `candidates.yaml`; test MILP đọc `.solution`).
- **B1** `greedy.py`: luồng giảm dần theo $d_k$, đường rẻ nhất còn chỗ, không có thì bỏ.
- **B3** `ga_scratch.py`: GA từ đầu trên tập đường chung, fitness là `objective` của `evaluate`, ngân sách theo số lần fitness hoặc thời gian. Quần thể đầu có kèm lời giải greedy (`seed_greedy: true`, tắt được để làm ablation).

**Giả định tôi tự đặt (chờ xác nhận: `TASKS.md` D15):** (1) GA seed bằng greedy: vẫn là "từ đầu" vì greedy không dùng lời giải cũ, và đảm bảo GA không tệ hơn B1; (2) số liệu mặc định GA (`pop_size 50`, `max_evals 5000`, `mutation_genes 2`, ...) chỉ là giá trị khởi đầu, chưa chỉnh; (3) greedy dùng biên `fit_tol` $10^{-9}$ nên từ chối luồng vừa khít dung lượng; (4) GA tự cài bằng NumPy, không thêm DEAP.

## 7. Cập nhật 2026-10-27: sửa lỗi sau review B1, B3

Nguyên tắc bạn đặt: hiệu năng kém **do giải từ đầu** thì giữ nguyên (GA chậm ở $K$ lớn; sinh lại toàn bộ Yen sau mỗi sự kiện). Chỉ sửa lỗi logic và phần chậm không phải do giải từ đầu.

| # | Vấn đề | Sửa | Kiểm chứng |
|---|---|---|---|
| R1 | GA trả lời giải **quá tải** khi nó có `objective` thấp hơn lời giải bỏ luồng (hai hệ số phạt bằng nhau mỗi đơn vị). Đã gặp: germany50, $\rho=0{,}8$, GA overload $0{,}38$, `feasible = False`, trong khi greedy hợp lệ | Luật khả thi của Deb trong chọn lọc, tinh hoa và lời giải trả về; **không đổi** định nghĩa `objective` | Chạy lại germany50 $\rho=0{,}8$: GA hợp lệ, bỏ 166 luồng (greedy 175). Test `test_ga_prefers_feasible_drop_over_cheaper_overload` |
| R2 | `params=None` khiến greedy/GA tính hệ số phạt trên mạng hiện tại $G_t$, khác hệ số của kịch bản (tính trên $G_0$) nên GA tối ưu một objective khác objective dùng để chấm | `params` bắt buộc với greedy và GA | Test báo lỗi khi thiếu |
| R3 | GA quay vòng không làm gì khi `pop_size <= n_elite`; chạy mãi khi không đặt ngân sách nào; có thể quay vòng khi mọi con đều đã gặp | Kiểm tra cấu hình đầu `solve`; dừng với `status = "converged"` khi một thế hệ không có cá thể mới | Test `test_ga_rejects_bad_settings` |
| R4 | `evaluate` chậm (gọi `np.add.at` cho từng luồng, truy cập từng phần tử numpy) | Viết lại vòng trong bằng list Python, một lần `np.add.at`; tổng cost cộng tuần tự như cũ | Trùng **từng bit** với bản cũ (`tests/test_evaluate_reference.py`); nhanh hơn 2,9–4,2 lần (germany50, ta2) |
| R5 | GA đánh giá lại cá thể đã gặp (4,6% số lần fitness trên germany50) | Cache theo băm nhiễm sắc thể, lần trúng không tính vào ngân sách | `meta["cache_hits"]` |
| R6 | Greedy truy cập từng phần tử numpy trong vòng trong | Đổi sang list Python | Kết quả không đổi (test cũ qua) |

Tổng hợp R4–R6: phần tìm kiếm của GA cho 3000 lần fitness trên germany50 ($\rho=0{,}8$) giảm từ 38,1 s xuống 4,4 s. Lưu ý: máy đo dao động tới khoảng 2 lần giữa các lần chạy (cùng lệnh Yen trên germany50: 2,2 s rồi 4,3 s), nên số đo runtime chính thức cần chạy lặp trên máy rảnh.

**Giữ nguyên (do giải từ đầu):** GA cải thiện ít ở $K$ lớn; sinh lại toàn bộ tập Yen sau mỗi sự kiện (chiếm trên 99% thời gian của greedy: định tuyến 8–29 ms, dựng tập đường 2–20 s). Ghi chú cho Pha 2: cập nhật tập đường tăng dần (giữ nguyên khi `congestion`; chỉ tính lại luồng có đường ứng viên đi qua cạnh/nút vừa chết) cho kết quả như tính lại toàn bộ (chỉ có thể khác thứ tự giữa các đường cùng cost), có thể là một phần của cơ chế WIR-GA.

**Lựa chọn của tôi (chờ xác nhận: `TASKS.md` D15):** R1 dùng luật Deb thay vì tăng `overload_penalty` (tăng hệ số phạt sẽ đổi định nghĩa objective).

**Chưa sửa (đã xử lý ở mục 8):** MILP mặc định hệ số phạt 1e6 và có thể trả lời giải quá tải theo cùng cơ chế R1.

## 8. Cập nhật 2026-10-27: sửa MILP (phương án 2)

Kiểm tra trước khi sửa: MILP **có** trả lời giải quá tải (germany50 $\rho=0{,}8$: overload $0{,}19$; ta2 $\rho=0{,}8$: $1{,}87\cdot10^5$), cùng cơ chế với R1: vì phạt quá tải và phạt bỏ luồng bằng nhau mỗi đơn vị, quá tải nhỏ hơn $d_k$ rẻ hơn bỏ luồng.

| # | Thay đổi | Ghi chú |
|---|---|---|
| M1 | **Phương án 2:** bỏ biến slack quá tải; dung lượng là ràng buộc cứng $\sum d_k x_{k,i} \le u_e(1-\text{fit\_tol})$, bỏ luồng là lối thoát duy nhất | Lời giải luôn overload bằng 0. Với lời giải không quá tải, objective của mô hình bằng objective của `evaluate`; cận dưới LP vẫn là cận dưới. MILP giờ giải bài toán "không cho phép quá tải" còn `evaluate` vẫn cho phép (và phạt) quá tải, hai giá trị trùng nhau trên lời giải hợp lệ |
| M2 | `params` bắt buộc, bỏ mặc định 1e6 | Chỉ dùng `drop_penalty` |
| M3 | Chừa biên `fit_tol` ($10^{-9}$, `configs/milp.yaml`) trên vế phải; nếu sau làm tròn vẫn có cạnh quá tải (dung sai HiGHS cỡ $10^{-6}$ có thể làm biến nhị phân lệch nhẹ) thì bỏ luồng nhỏ nhất trên cạnh đó (`_enforce_capacity`, `meta["repaired"]`) | Chưa gặp lần nào trên 5 ca đo |
| M4 | `time_limit` là ngân sách **tổng** (dựng tập đường + dựng mô hình + HiGHS), kể cả khi truyền tập đường dựng sẵn (thời gian dựng của nó được cộng vào) | Trước đây chỉ HiGHS bị giới hạn: ta2 mất 6,4 s Yen ngoài ngân sách |
| M5 | Hết giờ mà chưa có nghiệm thì trả lời giải **greedy**, ghi `meta["fallback"] = "greedy"` | Trước đây trả về "bỏ hết luồng" mà `evaluate` vẫn báo `feasible = True` |
| M6 | `mip_rel_gap` đưa vào `configs/milp.yaml` ($10^{-4}$, giá trị mặc định của HiGHS); bỏ `_DEFAULT_CFG` viết cứng trong code | Theo `CLAUDE.md`: không hard-code tham số |
| M7 | Tính chi phí đường từ `CandidateSet.unit_cost` (không tính lại); chỉ tạo hàng dung lượng cho cạnh có đường ứng viên đi qua | Mô hình nhỏ hơn |

**Số đo sau khi sửa** (một seed, SNDlib, MILP 30 giây tổng; gap so với cận LP):

| $\rho$ | Mạng | Trạng thái | Hợp lệ | Bỏ luồng | Gap |
|---|---|---|---|---|---|
| 0,8 | abilene | tối ưu | có | 0 | 0,26% |
| 0,4 | germany50 | tối ưu | có | 0 | 0,02% |
| 0,8 | germany50 | hết giờ | có | 8 | 27,9% |
| 0,4 | ta2 | tối ưu | có | 0 | 0,89% |
| 0,8 | ta2 | hết giờ | có | 373 | 453,0% |

## 9. Cập nhật 2026-10-28: B2 repair-only

**Đã làm** (69 test qua): `algorithms/repair.py` cùng hai thay đổi nhỏ để dùng lại mã: `evaluate.path_validity` (kiểm đường hợp lệ cho cả danh sách) và tham số `base` của `greedy_route` (đường giữ nguyên, trừ vào dung lượng trước).

**Quy tắc sửa** (chi tiết: `PROJECT_ARCHITECTURE.md` mục 3): giữ đường cũ còn hợp lệ; cạnh vượt dung lượng thì đuổi luồng lớn nhất trên cạnh đó cho tới khi vừa; định tuyến lại luồng chưa có đường bằng luật greedy; không vừa thì bỏ. Không có lời giải cũ thì bằng B1.

**Lựa chọn của tôi (chờ xác nhận: `TASKS.md` D15):**
1. Đuổi **luồng lớn nhất** trước (giải phóng nhiều chỗ nhất bằng ít luồng bị đổi nhất, vì churn đếm số luồng chứ không đếm lưu lượng). Luật đuổi về sau thành tham số `evict_rule` (mục 11).
2. Luồng đã bị bỏ ở bước trước được thử định tuyến lại (nếu bỏ thì mãi mãi bỏ thì B2 yếu một cách giả tạo).
3. B2 không thay đổi đường của luồng còn hợp lệ ngay cả khi có đường rẻ hơn (không tối ưu chi phí, chỉ sửa).

## 10. Cập nhật 2026-10-28: B4 MILP biết lời giải cũ

**Đã làm** (82 test qua). `algorithms/milp_old.py` dựng trên `milp.solve_model` (tách từ `milp.solve`, hành vi MILP gốc không đổi) và `repair.keep_old` (tách từ `repair`): giải lại tất cả luồng, mục tiêu có thêm $\lambda\cdot$churn ($\lambda$ = `params.lam`).

**Lựa chọn của tôi (chờ xác nhận: `TASKS.md` D15):**
1. Không có warm start thật (`scipy.milp` không hỗ trợ; `highspy` là thư viện mới, chưa thêm). Thay bằng: lời giải B2 làm điểm xuất phát, trả lời giải **tốt hơn** giữa MILP và B2. Hệ quả: B4 không bao giờ tệ hơn B2 (theo `objective` có $\lambda$), kể cả khi MILP hết giờ với nghiệm kém. Nếu muốn B4 "thuần" thì bỏ bước chọn này.
2. Cách tính churn trong MILP đúng với `evaluate`: đổi sang đường khác hoặc bị bỏ tính 1; luồng đã bị bỏ mà vẫn bỏ không tính; luồng có đường cũ hỏng luôn tính 1 (hằng số).
3. $\lambda$ đặt qua `params.lam`, không có tham số riêng. $\lambda=0$ thì B4 bằng MILP từ đầu.

## 11. Cập nhật 2026-10-28: luật đuổi của B2, gia cố

**Gia cố (theo review B2/B4):**
1. Ngưỡng đuổi luồng của B2 là **chính dung lượng** (thứ `evaluate` kiểm tra), không còn là `u·(1 − fit_tol)`; biên `fit_tol` chỉ dùng khi đặt luồng mới. Lời giải cũ hợp lệ nằm sát dung lượng không bao giờ bị đuổi oan (test `test_feasible_old_solution_on_capacity_margin_is_not_evicted`). Tải được cộng theo thứ tự luồng như `evaluate`, nên kết quả so ngưỡng khớp từng bit với `evaluate`.
2. Vòng lặp đuổi dừng khi cạnh không còn luồng (chỉ còn sai số làm tròn), tránh gọi `min()` trên tập rỗng.

**Luật đuổi (`evict_rule`, `configs/repair.yaml`).** Bốn luật, cài trong `repair.evict_overloaded`: `largest` (luồng lớn nhất), `smallest_sufficient` (luồng nhỏ nhất mà riêng nó đủ gỡ phần vượt, không có thì lớn nhất), `most_edges` (luồng đi qua nhiều cạnh quá tải nhất, rồi lớn nhất), `most_edges_sufficient` (nhiều cạnh quá tải nhất, rồi như `smallest_sufficient`).

Đang dùng `largest`; các luật khác giữ làm tùy chọn cho ablation; B4 dùng cùng luật. Bốn luật đã được so (bằng `scripts/compare_evict_rules.py`) trên 6 mạng SNDlib (`abilene`, `polska`, `geant`, `nobel-eu`, `france`, `germany50`), nhưng ở cấu hình sự kiện cũ nên số đo đã xóa; cần đo lại (`TASKS.md` V12).

**Thêm:** `core/candidates.add_old_paths` (bước chèn đường cũ tách khỏi `build_candidates`, để tính Yen một lần rồi chèn nhiều lời giải cũ; có test so với `build_candidates`). 89 test qua.

**Còn lại từ review B2/B4:** đã làm ở mục 12.

## 12. Cập nhật 2026-10-28: tập đường theo tập con, B4 gọi `keep_old` một lần

**Đã làm** (93 test qua):

1. `build_candidates(..., subset=...)` chỉ chạy Yen cho các luồng trong tập con; `CandidateSet` có thêm `subset` và `covers(ids)`. `add_old_paths` chỉ chèn đường cũ cho luồng trong tập con, và kiểm tra hợp lệ một lần cho cả danh sách (`path_validity`) thay cho từng luồng.
2. B2 (`repair.solve`) chạy `keep_old` trước rồi chỉ dựng tập đường cho các luồng chưa có đường. B4 vẫn dựng tập đầy đủ vì nó định tuyến lại mọi luồng.
3. B4 gọi `keep_old` **một lần** (trước đây hai lần) và dùng lại kết quả của đánh giá lời giải B2 cho trace (bớt một lần `evaluate`).
4. Chống dùng nhầm: greedy, GA, MILP và B4 báo lỗi nếu nhận tập con (`base.require_full`); B2 báo lỗi nếu tập truyền vào không đủ cho các luồng cần định tuyến.

**Vì sao vẫn đúng quy tắc D2:** đường ứng viên của một luồng chỉ phụ thuộc mạng, cặp nguồn–đích và đường cũ của chính nó, nên các đường dựng ra giống hệt bản đầy đủ. Đã kiểm: test so từng luồng của tập con với bản đầy đủ, và test so lời giải B2 (tập con) với khi dùng tập đầy đủ qua cả chuỗi sự kiện.

Lưu ý cho `src/experiments/` (chưa làm): để đo đúng thời gian của B2, **không** truyền cho nó tập đường đầy đủ dựng sẵn (thời gian dựng tập đầy đủ sẽ bị tính vào; *đã lỗi thời từ D24:* thời gian dựng không còn tính vào runtime), mà để chúng tự dựng tập con. Các thuật toán khác vẫn có thể dùng chung một tập đầy đủ dựng sẵn để tiết kiệm thời gian chạy thí nghiệm.

## 13. Cập nhật 2026-10-28: kiểm tra và sửa ba điểm bạn nêu ở B4 (và một lỗi thật ở B2)

| # | Điểm được nêu | Kết luận sau khi kiểm tra | Sửa |
|---|---|---|---|
| 1 | `meta["n_dropped"]` của B4 lấy từ lời giải B2 xuất phát, không cập nhật khi chọn nghiệm MILP | **Lỗi thật.** Tái hiện: một ca B2 bỏ 2 luồng, B4 trả nghiệm MILP chỉ bỏ 1 nhưng `meta` vẫn ghi 2 | `meta["n_dropped"]` lấy từ lời giải được trả về. Test `test_meta_n_dropped_counts_the_returned_solution` |
| 2 | Chọn MILP chỉ theo `objective`, không xét `feasible` | **Đúng là thiếu**, nhưng tiền đề "lời giải B2 luôn khả thi" **sai**: đã tái hiện được B2 trả lời giải quá tải $8{,}9\cdot10^{-16}$ (`feasible = False`), xem dưới | Chọn theo luật Deb (khả thi trước, rồi `objective`), giống GA. Test `test_choice_prefers_feasible_solution` |
| 3 | `if base_load` dựa vào truthiness | **Không phải lỗi** với kiểu hiện tại (`list[float]` có $m>0$ phần tử), nhưng sẽ lỗi nếu ai truyền mảng NumPy | Đổi thành `base_load is not None` |

**Lỗi thật phát hiện thêm (B2 và `_enforce_capacity` của MILP).** Sau khi đuổi/bỏ một luồng, tải của cạnh được cập nhật bằng cách **trừ dần**. Phép trừ số thực có thể cho kết quả nhỏ hơn tổng mà `evaluate` cộng lại từ đầu. Ví dụ tìm được: ba luồng $a, b, c$ trên một cạnh có dung lượng $(a+b+c)-b$; B2 đuổi $b$, tổng trừ dần bằng đúng dung lượng nên dừng, nhưng `evaluate` cộng $a+c$ ra lớn hơn dung lượng một ulp, gắn lời giải là không khả thi. Sửa: sau mỗi lần đuổi/bỏ, cộng lại tải các cạnh liên quan theo đúng thứ tự `evaluate` (`evaluate.load_in_demand_order`, cộng tuần tự, không dùng `sum()` vì `sum()` của Python 3.12 có bù sai số). Hai test hồi quy dùng đúng các bộ số tìm được.

**Kiểm chứng:** tạm đưa code về bản cũ thì cả 4 test hồi quy (n_dropped, Deb, hai ca ulp) đều fail; với bản sửa, 98 test qua.

## 14. Cập nhật 2026-10-27: tham số sự kiện

Đã chốt với bạn và đã ghi vào `configs/events.yaml` và các tài liệu (`HYPERPARAMETERS.md`, `docs/events/`, `README.md`, `CLAUDE.md`):

- `flow_top_frac` = `congestion_top_frac` = **0,5**; `shutdown_top_frac` = 0,25 (0,5 cho kết quả gần như giống hệt).
- $\beta$: nhẹ 0,6–0,8, vừa 0,5–0,7, nặng 0,4–0,6 (khoảng chung 40–80%).
- Lý do: ở $\rho = 0{,}4$ kịch bản mức vừa và nặng quá ngắn trên mạng nhỏ. Với các giá trị này, mức nhẹ đủ 10 sự kiện ở mọi mạng đã đo; mức nặng trên `abilene`, `polska`, `nobel-us` vẫn chỉ 3–5 sự kiện vì giới hạn $m - n + 1$ cạnh có thể đứt. **Chấp nhận** kịch bản ngắn và báo cáo số sự kiện thực tế. Số đo: `EVENTS_GENERATION.md` mục 7.1.
- Không đổi: trọng số loại sự kiện, số cạnh mỗi lần, `n_events`, quy tắc chặn.

## 15. Cập nhật 2026-11-04: siêu tham số, dọn số liệu cũ

- `docs/methods/HYPERPARAMETERS.md` viết lại theo ba nhóm: A (đề bài), B (luật thi chung), C (tham số thuật toán). Chỉ nhóm C được chỉnh.
- **Chốt:** chỉnh nhóm C bằng cách **tách theo mạng**: tập chỉnh và tập test không có mạng chung; bảng kết quả chính chỉ lấy từ tập test. Danh sách mạng đề xuất ở `HYPERPARAMETERS.md` mục 5.1, chờ duyệt.
- **Tạm chốt:** `*_top_frac` cố định 0,5 / 0,5 / 0,25, không quét.
- Đã xóa mọi số đo lấy ở cấu hình không còn dùng (cách đặt tải cũ, phép chiếu cũ, bộ sinh sự kiện khi chưa có quy tắc chặn, GA trước khi sửa lỗi) khỏi các tài liệu, và xóa bốn file `results/rho_events_*.csv` (cấu hình cũ, còn cột `gamma`).
- Xóa tiếp các số đo chạy ở cấu hình sự kiện cũ (`*_top_frac` 0,25, $\beta$ cũ; trước khi config đổi ngày 2026-11-02): bảng thử ở mục 9, 10, 12 và bảng so luật đuổi ở mục 11, cùng file `results/evict_rules_20261028_100825.csv`. Luật đuổi đang dùng vẫn là `largest`; cần đo lại (`TASKS.md` V12).
- Tạo `docs/project/TASKS.md` để giữ việc còn chờ; mục 1 cũ của file này (việc cần làm, cần duyệt, cần đo) chuyển hết sang đó.
- Đo mới về `brain` (Yen 92 s, LP 3 s): `TASKS.md` D8.

## 16. Cập nhật 2026-11-05: D14, D17, D19, hoãn D15 và D18

- **D14 (đóng):** Giữ quyết định 2026-10-24 (mục 2): **xóa** nút ở (0, 0). Phương án gán tọa độ tự suy ra cho các nút này bị loại.
- **D17 (đồng ý):** Sẽ cài B5 (sửa rồi leo đồi), ở phiên khác (`TASKS.md` I18).
- **D19 (xong):** `CLAUDE.md` mục 3 ghi biểu diễn đường đi đã chốt (D2) và danh sách baseline đã cài.
- **Hoãn:** D15 (các lựa chọn tự đặt khi cài baseline) chốt sau khi cài và chạy thử từng thuật toán; D18 (`highspy`) chốt sau.

## 17. Cập nhật 2026-11-05: D1, D6a, D11 (phần cố định), D12, D13

- **D11 (một phần):** Chốt các tham số cố định, không chỉnh: `area_km` $10$, `cost_scale` $1$, `demand_scale` `null`, `max_tries` $5$, $M = 10\times$ (vẫn kiểm tra một lần với $100\times$, V3), và tham số GA cố định `n_elite` $2$, `tournament` $3$, `crossover_prob` $0{,}9$, `mutation_drop_prob` $0{,}02$. Lưới chỉnh GA còn chờ (`TASKS.md` D11).
- **D12:** $\lambda$ mặc định ở Pha 2 $= 1\times\bar c$. $\bar c$ là chi phí trung bình một luồng: tổng chi phí định tuyến của lời giải ban đầu ($t=0$) chia cho số luồng được chở, tính một lần cho mỗi kịch bản. Độ nhạy $0 / 0{,}1 / 0{,}5 / 1 / 2$ lần $\bar c$. Căn cứ: không paper nào đưa ra con số chuẩn. Bài gần nhất ([Lamothe et al., 2023](https://arxiv.org/abs/2303.15558), luồng không tách, có phạt đổi đường) dùng phạt cố định, giống nhau mỗi lần đổi, không nhân theo lưu lượng ($\alpha = 1$, cố ý nhỏ để đổi đường là mục tiêu phụ), không quét độ nhạy. Các bài lập lại lịch dùng tổng có trọng số giữa hiệu quả và ổn định rồi quét trọng số. Ý nghĩa của $1\times$: đổi đường một luồng tệ ngang chi phí của một luồng trung bình; ở mức này gần như chỉ luồng bị hỏng mới đổi đường.
- **D13:** 20 seed sự kiện cho thí nghiệm chính (đề bài, mục 3, dòng Tuần 3–6: "Ablation, sensitivity, 20–30 seed, kiểm định thống kê"). Lý do không lấy 30: ước tính trường hợp xấu nhất (chưa đo, cần V13) khoảng 25 giờ máy mỗi seed cho 18 mạng test × 3 mức; kiểm định gom theo mạng nên thêm seed ít tăng sức mạnh kiểm định. Cỡ thí nghiệm độ nhạy/ablation và REPETITA còn chờ (`TASKS.md` D20).
- **D1:** Duyệt kế hoạch loader REPETITA (`TASKS.md` I1, I2, I6, I7).
- **D6a:** Dung lượng SNDlib = module đầu tiên (dung lượng lắp sẵn chỉ dùng khi link không có module), khớp `CLAUDE.md` "capacity = 1 module SNDlib". D6b (giới hạn số chặng) còn chờ.

## 18. Cập nhật 2026-11-05: D6b, D16

- **D6b:** **Không** áp giới hạn số chặng của SNDlib (`max_path_length`, 3 file); ghi vào phần giả định của báo cáo. Lý do: giới hạn đến từ thiết kế mạng cáp, không phải từ UAV; ở `ta1`, `ta2` (tối đa 20 link) gần như không cản gì (0/3960 và 20/17654 đường Yen vượt), còn ở `dfn-gwin` (2–3 link) 68% đường Yen và 30/110 đường rẻ nhất vượt, nên áp vào sẽ biến riêng mạng này thành bài toán khác (đo 2026-11-05, seed 0, $\rho=0{,}4$, mạng lúc đầu).
- **D16:** MILP từ đầu dùng **lời giải greedy làm điểm xuất phát**: dựng greedy trước (vài mili giây, tính vào ngân sách), giải MILP, trả lời giải tốt hơn theo luật Deb (khả thi trước, rồi `objective`; **đính chính 2026-11-14:** câu cũ ghi "không có churn" là sai, `objective` do `evaluate` luôn gồm $\lambda \times$ churn so với lời giải cũ, kể cả với MILP từ đầu; MILP chỉ không có số hạng churn trong mô hình của nó); `meta["picked"]` ghi bên nào thắng. Đây là cách bắt chước "MIP start" (đưa sẵn lời giải heuristic cho solver), tính năng chuẩn của Gurobi và `highspy` nhưng `scipy.milp` không có; cùng cách B4 đang làm với B2. MILP giữ cùng ngân sách 30 s như các thuật toán khác (`CLAUDE.md`: so sánh cùng ngân sách); không thêm "MILP tham chiếu" chạy lâu; cận LP vẫn là thước đo gap. Kiểm tra: 100/100 test qua (thêm 2 test); chạy thử germany50 $\rho=0{,}8$ (MILP hết giờ, vẫn hơn greedy: bỏ 9 so với 175 luồng, `picked = milp`) và abilene $\rho=0{,}4$ (tối ưu, `picked = milp`). Thời gian greedy đo riêng: 15 ms ở `ta2`.

## 19. Cập nhật 2026-11-05: D8

- **D8:** **Không dùng** mạng `brain` (14.311 luồng) trong thí nghiệm; ghi vào phần hạn chế của báo cáo. Lý do: dựng tập Yen $K=10$ mất 92 s mỗi trạng thái mạng, vượt ngân sách 30 s mỗi sự kiện (mục 3).

## 20. Cập nhật 2026-11-05: D18, một phần D20, đo thời gian GA theo số luồng

- **D18:** Thêm thư viện `highspy` 1.15.1 (`uv add`), để sau này warm start MILP thật (`Highs.setSolution`). Chưa đổi code (`TASKS.md` I20).
- **D20 (một phần):** Mỗi mạng REPETITA chỉ dùng **1 ma trận lưu lượng**, chọn ngẫu nhiên có seed; thay R2-a (dùng cả 5). Luồng ngẫu nhiên riêng `make_rng(seed, 5)` (các luồng đang dùng: 2 = chọn tập luồng, 3 = sự kiện, 4 = thuật toán), nên không trùng với seed sự kiện hay seed GA. Việc lọc làm bằng một script ngay khi tải, để chỉ lưu các file cần dùng.
- **Đo thời gian theo số luồng** (2026-11-05, seed 0, $\rho=0{,}4$, mạng lúc đầu, máy đang chạy WSL; thời gian Yen của `ta2` lần này 15,5–16 s, ngày 2026-11-04 đo được 8,6 s, nên các số có thể lệch khoảng 2 lần):

| Mạng | Số luồng $K$ | Số nút | Yen $K=10$ | GA 5000 lần fitness | Mỗi lần fitness |
|---|---|---|---|---|---|
| `germany50` | 662 | 50 | 4,0 s | 8,3 s | 1,7 ms |
| `ta2` | 1869 | 65 | 15,5 s | 19,5 s | 3,9 ms |
| `brain` | 14.311 | 161 | 131 s | khoảng 158 s (đo 300 lần) | 31,5 ms |

  Cả hai phần gần như tỉ lệ thuận với $K$: Yen khoảng 6–9 ms mỗi luồng, một lần fitness khoảng 2,2 µs mỗi luồng. Ước tính: Yen + GA 5000 lần $\approx 0{,}019 \times K$ giây. Với ngân sách 30 s, Yen một mình vượt ngân sách từ khoảng 3500–4000 luồng; `ta2` đã cần khoảng 35 s cho Yen + 5000 lần fitness.

## 21. Cập nhật 2026-11-05: script lọc REPETITA, bản chụp trùng lặp, tăng tốc tập đường

- **Duyệt:** kế hoạch script lọc REPETITA (`DATA_PREPARATION.md` mục 4). **Để sau:** I20 (chuyển MILP và B4 sang `highspy`).
- **Bản chụp cùng một mạng (đo trên bản TopoHub, 203 mạng):** tên Topology Zoo có dạng `<mạng><năm/tháng>`. 10 họ có nhiều bản chụp, tổng 71 bản: `Garr` 31, `Belnet` 8, `Cesnet` 8, `Renater` 6, `Arpanet` 5, `Geant` 4, `Nordu` 3, `Kentman`, `Uninett`, `VtlWavenet` mỗi họ 2. So cạnh (theo tên nút) giữa hai bản liên tiếp: `Garr` 14/30 cặp có tập cạnh giống hệt, `Belnet` 5/7, `VtlWavenet` giống 96%; nhưng `Arpanet` (4 đến 27 nút) và bản đầu với bản cuối của `Garr` (giống 5%) khác hẳn. So theo tên nút chưa chắc chắn (`Belnet`, `Kentman` cho 0% ở vài cặp, nhiều khả năng do đổi tên nút). Chưa đo trên 57 mạng REPETITA không có trong TopoHub.
- **Tăng tốc tập đường, đo 2026-11-05** (seed 0, $\rho=0{,}4$, mức vừa, 10 sự kiện): sau mỗi sự kiện, chỉ tính lại Yen cho luồng có ít nhất một đường ứng viên đi qua cạnh/nút vừa mất; luồng khác giữ nguyên tập cũ. Tập đường thu được **giống hệt** dựng lại từ đầu ở mọi trạng thái (0 luồng khác). Lý do: bỏ cạnh chỉ làm mất đường, không tạo đường rẻ hơn, nên $K$ đường rẻ nhất không đi qua cạnh bị mất vẫn là $K$ đường rẻ nhất; nghẽn không đổi chi phí nên không đổi tập đường (Yen bỏ qua dung lượng).

| Mạng | Dựng lại 10 lần | Cập nhật tăng dần | Luồng phải tính lại mỗi lần đứt link / tắt UAV |
|---|---|---|---|
| `germany50` (662 luồng) | 22,9 s | 9,6 s (nhanh hơn 2,4 lần) | 46–91% |
| `ta2` (1869 luồng) | 83,6 s | 28,0 s (nhanh hơn 3,0 lần) | 30–84% |

  Sự kiện nghẽn: 0 luồng phải tính lại. Tỉ lệ luồng bị ảnh hưởng cao vì sự kiện nhắm vào cạnh chở nhiều nhất và mỗi luồng có 10 đường ứng viên.

## 22. Cập nhật 2026-11-05: bỏ bản chụp trùng lặp (phương án b), D21

- **Bỏ bản chụp trùng lặp, phương án (b):** chỉ bỏ bản gần giống, không gộp cả họ thành 1 bản. Nhóm các bản theo tên `<mạng><năm/tháng>`; trong mỗi nhóm, xét các bản theo thứ tự ngẫu nhiên (`make_rng(seed, 5)`) và bỏ bản nào có tập link giống một bản đã giữ từ 90% trở lên (chỉ số Jaccard). Link so theo tọa độ hai đầu, không theo tên nút, vì đo ở mục 21 cho thấy tên nút có thể đổi giữa các năm (`Belnet`, `Kentman`). Lý do chọn (b) thay vì giữ 1 bản mỗi họ: giữ được các bản thật sự khác nhau (ví dụ `Arpanet` 4 đến 27 nút, bản đầu và bản cuối của `Garr` chỉ giống 5%). Ngưỡng 90% đặt trong `configs/repetita.yaml`.
- **D21:** Làm tăng tốc dựng tập đường (tính một lần ở mạng lúc đầu, sau mỗi sự kiện chỉ tính lại luồng bị ảnh hưởng), **dùng chung cho mọi thuật toán**, không phải phần riêng của WIR-GA. Lý do: tập đường giống hệt dựng lại từ đầu (mục 21) nên luật D2 vẫn giữ; dùng chung thì phần thắng về tốc độ của WIR-GA (nếu có) đến từ thuật toán chứ không từ cách dựng tập đường. Báo cáo nêu đây là một đóng góp kỹ thuật. Việc cài: `TASKS.md` I21.

## 23. Cập nhật 2026-11-05: loại mạng trên 2000 luồng, thí nghiệm scalability riêng, cách tính thời gian tập đường (D22–D24)

Bạn đã đồng ý đề xuất sau (nguyên văn ý: thêm một thí nghiệm scalability riêng, giữ thí nghiệm chính ở mức vừa phải). Ba quyết định:

- **D22 (Chốt, sửa lại cùng ngày) — Thí nghiệm chính chỉ dùng mạng có tối đa 2000 luồng; mạng nhiều hơn bị loại hẳn, không rút gọn. 20 seed.** Đóng phần (a) của D20 ("mạng quá lớn cỡ `brain`"). Ban đầu đề xuất giữ mạng lớn nhưng bốc ngẫu nhiên 2000 luồng; bạn đổi thành loại hẳn vì thí nghiệm scalability (D23) đã lo phần trên 2000 luồng. Lý do chọn loại hẳn: dữ liệu mạng còn lại giữ nguyên, không phải giải thích việc rút luồng, và khớp bước "loại mạng vượt ngưỡng" của script lọc REPETITA. Ngân sách 30 s mỗi sự kiện không đủ để thuật toán làm gì có ích khi số luồng lên hàng chục nghìn (mục 20: $\mathrm{Yen}+\mathrm{GA}\approx 0{,}019\times K$ giây).
  - Ngưỡng: số luồng $K\le 2000$ sau khi làm sạch (mạng `ta2` 1869 luồng còn trong, `brain` 14.311 luồng bị loại). SNDlib chỉ mất `brain`. Với Topology Zoo, ước tính thô khoảng 25/203 mạng TopoHub (12%) vượt ngưỡng (từ $N(N-1)>2000$; chưa đo trên REPETITA).
  - Hệ quả: cỡ "lớn" của REPETITA thành 1000–2000 luồng (`DATA_PREPARATION.md` mục 4 bước 4). Tham số `num_demands` (bốc tập con luồng, `make_rng(seed, 2)`) chỉ còn dùng cho thí nghiệm scalability. Hai điểm chưa chốt cũ (cách bốc 2000 luồng, luồng ngẫu nhiên) không còn cần cho thí nghiệm chính.
- **D23 (Chốt) — Thí nghiệm scalability riêng, vượt 2000 luồng có kiểm soát.**
  - Một bản đồ cố định: `brain` (161 nút). Chỉ tăng số luồng: 1000, 2000, 4000, 8000, 14.311. Mỗi mức là **tập con ngẫu nhiên có seed** của mức lớn hơn (các mức lồng nhau).
  - Vì sao giữ bản đồ cố định: khi đó chỉ số luồng thay đổi nên thấy rõ tác động riêng của số luồng. Thí nghiệm chính so nhiều bản đồ khác nhau nên lẫn nhiều yếu tố.
  - Ngân sách vẫn 30 s như thí nghiệm chính. Mục đích: xem thuật toán nào còn trả được lời giải tốt khi bài toán to lên.
  - Thu gọn để đỡ tốn máy: chỉ mức "vừa", 5–10 seed, chỉ các thuật toán chính (B2, GA, B4, WIR-GA, có thể thêm MILP). *(Đã chốt lại 2026-11-26, mục 63: 5 seed, 6 thuật toán B2, MILP, B4, B5, B3, WIR-GA, không B1.)*
  - Ước tính 15–30 giờ máy cho cả thí nghiệm (**ước tính, chưa đo**; bị chặn trên vì mỗi thuật toán dừng ở 30 s; kiểm tra thô: 5 mức × 10 seed × 10 sự kiện × 5 thuật toán × 30 s $\approx$ 21 giờ).
  - Báo cáo ghi rõ: dùng ít seed hơn thí nghiệm chính, và lý do (tốn máy).
  - Hệ quả với D8: `brain` vẫn **không** có trong thí nghiệm chính (nay do D22 loại mạng trên 2000 luồng), nhưng được dùng trong thí nghiệm scalability; "hạn chế" trong báo cáo phải sửa theo.
  - Các mức phải lồng nhau: nên xáo trộn một lần bằng `make_rng(seed, 2)` rồi lấy $k$ luồng đầu cho mỗi mức (gọi `choice` với các $k$ khác nhau không đảm bảo lồng nhau). Chưa cài. Lý do cũ của D8 (Yen vượt 30 s) được xử lý bằng D24.
- **D24 (Chốt) — Thời gian cập nhật tập đường tính riêng, không trừ vào 30 s của thuật toán.** Trả lời câu hỏi đang để ngỏ ở I21. Lý do: ở 14.311 luồng, riêng việc cập nhật tập đường mất khoảng 40–80 s mỗi sự kiện (số do bạn nêu, chưa có trong log; mục 21 chỉ đo `germany50` và `ta2`), hơn cả 30 s; nếu tính vào thời gian thuật toán thì ở mức lớn không thuật toán nào còn thời gian chạy. D21 đã cho mọi thuật toán dùng chung một tập đường nên tính riêng là công bằng. Cách làm: ghi thành một **cột riêng** (ví dụ `path_set_time`) trong CSV kết quả và báo cáo; 30 s chỉ áp cho phần tìm lời giải.
  - **Phạm vi (Chốt 2026-11-05):** quy tắc áp cho **mọi thí nghiệm** (chính, độ nhạy, ablation, scalability), không chỉ scalability. Lý do: tập đường dùng chung cho mọi thuật toán (D21), nên cách tính phải thống nhất giữa các thí nghiệm để kết quả so sánh được.
  - **Khác với mô tả cũ:** mô tả cũ ghi tập đường "sinh lại sau mỗi sự kiện, tính vào runtime". `CLAUDE.md` mục 3 đã sửa theo D24 (2026-11-05). Mục 4 của `docs/methods/PATH_REPRESENTATION.md` đã đánh dấu là cũ; code đã đổi 2026-11-07: các `solve` (greedy, repair, milp, milp_old, ga_scratch) không còn cộng `build_time` vào `runtime`/`time_limit`, thời gian dựng nằm ở `meta["cand_time"]`; test `test_milp_budget_excludes_candidate_build_time`. Phần còn lại của I21 (cập nhật tăng dần, cột CSV) chưa làm.
  - Việc cài: `TASKS.md` I21 (cần thêm cột thời gian riêng).

**Tách tài liệu (2026-11-05):** `docs/datasets/DATASETS_TO_UAV.md` bị xóa và tách thành `DATA_PREPARATION.md` (làm sạch, lọc, chọn mạng, instance, số đo), `UAV_MODEL.md` (ánh xạ khái niệm, chi phí, dung lượng, $\rho$) và `PROJECTION.md` (hướng dẫn phép chiếu). Phần quy tắc sự kiện chuyển thành mục 9 của `docs/events/EVENTS_GENERATION.md`. Các mục giả định (cũ §9) và bảng code so với thiết kế (cũ §10) không chuyển vì đã có ở `docs/project/LIMITATIONS.md` và `docs/project/PROJECT_ARCHITECTURE.md`. Mọi tham chiếu cũ đã được sửa. Các mục tham chiếu theo số trong những mục trước của file này (ví dụ mục 4.5, Phụ lục A) là số mục của file cũ.

## 24. Cập nhật 2026-11-05: loader REPETITA đã cài, ngân sách và lưới GA chuyển sang "chốt sau"

- **Cài đặt (I1 một phần, I2, I6, I7 của D1):** `src/core/loaders/repetita.py` (đọc, bỏ nút (0, 0), gộp cạnh có hướng, bỏ luồng giữa hai mảnh), `src/core/loaders/repetita_select.py` (lọc và bốc mạng, không đọc file), `scripts/select_repetita.py`, `configs/repetita.yaml`, `tests/test_repetita.py` (11 test mới; cả 111 test của dự án đều qua), `make_scenarios.py --dataset topology_zoo`.
- **Số đo khi chạy thử trên 260 mạng:** 9 mạng rỗng, 3 mạng không luồng, 43 mạng trên 2000 luồng, 24 bản chụp trùng; còn 181 mạng: 56 nhỏ, 101 vừa, 24 lớn. 88/260 mạng có link song song (loader ghép theo thứ tự dung lượng). Chạy thử bốc 10 / 10 / 10: 30 mạng, mọi instance dựng được và $z^\star$ đúng $\rho=0{,}4$.
- **Hai điểm tôi tự chọn khi viết loader** ((1) bạn đã đồng ý 2026-11-05; (2) chờ bạn xác nhận): (1) hai chiều của một link khác dung lượng thì lấy giá trị nhỏ hơn (chưa xảy ra trong dữ liệu); (2) số luồng để phân cỡ tính từ file `.graph` (mọi cặp nút có thứ tự cùng một mảnh, $\sum m(m-1)$), vì mọi ma trận REPETITA đều là toàn bộ cặp nút, nên chưa cần tải `.demands` khi lọc.
- **D20b (Chốt 2026-11-05): số mạng Topology Zoo mỗi cỡ là 25 / 30 / 10, tổng 65 mạng** (sẵn có sau lọc: 56 / 101 / 24). Đã chạy `select_repetita.py` đầy đủ: ghi `data/raw/repetita/SELECTION.json`, tải 65 file `.demands`, ghi sha256 vào `MANIFEST.json`. Chạy lại cho đúng kết quả cũ (đã kiểm tra); cả 65 instance dựng được và hiệu chuẩn đúng $\rho=0{,}4$.
  - Ước tính thời gian (cận trên, chưa đo, V13 chưa chạy): 65 mạng Zoo + 18 mạng SNDlib test = 83 mạng × 3 mức × 20 seed × (10 sự kiện × 30 s × 5 thuật toán dùng hết ngân sách) $\approx 2075$ giờ máy; chia cho 5 người × 10 nhân khoảng 42 giờ mỗi người (8 tiến trình mỗi máy: khoảng 52 giờ). Thực tế có thể chỉ bằng 40–70%. So sánh: 10 / 10 / 10 khoảng 24 giờ, 35 / 70 / 15 khoảng 69 giờ, toàn bộ 181 mạng khoảng 100 giờ mỗi người.
  - Đã nêu khi chia việc: chia theo mạng, mọi thuật toán của cùng một kịch bản chạy trên cùng một máy, ghi cấu hình máy vào CSV (cần cho I13).
  - Chưa sinh file kịch bản cho Topology Zoo (`make_scenarios.py --dataset topology_zoo --n-seeds 20`; `--n-seeds` là số chuỗi sự kiện mỗi mạng và mỗi mức, lấy 20 theo D13, không phải seed của dữ liệu).
- **D9 (ngân sách mỗi sự kiện) và D11 (lưới chỉnh GA)** chuyển sang bảng "Chốt sau" của `TASKS.md` theo yêu cầu của bạn.

## 25. Cập nhật 2026-11-05: seed thuật toán, tập mạng chung cho độ nhạy và ablation

- **Quy tắc seed (Chốt):** Sự kiện dùng `make_rng(seed, 3)`, thuật toán dùng `make_rng(seed, 4)`: hai dòng ngẫu nhiên độc lập. Mỗi kịch bản (mạng × mức × chỉ số seed $k$) chạy mỗi thuật toán **đúng một lần**, và seed thuật toán $=k$, trùng chỉ số seed kịch bản. Thuật toán tất định (MILP, B1, B2, B4) không dùng seed thuật toán. Lý do: không nhân số lần chạy lên 20 × 20; đơn vị thống kê là mạng, và 20 chuỗi sự kiện đã cho đủ độ biến thiên. Hệ quả: chênh lệch giữa hai lần chạy GA của cùng một kịch bản không được đo riêng. Việc cài: `TASKS.md` I13.
- **D10 và D20(c) (Chốt, gộp chung):** chỉnh GA, độ nhạy và ablation dùng **cùng một tập chỉnh** gồm 12 mạng: 7 SNDlib (`polska`, `abilene`, `france`, `nobel-eu`, `geant`, `germany50`, `ta2`) và 5 Topology Zoo (`Globalcenter#2`, `Telecomserbia#0`, `Belnet2010#2`, `Sunet#4`, `Roedunet#2`). Năm mạng Zoo bốc ngẫu nhiên có phân tầng (2 nhỏ, 2 vừa, 1 lớn) bằng `make_rng(0, 6)` từ 65 mạng đã chọn. Tập test = mọi mạng còn lại trong phần đã chọn: 18 SNDlib + 60 Zoo = 78 mạng. `brain` ngoài cả hai (chỉ cho scalability). Danh sách: `configs/network_split.yaml`.
  - Lý do gộp: tách riêng thì mỗi phần chỉ khoảng 6 mạng, quá ít để xếp hạng cấu hình GA và quá ít dạng mạng cho độ nhạy; muốn đủ thì phải lấy thêm từ tập test. Tập này không bao giờ vào bảng kết quả chính nên không làm hỏng tập test. Hạn chế: `LIMITATIONS.md` E8.
  - Hệ quả thời gian: lưới chỉnh GA 9 cấu hình × 12 mạng × 5 seed × 10 sự kiện × 30 s $\approx 45$ giờ máy (27 cấu hình: $\approx 135$ giờ); chặn trên, chưa đo (V13).
- **Số seed của độ nhạy và ablation (Chốt): 10 seed** (thí nghiệm chính 20, D13). Lý do: hai thí nghiệm này chạy nhiều biến thể trên 12 mạng nên 20 seed tốn gấp đôi thời gian máy. Hạn chế: `LIMITATIONS.md` E10.

## 26. Cập nhật 2026-11-05: thay 6 mạng Topology Zoo có nhiều link gần miễn phí (D25)

- **Vấn đề:** link nối hai UAV cùng tọa độ có chi phí gần 0 ($\text{cost}\propto\text{dist}^2$), vì dữ liệu Zoo chỉ chính xác đến mức thành phố (`DATA_PREPARATION.md` mục 3, R4-a). Trong 65 mạng bốc lần đầu, 6 mạng (đều nằm trong tập test) có từ 25% số link ngắn hơn 30 m (sau khi thu về 10×10 km): `Arpanet19706`, `Arpanet19719`, `Arpanet19723`, `Cynet`, `Grena`, `Iij`. Tập chỉnh (12 mạng) không bị ảnh hưởng (cao nhất `Belnet2010#2` 15%); SNDlib không có link nào như vậy.
- **D25 (Chốt):** chỉ thay riêng 6 mạng này, giữ nguyên 59 mạng còn lại (bạn chọn phương án này thay vì lọc ngưỡng ngay từ đầu, vì lọc từ đầu sẽ làm đổi cả lần bốc). Cài đặt như một luật chạy lại được: sau lần bốc đầu, mạng nào có tỉ lệ link gần miễn phí $\ge 0{,}25$ bị thay bằng một mạng cùng cỡ chưa được chọn và dưới ngưỡng (`make_rng(0, 7)`), ma trận lấy từ `make_rng(0, 8)`. Tham số: `max_colocated_share` và `colocated_tol_km` trong `configs/repetita.yaml`; chạy lại `select_repetita.py` cho đúng kết quả này.
- **Kết quả:** `Arpanet19706` $\to$ `Nordu1989`, `Arpanet19719` $\to$ `Rediris`, `Arpanet19723` $\to$ `Internetmci`, `Cynet` $\to$ `Airtel`, `Grena` $\to$ `Epoch`, `Iij` $\to$ `HurricaneElectric`. Cỡ mỗi nhóm giữ 25 / 30 / 10; 59 mạng còn lại có cùng ma trận như trước; tập chỉnh không đổi; số mạng test vẫn 60 Zoo + 18 SNDlib. Mạng mới có tỉ lệ link gần miễn phí cao nhất là `HurricaneElectric` (16%).
- **Khi viết báo cáo:** nói đúng quy trình: bốc ngẫu nhiên có seed, rồi thay mạng có từ 25% link chi phí gần 0 bằng bốc lại cùng cỡ, và nêu hệ quả (tập chọn lệch về mạng có tọa độ chi tiết; `LIMITATIONS.md` L5). `SELECTION.json` có mục `replaced_colocated` liệt kê các cặp thay.
- **File đã xóa (bạn yêu cầu):** 6 file `.demands` của mạng bị thay đã xóa khỏi `data/raw/repetita/` và `MANIFEST.json`; `select_repetita.py` mới không tải chúng nữa.

## 27. Cập nhật 2026-11-07: độ dài link bằng haversine thẳng, bỏ tọa độ phẳng

- **Quyết định (Chốt):** chi phí link tính từ khoảng cách haversine giữa hai nút, nhân mọi độ dài với một hệ số chung để hai nút xa nhất của mạng cách đúng `area_km` = 10 km. Bỏ phép chiếu azimuthal equidistant và bỏ `Network.coords`.
- **Lý do:** (i) code không đọc tọa độ phẳng ở đâu ngoài việc tính độ dài link; (ii) mọi phép chiếu chỉ xấp xỉ haversine (azimuthal còn 6/244 mạng sai trên 5%), còn haversine đúng theo định nghĩa; (iii) bớt một bước và một khái niệm phải giải thích. Bảng so sánh các phép chiếu đã thử: `PROJECTION.md` mục 0.
- **Hệ số thu:** trước đây cạnh dài nhất của hộp bao bằng 10 km; nay khoảng cách xa nhất giữa hai nút bằng 10 km, nên chi phí nhỏ đi một chút (hệ số chung, không đổi thứ hạng đường đi).
- **Đã đổi:** `src/core/uav.py` (`link_lengths_km` thay `_project_km`), `src/core/network.py` (bỏ `coords`), `src/core/loaders/repetita_select.py` (`colocated_share` dùng `link_lengths_km`), các test, và tài liệu liên quan.
- **Chọn mạng:** chạy lại phép đo tỉ lệ link gần miễn phí trên 251 mạng: chỉ 2 mạng đổi giá trị, không mạng nào qua ngưỡng 25%, nên `SELECTION.json` giữ nguyên (không chạy lại `select_repetita.py`, vì nó cần tải từ GitHub).
- **Kịch bản:** toàn bộ file kịch bản được sinh lại (20 chuỗi sự kiện x 3 mức x 26 mạng SNDlib và 65 mạng Zoo). Bản cũ (azimuthal) giữ ở `data/scenarios_azimuthal_old/`, chưa xóa.
- **Việc cần nhớ:** các số đo lấy trước ngày này mà phụ thuộc chi phí tuyệt đối (ví dụ số liệu trong `EVENTS.md` và `EVENTS_GENERATION.md`, như cận dưới LP của kịch bản mẫu) có thể lệch nhẹ; chưa đo lại.

## 28. Cập nhật 2026-11-07: lớp `Algorithm` chung, chỉ số đánh giá chia theo ba nhóm

- **Lớp `Algorithm` (Chốt):** thêm lớp cha trong `algorithms/base.py` làm phần khung chung (bấm giờ, xử lý candidate và trừ thời gian dựng theo D24, kiểm tra `params`, gọi `evaluate` để ghi trace, đóng gói `SolveResult`); mỗi thuật toán con chỉ viết phần riêng. Có bảng đăng ký tên thuật toán thay cho `_solvers()` trong `experiments/run.py`. Giao diện `solve(network, demands, old_solution, time_limit)` giữ nguyên. Việc đọc dữ liệu và replay sự kiện vẫn nằm ở `experiments/run.py`, không đưa vào lớp thuật toán. Lý do: bốn file thuật toán lặp lại cùng một đoạn khung; B5 sắp cài.
- **Ba nhóm chỉ số (Chốt):**
  - (A) tính từ một lời giải, đặt trong `evaluate.py`: FFR (`fully_feasible` = không đường sai, không quá tải, không bỏ luồng), lưu lượng bị bỏ, churn rate, churn bắt buộc / tự nguyện.
  - (B) cần trace hoặc cận dưới: Gap, $T_{\text{feas}}$, $T_{1\%}$; hàm hậu xử lý đọc `trace` và `lp_bound`.
  - (C) gộp qua nhiều lượt chạy (Mean/SD/P90, tỉ lệ đạt, median, $\Delta$Gap, tỉ lệ $T$ giữa các mức $K$ ở scalability): script phân tích đọc CSV, không thuộc `evaluate`.
- **Giữ `evaluate` nhẹ:** `evaluate` cũng là fitness của GA nên chỉ thêm thứ gần như miễn phí; phần đắt (churn bắt buộc, cần kiểm tra đường cũ trên mạng mới) nằm trong hàm `report(...)` cùng file `evaluate.py`, gọi một lần mỗi lượt solve.
- **Churn bắt buộc:** luồng có đường cũ khác `None` mà đường đó không còn hợp lệ trên mạng mới. Luồng mà lời giải cũ đã bỏ (đường `None`) rồi nay được định tuyến lại tính là churn **tự nguyện**.
- **Công thức Gap (Chốt):** $\mathrm{Gap}_t(\%) = 100\,(F_t - LB_t)/LB_t$, thay cột `ratio` $= F/LB$ trong CSV.
- **Sửa EVAL_METHODS mục 2 cho khớp D24:** thời gian đo không gồm thời gian cập nhật tập đường Yen (ghi ở cột `path_set_time`).

## 29. Cập nhật 2026-11-07: giữ nguyên mô hình, chỉ làm WIR-GA, có 5 máy chạy

- **Giữ nguyên mô hình (Chốt):** không tách luồng (unsplittable), $K$ luồng mỗi luồng có $(s_k, t_k, d_k)$, mục tiêu tổng chi phí $+ \lambda \cdot$ churn. Không đổi mô hình trong 3 tuần còn lại.
- **Một hướng chính (Chốt):** chỉ làm WIR-GA (sửa chỗ hỏng của lời giải cũ rồi để GA cải thiện). **Bỏ NSGA-II / đa mục tiêu** (trước đây là "làm nếu còn thời gian"); không làm hướng khác song song.
- **Tài nguyên (Chốt):** có **5 máy** chạy thí nghiệm. Ước lượng thô (chưa đo; giả định 15 mạng test, 7 thuật toán): chỉnh GA lưới 9 cấu hình khoảng 45 giờ máy (khoảng 9 giờ trên 5 máy); chạy full 20 seed tối đa khoảng 175 giờ máy (khoảng 35 giờ trên 5 máy); sensitivity, scalability, ablation khoảng 50–80 giờ máy. Lưới 27 cấu hình (khoảng 135 giờ máy) có thể làm nếu tuần 2 còn dư.
- **Lưu ý khi chạy song song:** thuật toán bị giới hạn bằng thời gian (30 s), nên mỗi máy chỉ chạy tối đa (số lõi − 1) tiến trình để CPU không tranh nhau làm nhiễu kết quả. Script chia việc theo (mạng, seed), mỗi máy ghi CSV riêng rồi gộp, không ghi đè.
- **Còn mở:** hạn nộp thật (kế hoạch đang giả định 29/11/2026); cấu hình và số lõi của 5 máy có giống nhau không; phân công 4 người (A thuật toán, B hạ tầng thí nghiệm, C chỉnh tham số và đo, D báo cáo) chưa được xác nhận. Kế hoạch 3 tuần chưa được ghi vào `TASKS.md`.

## 30. Cập nhật 2026-11-08: bảng thuật toán chính, phương án chạy đầy đủ, cách chia việc và chia máy

- **Đính chính (Chốt):** mục 29 và bản `WORKS.md` đầu giả định 15 mạng test, thực tế tập test có **78 mạng** (18 SNDlib + 60 Topology Zoo; `HYPERPARAMETERS.md` mục 5.1). Ước lượng 175 giờ máy ở bản đầu sai nhiều; số đúng ở bên dưới.
- **Bảng kết quả chính (Chốt):** 6 thuật toán: B2 repair, B3 GA từ đầu, MILP từ đầu, B4, B5, WIR-GA. **Phụ lục:** B1 greedy (chạy rất nhanh, không tốn máy). Cận dưới LP chỉ dùng để tính Gap. Không thêm baseline nào nữa.
- **Chạy phương án đầy đủ (Chốt):** 78 mạng × 20 seed × cả 3 mức sự kiện = 4680 kịch bản (không dùng tập con 20 mạng cho hai mức còn lại). Kịch bản của mọi mức đã sinh sẵn (mục 27).
- **Giả định tài nguyên (Chốt, để ước lượng):** 5 máy, số lõi mỗi máy khác nhau nhưng giả sử 8 lõi; chạy 7 tiến trình mỗi máy (lõi − 1) để CPU không tranh nhau làm nhiễu kết quả giới hạn theo thời gian.
- **Ước lượng thời gian (chưa đo; V13, V14 sẽ cho số thật):** 5 thuật toán chậm (MILP, B4, B3, B5, WIR-GA), mỗi lượt tối đa 10 sự kiện × 30 s = 300 s. Tổng gồm chạy chính khoảng 1950 giờ máy (cận trên) cộng tuning, độ nhạy, ablation, scalability khoảng 200 giờ. Chia 5 máy × 7 tiến trình: khoảng 61 giờ mỗi máy (cận trên), thực tế có thể khoảng một nửa vì nhiều lượt kết thúc sớm. Chi tiết mỗi máy (cận trên): chạy chính không dùng GA khoảng 22 giờ, B3 + B5 + WIR-GA khoảng 33 giờ, phần còn lại khoảng 6 giờ.
- **Chia máy theo seed, không theo mạng (Đề xuất, chưa duyệt chính thức):** máy $m$ chạy các seed của mình trên **mọi** mạng; tập chỉnh có 5 seed nên mỗi máy lấy 1 seed. Mọi thuật toán của một kịch bản chạy cùng một máy (so sánh thời gian công bằng, so sánh ghép cặp trong kịch bản). Khi biết số lõi thật, chia seed theo tỉ lệ số tiến trình. Việc cài: `TASKS.md` I22. Nếu thiếu thời gian: cắt số mạng test (lấy mẫu phân tầng theo cỡ và nguồn), **không** cắt số seed (đề yêu cầu 20–30).
- **Tách tuning (Đề xuất, `TASKS.md` D27):** tuning 1 (kiểm tra $\rho$, thuật toán rẻ, độc lập với thuật toán) trước, tuning 2 (tham số GA, rồi tham số WIR-GA) sau, độ nhạy cuối cùng với tham số đã đóng băng, không chỉnh lại. Lý do: chọn $\rho$ theo thuật toán nào thắng là chỉnh đề thi cho đội mình thắng; tham số GA tốt nhất lại phụ thuộc độ khó. Phải tuning sau I19 để hàm mục tiêu là $\lambda = 1\times\bar c$. Hạn chế cần ghi: GA chỉ chỉnh ở $\rho = 0{,}4$. Có thể rút lưới bằng hai vòng (9 cấu hình × khoảng 6 mạng × 2 seed, giữ top 3, rồi chạy đủ).
- **Biểu diễn đường đi và mã hóa GA (giữ D2):** vẫn một gen mỗi luồng, giá trị là chỉ số đường trong danh sách Yen (≥ $n_k$ là bỏ luồng). Không tìm được bài báo nào dùng đúng cách này cho bài toán không tách luồng, nên báo cáo ghi đây là lựa chọn của nhóm. Các cách khác (chuỗi nút biến độ dài của Ahn & Ramakrishna; mã hóa theo độ ưu tiên nút của Gen & Cheng) đều phá quy tắc "mọi thuật toán chọn trong cùng tập đường" nên không dùng. Ba điểm cho WIR-GA (**Đề xuất**, chưa cài): (1) lưu đường thật rồi mã hóa lại bằng `_encode` sau mỗi sự kiện, không chép chỉ số cũ vì danh sách đường đổi; (2) đường cũ được chèn cuối danh sách nên chỉ số cao, mà đột biến thiên về đường rẻ, nên WIR-GA cần đột biến tập trung vào luồng bị ảnh hưởng; (3) quần thể đầu gồm lời giải đã sửa, vài bản đột biến của nó ở mức khác nhau và vài cá thể ngẫu nhiên, vì dùng lại lời giải cũ không phải lúc nào cũng thắng khi thay đổi lớn.
- **Phân công (Đề xuất, `TASKS.md` D26):** P1 thuật toán (WIR-GA, ablation); P2 hạ tầng, B5, I19, bộ chạy, thống kê, hình; P3 tuning, V13, vận hành 5 máy; P4 bài báo. Mỗi người đọc chéo một mục của người khác. Kế hoạch theo ngày ở `docs/project/WORKS.md` (file tạm).

## 31. Cập nhật 2026-11-08: tách tập chỉnh và tập độ nhạy, tập test còn 68 mạng

- **Quyết định (Chốt):** tách tập chỉnh cũ (12 mạng, dùng chung cho chỉnh tham số, độ nhạy và ablation ở D10, D20(c)) thành **hai tập riêng**: **tập chỉnh** (chỉ chọn tham số; thư mục `data/scenarios/tuning/`) và **tập độ nhạy** (độ nhạy tham số và ablation; thư mục `data/scenarios/sensitivity/`). Lý do: độ nhạy và ablation chạy trên mạng đã dùng để chọn tham số thì hơi lạc quan (`LIMITATIONS.md` E8 cũ). Chỉ có **một** pha chỉnh (không tách `tuning_1`/`tuning_2` thành hai tập); các bước trong pha đó chạy lần lượt trên cùng tập chỉnh.
- **Cách tách (Chốt):** 12 mạng cũ chia đôi theo cỡ (mỗi nửa 2 nhỏ + 3 vừa + 1 lớn), rồi bốc thêm 10 mạng từ tập test cũ bằng `make_rng(0, 9)`, phân tầng 2 nhỏ + 2 vừa + 1 lớn cho mỗi tập (nhỏ $K<200$, vừa $K<1000$, lớn còn lại). Bốc từ chung SNDlib và Zoo, không chỉ định tay. Kết quả: tập chỉnh 11 (4 SNDlib + 7 Zoo), tập độ nhạy 11 (4 SNDlib + 7 Zoo), tập test **68** (17 SNDlib + 51 Zoo). Danh sách ở `configs/network_split.yaml` và `HYPERPARAMETERS.md` mục 5.1.
- **Hệ quả (Chốt):** số kịch bản chạy chính giảm từ 4680 xuống 4080 (68 × 20 seed × 3 mức); thời gian chạy chính giảm khoảng 13% (chưa đo lại). Tập chỉnh và tập độ nhạy có 660 file kịch bản mỗi tập (11 mạng × 3 mức × 20 seed).
- **Cài đặt:** `src/core/split.py` thêm tập `sensitivity`; `run_experiment.py --split` nhận thêm `sensitivity`; 960 file kịch bản chuyển thư mục bằng `git mv` (nội dung không đổi); `tests/test_network_split.py` kỳ vọng 11 + 11 + 68. Mục 29, 30 và các nơi ghi "78 mạng", "12 mạng chỉnh" là bản trước của quyết định này.


## 32. Cập nhật 2026-11-09: lớp `Algorithm`, cấu trúc kịch bản theo ρ, cấu trúc output đã chốt

- **Lớp `Algorithm` (Chốt):** mọi thuật toán kế thừa lớp trừu tượng `src/algorithms/base.py`, chỉ viết `_solve`; đăng ký bằng `@register`, khai tên trong `configs/experiments.yaml`. Các baseline cũ (dạng hàm `solve`) đã xóa khỏi code để thành viên cài lại; bản cũ còn trong git (commit `0625300`). `initial_algorithm` (thuật toán dựng S₀ trên G₀) đặt là `milp`.
- **Kịch bản theo ρ (Chốt):** `data/scenarios/rho<ρ>/<split>/<dataset>/<instance>/<mức>_seed<k>.json`; 5460 file cũ chuyển vào `rho0.4/`; đã sinh `rho0.6/` và `rho0.8/` cho tập độ nhạy (660 file mỗi mức). Ở ρ = 0,8 nhiều kịch bản mức nặng có ít sự kiện (có kịch bản 0 sự kiện) vì quy tắc an toàn.
- **Output hiện tại (đã cài):** mỗi kịch bản một file CSV trong thư mục chạy mới `results/<tên>_<giờ>/<dataset>/<instance>/<mức>_seed<k>.csv`; thêm 8 cột (`n_invalid`, `forced_churn`, `voluntary_churn`, `t_feas`, `t_1pct`, `n_flows`, `n_nodes`, `n_edges`).
- **Output đã chốt, chưa cài (I23):** `results/<thí nghiệm>/<run>/[<biến thể>/]<dataset>/<instance>/<mức>_seed<k>.csv`. Main và scalability không có tầng biến thể (main bỏ gọn). **Tên biến thể liệt kê đủ giá trị mọi tham số quét** (ví dụ `rho0.6_lam1_k10`, base là `rho0.4_lam1_k10`), cột `variant_params` ghi JSON đủ tham số. Scalability dùng tên mạng `brain@K<k>` vì các mức K cho kịch bản khác nhau. Ba cột mới: `experiment`, `variant`, `variant_params`. Lý do ghi đủ tham số: mở một file là biết cấu hình, không phải đoán các tham số còn lại ở mức chính.
- **S₀ lưu ra file (Chốt, chưa cài):** `data/initial/rho<ρ>/<dataset>/<instance>.json`, tính một lần. Lý do: nếu mỗi thuật toán chạy ở lần chạy riêng mà S₀ giải lại bằng MILP có giới hạn thời gian thì S₀ có thể khác nhau giữa các lần/máy, phá điều kiện "cùng lời giải ban đầu".
- **Chạy tiếp được (Chốt, chưa cài):** `--resume <thư mục run>` bỏ qua kịch bản đã có CSV, ghi file qua tên tạm.
- **Phân công (Chốt hướng, chờ xác nhận D26):** `docs/project/WORKS.md` (P1 WIR-GA; P2 B3, tuning, thống kê; P3 B1, B2, B5, chủ bài báo; P4 MILP, B4, hạ tầng, scalability).

## 33. Cập nhật 2026-11-09: chia máy theo seed, độ nhạy, scalability giữ 14.311 luồng, chia lại việc tuần 1

- **Danh sách λ của độ nhạy (Chốt):** $\{0;\ 0{,}5;\ 1;\ 2\}$ lần $\bar c$ (bỏ $0{,}1$). Độ nhạy có 8 biến thể: gốc, $\rho \in \{0{,}6; 0{,}8\}$, $\lambda \in \{0; 0{,}5; 2\}$, `k_paths` $\in \{5, 20\}$.
- **Độ nhạy chạy cho 5 thuật toán (Chốt):** WIR-GA, B3, B5, B2, B4.
- **Lưới GA 9 hay 27 cấu hình (D11, Chốt):** người code GA (P2) tự quyết.
- **Scalability giữ 14.311 luồng (Chốt):** các mức $K \in \{1000, 2000, 4000, 8000, 14311\}$ như D23. Từng cân nhắc dừng ở 12.000 nhưng không có lý do kỹ thuật rõ hơn. Thời gian dựng tập đường không giới hạn nhưng phải báo cáo (D24 giữ nguyên). S₀ của từng mức tính một lần, lưu file (MILP với giới hạn thời gian rộng; nếu không ra lời giải khả thi thì dùng B1, và báo cáo ghi rõ mức nào dùng gì).
- **Chia máy theo seed (Chốt, thay bảng "ai chạy" của `WORKS.md` mục 5 cũ):** máy $m$ chạy các seed của mình trên mọi mạng, mọi thuật toán của một kịch bản chạy cùng một máy (đúng D30). Xem lý do ở `WORKS.md` mục 5.
- **Chia lại việc hạ tầng tuần 1:** I23 (cấu trúc output) và I19 sang P2; `--resume` sang P3; I22 sang P4 ở tuần 2.
- **Bỏ bước 1 của D27 (Chốt):** $\rho = 0{,}4$ giữ nguyên, không kiểm tra lại trên tập chỉnh (tập chỉnh chưa có kịch bản $\rho = 0{,}6$ và $0{,}8$; $\rho$ đã có độ nhạy riêng). Ghi vào hạn chế của báo cáo. Pha tuning còn hai bước: (1) lưới GA, (2) tham số riêng của WIR-GA và B5.
- **S₀ riêng cho từng `k_paths` (Chốt):** biến thể `k5`, `k20` có S₀ tính riêng ở k tương ứng (chỉ tập độ nhạy, thêm 22 lần giải MILP một lần).

## 34. Cập nhật 2026-11-11: B1 greedy và B2 repair-only cài lại trên lớp `Algorithm`

- **Đã làm** (126 test qua, gồm test hợp đồng cho cả hai): `src/algorithms/greedy.py` (tên `greedy`) và `src/algorithms/repair.py` (tên `repair`). Logic giữ nguyên bản đã xóa ở commit `3227174` và `53c27f0`; chỉ đổi cách gắn vào hệ thống: kế thừa `Algorithm`, viết `_solve`, gọi `self.score` đúng một lần, tham số qua `self.config`. D15 các ý (2), (5), (6) giữ nguyên.
- **Hàm dùng chung (Chốt):** để B4 và B5 dùng lại, bước sửa của B2 là hàm ở mức module trong `repair.py`: `keep_old(network, demands, old_solution, rule) -> (kept, stats)` (bước 1–2, không sửa đầu vào), `unrouted(kept)`, `route_unrouted(network, demands, kept, cands, fit_tol) -> Solution` (bước 3), cùng `evict_overloaded`. `greedy_route(..., order, base)` nằm trong `greedy.py`, `repair.py` import từ đó.
- **`fit_tol` một nguồn (Chốt):** B2 đọc `fit_tol` từ `configs/greedy.yaml` (qua `Greedy.default_config()`), một lần trong `__init__` để thời gian đọc file không tính vào `runtime`. Không chép sang `repair.yaml`.
- **Đổi so với mục 12 (Chốt):** B2 không còn tự dựng tập đường chỉ cho luồng chưa có đường, vì lớp `Algorithm` dựng tập đường trước khi gọi `_solve`. B2 đặt `needs_full_candidates = False`, nên vẫn nhận tập con nếu được truyền vào (`route_unrouted` kiểm tra tập phủ đủ). Trong thí nghiệm bộ chạy luôn truyền tập đầy đủ dùng chung (D21) và thời gian dựng không tính vào `runtime` (D24), nên kết quả không đổi; test kiểm lời giải B2 với tập con và tập đầy đủ trùng nhau qua một chuỗi sự kiện abilene. Không sửa `base.py`.
- **Config:** `configs/experiments.yaml` có `algorithms: [greedy, repair]`. `initial_algorithm` vẫn là `milp` (chưa cài lại), nên chạy thử phải dùng `--initial-algorithm greedy`.
- **Chạy thử** (abilene, khởi đầu bằng greedy vì chưa có MILP; chỉ là kiểm tra chạy được, chưa phải kết quả): mức medium seed 0 thì B1 và B2 trùng nhau (lời giải đầu là greedy, sức chứa rộng, mọi churn là bắt buộc); mức heavy 3 seed: churn B2 256 so với B1 276 (churn tự nguyện 1 so với 28), tổng objective B2 cao hơn B1 khoảng 0,7%, không bỏ luồng, runtime dưới 1 ms. Thấy `path_set_time` của sự kiện `congestion` lớn bất thường (`TASKS.md` V15).

## 35. Cập nhật 2026-11-13: đường hòa chi phí ở hạng K được giữ hết

- **Đổi (Chốt, theo yêu cầu của bạn):** phần Yen không còn cắt ngẫu nhiên trong nhóm đường hòa chi phí ở hạng $K$. Mọi đường có chi phí bằng đường hạng $K$ (sai khác tương đối dưới $10^{-9}$) đều vào danh sách, nên danh sách có thể dài hơn $K$. Lý do: kết quả không phụ thuộc thứ tự Yen xếp các đường hòa, và MILP/GA không bị mất một đường tốt ngang nhau chỉ vì may rủi.
- **Code:** `candidate_paths(..., include_ties=False)` trong `src/core/paths.py`; `build_candidates` và `update_candidates` gọi với `include_ties=True`. Đường rẻ nhất (`cheapest_path_solution`, `evaluate`) vẫn lấy đúng một đường. Tính đúng của `update_candidates` giữ nguyên: nếu không đường nào trong danh sách đi qua cạnh bị mất thì tập (gồm cả nhóm hòa) không đổi.
- **Đo:** abilene ($\rho=0{,}4$, seed 0): mọi luồng có tối đa 10 đường, tức không có hòa ở hạng 10 (chi phí tỷ lệ bình phương khoảng cách nên hòa hiếm). Chưa đo các mạng khác.
- **Test:** `test_ties_at_the_kth_place_are_all_kept` (127 test qua).

## 36. Cập nhật 2026-11-14: D32, đường cũ chỉ chèn cho thuật toán dùng lời giải cũ

- **Quyết định (Chốt, theo yêu cầu của bạn):** sửa quy tắc của D2 về đường cũ. Nền Yen $K=10$ vẫn giống hệt nhau cho mọi thuật toán. **Đường cũ chỉ được chèn cho thuật toán dùng lời giải cũ** (B2, B4, B5, WIR-GA). Thuật toán giải từ đầu (B1, MILP từ đầu, B3) nhận danh sách Yen thuần (`old_solution=None` khi dựng danh sách).
- **Lý do:** (1) "giải từ đầu" mà nhận đường cũ trong danh sách là dùng lời giải cũ theo đường vòng, mâu thuẫn với tên của nó; (2) lý do cũ "cùng tập thì công bằng" thực ra không đúng, vì từ sự kiện thứ hai trở đi danh sách đã khác nhau giữa các thuật toán (mỗi thuật toán có lời giải cũ riêng); (3) việc được dùng lời giải cũ chính là thứ câu hỏi nghiên cứu kiểm chứng. "Công bằng" nay nghĩa là cùng nền Yen, cùng ngân sách, cùng hàm chấm điểm.
- **Không bỏ hẳn việc chèn:** nếu bỏ, đường cũ nằm ngoài top-10 sẽ mất khỏi tập của B2, B4, B5 và WIR-GA, nên chúng không giữ lại được đường cũ.
- **Hệ quả cho churn:** thuật toán giải từ đầu không chọn được đường cũ nằm ngoài top-10 Yen, nên việc đổi đường đó tính vào churn tự nguyện (đường cũ còn hợp lệ). Đây là hành vi thật của giải lại từ đầu.
- **Code:** `Algorithm.uses_old_solution` (mặc định `False`; `Repair` đặt `True`); `Algorithm.solve` chỉ truyền `old_solution` cho `build_candidates` khi cờ này bật; `experiments/run.py` chỉ gọi `add_old_paths` cho thuật toán có cờ; B4, B5, WIR-GA khi cài phải đặt `uses_old_solution = True`. `build_candidates` không đổi (vẫn không biết tên thuật toán).
- **Test:** `test_solve_builds_plain_yen_set_for_from_scratch_and_old_paths_for_warm_start` mới; `test_algorithm_contract.py` và `test_greedy.py` dựng tập theo quy tắc mới.
- **Phần chưa làm:** chạy lại thí nghiệm cũ (nếu có) vì kết quả B1 đổi nhẹ khi đường cũ không còn trong tập của nó.

## 37. Cập nhật 2026-11-14: ngân sách chỉ theo thời gian, dọn dấu vết B4 `fix`

- **Ngân sách chỉ là `time_limit` (Chốt):** bỏ so sánh theo số lần gọi fitness và bỏ trần `max_evals` (`configs/ga.yaml`: `max_evals: null`). Lý do: so theo giờ là thước chính của câu hỏi đề tài ("nhanh hơn"); chỉ GA mới có "số lần gọi fitness" nên không so được với MILP, B2, B4; giữ hai điều kiện dừng làm phức tạp việc áp nhất quán. `n_evals` vẫn ghi vào CSV để thống kê.
- **Dọn B4 `fix`:** xóa mọi nhắc tới chế độ `fix` khỏi tài liệu; B4 chỉ có một dạng (MILP phạt đổi đường), gọi là "B4".

## 38. Cập nhật 2026-11-14: chốt 1 luồng CPU mỗi lần chạy

- **1 luồng (Chốt):** mỗi lần giải dùng 1 luồng (`threads: 1` trong `configs/milp.yaml`, `OMP_NUM_THREADS=1`), song song hóa bằng nhiều tiến trình (7 mỗi máy, D30). Lý do: GA, B2, B5 là Python đơn luồng, nên MILP/B4 đa luồng được lợi thế phần cứng; ngân sách là thời gian thật nên tranh lõi gây nhiễu; nhiều tiến trình 1 luồng cho nhiều giờ-lõi hơn mỗi giờ thật. Số tiến trình thống nhất 7 (docs cũ ghi 6 ở `ALGORITHM_COMPARISON.md`). Khi cài `milp.py` phải đọc `threads` và truyền cho HiGHS. Có thể làm thí nghiệm phụ "MILP 8 luồng" nếu muốn kiểm tra độ nhạy.

## 39. Cập nhật 2026-11-14: ngân sách cố định 30 s cho mọi mạng, dọn số baseline

- **Ngân sách cố định 30 s, không đổi theo cỡ mạng (Chốt):** bỏ ý 5/10/30 s theo cỡ mạng của nhóm. Lý do: mọi thuật toán và mọi mạng cùng một thước thì kết luận mới gọn; log anytime cho đọc kết quả ở mọi mốc thời gian từ cùng một lần chạy; thuật toán xong sớm vẫn dừng sớm nên mạng nhỏ không tốn đủ 30 s. Nếu thiếu giờ máy thì cắt số seed hoặc số mạng, không cắt ngân sách.
- **Mốc đọc log anytime không cần chốt trước** (1 s, 5 s, 30 s chỉ là ví dụ), vì mọi điểm cải thiện đã được ghi.
- **Dọn số baseline:** bảng chính có 5 baseline (B2, B3, MILP, B4, B5) nên $m=5$ phép Holm; 6 thuật toán gồm WIR-GA; tập test 68 mạng (D31). Ước tính giờ máy: $6\times17\times20 = 2040$ giờ-lõi $\approx 291$ giờ với 7 tiến trình.

## 40. Cập nhật 2026-11-14: docs và config chỉ nêu GA ở mức chung

- **Quyết định (Chốt, theo yêu cầu của bạn):** chi tiết GA (kích thước quần thể, chọn cha mẹ, lai ghép, đột biến, giữ tinh hoa, quần thể đầu, các con số) do **người cài đặt GA tự chốt**, không ghi sẵn trong repo. Mục 5 của `BASELINE.md` viết lại chung chung; `HYPERPARAMETERS.md`, `TASKS.md`, `LIMITATIONS.md`, `WORKS.md` bỏ các giá trị GA cụ thể; xóa `configs/ga.yaml` (chưa có code nào đọc nó; người cài đặt tự tạo lại). Các mục 5, 6, 7, 9–10, 30 phía trên còn mô tả GA cũ, chỉ giữ làm lịch sử.
- **Nhắc việc:** thêm mục 8 vào `docs/guide/ALGORITHM_GUIDE.md`: sau khi chốt chi tiết và con số thì sửa docs liên quan.
- **D32 cho B3:** `BASELINE.md` mục 5.2 sửa lại cho khớp (B3 chỉ nhận danh sách Yen thuần).

*Ghi chú (2026-11-26):* các dòng dưới đây là bản chép lặp của mục 33, giữ làm lịch sử. Dòng cuối ("Code vẫn còn chế độ này") đã hết đúng: chế độ `fix` của B4 bị bỏ khỏi code ở mục 48.

- **Danh sách λ của độ nhạy (Chốt):** $\{0;\ 0{,}5;\ 1;\ 2\}$ lần $\bar c$ (bỏ $0{,}1$). Độ nhạy có 8 biến thể: gốc, $\rho \in \{0{,}6; 0{,}8\}$, $\lambda \in \{0; 0{,}5; 2\}$, `k_paths` $\in \{5, 20\}$.
- **Độ nhạy chạy cho 5 thuật toán (Chốt):** WIR-GA, B3, B5, B2, B4 `churn`.
- **Lưới GA 9 hay 27 cấu hình (D11, Chốt):** người code GA (P2) tự quyết.
- **Scalability giữ 14.311 luồng (Chốt):** các mức $K \in \{1000, 2000, 4000, 8000, 14311\}$ như D23. Từng cân nhắc dừng ở 12.000 nhưng không có lý do kỹ thuật rõ hơn. Thời gian dựng tập đường không giới hạn nhưng phải báo cáo (D24 giữ nguyên). S₀ của từng mức tính một lần, lưu file (MILP với giới hạn thời gian rộng; nếu không ra lời giải khả thi thì dùng B1, và báo cáo ghi rõ mức nào dùng gì).
- **Chia máy theo seed (Chốt, thay bảng "ai chạy" của `WORKS.md` mục 5 cũ):** máy $m$ chạy các seed của mình trên mọi mạng, mọi thuật toán của một kịch bản chạy cùng một máy (đúng D30). Xem lý do ở `WORKS.md` mục 5.
- **Chia lại việc hạ tầng tuần 1:** I23 (cấu trúc output) và I19 sang P2; `--resume` sang P3; I22 sang P4 ở tuần 2.
- **Bỏ bước 1 của D27 (Chốt):** $\rho = 0{,}4$ giữ nguyên, không kiểm tra lại trên tập chỉnh (tập chỉnh chưa có kịch bản $\rho = 0{,}6$ và $0{,}8$; $\rho$ đã có độ nhạy riêng). Ghi vào hạn chế của báo cáo. Pha tuning còn hai bước: (1) lưới GA, (2) tham số riêng của WIR-GA và B5.
- **S₀ riêng cho từng `k_paths` (Chốt):** biến thể `k5`, `k20` có S₀ tính riêng ở k tương ứng (chỉ tập độ nhạy, thêm 22 lần giải MILP một lần).
- **B4 `fix`:** đã xóa khỏi `BASELINE.md`. Code vẫn còn chế độ này (D30), chỉ không dùng trong thí nghiệm.

## 41. Cập nhật 2026-11-13: MILP baseline cài lại trên lớp `Algorithm`

- **Đã làm** (155 test qua, gồm 17 test MILP và contract test cho cả 4 thuật toán): `src/algorithms/milp.py` (tên `milp`). Kế thừa `Algorithm`, viết `_solve`, gọi `self.score` một lần, đọc `mip_rel_gap`, `time_limit`, `fit_tol` từ `self.config` (`configs/milp.yaml`), đọc `greedy_fit_tol` từ `Greedy.default_config()` một lần trong `__init__`.
- **Hàm dùng chung (Chốt):** giữ `solve_model(...)` và `_enforce_capacity(...)` ở mức module để B4 (`milp_old.py`) tái sử dụng.
- **MIP start emulation (D15 mục 6):** chạy `greedy_route` trước, tính thời gian còn lại cho HiGHS; nếu không có incumbent hoặc hết giờ thì fallback về greedy (`meta["fallback"] = "greedy"`); so sánh nghiệm MILP và greedy theo luật Deb (khả thi trước, rồi objective) để chọn nghiệm tốt hơn (`meta["picked"]` là `"milp"` hoặc `"greedy"`).
- **Config:** `configs/experiments.yaml` thêm `milp` vào `algorithms: [greedy, repair, milp]`. `initial_algorithm: milp` hoạt động trực tiếp từ registry mà không cần ghi đè `--initial-algorithm greedy`.

## 42. Cập nhật 2026-11-15: D33, B4 giữ B2 làm nghiệm xuất phát

- **Chốt:** nghiệm xuất phát (MIP start) của B4 là **B2**, như mục 10. Đã cân nhắc greedy B1 (giống MILP từ đầu) rồi bỏ.
- **Lý do:** B5 và WIR-GA cũng xuất phát từ B2; B1 không biết lời giải cũ nên khi MILP hết giờ B4 sẽ trả nghiệm churn cao, thành đối thủ yếu giả tạo.
- **Hệ quả:** B4 không bao giờ tệ hơn B2, kể cả khi MILP hết giờ.
- Nghiệm xuất phát khác lời giải cũ: lời giải cũ dùng để tính churn, nghiệm xuất phát chỉ là lời giải khả thi đưa cho bộ giải. Đã ghi rõ ở `BASELINE.md` mục 6.

## 43. Cập nhật 2026-11-15: D34, kiểm định ba chỉ số, mỗi chỉ số một nhóm Holm

- **Chốt:** kiểm định thống kê chạy cho **ba chỉ số**: Mean Gap, churn rate (churn tổng), và $T_{\text{feas}}$ chặn ở 30 s (lượt `NR` tính 30 s). Mỗi chỉ số một nhóm giả thuyết Holm riêng, $m=5$ (WIR-GA với B2, B3, MILP, B4, B5); mỗi pha có bộ ba nhóm riêng.
- **Lý do:** câu hỏi nghiên cứu là "nhanh hơn, ít churn hơn, gap nhỏ"; chỉ kiểm định Gap thì thiếu bằng chứng cho hai ý đầu. Gộp 15 so sánh vào một họ Holm làm giảm sức mạnh; ba chỉ số trả lời ba câu hỏi khác nhau nên tách nhóm.
- **Churn:** chỉ đo churn tổng. **Bỏ hẳn** việc tách churn bắt buộc/tự nguyện: xóa hai cột `forced_churn`, `voluntary_churn` khỏi `src/experiments/run.py`, test và docs. Các mục cũ ở trên (mục 28, 34, 36) giữ nguyên làm lịch sử; phần tách churn trong đó không còn hiệu lực.
- **Thời gian:** không dùng "thời gian đến nghiệm tối ưu" (không biết nghiệm tối ưu; MILP và B2 không có trace). Dùng $T_{\text{feas}}$ vì thời điểm kết thúc của thuật toán một lần cũng chính là lúc nhận được lời giải. Không so riêng trên các lượt thành công vì mỗi thuật toán thành công trên tập sự kiện khác nhau; tỉ lệ đạt và median trên lượt đạt chỉ để mô tả.
- **Câu kết luận chung** ("tốt hơn ở cả ba mặt") chỉ viết khi cả ba nhóm đều có $p$ hiệu chỉnh < 0,05.
- **Chi tiết:** `STATISTICAL_TESTING_PLAN.md` (viết lại gọn, chỉ phần kiểm định và giải thích phương pháp); `EVAL_METHODS.md` mục 2–3; `ALGORITHM_COMPARISON.md` mục 6.

## 44. Cập nhật 2026-11-15: khung GA chung và B3 GA từ đầu cài trên lớp `Algorithm`

- **Đã làm** (183 test qua, gồm 14 test riêng của GA và contract test cho `ga_scratch`; chạy lại contract test 3 lần đều qua):
  - `src/algorithms/ga_base.py`: lớp trừu tượng `GeneticAlgorithm` chứa toàn bộ vòng lặp GA (mã hóa, sửa khả thi, chọn lọc, lai, đột biến, tinh hoa, điều kiện dừng), cùng các hàm `random_genes`, `cost_order`, `encode`, `decode`, `repair_solution`. Lớp con chỉ viết `initial_population`. Lý do: B3 và WIR-GA chỉ khác quần thể đầu và tập đường (`BASELINE.md` mục 5.6), nên dùng chung một lớp đảm bảo mọi thứ khác giống hệt.
  - `src/algorithms/ga_scratch.py` (tên `ga_scratch`, B3): quần thể đầu = 1 cá thể greedy + cá thể ngẫu nhiên thiên về đường rẻ. `uses_old_solution = False` (D32).
  - `configs/ga.yaml`: tham số dùng chung cho mọi GA (`default_config` của lớp cha đọc file này thay vì `configs/<tên>.yaml`). Giá trị lấy từ bản GA cũ (mục 6), bỏ `max_evals` (mục 37), bỏ cờ `seed_greedy` (B3 luôn có cá thể greedy), thêm `stall_generations`. `fit_tol` đọc từ `greedy.yaml`, `evict_rule` từ `repair.yaml` (một nguồn, như B2).
  - `configs/experiments.yaml`: thêm `ga_scratch` vào `algorithms`.
- **Review độc lập bằng Codex** (gpt-5.x, chế độ chỉ đọc), kết luận ban đầu FAIL. Đã kiểm chứng và sửa cả sáu ý:
  1. GA trả lời giải quá tải (lặp lại lỗi R1, mục 7): thêm bước sửa khả thi trước khi chấm (BASELINE mục 5.2).
  2. Khởi tạo có thể vượt `time_limit`: hết giờ sau khi dựng quần thể đầu thì không sinh thêm cá thể ngẫu nhiên, chỉ chấm cá thể đầu; lớp con đọc được `self.deadline`. Vòng review thứ hai (Codex) chỉ ra bước dựng và chấm cá thể đầu vẫn có thể lố hạn khi `time_limit` cực ngắn; giữ nguyên và ghi thành **quy tắc ân hạn** (`BASELINE.md` mục 5.4): luôn có một lời giải trả về, giống MILP luôn chạy greedy trước. Không sửa `greedy_route` (code dùng chung của B1, B2). Test kiểm phần lố chỉ gồm đúng bước đó. Vòng hai xác nhận 5/6 ý còn lại đã sửa đúng, không có lỗi mới; ba lỗi nhỏ trong docs đã sửa (kể cả `HYPERPARAMETERS.md` mục 3 ghi sai rằng `time_limit` tính cả dựng tập đường, trái D24).
  3. "Dừng khi trì trệ" không đảm bảo tái lập khi bị cắt theo giờ: sửa lại lời văn trong docs.
  4. Đường cũ của WIR-GA nằm cuối danh sách nên phá giả định "xếp từ rẻ đến đắt": rút gen theo thứ hạng chi phí (`cost_order`); với B3 kết quả không đổi. Ghi rõ B3 và WIR-GA còn khác nhau ở tập đường (D32).
  5. Test bỏ sót: thêm test lời giải không quá tải dù quá tải rẻ hơn, test dừng đúng sau `stall_generations` thế hệ, test khởi tạo chậm, test rút theo thứ hạng chi phí.
  6. Đổi trạng thái `converged` thành `no_new_offspring`.
- **Lựa chọn tự đặt, chờ xác nhận (Đề xuất, `TASKS.md` D35):**
  1. **Sửa khả thi trước khi chấm, dùng chung cho mọi GA** (thay cho luật Deb của bản cũ). Khác với câu cũ "B3 không có bước sửa riêng" của `BASELINE.md`. Luật Deb không dùng được nữa vì log anytime của lớp `Algorithm` và test hợp đồng `test_returns_best_scored_solution` coi "tốt nhất" là `objective` nhỏ nhất. Khi mọi cá thể đã khả thi thì xếp theo `objective` trùng với luật Deb.
  2. **Dừng sớm khi trì trệ** (`stall_generations` = 100) hoặc khi một thế hệ không có chromosome mới. Không phải ngân sách thứ hai (mục 37 vẫn giữ: ngân sách là `time_limit`), mà là điều kiện dừng của chính thuật toán, giống MILP dừng khi chứng minh tối ưu. Giúp mạng dễ xong sớm và giúp test "cùng seed cùng kết quả" ổn định khi GA dừng trước hạn giờ.
- **Chạy thử** (chỉ để kiểm tra chạy được; `greedy`, `milp`, `ga_scratch`, 2 seed, mức nặng, `time_limit` 5 s, S₀ bằng MILP):
  - Ở $G_0$ GA không hơn greedy trên abilene, polska, geant (greedy đã tối ưu khi mạng còn rộng) và tự dừng sớm.
  - abilene: cả ba thuật toán gap 0%. geant (20 sự kiện): greedy gap 163,6% (bỏ 1194 luồng-sự kiện); GA 29,7%, 20/20 khả thi, bỏ 4, hết giờ ở 19/20 sự kiện; MILP 0,5%, bỏ 4. Trước khi thêm bước sửa: GA 33,7%, 5/20 quá tải, bỏ 332.
- **Chưa làm:** chỉnh tham số GA (I12, D11); WIR-GA (I14) sẽ kế thừa `GeneticAlgorithm`.

## 45. Cập nhật 2026-11-15: λ theo S₀ (I19), cấu trúc output (I23), script tuning GA (I12, D11)

Làm trên nhánh `feat/lambda-results-tuning`, tách từ nhánh S₀ của P4 (`feat/milp-on-algorithm`) và đã gộp nhánh GA (`feat/ga-framework-b3`), vì cần cả S₀ lẫn B3. 208 test qua; test qua ở từng commit.

- **λ (I19, Chốt theo B.7):** `src/experiments/lam.py`, một hàm `compute_lambda(network, demands, s0, lam_mult) -> (lam, cbar)`; $\bar c$ = chi phí đường đi của S₀ (từ `evaluate`) chia số luồng S₀ chở hợp lệ (luồng bỏ hoặc sai không vào mẫu số). Bộ chạy gọi một lần mỗi kịch bản sau khi có S₀; S₀ được tính với λ = 0. `configs/experiments.yaml`: `lam` đổi thành `lam_mult`, đặt **1,0** theo phân công tuần 8 (λ = 1 × c̄); cờ `--lam-mult`; config còn khóa `lam` cũ thì báo lỗi. CSV thêm cột `lam`, `cbar`.
- **Cấu trúc output (I23, theo B.5):** `results/<thí nghiệm>/<name>_<giờ>/[<biến thể>/]<dataset>/<instance>/<mức>_seed<k>.csv`; `run_meta.yaml` (lệnh, commit git kèm `-dirty`, `lam_mult`, bản chụp mọi `configs/*.yaml`); cột `experiment`, `variant`, `variant_params` (JSON) trong file chính, `experiment`, `variant` trong file trace. Tuning và sensitivity bắt buộc có biến thể. `run_experiment(..., run_dir=...)` cho nhiều biến thể ghi chung một run. Ghi đè tham số thuật toán qua `algorithm_configs` (tên tham số sai thì báo lỗi). **Chưa làm:** `--resume`, ghi qua tên tạm (P3).
- **Tuning GA (I12; D11 Chốt bởi người code GA):** lưới `pop_size` {20, 50, 100} × `mutation_genes` {1, 2, 4} (`configs/tuning.yaml`), mức vừa, 5 seed, λ = 1 × c̄, 11 mạng tập chỉnh. `src/experiments/tuning.py`: tên biến thể (`pop50_mut2`), hạng trung bình (hòa thì chia đều hạng; chỉ tính kịch bản mọi biến thể đều chạy xong), hòa hạng thì chọn cấu hình gần `configs/ga.yaml` hiện tại hơn (tổng |log tỉ số|). `scripts/tune_ga.py`: `--dry-run`, `--workers`, `--score`; tính S₀ của mọi mạng trước khi chạy song song để hai tiến trình không ghi cùng một file S₀.
- **Chạy thử** (polska, geant, 1 seed, 3 s, 2 tiến trình, chỉ kiểm tra chạy được): 18 job xong trong khoảng 3 phút 48 giây; bảng hạng ghi ra `summary/`. Với 2 kịch bản thứ hạng còn nhiễu (nhiều cấu hình hòa), đúng như dự kiến.
- **Lưu ý cho nhóm:** với λ = 1 × c̄, phần λ·churn chiếm phần lớn `objective` của thuật toán giải từ đầu (geant sự kiện 1: B3 đổi 246 luồng, `ratio` 1,51 dù chi phí đường đi gần bằng cận LP). Cận LP không có phần churn, nên "gap" ở Pha 2 gộp cả churn; nên báo cáo tách riêng `cost / lp_bound` và churn. *(Ghi chú 2026-11-26: đã chốt ở mục 61 ý 1: Gap báo cáo tính lại từ `objective − lam × churn`, không gồm λ·churn.)*
- **Review độc lập bằng Codex (vòng 3, cả nhánh GA và nhánh này), kết luận FAIL; đã kiểm chứng rồi sửa:**
  1. `k_paths` chỉ đổi tên file S₀, tập đường Yen của các sự kiện vẫn đọc `candidates.yaml`: nay một giá trị `k_paths` dùng cho cả S₀ và mọi tập đường (có test).
  2. CLI ghi nhãn biến thể (`--variant-params`) mà không áp tham số: bỏ hai cờ này; tuning chạy bằng `tune_ga.py`, sensitivity cần runner riêng (I25).
  3. Kiểm tra biến thể lỏng: tên biến thể phải là một tên thư mục (chặn `../`), bắt buộc `variant_params`, thí nghiệm lạ luôn bị chặn, thêm biến thể vào run có sẵn phải cùng thí nghiệm.
  4. `--score` đọc config hiện tại: nay đọc lưới và `ga.yaml` đã lưu trong `run_meta.yaml` của lần chạy.
  5. Không có kịch bản đủ thì vẫn chọn "tốt nhất" (hạng NaN): nay báo lỗi; kịch bản chỉ được tính khi mọi biến thể có đủ một dòng cho mỗi sự kiện của file kịch bản (CSV dở bị loại, kể cả khi mọi biến thể dở như nhau: lỗ này do vòng kiểm tra lại của Codex chỉ ra); đếm cả kịch bản không có file.
  6. `OMP_NUM_THREADS` dùng `setdefault` nên không ép một luồng (mục 38; mã D38 sau này dùng cho câu hỏi "Yen thuần", mục 53): nay ép cho OMP, OpenBLAS, MKL.
  7. `-dirty` bỏ qua file chưa track: nay tính cả file chưa track trong `src/`, `scripts/`, `configs/`, `tests/`.
  8. "Trường hợp xấu nhất 4,8 giờ" chỉ là ngân sách giờ GA: đổi lời, nêu rõ phần chưa tính.
  9. Docs: `PROJECT_ARCHITECTURE.md` còn nhắc cột `forced_churn` đã bỏ (D34); mục S₀ của P4 trùng số 35, đánh lại thành mục 46.
- **Chưa sửa, ghi lại:** S₀ chỉ kiểm tra số luồng, chưa kiểm tra `instance_seed` (chỉ lệch khi đặt `num_demands`; mặc định `null` nên không ảnh hưởng; I26, phần S₀ của P4). Khung GA có thể lố hạn nhỏ khi tạo cả quần thể ngẫu nhiên với K rất lớn (thao tác vector hóa, nhanh; chấp nhận như quy tắc ân hạn). D35 vẫn chờ nhóm xác nhận.

## 46. Cập nhật 2026-11-14 (P4, đánh số lại từ "35" bị trùng với mục 35 ở trên): Quản lý và lưu trữ lời giải ban đầu S₀ (data/initial/)

- **Đã làm** (163 test qua): Module `src/experiments/initial.py`, script `scripts/make_initial_solutions.py`, bộ test `tests/test_initial.py`, và cập nhật runner `src/experiments/run.py`.
- **Quy cách file (DATA_LAYOUT.md mục B.6):** Đường dẫn `data/initial/rho<rho>[_k<k>]/<dataset>/<instance>.json`. JSON gồm `paths` và `meta`. Không chứa timestamp/runtime để đảm bảo tính tất định tuyệt đối. Ghi file atomic thông qua file `.tmp` và `os.replace`.
- **Cơ chế runner:** `run_scenario` nạp $S_0$ từ file nếu đã tồn tại, kiểm tra chặt chẽ `rho`, `k_paths` và số luồng `demands` (báo `ValueError` nếu sai lệch); nếu chưa có file thì giải bằng `initial_algorithm` (mặc định MILP), ghi ra đĩa rồi tái sử dụng cho toàn bộ các thuật toán trong kịch bản.
- **Dữ liệu hoàn thành:** Đã sinh toàn bộ **113 file $S_0$**:
  - `data/initial/rho0.4/`: 91 file (26 SNDlib + 65 Topology Zoo)
  - `data/initial/rho0.6/`: 11 file (tập sensitivity: 4 SNDlib + 7 Topology Zoo)
  - `data/initial/rho0.8/`: 11 file (tập sensitivity: 4 SNDlib + 7 Topology Zoo)
- **Kiểm chứng tính tất định:** Thử nghiệm chạy lại với `--force` trên các mẫu mạng thuộc các rho và dataset khác nhau; mã băm SHA-256 hoàn toàn trùng khớp từng byte (byte-for-byte identical).

## 47. Cập nhật 2026-11-17: GA chỉ dừng theo `time_limit` (bỏ dừng sớm của mục 44)

- **Chốt (theo yêu cầu của bạn):** GA chỉ có một điều kiện dừng là hết `time_limit`, giống mục 37 ("ngân sách chỉ theo thời gian"). Bỏ `stall_generations` (dừng sau 100 thế hệ không cải thiện) và trạng thái `no_new_offspring` (dừng khi một thế hệ không có chromosome mới) mà mục 44 đã thêm.
- **Lý do:** hai điều kiện đó là một điều kiện dừng thứ hai ngoài ngân sách thời gian. Chúng làm GA dừng sớm trên mạng nhỏ, nên GA không dùng hết 30 s như các thuật toán tìm kiếm khác, và có thể dừng khi đang kẹt tạm thời. `ALGORITHM_COMPARISON.md` mục 5 vốn đã nói "GA chạy đến hết ngân sách thời gian".
- **Đã làm:** `ga_base.py` bỏ hai điều kiện và thông báo lỗi khi `time_limit` là `None` (GA không có cách dừng khác); `configs/ga.yaml` bỏ `stall_generations`; test dừng sớm đổi thành `test_stops_only_on_time_limit` (cả B3 và WIR-GA); sửa `BASELINE.md` mục 5.4, `HYPERPARAMETERS.md`, `WORKS.md`, `TASKS.md` (D35 chỉ còn ý "sửa khả thi từng cá thể").
- **Giữ nguyên:** quy tắc ân hạn (cá thể greedy đầu tiên luôn được dựng và chấm dù vượt `time_limit`), vì thiếu nó GA có thể không trả về lời giải nào khi `time_limit` cực ngắn. Đây là ngoại lệ duy nhất còn lại và rất nhỏ (vài chục ms).
- **D35 đã chốt (2026-11-17, theo bạn):** mọi GA sửa khả thi từng cá thể trước khi chấm, thay cho luật Deb của bản GA cũ. Lý do: chỉ số chính đòi `overload = 0`, B1, B2 và MILP luôn trả lời giải hợp lệ, và cách sửa tránh lỗi R1 (GA trả lời giải quá tải; geant: 5/20 sự kiện quá tải trước khi sửa, 0/20 sau). Giá: mỗi lần chấm tốn thêm thời gian sửa nên chấm được ít cá thể hơn, quần thể kém đa dạng hơn; B3 và WIR-GA cùng chịu nên so sánh vẫn công bằng. Đã xóa D35 khỏi `TASKS.md`.
- **Hệ quả:** mục 44 phần "dừng sớm", "tự dừng sớm" và số liệu chạy thử về dừng sớm không còn hiệu lực (giữ làm lịch sử). Khi mọi con đã gặp, vòng lặp vẫn chạy đến hết giờ (tra bộ nhớ đệm rất rẻ).

## 48. Cập nhật 2026-11-17: B4 `milp_old` cài lại trên lớp `Algorithm`

- **Đã làm:** `src/algorithms/milp_old.py` (tên đăng ký `milp_old`, B4), `configs/milp_old.yaml` (không có tham số riêng), `tests/test_milp_old.py` (12 test), thêm `milp_old` vào `configs/experiments.yaml`. Tác giả: nhánh `feat/milp-on-algorithm`; sửa cho khớp tài liệu ở lần duyệt PR #6 (xem dưới).
- **Một dạng duy nhất (D15 ý 5, mục 37):** giải lại mọi luồng, phạt `lam * churn` ngay trong mô hình (`solve_model(old=..., lam=params.lam)`); chọn đường cũ hoặc giữ nguyên trạng thái "bỏ" thì được giảm `lam`. Không có chế độ `fix`.
- **Nghiệm xuất phát là B2 (D33, mục 42):** `keep_old` + `route_unrouted` dựng trước; HiGHS chạy với thời gian còn lại; trả nghiệm tốt hơn theo luật Deb (khả thi trước, rồi `objective` có `lam`). B4 không bao giờ tệ hơn B2. `meta["picked"]` là `milp` hoặc `repair`, `meta["fallback"] = "repair"` khi solver không có nghiệm.
- **`uses_old_solution = True` (D32, I24):** tập đường của B4 có thêm đường cũ còn hợp lệ. Test `test_old_path_outside_the_yen_top_k_is_in_its_candidate_set` kiểm chứng.
- **Dùng chung với MILP:** `time_limit`, `mip_rel_gap`, `fit_tol` đọc từ `configs/milp.yaml`; `evict_rule` từ `configs/repair.yaml`; `fit_tol` của greedy từ `configs/greedy.yaml`; tất cả đọc một lần trong `__init__`. Chọn nghiệm cuối gọi `evaluate` trực tiếp giống `milp.py`; kết quả trả về chấm đúng một lần qua `self.score`.
- **Đã sửa khi duyệt PR #6 (so với bản gốc của PR):**
  1. Thiếu `uses_old_solution = True`: B4 sẽ không nhận đường cũ nằm ngoài top-10 Yen trong thí nghiệm thật.
  2. Có chế độ `fix` và `needs_full_candidates = False`, trái với mục 37 (đã dọn B4 `fix`); bỏ cả hai.
  3. Mục nhật ký gốc ghi sai cấu hình (`mip_rel_gap 0.01`, `evict_rule "all"`, `time_limit` trong `milp_old.yaml`) và dùng đường dẫn Windows; viết lại cho đúng, đánh lại số mục.
  4. Xung đột `configs/experiments.yaml` với `main` (thêm `ga_scratch`); commit S₀ trong nhánh trùng với PR #3 đã merge nên không còn khác biệt.

## 49. Cập nhật 2026-11-17: `--resume` và ghi file qua tên tạm (I23 phần cuối)

- **Đã làm:** `scripts/run_experiment.py --resume <thư mục run>` chạy tiếp trong thư mục cũ, bỏ qua kịch bản đã có CSV chính; `--name` và `--resume` không dùng cùng nhau. Mọi file CSV ghi qua `*.tmp` rồi `os.replace`; file trace đổi tên trước, file chính sau cùng, nên file chính có mặt là kịch bản trọn vẹn. File đã có mà không `--resume` thì báo `FileExistsError` ngay, trước khi tốn thời gian chạy. Cách dùng: `DATA_LAYOUT.md` B.1b. Tác giả gốc: PR #4 (nhánh `feat/resume`).
- **Kiểm tra khi chạy tiếp:** `run_meta.yaml` (do `write_run_meta` của mục 45 ghi) phải khớp hiện tại về `experiments_config` (có cờ ghi đè) và bản chụp từng `configs/*.yaml`; lệch thì dừng và nêu khóa lệch. Commit git khác chỉ cảnh báo. Mỗi lần chạy tiếp thêm một bản ghi vào `resumed`.
- **Giới hạn:** chưa chạy tiếp được tuning và sensitivity (nhiều biến thể trong một thư mục); S₀ đã lưu file nên không còn giới hạn "S₀ có thể khác" của bản PR gốc.
- **Đã sửa khi duyệt PR #4:** bản gốc viết trên `run.py` cũ (trước mục 45): xung đột 6 file với `main` vì mục 45 đã tự làm `run_meta.yaml` và cấu trúc `results/<thí nghiệm>/...`; mục nhật ký trùng số 44. Viết lại phần resume trên `run.py` mới (`resume_meta`, `_write_atomic`, `_write_csv`, tham số `resume`), bỏ `run_meta.yaml` thứ hai của bản gốc, đánh lại số mục.
- **Kiểm tra:** 3 test mới (ngắt giữa lưới rồi chạy tiếp, từ chối cấu hình lệch và cách dùng sai, không ghi đè khi thiếu `--resume`); chạy thử CLI abilene mức vừa: seed 0 rồi `--resume` với 2 seed thì seed 0 bỏ qua, seed 1 chạy; đổi `--time-limit` thì bị từ chối.

## 50. Cập nhật 2026-11-17: WIR-GA cài trên khung GA chung (I14)

- **Đã làm:** `src/algorithms/wir_ga.py` (tên đăng ký `wir_ga`, lớp con của `GeneticAlgorithm`, `uses_old_solution = True`), `configs/wir_ga.yaml`, `tests/test_wir_ga.py` (11 hàm test, 19 ca), thêm `wir_ga` vào `configs/experiments.yaml`, mô tả đầy đủ ở `docs/methods/WIR_GA.md`. Tác giả đề xuất và bản cài đầu: PR #5 (nhánh `thành viên 1`, thành viên 1); sửa cho khớp tài liệu ở lần duyệt.
- **Ba thành phần (đề xuất gốc, mặc định cài như đề xuất):** W (quần thể đầu: neo B2, bộ nhớ, nhiễu quanh neo, greedy, ngẫu nhiên), I (đột biến theo ba tầng luồng, quay về đường cũ khi $\lambda>0$), R (neo $S_{\text{rep}}$ = B2 được chấm đầu tiên nên không tệ hơn B2; sửa ưu tiên đuổi luồng vừa đổi gen). Chi tiết, tính chất T1–T5 và ablation: `WIR_GA.md`.
- **Dùng chung với B3 qua `ga_base.py`:** vòng lặp, toán tử, tham số `configs/ga.yaml`, sửa khả thi từng cá thể (D35), chỉ dừng theo `time_limit` (mục 47). `GeneticAlgorithm` thêm các móc không đổi hành vi B3: `mutation_rates`, `fresh_genes`, `finish_population`, cờ `prefer_changed`, thuộc tính `self.params`; `repair.evict_overloaded` thêm tham số tùy chọn `prefer`. Bộ nhớ giữa các sự kiện lưu trên đối tượng thuật toán (bộ chạy giữ một đối tượng cho mỗi thuật toán suốt chuỗi sự kiện); sự kiện 0 xóa bộ nhớ.
- **Đã sửa khi duyệt PR #5 (so với bản gốc của PR):**
  1. Nhánh cũ (chậm 90 commit so với `main`), xung đột 3 file; dùng API cũ (`SolveResult`, `require_full`, hàm `solve(...)`) và cấu trúc `docs/` phẳng. Cài lại trên lớp `Algorithm`.
  2. Có `ga_core.py` thứ hai và sửa `ga_scratch.py`: trái `BASELINE.md` mục 5.6 (B3 và WIR-GA dùng chung một vòng lặp). Bỏ `ga_core.py`, WIR-GA kế thừa `GeneticAlgorithm`.
  3. Dùng luật Deb, `max_evals`, `stall_gens`, trạng thái `converged`, `repair_mode`: trái D35, mục 37 và 47. Đã bỏ; vì mọi GA đều sửa khả thi, biến thể "bỏ sửa" (`repair_mode: off`) và neo `raw` (chỉ khác neo sau khi sửa) không còn ý nghĩa nên bỏ khỏi ablation; thêm `prefer_changed` làm biến thể thay.
  4. Tham số `seed_greedy` bỏ (cá thể greedy luôn có, như B3). `memory` không còn truyền qua `solve(...)` (bộ chạy không truyền được), chuyển sang trạng thái đối tượng.
  5. Tài liệu đặt ở `docs/` (phẳng) chuyển vào `docs/methods/` (`WIR_GA.md`, `PATH_PROPOSAL.md`), cập nhật cho khớp bản cài và đã sửa đường dẫn cũ. `PATH_PROPOSAL.md` là đề xuất riêng (thêm đường LP vào tập đường), chưa chốt, không phải một phần của WIR-GA: ghi thành `TASKS.md` D37.
- **Chạy thử** (chỉ để kiểm tra chạy được: geant, mức nặng, 1 seed, `time_limit` 5 s, `repair`, `ga_scratch`, `wir_ga`, S₀ bằng MILP): trung bình `objective` 10 sự kiện: B2 1,38e6; B3 1,93e6; WIR-GA 1,09e6; WIR-GA không tệ hơn B2 ở mọi sự kiện đã xem và có lời giải khả thi đầu tiên sau khoảng 0,01–0,1 s. Một seed, chưa chỉnh, chưa kết luận.
- **Chưa làm:** lưới chỉnh riêng 3 × 3, ablation, thí nghiệm chính (I14, D36); delta evaluation.

## 51. Cập nhật 2026-11-17: D36 chốt, B3 và WIR-GA khác nhau ở đâu

- **Chốt (theo bạn):** giữ cả ba thành phần W, I, R của WIR-GA và bộ nhớ giữa các sự kiện, lưới chỉnh riêng 3 × 3; delta evaluation không làm (chạm `evaluate` chung, phải cho B3 dùng; mở lại nếu thiếu thời gian chạy).
- **Cách hiểu "quần thể đầu":** mọi thuật toán xuất phát từ **cùng một S₀** (MILP, tính một lần). Từ sự kiện 1, B3 dựng quần thể lại từ đầu (greedy + ngẫu nhiên, bỏ qua lời giải cũ); WIR-GA dựng quanh lời giải cũ đã sửa. Nhánh "không có lời giải cũ" của WIR-GA (quần thể kiểu B3) chỉ chạy trong test, bộ chạy không gọi.
- **Sửa mâu thuẫn tài liệu:** `BASELINE.md` mục 5.6 từng ghi B3 và WIR-GA dùng "cùng toán tử" và chỉ khác quần thể đầu và tập đường; điều này không còn đúng vì WIR-GA có thêm đột biến tập trung (I) và bước sửa ưu tiên đuổi luồng vừa đổi gen. Mục 5.6 viết lại; phần nào có ích đọc từ ablation (`WIR_GA.md` mục 8), tắt hết thì WIR-GA là B3 (có test).
- **Docs sửa:** `BASELINE.md` mục 5.6, `WIR_GA.md` (trạng thái, mục 11), `TASKS.md` (xóa D36).

## 52. Cập nhật 2026-11-17: D37 chốt làm biến thể, đường LP vào tập đường

- **Chốt (theo bạn):** áp dụng biến thể $\Pi^{+}$ = Yen ∪ đường LP (đề xuất `PATH_PROPOSAL.md` của thành viên 1) **như một biến thể mặc định tắt**, đo bước 1 trước. D2 vẫn là tập đường của thí nghiệm chính; không đổi mô hình bài toán.
- **Lý do:** Yen bỏ qua dung lượng (ở mạng chật cả 10 đường có thể qua cùng cạnh đầy) và không đổi sau `congestion`; đường LP biết dung lượng và đổi theo sự kiện. Với $\Pi^{+}$, gap MILP so với cận dưới LP chỉ còn do không tách luồng. Rủi ro: LP vừa là cận dưới vừa là nguồn đường nên gap nhìn nhỏ hơn một phần (ghi ở `LIMITATIONS.md` P6); tập lớn hơn có thể làm GA chậm hơn; phải tính lại S₀ cho biến thể (cận trên 60 s mỗi mạng, đo thật 0,2–4,9 s ở mạng nhỏ và vừa).
- **Tiêu chí đưa vào độ nhạy:** gap MILP hoặc số luồng bị bỏ giảm rõ ở mạng chật, thời gian thêm nhỏ, GA không tệ hơn rõ rệt cùng ngân sách. Không thêm vào lưới độ nhạy 8 biến thể cho tới khi có số đo.
- **Docs sửa:** phương pháp chi tiết ở `docs/methods/PATH_REPRESENTATION.md` mục 9 (bản chính thức); `PATH_PROPOSAL.md` (trạng thái, giữ lập luận, độ phức tạp, code, kế hoạch đo); `HYPERPARAMETERS.md` (`lp_paths`, `lp_min_flow`); `LIMITATIONS.md` (P6); `DATA_LAYOUT.md` B.6 (thư mục S₀ `rho<ρ>_lp`); `docs/README.md`; `CLAUDE.md` mục 3; `TASKS.md` (xóa D37, thêm I27 cài đặt và V16 đo).
- **Chưa làm:** toàn bộ code (I27) và phép đo (V16).

## 53. Cập nhật 2026-11-17: D37 đổi, đường LP làm tập đường chính (thay D2)

- **Chốt (theo bạn):** tập đường của thí nghiệm chính là **Yen ∪ đường LP** (mục 52 chỉ chốt làm biến thể mặc định tắt; mục này thay bằng "chính"). D2 đổi: nền Yen $K=10$ vẫn có, nhưng cộng thêm đường mà lời giải LP dùng (cách dựng ở `PATH_REPRESENTATION.md` mục 9). Quy tắc D32 (đường cũ chỉ cho thuật toán dùng lời giải cũ) và D21 (Yen cập nhật tăng dần) giữ nguyên; phần LP tính lại ở mọi sự kiện.
- **Lý do:** như mục 52 (Yen bỏ qua dung lượng và không đổi sau `congestion`; với $\Pi^{+}$ gap MILP so với LP chỉ còn do không tách luồng).
- **Hệ quả bạn đã biết (ghi lại):** (1) chưa có số đo nào trước khi đổi; bước 1 chạy sau khi cài như kiểm tra hợp lý (V16); (2) phải tính lại S₀ trên tập mới (`data/initial/rho<ρ>_lp/`, tối đa khoảng 1,9 giờ máy, thực tế ít hơn nhiều) rồi tuning GA rồi thí nghiệm chính; kết quả cũ trên Yen thuần không dùng cho bảng chính; (3) file kịch bản không đổi (sự kiện chọn theo tải LP, không theo tập đường); (4) rủi ro chưa đo: LP và phân rã ở mạng rất lớn, GA hội tụ chậm hơn trên tập lớn.
- **Đã sửa docs:** `PATH_REPRESENTATION.md` (đầu file và mục 9), `PATH_PROPOSAL.md` (trạng thái), `HYPERPARAMETERS.md` (`lp_paths` mặc định `true`), `LIMITATIONS.md` (P1, P6), `DATA_LAYOUT.md` B.6, `CLAUDE.md` mục 3, `README.md`, `ALGORITHM_GUIDE.md`, `TASKS.md` (I27 chặn mọi thứ phía sau, V16 thành kiểm tra hợp lý, thêm D38).
- **Chờ bạn chốt (D38):** có thêm biến thể "Yen thuần" vào độ nhạy hay không. *(Đã chốt 2026-11-26, mục 64: không thêm.)*
- **Chưa làm:** toàn bộ code (I27).

## 54. Cập nhật 2026-11-17: I27 cài xong (tập đường Yen ∪ LP), V16 đã đo, S₀ tính lại trên tập mới

Làm trên nhánh `feat/lp-paths` (tách từ `fix/ga-time-limit-only`, vì nhánh này giữ các quyết định D37 và D38 chưa vào `main`). Theo `PATH_REPRESENTATION.md` mục 9; không đổi mô hình bài toán.

- **Code (I27):** `src/core/lp.py`: `solve_lp_bound` giữ nguyên kết quả, thêm `solve_lp_flows` trả luồng theo cung của từng nguồn và lượng LP giao cho từng cặp. `src/core/lp_paths.py` (mới): phân rã luồng (đi theo cung có chỉ số nhỏ nhất, gặp chu trình thì trừ luồng nhỏ nhất của chu trình, tới đích còn cần thì lấy một đường), `build_lp_paths`, `path_lp_objective`. `src/core/candidates.py`: `build_candidates(..., lp_paths, params)`, `add_lp_paths`, `lp_paths_enabled`; `CandidateSet` thêm `n_lp`, `lp_time`. `configs/candidates.yaml`: `lp_paths: true`, `lp_min_flow: 0.0`. Dùng `params` của kịch bản (hệ số phạt cố định trên $G_0$) cho LP, giống `lp_bounds`; nơi gọi không có `params` thì `default_params`.
- **Runner:** mỗi sự kiện cập nhật Yen tăng dần (D21), giải LP một lần, thêm đường LP vào tập Yen, rồi từng thuật toán dùng lời giải cũ thêm đường cũ của nó (D32). Cột mới `lp_path_time` (ngoài `runtime`, như D24). `cfg["lp_paths"] = false` cho biến thể Yen thuần (D38 chưa chốt có đưa vào độ nhạy không). Thứ tự trong danh sách: Yen, LP (theo chi phí), đường cũ.
- **S₀:** thư mục `data/initial/rho<ρ>[_k<k>]_lp/`; `meta` có `lp_paths`; đọc file kiểm tra `lp_paths` (file cũ không có khóa này được coi là Yen thuần). `scripts/make_initial_solutions.py` thêm `--yen-only` và `--shard I/N` (chạy song song).
- **Test:** 278 test qua (thêm `tests/test_lp_paths.py`, 11 test: phân rã khôi phục tải, chi phí và lượng giao của LP; chu trình bị bỏ; tất định và thứ tự chi phí; `lp_paths: false` giống Yen từng bit; LP theo đường trên Yen ∪ LP bằng cận dưới LP (T2); tập con; thứ tự "cập nhật Yen rồi thêm LP" bằng dựng đầy đủ; đường cũ không bị chèn trùng). Các test chỉ kiểm tra phần Yen đặt `lp_paths` về tắt. Một test chạy runner ghi nhầm S₀ giả vào `data/initial/` (đã xóa file đó và thêm `initial_dir` tạm cho test).
- **V16 (đo, `scripts/check_lp_paths.py`, kết quả thô ở `results/lp_paths_check/`):** mức nặng, ρ = 0,8 (ρ = 0,4 cho `ta2`), seed 0–2 cho phần tập đường, seed 0 cho phần thuật toán.
  - *Số đường LP thêm:* trung bình mỗi luồng 0,05 (`nobel-eu`), 0,10 (`sun`), 0,20 (`germany50`), tối đa 3 đường; 5–19% luồng nhận ít nhất một đường mới; `abilene` (12 nút) không thêm đường nào.
  - *Thời gian:* giải LP 0,01–0,38 s, phân rã dưới 0,05 s mỗi sự kiện; Yen cập nhật tới 2,8 s (`germany50`) và 9,1 s (`ta2`). `brain` ($K$ = 14.311, mạng gốc): LP 0,4 s, phân rã 0,2 s.
  - *T2:* LP theo đường trên Yen ∪ LP bằng cận dưới LP của kịch bản, sai số tương đối nhỏ hơn $3\cdot 10^{-15}$ ở mọi sự kiện đã đo (`abilene`, `nobel-eu`, `germany50`, `sun`). Trên Yen thuần LP theo đường cao hơn cận dưới: cao hơn cận dưới trung bình 121% ở `germany50` (tập Yen không chở nổi nghiệm LP), 25% ở `nobel-eu`, 17% ở `sun`.
  - *Thuật toán, 3 sự kiện đầu, 5 s, một seed, chưa kết luận thống kê:* MILP ở `germany50` từ tỉ số 1,43 xuống 1,00 so với cận dưới và không còn bỏ luồng (trung bình 15,3 xuống 0); GA từ đầu 3,19 xuống 2,55; WIR-GA 2,10 xuống 1,65; B2 2,66 xuống 2,36. Ở `nobel-eu` và `sun` các số gần như không đổi. Số lần gọi fitness của GA cùng cỡ ở hai tập (`germany50` 1570 so với 1627, 2011 so với 1977), nên GA không chậm đi rõ rệt.
  - *Kết luận V16:* không có số đo bất thường, D37 giữ nguyên.
- **S₀ tính lại:** 113 file (91 + 11 + 11) trong `data/initial/rho0.4_lp`, `rho0.6_lp`, `rho0.8_lp`, chạy 8 tiến trình song song, mất khoảng 4 phút (không phải 1,9 giờ: mạng nhỏ giải xong trong giây lát). 112 file `optimal`, 1 file `time_limit`; không file nào tệ hơn S₀ cũ trên Yen thuần; 26 file tốt hơn (ví dụ `Cesnet201006#4` ρ = 0,8: từ 216 luồng bị bỏ xuống 0). Hai mạng có 1 luồng bị bỏ ở cả hai bản (`di-yuan`, `Belnet2004#0`). Thư mục cũ `rho<ρ>/` giữ nguyên.
- **Chưa làm:** tuning GA (I12) và các thí nghiệm trên tập mới; chưa chạy full thuật toán trên chuỗi sự kiện đầy đủ; scalability trên tập mới (LP trên các mức $K$ ngoài `brain` gốc chưa đo); D38.

## 55. Cập nhật 2026-11-18: V13 và V14(b) đo xong, V14(a) đo một phần (script đo viết lại theo `run.py`)

Không đổi mô hình bài toán. Chạy trên nhánh `feat/benchmark-v13-v14`; kết quả ở `results/benchmarks/v13_v14_20261118_201436/` (`report.md`, `events.csv` có cột `note`, `summary.csv`, `run_meta.yaml`).

- **Vì sao viết lại script đo:** bản đầu (commit `8d23a33`) khác bộ chạy thật nên số đo không dùng được: thiếu đường LP (D37); cho cả thuật toán từ đầu nhận đường cũ (trái D32); GA 10 s và MILP không giới hạn thay vì 30 s; tham số viết cứng; tên file cố định nên chạy lại sẽ ghi đè. Chế độ "7 tiến trình" thực ra là 9 tác vụ chia cho 7 worker, nên chỉ đầy tải vài giây đầu. RAM đo bằng `tracemalloc` (chỉ heap Python, không thấy HiGHS). Nhận xét V14 trái CSV (ví dụ ghi "6 lõi vật lý", máy đo có 8). Hai file kết quả của bản đó đã gỡ.
- **Code mới:** `scripts/benchmark_v13_v14.py` (CLI, ép 1 luồng BLAS/OpenMP theo mục 38), `src/experiments/bench_timing.py` (đo), `src/experiments/bench_report.py` (phân tích, báo cáo), `configs/benchmark.yaml` (mạng, thuật toán, severity, seed, số bản sao), `tests/test_bench_report.py` (8 test). Mỗi tiến trình gọi `run_scenario` một lần với cả B2, MILP, B3 (tập đường dùng chung như `run.py`), có một lượt khởi động ngắn trước khi đo. Chế độ đầy tải: 7 bản sao cùng một kịch bản bắt đầu cùng lúc (barrier). Ghi chú và kết luận trong báo cáo được tính từ dữ liệu, không viết sẵn.
- **Cách đo:** `polska` (nhỏ, 5 sự kiện: kịch bản dừng sớm, mục 14), `france` (vừa), `ta2` (lớn, K = 1869), mức vừa, seed 0, ρ = 0,4, `time_limit` 30 s. Máy: i5-12450HX, 8 lõi vật lý, 12 luồng, 11,7 GiB RAM, Windows 11. Một lần alone và một lần 7 bản sao mỗi mạng.
- **Giờ máy một kịch bản (cả 3 thuật toán, giây):** alone 152 / 318 / 464 và đầy tải 152 / 323 / 581 (`polska` / `france` / `ta2`). Ở `ta2`, dựng đường Yen khoảng 54 s (62 s khi đầy tải), đường LP khoảng 3 s, phần còn lại (evaluate, nạp S₀...) khoảng 20 s, đều nằm ngoài cột `runtime`.
- **V14(a), tỉ lệ đầy tải / alone (trung vị theo cặp sự kiện):**
  - MILP: ×1,18 (`polska`), ×1,32 (`france`), ×2,85 (`ta2`; trung vị 7,7 s lên 17,3 s; 14/70 mẫu chạm `time_limit` so với 0/10 khi alone; max 30,6 s).
  - B2: ×0,88, ×1,27, ×1,28 (`polska` ở mức dưới 1 ms, lệch giữa các bản sao tới ×6,8, nên không có nghĩa).
  - GA: số lần gọi fitness ×0,80, ×0,76, ×0,60; `objective` ×1,00, ×1,00, ×1,01. Số lần gọi fitness chỉ là chỉ báo (phụ thuộc cache và sự kiện).
- **V14(b):** RAM đỉnh của một tiến trình trên `ta2` (K = 1869, đủ 10 sự kiện, 30 s): B2 107 MiB, MILP 307 MiB, GA 153 MiB; 7 tiến trình MILP khoảng 2,1 GiB trên máy 11,7 GiB. Chưa kiểm tra `ta2` có phải mạng có K lớn nhất.
- **Giới hạn:** chỉ một lần alone, nên độ nhiễu nền chưa đo. Lần chạy cũ (khác điều kiện, chỉ để tham khảo) cho MILP `france` alone 0,65 s so với 1,24 s lần này, và từng sự kiện MILP `ta2` alone lệch tới ×2 giữa hai lần. Vì vậy ×1,2–1,3 ở `polska`, `france` chưa phân biệt được với nhiễu; hướng chậm hơn của MILP `ta2` thì chắc, độ lớn chỉ tin ở mức ×2–3. 7 bản sao cùng một kịch bản chạy MILP cùng lúc (trường hợp xấu); chạy thật gồm các kịch bản khác nhau nên có thể nhẹ hơn. Một seed, chưa suy ra được cho máy có CPU khác.
- **Hệ quả:** D30 (7 tiến trình mỗi máy) chưa đổi; chưa quyết. MILP trên mạng lớn có thể chạm 30 s khi đầy tải, nên "tối ưu" của MILP ở đó có thể yếu hơn so với khi chạy một mình; so sánh vẫn cùng điều kiện cho mọi thuật toán. Ước lượng giờ máy ở mục 39 (khoảng 2040 giờ CPU) chưa tính lại bằng các số này.
- **Chưa làm:** chạy alone lần hai để đo nhiễu nền; số lõi và RAM của 5 máy khác; quyết định giữ hay giảm 7 tiến trình (cả ba ở `TASKS.md` V14).

## 56. Cập nhật 2026-11-18: đo nhiễu nền (alone lần hai) và MILP với ngân sách 1000 s; V14(a) xong

Bổ sung cho mục 55 (mục "Giới hạn" và "Chưa làm" của mục 55 về nhiễu nền nay đã đo). Không đổi mô hình; `configs/experiments.yaml` vẫn `time_limit: 30.0` (D9, mục 39); 1000 s chỉ dùng cho phép đo này và chỉ cho MILP (GA luôn dùng hết ngân sách nên 1000 s sẽ tốn khoảng 7 giờ mỗi lần).

- **Code:** `scripts/benchmark_v13_v14.py` thêm `--name`, `--time-limit`, `--algorithms`, `--instances`, `--modes`, `--skip-ram`, và bộ chặn RAM (bỏ lượt 7 bản sao nếu 7 × đỉnh RAM của lần alone vượt `ram_safety_fraction` = 70% RAM máy; không kích hoạt lần nào). Ba ngưỡng của báo cáo (`budget_frac`, `overshoot_tol`, `ratio_tol`) chuyển vào `configs/benchmark.yaml`. Mới: `scripts/compare_benchmark_runs.py`. `tests/test_bench_report.py` có 14 test (thêm test tích hợp chạy 2 tiến trình thật). Mô tả các file kết quả: `results/benchmarks/README.md`.
- **Các lần chạy** (`results/benchmarks/`): `v13_v14_20261118_201436` (30 s, alone + 7 bản sao, mục 55), `alone2_20261118_222111` (30 s, alone lần hai, 16 phút), `milp1000_20261118_223730` (MILP, 1000 s, alone + 7 bản sao, 3 mạng, 11 phút), `comparison_20261118_224948` (đối chiếu). Code hiện tại nằm ở commit `4d6152c`; `run_meta.yaml` ghi `8d23a33-dirty` vì các lần chạy làm trước khi commit. Lần đo chính (`v13_v14_20261118_201436`) chạy trước khi thêm các tùy chọn dòng lệnh, bộ chặn RAM và chuyển ba ngưỡng vào config: phép đo giống hệt, chỉ khác cách cấu hình.
- **Nhiễu nền** (alone lần hai / lần một, trung vị theo sự kiện): MILP ×0,88 (`polska`), ×0,90 (`france`), ×1,04 (`ta2`); B2 ×0,89, ×1,04, ×1,38; số lần gọi fitness của GA ×1,23, ×0,97, ×0,91. Khoảng p25–p75 và min–max nằm trong `comparison.md`; nhiễu theo từng sự kiện lớn (B2 và MILP có sự kiện lệch tới ×2,3–5), nhưng trung vị lệch dưới 40%.
- **Hiệu ứng của 7 tiến trình so với nhiễu** (đầy tải / alone, theo lần alone thứ nhất và thứ hai; "rõ" khi vượt p25–p75 của nhiễu ở cả hai mốc):
  - MILP: `polska` ×1,18 / ×1,48, `france` ×1,32 / ×1,57, `ta2` ×2,85 / ×2,60: **rõ hơn nhiễu ở cả ba mạng**. Lần chạy 1000 s (không bị cắt, độc lập) cho ×1,56, ×1,64, ×3,07, cùng chiều và cùng cỡ.
  - B2: ×0,88–×1,38 tùy mạng và mốc: chưa phân biệt được với nhiễu (thời gian ở mức mili-giây).
  - GA, số lần gọi fitness (chỉ là chỉ báo): `polska` ×0,80 / ×0,75 và `ta2` ×0,60 / ×0,66 là rõ; `france` ×0,76 / ×0,65 chưa phân biệt được.
- **MILP không bị cắt (1000 s):** cả 25 sự kiện × (1 alone + 7 bản sao) đều `optimal`, không lần nào chạm 1000 s. `ta2`: alone trung vị 7,3 s, max 38,2 s; 7 bản sao trung vị 24,1 s, max 88,6 s.
- **Các mẫu bị cắt ở 30 s:** `ta2` sự kiện 2: alone cần 38,2 s (lần alone thứ hai bị cắt ở 30,4 s), 7 bản sao cần 88,3 s; ở 30 s nghiệm bị cắt của 7 bản sao có objective cao hơn tối ưu 77,7% (nghiệm của lần alone bị cắt thấp hơn 1,4%, nằm trong phần churn mà MILP từ đầu không tối ưu). `ta2` sự kiện 10: 7 bản sao cần 30,1 s, ở 30 s cao hơn tối ưu 1,1%. Không mẫu nào của `polska`, `france` bị cắt.
- **RAM:** đỉnh một tiến trình MILP trên `ta2` vẫn 305–307 MiB khi cho 1000 s; 7 tiến trình khoảng 2,1 GiB trên máy 11,7 GiB.
- **Hệ quả cho D30 và ngân sách 30 s (chưa quyết):** khi 7 tiến trình chạy cùng lúc, MILP trên mạng lớn chậm ×2,6–3,1 và có sự kiện (`ta2`, sự kiện 2 và 10) bị cắt ở 30 s với nghiệm kém hơn tối ưu tới 78%, nên "MILP tối ưu" ở đó yếu hơn khi chạy một mình. So sánh vẫn cùng điều kiện cho mọi thuật toán. Ước lượng giờ máy ở mục 39 (khoảng 2040 giờ CPU) vẫn chưa tính lại bằng các số này.
- **Giới hạn:** một seed, một mạng mỗi cỡ, một máy (i5-12450HX, 8 lõi vật lý, 11,7 GiB); 7 bản sao cùng kịch bản chạy MILP cùng lúc (trường hợp xấu); chưa có số của 5 máy của nhóm.
- **Chưa làm:** số lõi và RAM của 5 máy; quyết định giữ hay giảm 7 tiến trình, hoặc cách xử lý MILP bị cắt (`TASKS.md` V14).

## 57. Cập nhật 2026-11-23: B5 `repair_ls` cài trên lớp `Algorithm` (I18)

- **Đã làm:** `src/algorithms/repair_ls.py` (tên đăng ký `repair_ls`, B5), `configs/repair_ls.yaml` (`order: largest`, `make_room: true`, `improve_tol: 1e-9`), `tests/test_repair_ls.py` (21 test, thêm 12 test hợp đồng tự chạy), thêm `repair_ls` vào `configs/experiments.yaml`. Mô tả đầy đủ: `BASELINE.md` mục 7.
- **Thiết kế (người cài chốt, theo `ALGORITHM_GUIDE.md` mục 8):** xuất phát từ nghiệm B2 (`keep_old` + `route_unrouted`, luôn chấm dù vượt giờ, như quy tắc ân hạn của GA). Mỗi vòng thử từng luồng theo `order`. Luồng được gỡ ra rồi đặt lại vào ứng viên còn chỗ có $d_k c(P) + \lambda [P \ne \text{đường cũ}]$ nhỏ nhất; đường hiện tại thắng khi hòa. Lời giải thử chấm qua `self.score`, giữ ngay nếu khả thi và `objective` giảm hẳn (first improvement). Dừng khi một vòng không giữ được bước nào (`local_optimum`) hoặc hết `time_limit`. `uses_old_solution = True` (D32), cần tập đường đầy đủ.
- **Khác bản dự kiến ở `BASELINE.md`:** (1) chỉ giữ bước giảm hẳn thay vì "không tệ hơn", để chắc chắn dừng và không đổi đường vô ích giữa các đường cùng giá; (2) không dùng `greedy_route(order=[k])` để đặt lại luồng, vì greedy chỉ nhìn chi phí, không biết churn: khi $\lambda > 0$ nó không đưa luồng về đường cũ được. Bước chọn đường tự viết, cùng luật "đủ chỗ" với `fit_tol` như greedy; điểm số vẫn chỉ do `evaluate` (qua `self.score`) quyết định.
- **Dừng ở cực trị địa phương, không dùng hết 30 s:** khác GA (mục 47). Leo đồi tất định không có gì để làm sau khi đạt cực trị địa phương; muốn dùng hết ngân sách thì phải thêm nhiễu hoặc khởi động lại (thành ILS), tức là một thuật toán khác. Giữ đúng `BASELINE.md` ("dừng khi một vòng không còn cải thiện").
- **Chạy thử (1 seed, mức nặng, `time_limit` 5 s; `results/main/thu_b5_*`, không commit):** với $\lambda = \bar c$ (abilene, geant), B5 không giữ bước nào, kết quả trùng B2: dời một luồng hiếm khi bù được $\lambda$. Với $\lambda = 0$ (abilene, geant, germany50, cùng B4), B5 chạy vài ms mỗi sự kiện, luôn khả thi, nhưng chỉ hơn B2 chút ít. Ví dụ germany50: B2 bỏ 18–60 luồng mỗi sự kiện, B5 bớt được 0–3, B4 bỏ 0. Vì mỗi thuật toán đi theo chuỗi lời giải cũ của riêng mình, ở vài sự kiện sau B5 tệ hơn B2 (germany50 sự kiện 8, 9; geant sự kiện 10). Từ cùng một lời giải cũ thì B5 không bao giờ tệ hơn B2 (có test).
- **Bước nhường chỗ (Chốt, theo bạn, cùng ngày):** bản chỉ dời một luồng là đối chứng yếu, gần như B2, dễ bị phản biện là "đối thủ rơm". Thêm bước 2b (`make_room: true`): luồng đang bị bỏ mà không đường nào còn chỗ được thử lần lượt trên các đường của nó từ rẻ đến đắt; mỗi lần đặt nó vào, đuổi luồng chắn (`evict_overloaded`, luồng khác ra trước), xếp lại mọi luồng chưa có đường bằng `greedy_route`, chấm và giữ nếu `objective` giảm hẳn. Chỉ kích hoạt bởi luồng đang bị bỏ (đúng đề xuất); `make_room: false` giữ bản cũ để so sánh. Hàm `make_room` ở mức module, có test riêng (4 test mới, tổng 20; sau review thêm 1 test cho luồng đã có đường ngoài tập ứng viên, tổng 21).
- **Chạy thử lại (cùng kịch bản, `results/main/thu_b5room_*`, không commit):** $\lambda = 0$: geant Gap TB 26,8% → 15,5% (B2 → B5), bỏ 74 → 13 luồng; germany50 88,4% → 52,3%, bỏ 400 → 147; B4 0,05% và 0 luồng. $\lambda = \bar c$: geant 42,3% → 30,9%, bỏ 74 → 3; germany50 96,1% → 61,1%, bỏ 400 → 202; B4 15,3% và 9,8%. Thời gian B5 tối đa 2,7 s mỗi sự kiện; cả 44 lượt dừng ở `local_optimum`. B5 nay nằm giữa B2 và B4. Một seed, chưa có kiểm định.

## 58. Cập nhật 2026-11-24: chỉnh tham số GA xong (I12), `pop_size` 100, `mutation_genes` 2

Chạy đủ lưới D11 theo `HYPERPARAMETERS.md` mục 5.2 và chép cấu hình thắng vào `configs/ga.yaml` (dùng chung cho B3 và WIR-GA, mục 5.3). Từ đây `configs/ga.yaml` đóng băng cho thí nghiệm chính.

- **Lần chạy chính thức:** `results/tuning/tune_ga_w7_20261124_051256/` (`scripts/tune_ga.py --workers 7`), commit `2648463` (sạch), tập chỉnh 11 mạng × 5 seed (0–4) × mức vừa, ρ = 0,4, tập đường Yen ∪ LP (D37), λ = 1 × c̄, 30 s mỗi sự kiện, GA chỉ dừng theo `time_limit` (mục 47). 9 cấu hình × 445 sự kiện. Máy Apple M1 Pro (6 lõi hiệu năng + 2 lõi tiết kiệm), 7 tiến trình một luồng như `RUN_NOTES.md` mục 5; chạy 05:12–10:14 (5 giờ 2 phút).
- **Kết quả** (hạng trung bình trên 55/55 kịch bản, không kịch bản nào thiếu; gap trung bình % trong ngoặc): `pop100_mut2` 4,200 (17,61); `pop100_mut1` 4,636 (17,44); `pop50_mut4` 4,800 (17,97); `pop100_mut4` 4,818 (17,97); `pop50_mut2` 4,909 (17,85, cấu hình cũ); `pop20_mut4` 5,073; `pop20_mut2` 5,273; `pop50_mut1` 5,545; `pop20_mut1` 5,745. Bảng: `summary/tuning_ranks_20261124_101455.csv`.
- **Chọn** `pop100_mut2` theo đúng quy tắc 5.2 bước 5 (hạng trung bình tốt nhất; quy tắc "gần giá trị hiện tại" chỉ dùng khi hòa hẳn). `configs/ga.yaml`: `pop_size` 50 → 100, `mutation_genes` giữ 2.
- **Độ chắc:** Friedman trên 9 cấu hình × 55 kịch bản (gap trung bình mỗi kịch bản): χ² = 21,0, p = 0,0071, nên lưới có ảnh hưởng thật. Wilcoxon cặp đôi `pop100_mut2` với từng cấu hình khác (p chưa hiệu chỉnh Holm): kém rõ là `pop50_mut1` (p = 0,0066, thắng/hòa/thua 25/20/10) và `pop20_mut1` (p = 0,025, 26/21/8); các cấu hình còn lại **không phân biệt được** (p ≥ 0,085), ví dụ so `pop100_mut1` p = 0,71 (19/21/15), so `pop50_mut2` p = 0,26 (21/23/11). Gap trung bình của `pop100_mut1` còn thấp hơn một chút. Kết luận cho bài: tham số GA trong vùng `pop_size` 50–100, `mutation_genes` 2–4 (và `pop100_mut1`) cho kết quả gần như nhau, chỉ `mutation_genes` 1 với `pop_size` 20–50 là kém rõ; chọn theo quy tắc đã định trước, không chọn lại sau khi xem số. Các p-value tính một lần bằng `scipy.stats` trên CSV của lần chạy, chưa có script trong repo (sẽ nằm trong script thống kê, Sheet tuần 9 mục 7).
- **Đối chiếu với lượt chạy 6 tiến trình** (`results/tuning/tune_ga_20261122_001110/`, cùng lưới và kịch bản, commit `789195a`, 2026-11-22, 5 giờ 50 phút; bảng hạng `summary/tuning_ranks_20261122_060143.csv`): cũng thắng `pop100_mut2` (4,418), sát `pop100_mut1` (4,436) và `pop50_mut2` (4,464); Friedman χ² = 30,6, p = 0,00017. Thứ hạng 9 cấu hình giữa hai lượt tương quan Spearman 0,93. Gap từng ô (kịch bản × cấu hình) lệch trung bình 0,87 điểm % giữa hai lượt, không lệch về phía nào (trung bình −0,005), tức là nhiễu do thời gian chạy (GA dừng theo giờ) lớn cỡ khoảng cách giữa các cấu hình đầu bảng. Kết luận chọn cấu hình không đổi giữa 6 và 7 tiến trình. Lượt 6 tiến trình lệch quy ước 7 tiến trình mỗi máy (`RUN_NOTES.md` mục 5); thành viên 5 đề nghị chạy lại bằng 7 để cùng điều kiện với thí nghiệm chính. Lý do chọn 6 ghi lúc đầu ("tiến trình rơi vào lõi tiết kiệm bị xếp hạng oan") là nói quá: macOS chuyển luồng qua lại giữa các lõi nên thiệt hại chia đều cho các cấu hình, không đổ dồn vào một cấu hình.
- **Không lưu vào git:** CSV thô theo sự kiện (khoảng 45 MB mỗi lượt) giữ trên máy thành viên 2; trong repo chỉ có `run_meta.yaml` và bảng hạng của cả hai lượt. `--score` chấm lại được khi có CSV thô.
- **Tiếp theo:** chỉnh riêng tham số WIR-GA (`impact_weight`, `memory_frac`) trên nền giá trị này (Sheet tuần 9 mục 2); B3 vào thí nghiệm chính.

## 59. Cập nhật 2026-11-25: chỉnh tham số riêng của WIR-GA (D36), `memory_frac` 0,6; `impact_weight` giữ (16, 4)

- **Cách chạy:** `scripts/tune_ga.py --config configs/tuning_wir_ga.yaml --name tune_wir_ga --workers 7` (lưới mới `configs/tuning_wir_ga.yaml`: `impact_weight` {(1,1), (4,2), (16,4)} × `memory_frac` {0; 0,3; 0,6}). Tham số GA dùng chung lấy từ `ga.yaml` đã chỉnh cho B3 (mục 58: `pop_size` 100, `mutation_genes` 2). Cùng tập chỉnh 11 mạng × 5 seed × mức vừa, λ = 1 × c̄, 30 s mỗi sự kiện, 7 tiến trình. Thư mục `results/tuning/tune_wir_ga_20261124_232937/`; bảng hạng `summary/tuning_ranks_20261125_043340.csv`. Code sửa: `tuning.py` nhận giá trị dạng list và giá trị 0, giá trị "hiện tại" ghép `ga.yaml` với `wir_ga.yaml`.
- **Kết quả** (hạng trung bình trên 55/55 kịch bản; gap trung bình % trong ngoặc): `iw16-4_mem0.6` 4,645 (11,60); `iw16-4_mem0.3` 4,673 (11,51, cấu hình cũ); `iw4-2_mem0.3` 4,682; `iw16-4_mem0` 4,900 (11,47); `iw4-2_mem0.6` 5,064; `iw4-2_mem0` 5,136; `iw1-1_mem0.6` 5,145; `iw1-1_mem0.3` 5,327; `iw1-1_mem0` 5,427.
- **Chọn:** theo quy tắc hạng trung bình thấp nhất: `impact_weight` (16, 4) (không đổi), `memory_frac` 0,3 → 0,6.
- **Lưu ý (không nói quá):** Friedman χ² = 8,02, p = 0,43: 9 cấu hình không khác nhau có ý nghĩa thống kê. Ba cấu hình đầu cách nhau 0,04 hạng, nhỏ hơn nhiễu do thời gian chạy đã đo ở mục 58. Việc đổi 0,3 → 0,6 vì thế yếu; chỉ có phần nhóm `iw1-1` (tắt I) xếp cuối là nhất quán với kỳ vọng. Mức 0,6 cũng cho gap trung bình cao hơn một chút so với 0,3 (11,60 so với 11,51).
- **Không lưu vào git:** CSV thô theo sự kiện và file `_trace` (990 file, khoảng 9,6 MB) giữ trên máy; trong repo chỉ có `run_meta.yaml` và bảng hạng. `--score` chấm lại được khi có CSV thô.

## 60. Cập nhật 2026-11-24: chỉnh tham số riêng của B5 xong, `order` giữ `largest`

Bước 2 của pha tuning (D27) cho B5, theo đúng quy trình và cách chấm của `HYPERPARAMETERS.md` mục 5.2 như lưới GA (mục 58).

- **Lưới:** `order` ∈ {`largest`, `random`} (`configs/tuning_repair_ls.yaml`). Đây là lựa chọn riêng duy nhất của B5: `make_room` đã chốt theo thiết kế (mục 57), `improve_tol` chỉ chống nhiễu làm tròn; `evict_rule` (`repair.yaml`) và `fit_tol` (`greedy.yaml`) là của B2/chung nên không chỉnh ở đây.
- **Script:** dùng lại `scripts/tune_ga.py`, thêm `--config <tuning config>`; tuning config có khóa `algorithm_config` (file config của thuật toán được chỉnh, mặc định `ga.yaml`) để quy tắc hòa đọc giá trị hiện tại từ đó. Khoảng cách tới giá trị hiện tại cho tham số không phải số dương: 0 nếu trùng, 1 nếu khác. Lượt GA cũ chấm lại vẫn như trước (không có khóa thì dùng `ga.yaml`). Khi merge với mục 59 (WIR-GA làm cùng việc, song song), hai cách được gộp: giá trị hiện tại = `ga.yaml` đè bởi file riêng của thuật toán (`algorithm_config`, không có thì `<algorithm>.yaml` nếu tồn tại); khoảng cách nhận cả danh sách, số 0 (WIR-GA) và giá trị chữ/bool (B5).
- **Lần chạy:** `results/tuning/tune_b5_20261124_165911/` (`--config configs/tuning_repair_ls.yaml --workers 7`), commit `3ad9b9b-dirty` (phần sửa script ở trên chưa commit lúc chạy), tập chỉnh 11 mạng × 5 seed (0–4) × mức vừa, ρ = 0,4, Yen ∪ LP, λ = 1 × c̄, 30 s mỗi sự kiện. 2 cấu hình × 445 sự kiện. Máy Windows 11, 24 luồng logic, 7 tiến trình một luồng; chạy 16:59–17:06 (khoảng 7 phút).
- **Kết quả** (55/55 kịch bản, không thiếu): `largest` hạng trung bình 1,445 (gap TB 24,54%), `random` 1,555 (25,27%). Bảng: `summary/tuning_ranks_20261124_170558.csv`. Thắng/hòa/thua của `largest` theo kịch bản: 17/27/11; Wilcoxon cặp đôi p = 0,68, tức là **không phân biệt được**. Hòa hẳn ở Belnet2010#2, Renam#3, Rnp#2, Sanren#0 (thứ tự không đổi được kết quả); `random` thắng nhiều hơn ở ta2 (4/5) và Globalcenter#2 (3/5), thua ở Arnes#2 (1/5).
- **Thời gian:** 889/890 lượt giải dừng ở `local_optimum`; runtime trung bình 0,52 s (`largest`) và 0,49 s (`random`); một lượt `largest` chạm `time_limit` 30 s, max của `random` 20,7 s (mạng lớn).
- **Chọn** `largest` theo quy tắc 5.2 bước 5 (hạng trung bình tốt nhất, cũng là giá trị hiện tại). `configs/repair_ls.yaml` giữ `order: largest`, thêm ghi chú đã chỉnh. Ưu điểm phụ: tất định, cùng thứ tự với B1/B2.
- **Không lưu vào git:** CSV thô (`orderlargest/`, `orderrandom/`) giữ trên máy chạy; như mục 58, trong repo chỉ nên có `run_meta.yaml` và bảng hạng. Lượt chạy thử `results/tuning/trial_b5_20261124_165859/` (polska, 1 seed, 5 s) chỉ để kiểm tra script.

## 61. Cập nhật 2026-11-26: script thống kê (Sheet tuần 9 mục 7, I13)

Cài phần còn thiếu của I13: gộp kết quả, kiểm định và vẽ hình, theo `EVAL_METHODS.md` và `STATISTICAL_TESTING_PLAN.md` (D34: mỗi chỉ số một nhóm Holm). Cách dùng ở `DATA_LAYOUT.md` mục B.8.

- **Code:** `src/experiments/aggregate.py` (đọc mọi lần chạy của một thí nghiệm, báo thiếu/trùng/dở, chỉ số từng sự kiện, bảng $Y[b,a]$), `src/experiments/stat_tests.py` (Friedman, Wilcoxon, sign test, Holm, bootstrap), `src/experiments/report.py` (bảng mô tả, kiểm định, ΔGap độ nhạy), `src/experiments/plots.py`, `scripts/analyze_results.py`, `configs/stats.yaml`; 21 test. Thêm thư viện `matplotlib` (đã hỏi thành viên 2). Cùng PR: sửa 3 lỗi `ruff` còn lại trên main (`wir_ga.py`, `test_machines.py`, `test_wir_ga.py`) và cập nhật `EVAL_METHODS.md`, `DATA_LAYOUT.md`, `HYPERPARAMETERS.md`, `LIMITATIONS.md`, `RUN_NOTES.md`, `STATISTICAL_TESTING_PLAN.md`.
- **Lựa chọn của người cài, đã được quản lý duyệt ngày 2026-11-26** (sau khi đối chiếu từng điểm với `EVAL_METHODS.md` và `STATISTICAL_TESTING_PLAN.md`):
  1. **Gap tính lại từ `objective − lam × churn`**, không dùng cột `ratio`: `ratio` có cả λ·churn, còn Gap theo `EVAL_METHODS.md` mục 1 thì không (định nghĩa đã chốt từ D28; việc tính từ CSV là cách cài). **Chốt: kết quả cuối báo Gap không phạt churn.** Hệ quả cho tuning: bảng hạng ở mục 58–60 (`src/experiments/tuning.py`) dùng `ratio`, tức là chấm theo mục tiêu đầy đủ có λ·churn (đúng thứ thuật toán tối ưu), không phải theo Gap của bài. **Chốt: giữ nguyên tuning, không chấm lại**, ghi rõ trong báo cáo (`LIMITATIONS.md` E14, `HYPERPARAMETERS.md` mục 5.2). Ví dụ vì sao hai cách có thể xếp khác nhau: sàn LP = 100, λ = 1 mỗi luồng đổi đường; cấu hình X có chi phí 103 và đổi 12 luồng (mục tiêu đầy đủ 115, Gap 3%), cấu hình Y có chi phí 105 và đổi 2 luồng (107, Gap 5%): chấm đầy đủ chọn Y, chấm theo Gap chọn X. Nếu muốn kiểm tra thì chấm lại bằng `scripts/tune_ga.py --score` khi có CSV thô (đang ở máy thành viên 2).
  2. **Trùng kịch bản** (hai lần chạy cùng một thuật toán, kịch bản): giữ lần chạy sớm nhất (theo giờ trong tên thư mục) và báo `duplicate`; có trùng thì không kiểm định cho tới khi xử lý. **Chốt (quản lý duyệt)**; trước đó docs chỉ dặn dùng đúng `--machine` để không trùng (`RUN_NOTES.md` mục 2).
  3. **Wilcoxon luôn dùng p hoán vị** (liệt kê đủ khi ≤ 20 hiệu khác 0, nếu không thì 99.999 lần lật dấu). Kế hoạch chỉ đòi điều này khi có hòa; dùng luôn cho mọi cặp để một cách tính duy nhất. Không có hòa thì trùng p chính xác của SciPy (có test). Đã ghi vào `STATISTICAL_TESTING_PLAN.md` mục 4.2.
  4. **`T_feas` vượt 30 s tính là NR** (gán 30 s), kể cả khi lời giải cuối khả thi đầy đủ (ví dụ MILP chạy quá giờ). Vì vậy tỉ lệ đạt có thể thấp hơn FFR một chút. Đúng theo `EVAL_METHODS.md` mục 2 và kế hoạch mục 1 (không cần chốt thêm).
  5. **"Lưu lượng bị bỏ" đo theo khối lượng $d_k$**, không theo số luồng (**chốt 2026-11-26**; bản đầu của PR đo theo số luồng vì tưởng CSV không đủ dữ liệu). Không cần chạy lại và không thêm cột: `evaluate` cộng `drop_penalty × khối lượng bỏ` vào `objective`, nên khối lượng = (`objective` − `cost` − `lam` × `churn` − `overload_penalty` × `overload`) / `drop_penalty`; hai hệ số phạt nằm trong file kịch bản, tổng khối lượng lấy từ mạng dựng lại. Số luồng bị bỏ (% số luồng) vẫn ghi ở cột `dropped_flows`. Kiểm tra: chạy lại cả 7 thuật toán trên 7 kịch bản (có cả MILP, B4, B3, WIR-GA bỏ luồng), khối lượng tính ngược khớp khối lượng thật tới sai số $10^{-16}$; áp lên cả 67.218 dòng của `results/main/` không dòng nào mâu thuẫn (không âm, bằng 0 đúng khi `n_dropped = 0`, nằm giữa $n \cdot \min d$ và $n \cdot \max d$). Công thức chỉ đúng khi không đổi `evaluate`, các cột CSV và file kịch bản: nhắc các máy ở `RUN_NOTES.md` mục 3; script báo `bad_volume` nếu vượt 100%. Chi tiết: `EVAL_METHODS.md` mục 4, `LIMITATIONS.md` E15.
  6. **Độ nhạy:** giá trị mỗi biến thể = trung bình qua mạng (mỗi mạng: trung bình seed theo mức, rồi đều các mức), CI 95% bootstrap theo mạng; ΔGap ghép cặp theo mạng với biến thể gốc `rho0.4_lam1_k10`. Hình: một đường mỗi thuật toán theo mức của từng tham số (OFAT). Khớp `EVAL_METHODS.md` mục 6 (độ nhạy chỉ chạy mức vừa nên bước "đều các mức" không có tác dụng).
  7. **`--partial`** (chỉ để chạy thử): mỗi mạng chỉ dùng các kịch bản mà mọi thuật toán so sánh đều có, nên vẫn là dữ liệu ghép cặp; kết quả chính thức phải chạy không có cờ này. Là cờ của công cụ, không phải quyết định phân tích.
- **Chạy thử trên dữ liệu máy 5** (seed 16–19, 68 mạng × 3 mức; WIR-GA, B2, MILP, B4, B3, `--partial`, proposed = WIR-GA; B5 chưa có dữ liệu; kết quả không commit; chạy hết khoảng 30 giây gồm cả đọc file kịch bản để tính khối lượng bị bỏ): không trùng, không Gap âm; 3 chỉ số đều qua Friedman (p hoán vị ≤ 2e-4). Mean Gap: MILP 26,5%, B4 27,0%, WIR-GA 30,9%, B3 33,7%, B2 69,8%; FFR: MILP 96,6%, B4 95,9%, WIR-GA 91,3%, B3 89,4%, B2 61,0%; khối lượng bị bỏ (số luồng bị bỏ): MILP 0,34% (0,12%), WIR-GA 0,48% (0,18%), B3 0,62% (0,22%), B2 2,39% (2,15%). WIR-GA so B3: Gap median $d$ = 0,00 (thắng/hòa/thua 29/18/21, Holm p = 0,049), churn thấp hơn (median $d$ = −0,83 điểm %, Holm p = 4e-5); so MILP và B4 Gap kém hơn (median $d$ = +0,80 và +0,51 điểm %, Holm p = 4e-5) nhưng churn thấp hơn MILP (median $d$ = −2,85). Đây chỉ là chạy thử 4 seed của một máy, chưa phải kết quả của bài.
- **Phủ hiện tại** (`--coverage-only`, seed 0–19, sau khi gộp PR #20): mọi thuật toán thiếu seed 0–15 (3264 kịch bản mỗi thuật toán; máy 1–4 chưa gửi kết quả); `repair_ls` chưa có kịch bản nào (4080 thiếu); `wir_ga` thiếu thêm 1 kịch bản trong seed 16–19 (`topology_zoo`, `Cesnet1997#4`, `heavy`, seed 19), cần chạy bù trên máy 5.
- **Chưa làm:** bảng scalability (không thuộc mục 7); bảng LaTeX và hình cuối cho bài (mục 9, hạn 29/11).

## 62. Cập nhật 2026-11-26: runner độ nhạy (I25) cài xong

**Làm gì.** `scripts/run_sensitivity.py` + `src/experiments/sensitivity.py` + `configs/sensitivity.yaml` + `tests/test_sensitivity.py`. Quét một tham số mỗi lần (OFAT, `EVAL_METHODS.md` mục 6): ρ {0,4; 0,6; 0,8}, `lam_mult` {0; 0,5; 1; 2}, `k_paths` {5; 10; 20}; mức chính ρ 0,4, `lam_mult` 1, `k_paths` 10. Base là một biến thể thường nên có 1 + 2 + 3 + 2 = 8 biến thể (`rho0.4_lam1_k10`, ..., `rho0.4_lam1_k20`). Năm thuật toán (WIR-GA, B3, B5, B2, B4), 11 mạng độ nhạy, mức vừa, seed 0–9.

**Nhãn khớp tham số.** Tên biến thể, `variant_params` và các khóa ghi đè của bộ chạy (`rho`, `lam_mult`, `k_paths`) sinh từ cùng một dict. Thêm `effective_settings(cfg)` trong `run.py` (nguồn duy nhất cho ρ, `lam_mult`, `k_paths` mà `run_scenario` thực sự dùng) và `check_variant_matches_settings`: `run_experiment(experiment="sensitivity")` báo lỗi trước khi chạy nếu nhãn khác tham số áp dụng. `variant_params` dùng khóa `lam_mult` (không phải `lam` như ví dụ cũ ở `DATA_LAYOUT.md` B.5): `lam` dễ nhầm với λ thật, và `lam` còn là khóa cấu hình cũ bị từ chối. Đã sửa ví dụ ở B.5.

**S₀ riêng cho `k_paths` 5 và 20 (đã tính 2026-11-26).** Mỗi biến thể cần S₀ ở (ρ, `k_paths`) của nó: `rho0.4_lp`, `rho0.6_lp`, `rho0.8_lp` (đã có từ trước), thêm `rho0.4_k5_lp` và `rho0.4_k20_lp`. Hai thư mục mới có đủ 11 mạng (22 file: 2 file abilene tạo ở lần chạy thử, 20 file còn lại bằng `run_sensitivity.py --prepare-initial --workers 7`). Cả 22 file đều khả thi, không bỏ luồng nào, status `optimal` (kể cả Cesnet201006#4 và Roedunet#2 ở `k_paths` 20). Mục tiêu S₀ bằng nhau ở `k_paths` 5 và 20 trên 9/11 mạng; HurricaneElectric#3 (46946207,89 ở k5, 46944770,07 ở k20) và Roedunet#2 (6103990,88 ở k5, 6104192,38 ở k20) khác nhau chút (chưa tìm nguyên nhân; chưa so với `rho0.4_lp`, k10). **Các file chưa commit**: cần commit như S₀ khác để mọi máy dùng chung. *(Ghi chú: 22 file đã được commit cùng commit `7f35a5b` của runner.)* Chạy với `--machine` mà thiếu S₀ thì báo lỗi, vì MILP có giới hạn thời gian không tất định giữa các máy.

**Chạy nhiều máy và chạy tiếp.** `configs/machines.yaml` thêm `sensitivity: 2` (máy m lấy seed 2(m−1), 2(m−1)+1; `RUN_NOTES.md` mục 1). Công việc là (biến thể × mạng), chạy song song `--workers`; một việc lỗi không dừng các việc khác, mã thoát 1. `--resume <thư mục run>` (lặp lại đúng các cờ lệnh đầu) so `run_meta.yaml` (config độ nhạy, config thí nghiệm, bản chụp mọi `configs/*.yaml`) rồi bỏ qua kịch bản đã có CSV; `resume_meta` chung vẫn từ chối tuning và sensitivity.

**Chạy thử** (abilene × 8 biến thể × seed 0 × 5 thuật toán, `--time-limit 3`, 4 tiến trình, 1 phút 22 giây, kể cả tạo 2 S₀): kết quả thử **không commit** (chỉ để kiểm tra chạy được). Mọi dòng khả thi; `lam / cbar` đúng bằng `lam_mult` ở cả 8 biến thể; số sự kiện thực hiện được giảm theo ρ (6 ở 0,4, 5 ở 0,6, 4 ở 0,8), tức là biến thể ρ đọc đúng kịch bản của ρ đó. Chưa chạy: bất kỳ mạng nào khác, nhiều seed, ngân sách 30 s.

**Ngân sách** (`--dry-run`, cả 11 mạng × 10 seed × 8 biến thể × 5 thuật toán × 30 s): 7039 (biến thể, mạng, seed, sự kiện) và cận trên 293 giờ CPU nếu cả năm thuật toán dùng hết giới hạn (thực tế thấp hơn: B2, B4, B5 dừng sớm). Chia 5 máy × 7 tiến trình: cận trên khoảng 8,4 giờ mỗi máy. Chưa gồm S₀, dựng tập đường và I/O.

**Chưa làm.** Biến thể "Yen thuần" (D38; sau đó chốt không thêm, mục 64) chưa nằm trong `configs/sensitivity.yaml`; thêm thì cần một khóa `lp_paths` trong tên và nhãn biến thể. Phân tích (ΔGap, bootstrap theo mạng, hình) chưa viết.

## 63. Cập nhật 2026-11-26: kịch bản và S₀ của thí nghiệm scalability

**Tên mạng theo mức.** Mỗi mức K là một "mạng" tên `brain@K1000`, ..., `brain@K14311` (`configs/scalability.yaml`: mạng, các mức, mức vừa, seed 0–4, seed xáo trộn 0, giới hạn MILP cho S₀ 600 s, dự phòng `greedy`). `src/experiments/instances.py` thêm `parse_level`, `scalability_names`, `build_named_instance`; bộ chạy, `make_scenarios.py` và `initial.py` dựng instance qua hàm này. `list_instances` **không** liệt kê các mức (nên "mọi mạng" không kéo theo chúng), và `split_of` xếp `<mạng>@K<k>` cùng tập với mạng gốc (`brain@K*` là `excluded`).

**Các mức lồng nhau (D23, mục 23, đã sửa).** `build_instance` với `num_demands` trước đây chọn bằng `choice(n, K)`, mỗi K một tập khác không lồng nhau. Nay lấy K luồng đầu của một lần xáo trộn `make_rng(seed, 2).permutation(n)` rồi sắp lại theo thứ tự gốc. Chỉ scalability dùng `num_demands` (mặc định `null`), nên các kịch bản và S₀ đã có không đổi. Đã kiểm tra: id luồng của mỗi mức nằm trong mức kế tiếp; mức 14311 là toàn bộ 14311 luồng của `brain` sau khi làm sạch.

**Giả định đã chốt (ρ theo từng mức, bạn đồng ý giữ 2026-11-26).** Việc bốc K luồng diễn ra trước bước hiệu chỉnh theo ρ (đúng thứ tự trong `build_instance`), nên mỗi mức có tải ρ = 0,4 riêng: tổng lưu lượng cùng cỡ ở mọi mức (5,8·10⁹ đến 7,2·10⁹, thấp nhất ở K = 4000) và lưu lượng mỗi luồng nhỏ đi khi K lớn. Cách khác là giữ nguyên lưu lượng mỗi luồng của mức 14311 (tải tăng theo K, ρ = 0,4 chỉ ở mức cuối). Tôi chọn cách đầu vì khớp D23 ("chỉ K thay đổi") và code sẵn có; nếu muốn cách sau thì phải đổi `build_instance` và sinh lại.

**Sinh kịch bản.** `scripts/make_scenarios.py --scalability` (mức vừa, 5 seed): 5 thư mục `data/scenarios/rho0.4/excluded/sndlib/brain@K*/`, mỗi thư mục 5 file `medium_seed0..4.json`, 25 kịch bản, mỗi kịch bản đủ 10 sự kiện; sinh mất 14,6–34,9 s mỗi mức (K = 14311: 34,9 s).

**S₀ từng mức.** `scripts/make_initial_solutions.py --scalability`: MILP giới hạn 600 s, nếu MILP không ra lời giải khả thi (có đường hỏng hoặc quá tải, theo `evaluate`) thì dùng B1 (`compute_initial(fallback_algo=...)`; meta ghi `fallback_from`, `first_*`). **Chốt 2026-11-26:** lời giải khả thi mà còn bỏ luồng vẫn được giữ làm S₀, không chuyển sang B1 (bản đầu của PR chuyển cả khi còn bỏ luồng; đã sửa điều kiện và test). Kết quả: **cả 5 mức MILP ra nghiệm tối ưu, khả thi, không bỏ luồng**, nên **không mức nào dùng B1** (thời gian 5 s ở K = 1000 đến 74 s ở K = 14311, tức là 600 s không cần đến). Mục tiêu: 7,21·10¹⁰ (1000), 7,01·10¹⁰ (2000), 6,85·10¹⁰ (4000), 7,11·10¹⁰ (8000), 8,28·10¹⁰ (14311); không so được giữa các mức vì mỗi mức có tập luồng và lưu lượng riêng.

**Thư mục S₀: `rho0.4_lp`, không phải `rho0.4` (bạn đã đồng ý 2026-11-26).** Đề việc ghi `data/initial/rho0.4/sndlib/brain@K*.json`, nhưng từ D37 bộ chạy đọc S₀ trên Yen ∪ LP ở `rho0.4_lp/` (`rho0.4/` là S₀ Yen thuần cũ); đặt vào `rho0.4/` thì bộ chạy không tìm thấy và tự tính lại không có dự phòng. Nên 5 file nằm ở `data/initial/rho0.4_lp/sndlib/brain@K*.json`.

**S₀ của mức không tự tính.** Bộ chạy báo lỗi (trước khi tạo thư mục run, `check_level_initial`) nếu S₀ của một mức `<mạng>@K<k>` chưa có, thay vì tự tính MILP 60 s không có dự phòng B1: S₀ phải là file dùng chung, tạo một lần.

**CLI.** `run_experiment.py --experiment scalability --dataset sndlib` mặc định chạy 5 mức ở mức vừa với 6 thuật toán của `configs/scalability.yaml` (B2, MILP, B4, B5, B3, WIR-GA; **không B1**, chốt 2026-11-26, khớp `EVAL_METHODS.md` mục 5); `--machine m` lấy seed m−1 (`configs/machines.yaml`).

**Chạy thử** (`run_experiment.py --dataset sndlib --experiment scalability --n-seeds 1 --time-limit 10 --name trial_scal`; seed 0, 5 mức, 7 thuật toán của `configs/experiments.yaml` (có B1; nay đã bỏ B1, xem **CLI**), giới hạn **10 s** do cờ `--time-limit 10` của lần chạy thử, **không phải** giới hạn thật (chạy thật lấy 30 s từ `configs/experiments.yaml`); Windows 11, chạy tuần tự một tiến trình): `results/scalability/trial_scal_20261126_131224/sndlib/brain@K*/medium_seed0.csv`. Mỗi mức 70 dòng (10 sự kiện × 7 thuật toán); cột `path_set_time` có và > 0 ở mọi dòng, lớn dần theo K: tối đa 7,9 s (K = 1000), 16,9 s, 34,2 s, 69,5 s, 117,2 s (K = 14311), ngoài thời gian thuật toán (D24). Đã thấy (chưa điều tra nguyên nhân, chỉ có một seed và giới hạn 10 s):
- K = 2000: B1 (`greedy`) bỏ 1228 luồng tổng cộng qua 4 sự kiện (NR 4) và `milp_old` bỏ tổng 9 luồng (NR 9 sự kiện), trong khi `repair`, `repair_ls`, `wir_ga` bỏ 0; các mức khác không thuật toán nào bỏ luồng.
- K = 14311: `milp` chạy tối đa 12,2 s và `milp_old` 21,2 s với giới hạn 10 s, tức là vượt giới hạn (có thể do dựng mô hình; chưa kiểm tra). Ở 30 s cần xem lại vì ngân sách bằng nhau là yêu cầu của so sánh (và lượt đo vượt 30 s tính là NR); sẽ kiểm tra riêng trước khi 5 máy chạy thật.
- Ở K = 4000, 8000 và 14311 gap trung bình của các thuật toán gần như bằng nhau (cùng 1,055 ở K = 14311), nên mức lớn có thể ít phân biệt được thuật toán; chưa kiểm tra có phải cùng một nghiệm.
Chưa chạy: ngân sách 30 s, nhiều seed (seed 1–4 của các máy khác), chạy song song nhiều tiến trình. Lần chạy trước bị tắt giữa chừng (thư mục `trial_scal_20261126_114300/`, chỉ có K = 1000) đã xóa theo yêu cầu.

**Chưa làm.** Chưa kiểm tra `instance_seed` khi đọc S₀ (I26) dù mức scalability nay phụ thuộc vào nó (seed xáo trộn 0 ở mọi nơi nên chưa lệch).

## 64. Cập nhật 2026-11-26: soát lại docs, chốt các điểm còn lệch

Soát toàn bộ docs với nhau và với code/config (hai lượt, mỗi lượt do một agent đọc, tôi kiểm lại các chỗ quan trọng). Sửa các tham chiếu sai, các mục "chưa làm" đã xong, số seed và danh sách thuật toán, `memory_frac` sau khi chỉnh (0,6), v.v. Các điểm bạn chốt trong lượt này:

- **NSGA-II đã bỏ** (đã ghi ở mục 29): `CLAUDE.md` mục 3 sửa theo.
- **Độ nhạy chỉ ở mức sự kiện "vừa"** (chốt): ghi hạn chế E16.
- **M cố định 10**, không quét: xóa dòng quét 100× còn sót ở `HYPERPARAMETERS.md` mục 6.
- **$T_{1\%}$ theo code**: đo trên mục tiêu có λ·churn, không phải Gap không churn; sửa `EVAL_METHODS.md` mục 2 và `ALGORITHM_GUIDE.md`, ghi hạn chế E17. Đo trên máy 5: đạt ở 42% sự kiện so với 64% nếu bỏ churn.
- **7 tiến trình mỗi máy** (chốt, xóa V14 khỏi `TASKS.md`); **xóa I16** (trùng I21, đã cài); sửa hàng D26 bị lệch cột.
- **`milp` và `milp_old` quá giờ ở K = 14311** (lần chạy thử 10 s trên Windows: 12,2 s và 21,2 s): chẩn đoán trên Linux (WSL) cho thấy nguyên nhân là bước chuẩn bị trong HiGHS khoảng 4–7 s không tuân theo giới hạn thời gian; dựng mô hình chỉ 0,1–0,35 s. Ở 30 s cả 10 sự kiện đều xong trong 2,9–7,4 s, không quá giờ; chưa tái hiện được số của lần chạy thử Windows. **Chốt: không đổi cách bộ giải chạy và không trừ thời gian dựng mô hình khỏi giới hạn** (lợi chỉ khoảng 0,3 s, và code thuật toán đã đóng băng). Hạn chế E18.
- **Khóa `threads: 1` của `configs/milp.yaml` không có tác dụng.** Không chỗ nào trong `src/` đọc nó (chỉ `scripts/benchmark_v13_v14.py` in ra); `scipy.optimize.milp` không có tùy chọn số luồng, và `OMP_NUM_THREADS=1` không tác động HiGHS (HiGHS tự có nhóm luồng). Đo trên Linux (16 CPU, một tiến trình, giới hạn 30 s, mỗi lần một sự kiện của `brain@K*`): `milp` K = 1000 / 4000 / 14311 dùng thời gian CPU gấp 1,30 / 1,18 / 1,29 lần thời gian thật, `milp_old` K = 14311 gấp 1,78 lần; HiGHS mở 9 luồng và có lúc 4 đến 9 luồng cùng chạy. Nên quyết định "mỗi lần giải 1 luồng" (mục 38) chưa được áp dụng cho MILP; khi chạy 7 tiến trình song song trên máy 8 lõi thì các tiến trình MILP tranh nhau CPU (có thể là một phần lý do MILP chậm 2,6–3,1 lần ở mục 56; chưa kiểm chứng). **Chốt (bạn, sau khi đo): ép HiGHS dùng 1 luồng** (ghim 1 CPU chỉ chậm hơn 20–30%: K = 4000 từ 2,0 s lên 2,4 s, K = 14311 từ 7,3 s lên 9,4 s) thay vì để số luồng mặc định phụ thuộc số CPU từng máy; làm ở phiên code sau (`TASKS.md` I31) và phải chạy lại `milp`, `milp_old` trên mọi máy. Vì khóa `threads: 1` sẽ được dùng thật, **giữ khóa**; PR #26 chỉ sửa chú thích (không đổi giá trị cấu hình nên không ảnh hưởng `--resume`). Hạn chế E19.
- **Kiểm định thống kê:** dung sai hòa `tie_tol` 1e-9 và seed 0 trong `configs/stats.yaml` đã được xác nhận. Dòng "Pha 1 có bộ kiểm định riêng" của `STATISTICAL_TESTING_PLAN.md` sửa lại: chỉ Pha 2 có bảng kiểm định; bỏ `network_group_id`; dòng lưu `d_b` nới lỏng cho khớp bản cài.
- **Đối chiếu đề môn học**: Pha 1 bắt buộc có kết quả baseline trên benchmark công bố; tuần 7–9 yêu cầu so sánh SOTA, gói tái lập, case study. Đã đồng ý làm case study (`TASKS.md` I28); ghi việc tìm hiểu SOTA (I29). Bảng tĩnh cho Pha 1 và việc ablation (chưa có bộ chạy) đang chờ bạn quyết.
- **Các việc đã duyệt, làm ở phiên code sau (đã ghi `TASKS.md`):** bảng tĩnh Pha 1 (I30), case study (I28), tìm hiểu SOTA (I29), ép HiGHS 1 luồng (I31), ablation (I32: giao thành viên 4; kiểm định Wilcoxon ghép theo mạng + Holm trên Gap và churn đã xác nhận).
- **Đã chốt không làm / đóng:** biến thể "Yen thuần" ở độ nhạy (D38; lý do: đã nhiều thí nghiệm). **D15** (6 lựa chọn tự đặt khi cài baseline) được xác nhận theo lựa chọn của người cài (bạn: "cho tự do chốt"): xóa D15 khỏi `TASKS.md`.

## 65. Cập nhật 2026-11-27: HiGHS chạy 1 luồng cho `milp` và `milp_old` (I31)

- **Đã cài:** `solve_model` (`src/algorithms/milp.py`, dùng chung cho `milp` và `milp_old`) gọi HiGHS qua `highspy` (hàm `run_highs`) thay cho `scipy.optimize.milp`, với `threads` đọc từ `configs/milp.yaml` (giá trị 1, không đổi). Mô hình (biến, ràng buộc, mục tiêu), `time_limit`, `mip_rel_gap` và cách đổi trạng thái HiGHS sang `optimal`/`time_limit`/... giữ như cũ. Cận dưới LP (`lp.py`, `lp_paths.py`) vẫn dùng `scipy.optimize.linprog` (bản HiGHS riêng của scipy, không bị ảnh hưởng).
- **HiGHS cố định nhóm luồng ở lần giải đầu tiên của một tiến trình**; lần giải sau xin số luồng khác thì HiGHS báo lỗi. `run_highs` khi đó dừng hẳn (RuntimeError) chứ không lặng lẽ trả lời giải khởi đầu. Với `threads` cố định trong config thì không xảy ra.
- **Tái hiện và đo** (máy 16 CPU, WSL, một tiến trình, chạy bằng chính `run_scenario` của bộ chạy, `brain@K*` mức vừa seed 0, 10 sự kiện × `milp` và `milp_old`, chỉ tính thời gian trong `solve_model`): K = 4000: CPU/thời gian thật từ 1,15 xuống 1,04, thời gian thật 13,1 s → 14,5 s; K = 14311: từ 1,22 xuống 1,04, 75,2 s → 84,8 s (chậm hơn khoảng 13%). Phần 0,04 còn lại là Python dựng mô hình. Mọi lần giải vẫn `optimal`.
- **Test:** `tests/test_milp.py` thêm hai test (số luồng tới HiGHS cho cả hai thuật toán; số luồng thứ hai trong cùng tiến trình thì báo lỗi, chạy trong tiến trình riêng).
- **Hệ quả:** kết quả `milp` và `milp_old` đã chạy trước bản này dùng nhóm luồng mặc định, phải chạy lại trên mọi máy (thí nghiệm chính; scalability có cả hai; độ nhạy có `milp_old`). Thuật toán khác không đổi. S₀ đã lưu (`data/initial/`) giữ nguyên, không tính lại (S₀ chỉ là điểm xuất phát chung, đổi nó thì phải chạy lại mọi thuật toán). Vì giá trị `threads` không đổi, `--resume` **không** phân biệt thư mục chạy cũ với bản mới: không được `--resume` một thư mục `milp`/`milp_old` chạy bằng code cũ, phải tạo thư mục mới. Hạn chế E19 đóng.
- **Lịch chạy lại (bạn chốt 2026-11-27):** mỗi máy tự chạy lại `milp`, `milp_old` cho seed của mình, không dồn về một máy. Lý do: chạy một máy cho cả 20 seed thì MILP và thuật toán khác của cùng kịch bản nằm ở hai máy khác nhau, phá quy tắc I22; objective gần như không đổi (MILP tối ưu trước 30 s ở khoảng 98–99% sự kiện, số máy 5) nhưng `runtime` và `t_feas` phụ thuộc máy. Việc giao cho từng máy làm qua GitHub issue ở phiên sau (`TASKS.md` I31).

## 66. Cập nhật 2026-11-27: thiết kế và phân việc bảng tĩnh Pha 1 (I30)

- **MILP 30 s, chạy lại** (không đọc S₀): mọi thuật toán của bảng cùng ngân sách 30 s như Pha 2; 60 s của S₀ chỉ để tạo điểm xuất phát. File S₀ không ghi thời gian chạy và được tạo khi HiGHS còn đa luồng (mục 65).
- **B3 có mặt, 5 seed**: GA có ngẫu nhiên nên báo trung bình ± độ lệch; 5 seed đủ cho bảng mô tả (khoảng 68 × 5 × 30 s ≈ 2,8 giờ CPU). LP, MILP, B1 tất định, chạy 1 lần. B2, B4, B5, WIR-GA không có vì cần lời giải cũ.
- **Cận dưới LP đọc từ `lp_bounds[0]` của file kịch bản**: đã kiểm tra là LP trên G₀ tính bằng `src/core/lp.py`, mọi kịch bản của cùng mạng cho cùng số (ví dụ 60 kịch bản `abilene`: 764876,69); đây cũng là số Gap của Pha 2 dùng. Script có test tính lại trên một mạng nhỏ.
- **Một máy (máy 5) chạy cả bảng**, để mọi thuật toán cùng phần cứng.
- **Phân việc:** code script chạy (bạn), code phần làm bảng (thành viên 2), chạy (bạn, máy 5), viết đoạn Pha 1 trong Results (thành viên 4). Code ở phiên sau (`TASKS.md` I30).
- **Phạm vi chạy lại (bạn chốt 2026-11-27):** thí nghiệm chính bắt buộc; scalability nên làm (thời gian là chỉ số chính, K = 14311 là nơi đa luồng ảnh hưởng mạnh nhất, chi phí thấp); độ nhạy chỉ khi máy rảnh (chỉ có `milp_old` làm mốc, xem Gap và churn; trên mạng nhỏ và vừa B4 hầu như tối ưu trước 30 s), không chạy lại thì ghi vào E19. Thí nghiệm nào máy chưa chạy thì không gọi là chạy lại: chạy bình thường sau khi PR #28 nhập `main`. Pha 1 (mục 4 của đề) không yêu cầu scalability và độ nhạy; hai thí nghiệm này thuộc yêu cầu chung (mục 1 và lộ trình tuần 3–6 của đề) nên vẫn làm ở Pha 2.

## 67. Cập nhật 2026-11-28: PR #28 nhập `main`, issue chạy lại cho từng máy, code bảng tĩnh Pha 1 (I30 phần a)

- **PR #28 (HiGHS 1 luồng, I31) đã nhập `main`** (commit `2046540`, 2026-11-27) bằng `--admin` theo yêu cầu của bạn; không có người duyệt thứ hai; `pytest` của CI qua.
- **Issue chạy lại cho từng máy (I31):** #29 (máy 1, thành viên 1), #30 (máy 2, thành viên 2), #31 (máy 3, thành viên 3), #32 (máy 4, thành viên 4), #33 (máy 5, thành viên 5). Mỗi issue: lệnh chạy lại `milp`, `milp_old` của thí nghiệm chính (7 tiến trình, chia 68 mạng test thành 7 nhóm như các lần chạy trước của máy 5), scalability, độ nhạy; ghi rõ thí nghiệm nào chưa chạy thì chạy bình thường đủ thuật toán sau `git pull` + `pytest`, không gọi là chạy lại; thư mục mới, không `--resume` thư mục cũ.
- **Lưu ý khi gộp (ghi vào issue #30 cho thành viên 2):** `aggregate.load_results` gặp một đơn vị ở nhiều thư mục thì giữ thư mục **sớm nhất**, tức là giữ `milp`/`milp_old` cũ và bỏ bản chạy lại. Phải xử lý trước khi gộp (chọn `--runs` hoặc luật ưu tiên bản chạy lại); chưa làm.
- **Máy 5 đã bắt đầu chạy** (2026-11-27 23:54, `main` `2046540`, `pytest` 420 qua): chính chạy lại `milp`, `milp_old` (`results/main/main_m5_milp_w*_{snd,zoo}_*`), rồi scalability đủ 6 thuật toán (`scal`), rồi độ nhạy đủ (`sens`, 7 tiến trình). Máy 5 chưa chạy scalability và độ nhạy trước đó nên hai phần này là chạy lần đầu.
- **I30 phần (a) đã code:** `configs/static.yaml` (tập test, `greedy`, `milp`, `ga_scratch`; `ga_scratch` 5 seed, còn lại 1; 30 s; đọc kịch bản `medium_seed0` để lấy phạt và `instance_seed`), `src/experiments/static.py`, `scripts/run_static.py` (`--workers`, `--resume`, `--dry-run`, `--instances`, `--time-limit`, `--algorithms`), `tests/test_static.py` (6 test). Thêm `static` vào `EXPERIMENTS` của `run.py`. Một tập đường Yen ∪ LP (D37) dựng một lần trên G₀ cho mọi thuật toán, không có đường cũ (D32); thời gian dựng ghi ở `path_set_time`, ngoài `runtime` (D24). Thuật toán cần lời giải cũ (B2, B4, B5, WIR-GA) bị từ chối.
- **Cận dưới:** `lp_bounds[0]` đọc từ file kịch bản; script đọc **mọi** file kịch bản của mạng và dừng nếu `lp_bounds[0]` lệch nhau (sai số tương đối 1e-9). Test tính lại LP bằng `solve_lp_bound` trên G₀ của `abilene` khớp số đã lưu (sai số tương đối 1e-6).
- **Chạy thử** (`--instances abilene atlanta --time-limit 3 --workers 2`): mỗi mạng 7 dòng (B1, MILP, B3 × 5); ở `atlanta` cả ba đạt đúng cận dưới LP (tỉ số 1,0). Thư mục thử đã xóa. `--resume` bỏ qua cả hai mạng. `--dry-run`: 68 mạng, cận trên 4,0 giờ CPU, khoảng 0,6 giờ với 7 tiến trình. **Chưa chạy bảng thật** (phần c): chạy trên máy 5 sau khi thí nghiệm chính, scalability và độ nhạy của máy 5 xong, để không tranh CPU.
- **Phần (b) giao thành viên 2** (issue #34): đọc `results/static/*/`, tính Gap = 100 (objective / lp_bound − 1), bảng trung bình theo nhóm mạng, B3 trung bình ± độ lệch qua 5 seed, xuất LaTeX, thêm vào script thống kê.

## 68. Cập nhật 2026-11-28: hoàn thành Case study (I28) và đánh giá SOTA (I29)

- **Đồng bộ `GEMINI.md` và `CLAUDE.md`:** tạo `GEMINI.md` trùng khớp hoàn toàn với `CLAUDE.md`, kèm ghi chú giữ đồng bộ hai file ngay đầu tài liệu.
- **I28 (Case study):** cài `src/experiments/case_study.py`, `scripts/make_case_study.py` và 1 test (`tests/test_case_study.py`, chạy thử trên `abilene`). Xuất bộ hình minh họa trên `nobel-eu` (mức vừa, `seed=8`, sự kiện `t=8` `link_failure` cắt `Brussels–Paris` và `Frankfurt–Hamburg`, $\rho=0{,}4$, $\lambda=1\cdot\bar c$):
  - `figures/case_study/nobel-eu_medium_seed8_t8_map.png`: 6 khung bản đồ UAV gồm lời giải cũ $S_{t-1}$ và cả 5 thuật toán (`B2`, `B5`, `B3`, `WIR-GA`, `B4`). B2 bỏ 2 luồng (`Stockholm→Strasbourg`, `Stockholm→Zurich`, Gap `11,31%`); B5 còn bỏ 1 luồng (`8,47%`); B3 cứu được đủ luồng (`3,22%`, $T_{\text{feas}}=0{,}950\text{ s}$); WIR-GA đạt Gap `2,50%`, bỏ 0, $T_{\text{feas}}=0{,}070\text{ s}$ (nhanh gấp 13,6 lần B3); B4 đạt `1,09%` (`0,462 s`).
  - `figures/case_study/nobel-eu_medium_seed8_t8_trace.png`: đường hội tụ anytime và bảng số tổng hợp; `results/case_study/nobel-eu_medium_seed8_t8.json` lưu đường đi cụ thể từng luồng nổi bật.
- **I29 (Đối chiếu SOTA và độ mạnh MILP/B4):** ghi chi tiết ở `docs/evaluation/SOTA_COMPARISON.md` và mục B8 của `docs/project/LIMITATIONS.md`:
  - **Vị trí văn học:** [Ni et al. (2026)](https://doi.org/10.1016/j.cie.2026.111844) giải bài toán nhận diện hỏng trạm + bay tuần tra DTN, không phải dynamic unsplittable MCF. SOTA của UMCF/Dynamic TE gồm *Column Generation / Branch-and-Price*, *LNS-MILP / Fix-and-Optimize*, và *DOTE/DRL*. Không gọi B4 (`milp_old`) là "SOTA công bố", mà gọi đúng là *Exact Path-based MILP Baseline (churn-aware)* trên $\Pi^+$.
  - **Đo trên dữ liệu thật (HiGHS 1 luồng, 30 s):** trên 6.681 sự kiện máy 5 (`main_m5_milp_*`), `milp` chứng minh `optimal` ở **98,82%** (trung vị Gap không bỏ luồng `0,000%`) và `milp_old` (B4) ở **98,34%** (trung vị Gap `0,028%` so với sàn LP toàn đồ thị). Trên `brain` scalability (`scal_20261128_014848`), cả hai đạt `optimal` 10/10 đến $K=14.311$.
  - **Kiểm chứng 5 mạng nhỏ/vừa (`src/experiments/edge_milp.py`, `scripts/audit_sota_milp.py`, 3 test trong `tests/test_edge_milp.py`):** so sánh **Edge-based MILP toàn đồ thị** (không giới hạn $\Pi^+$) với `milp` và `milp_old` trên `Telecomserbia#0`, `abilene`, `sun`, `HiberniaNireland#1`, `nobel-eu` (`seed=8`, $\rho \in \{0{,}4;\ 0{,}8\}$, 60 s, 63 sự kiện, `results/sota_audit/edge_vs_pi_plus.csv`). Kết quả: **0/63** sự kiện Edge-MILP bỏ ít luồng hơn $\Pi^+$; ở $\rho=0{,}4$ (36 sự kiện), 4/5 mạng khớp `0,00%`, chỉ `sun` chênh tối đa `0,12%` (`milp`) và `1,00%` (B4); ở $\rho=0{,}8$ (27 sự kiện), chênh tối đa `1,88%` / `2,83%`, nhưng Edge-MILP chậm hơn ~7–10 lần và chạm ngưỡng `60 s` ở 5/27 lượt B4.
  - **Chốt:** giữ B4 làm mốc trần thực nghiệm trên $\Pi^+$, không cài thêm baseline cho toàn bộ 68 mạng, và ghi rõ giới hạn ở B8.

## 69. Cập nhật 2026-11-28: luật gộp ưu tiên bản chạy lại `milp`/`milp_old` (I31, issue #30)

- **Vấn đề:** `aggregate.load_results` gặp một đơn vị (thuật toán, biến thể, mạng, mức, seed) ở nhiều thư mục thì giữ thư mục **sớm nhất**, tức là giữ `milp`/`milp_old` cũ (HiGHS đa luồng) và bỏ bản chạy lại (mục 65, 67).
- **Cách làm (thành viên 2):** `configs/stats.yaml` thêm `rerun: {algorithms: [milp, milp_old], fixed_in: 15ffa08...}` (commit sửa của PR #28). Một lần chạy là "sau bản sửa" khi `fixed_in` là tổ tiên của `git_commit` ghi trong `run_meta.yaml` (`git merge-base --is-ancestor`, bỏ đuôi `-dirty`). Không dựa vào tên thư mục hay giờ chạy: máy chạy sau ngày 27/11 mà chưa `git pull` vẫn là code cũ.
  - Với `milp`/`milp_old`: bản sau bản sửa thắng mọi bản trước; bản cũ báo `superseded`, không chặn. Hai bản sau bản sửa cùng đơn vị vẫn là `duplicate` (chặn), giữ bản sớm nhất.
  - Chỉ có bản cũ: giữ dòng cũ, báo `old_code`. Thí nghiệm chính đặt `rerun_required: true` nên `old_code` chặn kiểm định (chạy lại là bắt buộc); độ nhạy đặt `false` nên chỉ báo (chạy lại `milp_old` tùy máy, không kịp thì ghi E19).
  - Commit của một lần chạy không có trong repo local thì script dừng và yêu cầu `git fetch`; `run_meta.yaml` không có `git_commit` cũng dừng. Thuật toán khác giữ luật cũ (lần chạy sớm nhất).
- **Không chọn `--runs`:** phải liệt kê tay hàng chục thư mục, dễ sót; và vẫn phải tách dòng `milp` khỏi thư mục cũ có cả thuật toán khác.
- **Thử trên dữ liệu local** (`results/main/`, 67 lần chạy, chỉ đọc): `milp`, `milp_old` của máy 5 seed 16–19 (bản cũ) báo `old_code` 816 kịch bản mỗi thuật toán, đúng vì bản chạy lại của máy 5 chưa có ở máy này; máy 2 seed 4–7 chạy đủ 6 thuật toán sau PR #28 nên không có `superseded`. Lặp 14 kịch bản × 4 thuật toán ở `main_m2_w*_snd_20261127_182256` (lượt chạy dở của máy 2 trước khi resume bị từ chối do PR #35 thêm `configs/static.yaml`) báo `duplicate`: khi gộp phải bỏ 7 thư mục này (không gửi chúng).
- **Test:** `tests/test_aggregate.py` thêm 4 test (bản sau bản sửa thắng, thuật toán khác vẫn giữ bản sớm nhất; `old_code` và hai bản chạy lại; thiếu `git_commit`; `git_is_ancestor` trên lịch sử repo thật).

## 70. Cập nhật 2026-11-29: bảng tĩnh Pha 1, phần làm bảng (I30 phần b, issue #34)

- **Đã làm (thành viên 2):** `src/experiments/static_report.py` (đọc, kiểm tra phủ, bảng theo mạng và theo nhóm, LaTeX), cờ `--experiment static` của `scripts/analyze_results.py`, mục `experiments.static` trong `configs/stats.yaml` (tập `test`, thuật toán `greedy`, `milp`, `ga_scratch`, nhãn B1/MILP/B3, ngưỡng cỡ). Số seed mỗi thuật toán đọc từ `configs/static.yaml` (một nguồn). `tests/test_static_report.py` (5 test).
- **Cách nhóm (thành viên 2 chọn):** bộ dữ liệu (SNDlib, Topology Zoo) × cỡ theo số luồng K: nhỏ K < 200, vừa K < 1000, lớn còn lại. Đây đúng là ngưỡng đã dùng khi chia tập trong `configs/network_split.yaml`, nên không đặt ngưỡng mới sau khi xem số. Mỗi nhóm báo Gap trung bình theo mạng (mỗi mạng một phiếu, B3 lấy trung bình 5 seed trước) và **trung vị** trong ngoặc, cùng % khả thi đầy đủ (FFR) và thời gian; bảng chi tiết mỗi mạng một dòng, B3 có ± độ lệch chuẩn qua seed.
- **Vì sao kèm trung vị:** vài mạng bỏ luồng ngay ở t = 0 nên Gap (có phạt bỏ luồng) lên hàng trăm, hàng nghìn %: `Belnet2004#0` 1735% cho cả B1, MILP, B3; `di-yuan` 111% cho MILP và B3. Hai mạng này kéo Gap trung bình của MILP lên 27,19%, trong khi trung vị là 0,00%.
- **Kết quả trên `results/static/static_20261128_062403` (máy 5, 68/68 mạng, không thiếu, không trùng):** tất cả 68 mạng: Gap trung bình (trung vị) B1 111,65% (0,43%), MILP 27,19% (0,00%), B3 30,67% (0,02%); FFR B1 61,8%, MILP 97,1%, B3 92,6%. Trùng số sơ bộ thành viên 5 báo ở PR #36. Bảng: `results/static/static_table_20261129_011022/summary/`.
- **Kiểm tra:** hai bảng compile được bằng XeLaTeX với cùng bộ gói của báo cáo (booktabs), không tràn lề; số rất nhỏ âm do sai số dấu phẩy động in là 0,00, không in "−0,00".
- **Còn:** phần (d), đoạn Pha 1 trong Results (thành viên 4), dùng `static_tables_*.tex`.

## 71. Cập nhật 2026-11-29: script thống kê tự xuất bảng LaTeX cho bài (Sheet tuần 9 mục 9)

- **Vì sao:** hai bảng tạm của mục 9 trong báo cáo LetX (`member2.tex`: kiểm định Holm, ΔGap độ nhạy) đang chép tay từ CSV. Khi các máy gửi đủ seed phải thay hơn 100 con số, dễ chép sai lúc gấp.
- **Đã làm (thành viên 2):** `src/experiments/latex_tables.py` (`descriptive_table`, `pairwise_table`, `sensitivity_table`, cùng hàm định dạng số `tex_num` mà `static_report.py` nay dùng chung); `scripts/analyze_results.py` ghi `summary/tables_<giờ>.tex` cho thí nghiệm chính (bảng mô tả + bảng kiểm định) và độ nhạy (bảng ΔGap). Tên thuật toán trong bảng chuyển về một chỗ: `labels` của `configs/stats.yaml` (bỏ `labels` riêng của mục `static`). `tests/test_latex_tables.py` (5 test).
- **Chống nhầm bản tạm:** chú thích ghi số seed thực có trong dữ liệu (ví dụ "8/20 seed: 4–7, 16–19"); ít hơn `n_seeds` của thí nghiệm hoặc chạy với `--partial` thì chú thích có **Bản tạm**.
- **Kiểm tra:** chạy trên dữ liệu hiện có (chính: máy 2 + máy 5, seed 4–7 và 16–19; độ nhạy: seed 2–3 và 8–9) cho đúng các số của hai bảng tạm đang ở `member2.tex`; ba bảng compile được bằng XeLaTeX với bộ gói của báo cáo, không tràn lề.
- **Khác bảng chép tay:** thứ tự baseline theo `baselines` của `configs/stats.yaml` (B2, B3, MILP, B4, B5); có thêm `*` đánh dấu cặp có ý nghĩa và p Friedman từng chỉ số trong chú thích.


## 72. Cập nhật 2026-11-29: bộ chạy ablation WIR-GA (I32)

- **Code:** `scripts/run_ablation.py` + `src/experiments/ablation.py` + `configs/ablation.yaml` + `tests/test_ablation.py` (10 test). Thiết kế theo `TASKS.md` I32 (đã chốt 2026-11-26): chỉ WIR-GA, mỗi biến thể của bảng `variants` trong `configs/wir_ga.yaml` (`full`, `no_anchor`, `no_prefer`, `no_impact`, `no_memory`, `no_warm`, `no_revert`, `b3_like`) chạy một lần; tập độ nhạy (11 mạng), mức vừa, λ = 1 × c̄, 30 s, S₀ chính (`rho0.4_lp`). Output `results/ablation/<run>/<biến thể>/<dataset>/<instance>/<mức>_seed<k>.csv`.
- **Nhãn khớp tham số:** phần ghi đè của biến thể được đưa vào bộ chạy qua `algorithm_configs: {wir_ga: ...}` và ghi vào `variant_params` (kèm `wir_ga_variant` để `full` không rỗng); `run_experiment(experiment="ablation")` từ chối trước khi chạy nếu thuật toán khác `[wir_ga]` hoặc phần ghi đè khác bảng `variants` (`check_ablation_matches`). `run.py` thêm `ablation` vào `EXPERIMENTS` và `WITH_VARIANT`.
- **Chạy nhiều máy, chạy tiếp:** `configs/machines.yaml` thêm `ablation: 2` (máy m lấy seed 2(m−1), 2(m−1)+1); `--workers`, `--resume` như `run_sensitivity.py` (`sensitivity.check_resume` nay nhận `experiment` và `config_key`).
- **Chạy thử:** abilene × 8 biến thể × seed 0, `--time-limit 3`, 4 tiến trình: mỗi biến thể 6 dòng, đều khả thi, `variant_params` đúng phần ghi đè. Thư mục thử đã xóa.
- **Chưa làm:** phân tích ablation trong `scripts/analyze_results.py` (Wilcoxon ghép theo mạng giữa từng biến thể và `full`, Holm, Gap và churn).


## 73. Cập nhật 2026-11-30: phân tích ablation WIR-GA (I32)

- **Code:** `scripts/analyze_results.py --experiment ablation` (hàm `ablation_main`), `report.ablation_rows`, `latex_tables.ablation_table`, mục `ablation` của `configs/stats.yaml` (tập độ nhạy, 10 seed, mức vừa, tham chiếu `full`, chỉ số Gap và churn, nhãn LaTeX của biến thể), test ở `tests/test_report.py` và `tests/test_latex_tables.py`. Gộp mọi `results/ablation/*/` như các thí nghiệm khác.
- **Thiết kế (đúng mục chốt 2026-11-26 ở `TASKS.md` I32):** mỗi biến thể đóng vai một thuật toán (chỉ dòng `wir_ga`); Friedman trên 8 biến thể; `full` so với 7 biến thể còn lại bằng Wilcoxon ghép theo mạng (khối = mạng, như thí nghiệm chính), Holm trong từng chỉ số, CI bootstrap, rank-biserial. Dùng lại `report.tests` nên hạt giống, hoán vị và ngưỡng hòa giống thí nghiệm chính.
- **Bảng LaTeX:** `tab:ablation`, mỗi chỉ số một khối: TB theo mạng, $\tilde d$ = biến thể − `full` (đổi dấu so với `pairwise_*.csv`, dương là bỏ thành phần làm kém đi), T/H/B (số mạng biến thể tốt hơn / hòa / kém hơn `full`), $p_{\mathrm{Holm}}$. Thiếu seed thì ghi "Bản tạm" như các bảng khác.
- **Đã chạy thử:** xem phần kiểm tra trong PR (3 mạng nhỏ, 2 seed, 8 biến thể, giới hạn 2 s, `--partial`). Chưa có số ablation thật: các máy chưa chạy.


## 74. Cập nhật 2026-11-30: phân tích scalability (I33) và điều tra V15

- **Code (I33):** `scripts/analyze_results.py --experiment scalability` (`scalability_main`), `src/experiments/scalability_report.py` (bảng theo mức, bảng thời gian tập đường, danh sách kịch bản mong đợi), `latex_tables.scalability_tables`, `plots.scalability_plots`, mục `scalability` của `configs/stats.yaml` (`rho`, `min_reach`), `tests/test_scalability_report.py` (5 test). Làm theo cách của ablation (mục 73). Chỉ mô tả, không kiểm định (`EVAL_METHODS.md` mục 5). Mức, seed, thuật toán đọc từ `configs/scalability.yaml`; kiểm phủ 5 mức × 6 thuật toán × 5 seed.
- **Tỉ lệ $T$ giữa hai mức** chỉ tính khi cả hai mức đạt ít nhất 50% lượt (`min_reach`), kèm số mũ $b = \ln(\text{tỉ lệ } T) / \ln(\text{tỉ lệ } K)$ để đọc "tuyến tính" là $b \approx 1$.
- **Đã chạy thử trên dữ liệu có sẵn** (2 trong 5 seed: seed 1 máy 2 và seed 4 máy 5, `--partial`, nên bảng ghi "Bản tạm"): B2, B3, B4, B5, WIR-GA có $b \approx 1$ ở mọi bước (tăng gần tuyến tính theo $K$); MILP từ đầu $b \approx 1$ rồi nhảy lên 3,7 ở bước 8000 → 14311 (13,4 s, chỉ đạt 90% lượt). **Chưa phải số chính thức**: còn thiếu 3 seed.
- **`path_set_time` lớn hơn mọi thời gian thuật toán** ở $K$ lớn: trung vị cho sự kiện đứt link tăng 1,8 s ($K$=1000) → 28 s ($K$=14311), lớn nhất 67 s; trong khi $T_{\mathrm{feas}}$ của B2/B5 chỉ 2–33 ms. Đây là chỗ tốn thời gian thật khi mở rộng, cần nói rõ trong Results (D24: không tính vào 30 s của thuật toán).
- **V15 (điều tra xong): không tái hiện được.** Chạy end-to-end lại abilene, mức vừa, B1 + B2: (a) trên code hiện tại và (b) trên commit `30ebf1fc` (2026-11-11, ngày thấy số lạ): `path_set_time` của `congestion` là khoảng 0,0001 s, của `link_failure` 0,007–0,06 s, **không có** 3,6–4,7 s. Đo trên toàn bộ dữ liệu đã chạy: 9347 sự kiện `congestion` có `path_set_time` trung vị 0,0003 s, lớn nhất 0,04 s (`link_failure` 4010 sự kiện: trung vị 0,25 s, lớn nhất 6,4 s). Trên `brain` ở mọi $K$, `congestion` luôn khoảng 0,001 s, `link_failure` mới là loại chậm (và tăng theo $K$).
- **Vì sao `congestion` phải nhanh (không phải trường hợp đặc biệt):** `update_candidates` chỉ tính lại Yen cho luồng có đường ứng viên đi qua cạnh **bị mất** (D21); sự kiện nghẽn chỉ giảm dung lượng, không làm mất cạnh nào (`usable_mask` chỉ cần dung lượng > 0), nên không có luồng nào bị tính lại. Thêm test hồi quy `test_congestion_event_recomputes_no_yen_path` (`tests/test_candidates.py`). Số 3,6–4,7 s năm 2026-11-11 không còn dữ liệu gốc; **chưa xác định được nguyên nhân** (không tái hiện được; không phải hành vi của code hiện tại hay của commit hôm đó). Không ảnh hưởng kết quả chính vì `path_set_time` nằm ngoài time limit (D24). Kết luận cho bài: `path_set_time` đo thời gian cập nhật tập đường Yen (không gồm LP, có cột `lp_path_time` riêng); sự kiện `congestion` gần như bằng 0 vì không mất cạnh nào, `link_failure` và `uav_shutdown` tốn thời gian theo số luồng có đường đi qua cạnh/nút mất.
- **Quan sát thêm (chưa điều tra):** ở $K$ = 2000, seed 4, từ sự kiện 4 trở đi, MILP từ đầu báo `optimal` nhưng bỏ 1 luồng, B2 bỏ 53 luồng, trong khi WIR-GA, B4, B5 không bỏ luồng nào. Hợp lý nếu do D32 (thuật toán dùng lời giải cũ có thêm đường cũ trong tập ứng viên) nhưng chưa kiểm.


## 75. Cập nhật 2026-12-03: bỏ 8 CSV hỏng của máy 3 khi gộp thí nghiệm chính (PR #50)

- **Sự việc:** máy 3 có 7 kịch bản thí nghiệm chính, mỗi kịch bản một lượt giải khoảng 3290–3310 s vì laptop ngủ (2026-12-02), và 1 kịch bản (`Nsfnet#2`, light, seed 10) có `ga_scratch` chạy 47 s vì máy bận. Cả 8 kịch bản đã chạy lại đủ 6 thuật toán (`main_m3_rerun_0..7`).
- **Lỗi khi gộp:** script giữ lần chạy sớm nhất (bản hỏng) và báo 48 `duplicate` (8 kịch bản × 6 thuật toán).
- **Quyết định:** liệt kê đích danh 8 CSV cũ ở `experiments.main.replaced` của `configs/stats.yaml`; script bỏ qua chúng và báo `replaced` (không chặn). File gốc giữ nguyên. Không dùng quy tắc tự động (như "runtime quá dài thì bỏ") để không loại số liệu ngoài những ca đã biết nguyên nhân. Thay cả kịch bản (6 thuật toán) để mọi thuật toán cùng một lần chạy.

## 76. Cập nhật 2026-12-15: đồng bộ tài liệu với code và kết quả

Chỉ sửa các file Markdown, không đổi code, cấu hình, mô hình bài toán hay quyết định nào.

- **Sửa các chỗ tài liệu lạc hậu so với code:** MILP gọi HiGHS qua `highspy` (chưa đưa MIP start); B4 ở $\lambda = 0$ cùng mục tiêu với MILP từ đầu nhưng không trùng hệt (có đường cũ trong tập ứng viên, D32, và lấy B2 làm mốc, D33); cây thư mục, số test và đường dẫn trong `README.md`, `PROJECT_ARCHITECTURE.md`, `DATA_LAYOUT.md`.
- **Đưa số liệu đã chạy vào tài liệu:** tóm tắt thí nghiệm chính và kiểm định ở `docs/methods/BASELINE.md`; kết quả ablation và đối chiếu H1–H5 ở `docs/methods/WIR_GA.md`; số kiểm lại trên cả 5 máy ở `docs/evaluation/SOTA_COMPARISON.md`; thời gian chạy và việc chạm `time_limit` ở `LIMITATIONS.md`. Các số này đọc từ `results/`; phần tổng hợp của thí nghiệm chính, độ nhạy, ablation và scalability lấy bằng cách chạy `scripts/analyze_results.py`. **Bản phân tích đầy đủ chưa lưu vào `results/`** (`TASKS.md` I13).
- **Kết quả cần lưu ý khi viết bài:** WIR-GA có Gap cao hơn MILP và B4 trên thí nghiệm chính; ở ablation không cặp nào khác biệt có ý nghĩa sau hiệu chỉnh Holm.
- **Chỗ lệch giữa quyết định và lượt chạy, chưa xử lý:** `HYPERPARAMETERS.md` ghi $\rho = 0{,}95$ cho Pha 1 (bài tĩnh), nhưng bảng tĩnh đã chạy ở $\rho = 0{,}4$ (mục 66, `configs/static.yaml`). Cần người quyết: giữ $0{,}4$ và sửa quyết định, hay chạy thêm ở $0{,}95$.
- **`TASKS.md`:** bỏ các dòng đã làm xong và thu gọn các dòng còn lại theo phần còn dở.

## 77. Cập nhật 2026-12-23: nhập ablation lần 2, soát tài liệu, hoàn thiện repo

- **Ablation lần 2 (nhánh `thành viên 1`):** `configs/ablation_v2.yaml`, chạy 2026-12-19, kết quả ở `results/ablation_v2/`. Lý do chạy thêm: lần 1 chỉ có 8 mạng không hòa nên không thể đạt ý nghĩa sau Holm với 7 phép so. Thiết kế cố định trước khi chạy: 42 mạng test có K ≥ 200, 4 phép so, 5 seed, 5 s. Kết quả: khởi tạo ấm giảm churn, `prefer_changed` giảm Gap, đột biến tập trung chưa thấy tác dụng rõ (`WIR_GA.md` mục 8). Dùng lại mạng test là ngoại lệ, ghi ở `LIMITATIONS.md` E20.
- **Lưu bản phân tích đầy đủ (I13):** chạy `scripts/analyze_results.py` cho thí nghiệm chính, độ nhạy, ablation, scalability; bảng ở `results/<thí nghiệm>/analysis_20261223_*/summary/`, hình ở `figures/<thí nghiệm>/`. Độ nhạy phải kèm `--algorithms` vì không chạy MILP từ đầu. Số khớp với các bảng đã có trong `BASELINE.md` và `WIR_GA.md`.
- **Báo cáo:** các phần bảng tĩnh, ablation, case study, so sánh với SOTA, độ phức tạp, giả định và hạn chế đã có trong bản LaTeX, nên xóa I8, I30, I32, I34–I37 khỏi `TASKS.md`; D26 (hạn nộp, phân công) đã qua nên cũng xóa.
- **Case study:** hình và JSON hiện có là của lần chạy lại 2026-12-09, nên số khác mục 68 (ví dụ Gap của WIR-GA 2,70% thay vì 2,50%, B3 2,79% thay vì 3,22%): GA dừng theo thời gian thật nên mỗi lần chạy cho kết quả hơi khác.
- **Tài liệu:** thêm `docs/methods/PIPELINES.md`, viết lại `README.md`, sửa các câu lạc hậu trong `PROJECT_ARCHITECTURE.md`, `DATA_LAYOUT.md`, `ALGORITHM_GUIDE.md`, `PATH_REPRESENTATION.md`.

## 78. Cập nhật 2026-12-23: viết lại lịch sử git trước khi công khai repo

- **Đã xóa khỏi mọi commit:** PDF paper và PDF đề bài (nay dẫn bằng DOI), slide cũ, `docs/project/WORKS.md`, email cá nhân; tên thành viên trong tài liệu đổi thành "thành viên 1–5" (số trùng số máy).
- **Mã commit đổi hết.** Các mã trong `configs/stats.yaml` (`fixed_in`), `run_meta.yaml` của kết quả, tài liệu và một test đã được đổi sang mã mới tương ứng, vì `scripts/analyze_results.py` cần chúng để biết lần chạy nào mới hơn. Số liệu trong `results/` không đổi.
- **Ai đang có bản clone cũ phải clone lại**, không push hay merge từ bản cũ, nếu không lịch sử cũ sẽ quay lại.
