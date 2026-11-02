# Nhật ký quyết định và việc cần làm tiếp

Ghi lại những gì đã chốt và những gì còn phải làm sau các phiên làm việc về mô hình hóa và chuyển dataset sang UAV. Cập nhật lần cuối: 2026-10-28 (chốt D2, thêm baseline B1 greedy và B3 GA từ đầu, sửa lỗi sau review — mục 7, sửa MILP — mục 8; B2 repair-only — mục 9; B4 MILP biết lời giải cũ — mục 10; luật đuổi của B2 và đính chính số đo — mục 11; tập đường theo tập con — mục 12; sửa lỗi B2/B4 — mục 13).

Tài liệu liên quan: `README.md` (phát biểu bài toán), `docs/datasets/` (mô tả dataset và cách chuyển), `docs/HYPERPARAMETERS.md` (siêu tham số), `docs/PROJECT_ARCHITECTURE.md` (kiến trúc code).

Quy ước trạng thái: **Chốt** = bạn đã đồng ý; **Đề xuất** = tôi đề xuất, chưa được duyệt; **Mở** = chưa quyết; **Chưa kiểm chứng** = còn cần đo hoặc đối chiếu.

## 1. Việc cần làm tiếp

### 1.1 Cần bạn quyết định hoặc duyệt trước

| # | Việc | Ghi chú |
|---|---|---|
| D1 | **Duyệt kế hoạch viết bộ đọc REPETITA** sinh 5 instance mỗi mạng | Bạn đã chọn "lập kế hoạch" trong Lavish; kế hoạch chi tiết (các bước, kiểm thử, rủi ro) tôi chưa gửi. Theo `CLAUDE.md`, thay đổi lớn cần duyệt kế hoạch trước khi code |
| D6 | **Các mục SNDlib còn mở** | (a) luồng không tự đi nổi thì loại hay cắt giá trị; (b) dùng dung lượng lắp sẵn và nhiều module hay chỉ module đầu; (c) có tôn trọng giới hạn hop (3 file) không |
| D7 | **Có cập nhật `docs/PROJECT_ARCHITECTURE.md` không** | Mục 7 vẫn ghi loader Topology Zoo "chờ kiểm tra", và sơ đồ luồng dữ liệu còn theo cách cũ (co demand, `target_util`) |

### 1.2 Việc cài đặt (sau khi D1 được duyệt)

| # | Việc | Ghi chú |
|---|---|---|
| I1 | Tải REPETITA vào `data/raw/`, ghi sha256 vào `MANIFEST.json` | Thêm nguồn vào `scripts/download_data.py`, ghim commit `9426854a948663a363b8afaad1417e95b188ec4d`, chỉ lấy thư mục `2016TopologyZooUCL_inverseCapacity` (khoảng 62 MB) |
| I2 | Loader REPETITA (`src/core/loaders/`) | Đọc `.graph` và `.demands`; bỏ nút ở tọa độ (0, 0); gộp hai cạnh có hướng thành một link vô hướng; xóa 9 mạng trống; bỏ luồng giữa hai mảnh; sinh 5 instance mỗi mạng |
| I3 | Hiệu chuẩn $\rho$ trong `uav.py` | **Đã làm 2026-10-25** (`min_max_utilization` trong `lp.py`, `calibrate_demands` trong `uav.py`, `rho` trong `configs/uav.yaml`, thay `target_util` và `max_demand_frac`; có test). Không có $\gamma$ (bỏ 2026-10-26): không còn cắt luồng, nên một luồng có thể lớn hơn một link và bị bỏ kèm phạt (đo trên 4 mạng thử: luồng lớn nhất / link trung vị $\le 0{,}39$). Áp dụng cho cả SNDlib và REPETITA khi có loader |
| I4 | Sửa `src/events/generator.py` | **Đã làm 2026-10-25** (xem mục 5). `uav_shutdown` chỉ chọn UAV trung chuyển và không phải điểm khớp; mạng không có UAV như vậy thì bỏ loại này; `link_failure` không chọn cạnh cầu; dừng sớm khi hết sự kiện an toàn. **Thêm 2026-10-25:** quy tắc chặn sự kiện làm mạng vô nghiệm và không nghẽn lại cạnh đã nghẽn (mục 2, "Sự kiện") |
| I5 | ~~Cận dưới LP và baseline MILP~~ | **Đã làm 2026-10-27.** LP đã có từ trước (`core/lp.py`). MILP path-indexed đã cài (`src/algorithms/milp.py`): dùng Yen K=10 đường, solver HiGHS qua `scipy.optimize.milp`, solve-from-scratch. Config: `configs/milp.yaml`. Test: `tests/test_milp.py` (7 tests). Đã chọn path-based (quyết định D2 mặc định K=10 có thể điều chỉnh trong config). |
| I9 | ~~Baseline B1 greedy, B3 GA từ đầu, tập đường chung~~ | **Đã làm 2026-10-27** (mục 6): `core/candidates.py`, `algorithms/base.py`, `greedy.py`, `ga_scratch.py`; MILP chuyển sang tập đường chung và trả `SolveResult`. Còn lại: B2 repair-only, B4 MILP biết lời giải cũ, sửa MILP (mục 6, "Chưa làm") |
| I10 | ~~Baseline B2 repair-only~~ | **Đã làm 2026-10-28** (mục 9): `algorithms/repair.py`, `evaluate.path_validity`, `greedy_route(base=...)`. Còn lại: B4 MILP biết lời giải cũ |
| I11 | ~~Baseline B4 MILP biết lời giải cũ (V11)~~ | **Đã làm 2026-10-28** (mục 10): `algorithms/milp_old.py`, `milp.solve_model`, `repair.keep_old`. Còn lại: warm start thật (`highspy`) nếu bạn duyệt thêm thư viện |
| I6 | Cập nhật `configs/*.yaml` | Thêm $\rho$, nguồn dữ liệu, các ma trận lưu lượng; không hard-code (theo `CLAUDE.md`) |
| I7 | Kiểm thử `pytest` | Bộ đọc (Abilene), bỏ nút (0, 0), gộp cạnh có hướng, bỏ luồng giữa các mảnh, tên 5 instance, hiệu chuẩn $\rho$ đúng sai số cho phép, sự kiện không tắt nguồn/đích và không cắt đứt mạng |
| I8 | Viết giả định vào báo cáo (U7) | Danh sách 10 giả định ở `docs/DATASETS_TO_UAV.md` mục 9 |

### 1.3 Thí nghiệm và kiểm chứng còn thiếu

| # | Việc | Vì sao |
|---|---|---|
| V1 | Thử nhỏ để chốt các mức $\rho$ trên 5–6 mạng đại diện | Mới có số đo trên 4 mạng SNDlib, một seed, MILP giới hạn 20 giây, 20 lộ trình mỗi luồng. Chưa chạy trên dữ liệu REPETITA |
| V2 | Chạy lại các thí nghiệm trên mạng `brain` (14.311 luồng) | Chưa chạy vì sinh danh sách đường quá chậm |
| V3 | Kiểm tra độ nhạy hệ số phạt bỏ luồng ($10\times\to100\times$) | Chưa chạy |
| V4 | Đo số sự kiện thực hiện được khi chỉ yêu cầu các đầu cuối liên thông | Mới đo khi yêu cầu mọi nút liên thông |
| V5 | Đo sự thay đổi số cầu và nút lá sau khi bỏ nút (0, 0) | Chưa đo |
| V6 | Đối chiếu sha256 các file SNDlib với bản chính thức | Hiện lấy từ bản sao GitHub vì trang chính thức lỗi chứng chỉ |
| V7 | Hiểu vì sao hai thư mục `inverseCapacity` và `unary` có ma trận lưu lượng khác nhau | Đã so sánh 260 mạng / 1300 instance: cùng topology, dung lượng, cặp (nguồn, đích), mức tải và độ lệch $d_k$; chỉ khác giá trị $d_k$ (tương quan 0,40). Hai bộ tương đương về độ khó nên giữ `inverseCapacity` (chọn ban đầu theo README); dùng cả hai chỉ làm gấp đôi instance mà không thêm mạng mới. Chưa rõ cách REPETITA sinh lưu lượng cho từng bộ |
| V8 | Xác nhận đơn vị của `bw` và `delay` trong REPETITA | Hiện chỉ là suy luận |
| V9 | Giấy phép phần dữ liệu REPETITA bổ sung | Chưa có giấy phép riêng trong kho; có thể hỏi tác giả nếu cần đăng lại dữ liệu đã chỉnh sửa |
| V10 | Thí nghiệm riêng về "UAV tự ngắt" nếu cần thêm bằng chứng | Hiện chỉ 5/26 mạng SNDlib thử được loại sự kiện này và không mạng REPETITA nào. Cách chia đầu cuối / trung chuyển bằng $\tau$ đã bị bỏ, có thể xét lại nếu cần |
| V11 | Thí nghiệm warm start cho MILP và MILP có $\lambda>0$ | Là đối thủ trực tiếp của ý tưởng "giữ lời giải cũ rồi sửa"; chưa thử |

### 1.4 Lưu ý cho phần thống kê

- 5 instance của cùng một mạng chung bản đồ nên **không độc lập**. Kiểm định phải ghép cặp trên từng mạng hoặc gom theo mạng.
- Tổng số lần chạy = số instance × số seed sự kiện × số mức độ nặng nhẹ; khi chạy thử cần chọn tập con mạng.
- Kết quả "UAV tự ngắt" phải báo cáo tách theo loại sự kiện, vì các mạng khác nhau có tập loại sự kiện khác nhau.

## 2. Quyết định đã chốt (2026-10-24)

### Bài toán và mô hình

| Quyết định | Lý do ngắn |
|---|---|
| Bài toán nhiều luồng, mỗi luồng có nguồn và đích riêng, **không tách luồng** | Khớp SNDlib (`SINGLE_PATH`) và bài toán động của Lamothe et al. |
| LP làm cận dưới; MILP làm baseline (U8) | Đo được chất lượng lời giải so với cận; MILP giải tối ưu trong vài giây ở cấu hình hiện tại |
| Ghi rõ giả định trong báo cáo (U7) | Nhiều lựa chọn là của nhóm, không có nguồn |

### Chuyển dataset

| Quyết định | Lý do ngắn |
|---|---|
| Thêm siêu tham số $\rho$ (mức tải), thay `target_util` và `max_demand_frac` (U1) | Luồng điển hình chỉ bằng khoảng 0,6% link nên ràng buộc không tách luồng gần như vô nghĩa; 8/26 mạng tầm thường ở `target_util` 0,3 |
| **Bỏ hẳn $\gamma$ (cỡ luồng) (2026-10-26)**: chỉ giữ $\rho$; không có quy tắc nén/giãn luồng (dạng $d^p$), không đo hay ghi $\gamma$ khi chạy. Thay quyết định 2026-10-24 (cả hai là siêu tham số) | (1) Nhân luồng để đạt $\rho$ làm $\gamma = c\cdot\rho$ ($c$ là hằng số của instance), nên hai tham số không độc lập; muốn tách phải thêm quy tắc nén/giãn phức tạp, không có nguồn, và không điều khiển được mọi mạng (`pioro40` gần như không đổi theo $p$). (2) REPETITA chỉ co lưu lượng theo mức tải ([Gay et al.](https://arxiv.org/pdf/1710.08665)). Các bộ sinh unsplittable flow độc lập hai thứ vì tự sinh luồng từ dưới lên, chặn cỡ luồng bằng $\hat D_{\max}$ rồi xếp đến khi đầy ([Lamothe et al.](https://arxiv.org/pdf/2303.15558)); ta dùng dữ liệu thật nên không đi hướng đó. Không paper nào tìm được đặt cả hai rồi gỡ sự phụ thuộc. (3) Đo thử 4 mạng SNDlib ở $\rho = 0{,}95$: luồng lớn nhất bằng $0{,}33$–$0{,}43$ link trung vị ở 3/4 mạng; REPETITA ($\rho = 0{,}9$) có trung vị khoảng $0{,}27$; ở $\rho = 0{,}4$ ước tính (chưa đo) khoảng $0{,}12$. Hệ quả cần ghi trong báo cáo: quét $\rho$ cũng làm luồng lớn nhất to hơn nên không tách riêng được hai tác động; luồng lớn hơn mọi link bị bỏ và chịu phạt. Các file CSV cũ trong `results/` vẫn có cột `gamma` (không sửa) |
| Topology Zoo lấy qua **REPETITA**, thư mục `inverseCapacity` | Có sẵn dung lượng và lưu lượng đã công bố nên ít phải tự đặt |
| Chỉ bỏ nút ở tọa độ (0, 0), **không thêm bộ lọc nào khác** | (0, 0) là chỗ giữ chỗ cho "chưa biết vị trí"; giữ nó làm link thật ngắn đi trung vị 5,4 lần. Không giữ riêng mảnh lớn nhất, không loại mạng nhỏ |
| Chiếu tọa độ bằng **azimuthal equidistant** thay cho equirectangular (2026-10-26) | Chi phí tỉ lệ $d^2$ nên cần độ dài link đúng. Đo trên 244 mạng REPETITA: sai lệch trung vị 1,2% xuống 0,0%; mạng sai lệch >5% từ 19 xuống 6. Chi tiết và Phụ lục A: `DATASETS_TO_UAV.md` |
| Xóa 9 mạng mà mọi nút ở (0, 0) | Không còn nút nào. Còn 251 mạng |
| R1-a: giữ mọi nút; luồng giữa hai mảnh không nối nhau không đưa vào bài toán | Luồng không có đường thì thuật toán nào cũng không giải được |
| R2-a: dùng cả 5 ma trận lưu lượng; mỗi (mạng, ma trận) là một instance riêng | Năm ma trận khác nhau thật (tương quan trung vị 0,42); hỗ trợ yêu cầu 20–30 lần chạy |
| R3-a: giữ mô hình vô hướng, dung lượng một chiều làm dung lượng chung | Không đổi mô hình bài toán; hệ số nhân bị triệt tiêu nhờ hiệu chuẩn theo $\rho$. Đã kiểm tra 2026-10-26: hai chiều có `bw` bằng nhau ở 11.645/11.645 link; xác nhận lại lựa chọn này (dùng chung dung lượng cho hai chiều) |
| R4-a: giữ nguyên nút trùng vị trí | Không thêm bước chỉnh sửa; hệ quả: 89/251 mạng có link gần miễn phí (phép chiếu mới; nguyên nhân là tọa độ chỉ chính xác đến mức thành phố) |

### Sự kiện

| Quyết định | Lý do ngắn |
|---|---|
| Sự kiện **không bao giờ** làm chết nguồn hoặc đích của luồng (U3) | Luồng mất đầu mút thì thuật toán nào cũng không cứu được, chỉ gây nhiễu so sánh |
| Câu 3, phương án B: chỉ mạng có UAV chỉ trung chuyển mới bật `uav_shutdown`; mạng khác giữ nguyên | Không đổi dữ liệu, không có tham số $\tau$ mới. Cái giá: chỉ 5/26 mạng SNDlib và không mạng REPETITA nào thử được loại sự kiện này |
| Sự kiện không cắt đứt mạng; số sự kiện thích ứng theo mạng (U4) | Mạng Zoo rất thưa: sau 10 sự kiện ngẫu nhiên trung vị 55% số cặp nút mất liên thông (SNDlib: 6%) |
| **Quy tắc chặn** (2026-10-25): sự kiện làm LP phải bỏ thêm luồng hoặc quá tải thêm thì bị từ chối và bốc lại; kịch bản ngắn được **giữ và báo cáo số sự kiện thực tế** | Đo: không có quy tắc, mức đầy $z^\star$ trung vị sau 10 sự kiện là $1{,}8$ đến $308$ (>1 nghĩa là phải bỏ luồng) nên gap mất nghĩa. Với quy tắc, mọi $G_t$ chở được hết lưu lượng khi cho tách luồng |
| `congestion` không nghẽn lại cạnh đã nghẽn (2026-10-25) | Tránh $\beta$ nhân dồn (đo: một cạnh còn 32% dung lượng sau hai lần nghẽn) |
| Các mức $\rho$ quét $\{0{,}4;\,0{,}6;\,0{,}8\}$, **mức chính của thí nghiệm động $\rho = 0{,}4$**; $\rho = 0{,}95$ chỉ cho Pha 1 (2026-10-25) | Ở $\rho = 0{,}6$ mạng thưa như `abilene` chịu được chừng 1 sự kiện (khi chưa có quy tắc chặn); $0{,}4$ cho kịch bản đủ dài để thấy lợi ích của việc sửa lời giải cũ |
| $\rho$ cố định cho mỗi instance, áp dụng một lần lúc dựng instance, thuật toán không đổi nó (2026-10-25) | $\rho$ chỉ là nhãn "độ chật lúc đầu" |

### Không làm

| Mục | Ghi chú |
|---|---|
| U2: lập lại danh sách đường sau sự cố | Chưa cần; biểu diễn đường đi chưa chốt (D2) |
| U6: sự kiện hư hại một phần theo UAV | Chưa cần |
| Cách chia đầu cuối / trung chuyển bằng $\tau$ | Đã thay bằng phương án B |

### Biểu diễn đường đi (2026-10-27)

| Quyết định | Lý do ngắn |
|---|---|
| **D2 chốt: biểu diễn theo danh sách đường.** Tập đường ứng viên của mỗi luồng = Yen $K=10$ cheapest trên mạng còn dùng được (sinh lại sau mỗi sự kiện, tính vào runtime), **cộng đường cũ của luồng nếu nó còn hợp lệ mà Yen chưa liệt kê**. Mọi thuật toán (MILP, greedy, GA, và các thuật toán sau) chọn trong đúng tập này | Theo `CLAUDE.md`: nếu chọn Yen thì mọi thuật toán phải chọn trong cùng tập đường. Chèn đường cũ để lời giải cũ luôn biểu diễn được (nếu không, thuật toán sửa lời giải cũ và churn không tính đúng). Mô hình theo cạnh bị loại vì MILP và GA khi đó khác hẳn nhau về không gian tìm kiếm |
| Tập đường chỉ phụ thuộc `(network, demands, old_solution)`, không phụ thuộc thuật toán; thuật toán giải từ đầu cũng nhận tập có đường cũ (chỉ không ưu tiên nó) | Cùng tập thì so sánh công bằng |
| Tập đường có thể dựng cho **một tập con** luồng (2026-10-28): thuật toán chỉ định tuyến một phần luồng (B2, B4-fix) chỉ chạy Yen cho phần đó | Đường của một luồng không phụ thuộc luồng khác, nên các đường dựng ra giống hệt bản đầy đủ: quy tắc "mọi thuật toán chọn trong cùng tập đường" vẫn giữ. Thuật toán có thể định tuyến mọi luồng thì từ chối tập con. Chi tiết mục 12 |

Hệ quả cần ghi trong báo cáo: $K=10$ là giới hạn của biểu diễn, nên "tối ưu" của MILP là tối ưu trong tập này, không phải tối ưu thật; ở mạng đông $K=10$ chưa đủ (số đo cũ, mục 3). Số $K$ nằm ở `configs/candidates.yaml`, quét được để làm độ nhạy.

## 3. Tóm tắt phát hiện số liệu (làm căn cứ)

Tất cả đo bằng code của repo hoặc script thử nghiệm ngoài repo, thường với một seed. Chi tiết và giới hạn: `docs/HYPERPARAMETERS.md` mục 6–7 và `docs/DATASETS_TO_UAV.md` mục 8–9.

- Dữ liệu thô SNDlib không dùng thẳng được: chỉ 6/25 mạng (trừ `brain`) chở được hết lưu lượng; 15/26 mạng có luồng lớn hơn link lớn nhất.
- Ở `target_util` 0,3, MILP giải tối ưu 17/17 mạng cần tối ưu trong tối đa 3,4 giây; khoảng cách so với cận LP từ 0% đến 1,6%. Ở tải cao (0,8–0,95) MILP bắt đầu hết giờ, nhưng lời giải vẫn sát cận LP (tối đa 1,14% ở 4 mạng thử).
- Topology Zoo mỏng manh hơn SNDlib: trung vị 22,7% nút là lá và 28,6% cạnh là cầu (bản TopoHub).
- Sau 10 sự kiện mức vừa ở SNDlib, trung vị 23,6% luồng còn liên thông nhưng hết 10 lộ trình lập từ đầu; sinh danh sách Yen cho `ta2` mất 8–9,5 giây, trong khi LP chỉ 0,3 giây.

## 4. Trạng thái các công cụ

- Phiên Lavish đã được bạn kết thúc; không mở lại trừ khi bạn yêu cầu. Các trang nằm trong `.lavish/` (chưa nằm trong `.gitignore`).
- Mã thử nghiệm dùng cho các số đo nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`. Nếu cần tái lập, phải đưa chúng vào `scripts/` theo quy ước của dự án.

## 5. Cập nhật 2026-10-25: bộ sinh sự kiện theo tải LP

Đã chốt với bạn và đã cài đặt (chi tiết: `docs/events/EVENTS_GENERATION.md`, `docs/events/EVENTS.md`):

- Cả ba loại sự kiện chọn đối tượng theo **tải của LP tham chiếu** (cho phép tách luồng, không thuộc thuật toán nào được so sánh), không còn dùng đường rẻ nhất: đứt cạnh theo khối lượng qua cạnh; nghẽn theo độ đầy; tự ngắt theo khối lượng đi qua UAV trung chuyển.
- Lọc an toàn trước, lấy top (`flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac`, cùng 0,25) sau, rồi bốc đều trong top. An toàn = số thành phần liên thông không tăng (bao luôn quy tắc "không đứt cầu" và "không tắt điểm khớp").
- Loại đã bốc không làm được thì thử loại kế tiếp **cho cùng lượt**; chỉ dừng sớm khi không loại nào làm được. File ghi cả loại đã bốc và loại thực sự xảy ra.
- LP có hai van xả (bỏ luồng, quá tải) với đúng hệ số phạt của `evaluate`, nên luôn giải được và là cận dưới thật sự của `objective`.
- Kịch bản sinh một lần, lưu `data/scenarios/<dataset>/<instance>/<mức>_seed<k>.json`, không ghi đè; mọi thuật toán đọc cùng file.
- "Bước" $t$ là số thứ tự sự kiện; sự kiện đến sau khi thuật toán trả lời xong ở lượt trước (giả định, cần ghi vào báo cáo).

Còn mở: (a) bộ sinh mới chạy ở cấu hình dữ liệu hiện tại, mức vừa và nặng làm gần nửa lưu lượng không chở nổi sau 10 sự kiện, cần chỉnh độ nặng cùng với hiệu chuẩn $\rho$; (b) kịch bản cho REPETITA chờ loader; (c) `--n-seeds` chưa có giá trị chốt.

## 6. Cập nhật 2026-10-27: tập đường chung, B1 greedy, B3 GA từ đầu

**Đã làm** (50 test qua):

- `core/candidates.py` + `configs/candidates.yaml`: tập đường chung (quyết định D2 ở mục 2). `evaluate.py` đổi tên hàm nội bộ `_valid` thành `is_valid_path` (công khai) để tập đường dùng lại, không viết lại logic.
- `algorithms/base.py`: `SolveResult` (solution, runtime gồm thời gian dựng tập đường, status, trace anytime, n_evals, meta). Mọi thuật toán trả kiểu này; MILP đã chuyển theo (`k_paths` chuyển từ `milp.yaml` sang `candidates.yaml`; test MILP đọc `.solution`).
- **B1** `greedy.py`: luồng giảm dần theo $d_k$, đường rẻ nhất còn chỗ, không có thì bỏ.
- **B3** `ga_scratch.py`: GA từ đầu trên tập đường chung, fitness là `objective` của `evaluate`, ngân sách theo số lần fitness hoặc thời gian. Quần thể đầu có kèm lời giải greedy (`seed_greedy: true`, tắt được để làm ablation).

**Giả định tôi tự đặt (cần bạn xác nhận):** (1) GA seed bằng greedy: vẫn là "từ đầu" vì greedy không dùng lời giải cũ, và đảm bảo GA không tệ hơn B1; (2) số liệu mặc định GA (`pop_size 50`, `max_evals 5000`, `mutation_genes 2`, ...) chỉ là giá trị khởi đầu, chưa chỉnh; (3) greedy dùng biên `fit_tol` $10^{-9}$ nên từ chối luồng vừa khít dung lượng; (4) GA tự cài bằng NumPy, không thêm DEAP.

**Số đo thử, chạy trước khi sửa lỗi ở mục 7 (cột GA chưa có luật Deb; một seed, SNDlib, tập đường chung $K=10$, GA 60 giây hoặc 5000 lần fitness, MILP 30 giây; gap so với cận LP, "bỏ" là số luồng bị bỏ):**

| $
ho$ | Mạng ($K$ luồng) | Greedy | GA từ đầu | MILP |
|---|---|---|---|---|
| 0,4 | abilene (132) | 0%, bỏ 0 | 0%, bỏ 0 | 0%, tối ưu |
| 0,4 | germany50 (662) | 60,5%, bỏ 21 | 2,4%, bỏ 0 | 0,02%, tối ưu |
| 0,4 | ta2 (1869) | 450,7%, bỏ 522 | 368,7%, bỏ 481 | 0,90%, tối ưu |
| 0,8 | abilene | 163,8%, bỏ 48 | 10,5%, bỏ 0 | 0,26%, tối ưu |
| 0,8 | germany50 | 445,5%, bỏ 175 | 321,3%, bỏ 123 | 27,8%, hết giờ, bỏ 4 |
| 0,8 | ta2 | 591,4%, bỏ 1029 | 591,4%, bỏ 1029 | 434,2%, hết giờ, bỏ 500 |

Nhận xét (chỉ từ phép đo này, chưa kiểm định thống kê): greedy rẻ-nhất-trước bỏ rất nhiều luồng khi mạng đông; GA với ngân sách hiện tại cải thiện tốt trên mạng nhỏ nhưng gần như không nhúc nhích ở $K$ lớn (mỗi lần fitness tốn $O(K)$ nên 5000 lần là quá ít; ta2 đã hết 60 giây trước khi hết số lần fitness). Ngân sách và toán tử GA cần chỉnh trước khi so sánh với WIR-GA. MILP ở $\rho=0{,}8$ mạng lớn cũng yếu (có thể do $K=10$ và hết giờ).

**Chưa làm** (chờ duyệt): (B2 đã làm ở mục 9, B4 ở mục 10). (Phần "sửa MILP" và "dung sai overload" nêu trước đây: MILP đã sửa ở mục 8; `evaluate` giữ nguyên.) `CLAUDE.md` mục 3 vẫn ghi "Biểu diễn đường đi: chưa chốt" và "Baseline Pha 1: chưa chốt"; file này của bạn nên tôi không sửa.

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

**Lựa chọn của tôi, cần bạn xác nhận:** R1 dùng luật Deb thay vì tăng `overload_penalty` (tăng hệ số phạt sẽ đổi định nghĩa objective).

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

So với trước khi sửa: germany50 $\rho=0{,}8$ bỏ 8 luồng (trước đó bỏ 4 nhưng quá tải $0{,}19$, tức không hợp lệ); ta2 $\rho=0{,}8$ bỏ 373 luồng và hợp lệ (trước đó bỏ 500 trong 20 giây và quá tải). Bảng ở mục 6 chạy trước các sửa này.

**Chưa làm:** nếu MILP có nghiệm nhưng tệ hơn greedy (hết giờ sớm) thì vẫn trả nghiệm MILP, chưa chọn "tốt hơn trong hai" (đề xuất nếu bạn muốn MILP không bao giờ tệ hơn B1).

## 9. Cập nhật 2026-10-28: B2 repair-only

**Đã làm** (69 test qua): `algorithms/repair.py` cùng hai thay đổi nhỏ để dùng lại mã: `evaluate.path_validity` (kiểm đường hợp lệ cho cả danh sách) và tham số `base` của `greedy_route` (đường giữ nguyên, trừ vào dung lượng trước).

**Quy tắc sửa** (chi tiết: `PROJECT_ARCHITECTURE.md` mục 3): giữ đường cũ còn hợp lệ; cạnh vượt dung lượng thì đuổi luồng lớn nhất trên cạnh đó cho tới khi vừa; định tuyến lại luồng chưa có đường bằng luật greedy; không vừa thì bỏ. Không có lời giải cũ thì bằng B1.

**Lựa chọn của tôi, cần bạn xác nhận:**
1. Đuổi **luồng lớn nhất** trước (giải phóng nhiều chỗ nhất bằng ít luồng bị đổi nhất, vì churn đếm số luồng chứ không đếm lưu lượng). Đổi lại, luồng lớn đắt hơn khi đi đường vòng; chưa so với cách đuổi luồng đắt nhất hoặc nhỏ nhất.
2. Luồng đã bị bỏ ở bước trước được thử định tuyến lại (nếu bỏ thì mãi mãi bỏ thì B2 yếu một cách giả tạo).
3. B2 không thay đổi đường của luồng còn hợp lệ ngay cả khi có đường rẻ hơn (không tối ưu chi phí, chỉ sửa).
4. Không có `repair.yaml`: tham số duy nhất `fit_tol` dùng chung với greedy.

> **Đính chính 2026-10-28 (mục 11):** bảng dưới đây đã chạy lại. Bản trước dùng script đo bị lệch chỉ số (bỏ mất sự kiện đầu, ghép mạng $G_{t+1}$ với cận LP và nhãn sự kiện của $G_t$), nên các số cũ không dùng được.

**Số đo thử** (một seed, SNDlib germany50, $\rho=0{,}4$, mức vừa, K = 662 luồng, tập đường chung $K=10$, $\lambda=0$; lời giải đầu là MILP, rồi B2 đi theo chuỗi sự kiện của chính nó; ở mỗi sự kiện chạy cả greedy và MILP từ đầu trên cùng tập đường; gap so với cận LP của đúng mạng đó):

| Sự kiện | B2: gap, bỏ, churn | Greedy: gap, bỏ, churn | MILP: gap, bỏ, churn |
|---|---|---|---|
| 1 đứt cạnh | 2,9%, 1, 223 | 5,8%, 2, 258 | 0,00%, 0, 247 |
| 2 đứt cạnh | 25,8%, 11, 167 | 26,9%, 11, 219 | 0,00%, 0, 191 |
| 6 nghẽn | 1,9%, 0, 0 | 0,7%, 0, 102 | 0,01%, 0, 87 |
| 7 nghẽn | 52,0%, 1, 8 | 15,2%, 7, 159 | 0,01%, 0, 112 |
| 9 đứt cạnh | 101,3%, 68, 192 | 127,2%, 87, 286 | 89,6%, 55, 273 |

Thời gian phần thuật toán: B2 và greedy $\le 0{,}02$ s; MILP $0{,}8$–$6{,}8$ s; dựng tập đường $3{,}9$–$5{,}9$ s (chiếm gần hết thời gian của B2 và greedy).

Nhận xét (một chuỗi sự kiện, chưa kiểm định thống kê): B2 đổi ít đường hơn rõ rệt (sự kiện 6: 0 so với 87–102; sự kiện 7: 8 so với 112–159) và gần như không tốn thời gian, nhưng gap cao hơn MILP khi phải bỏ luồng: B2 không dời được luồng đang giữ đường để nhường chỗ, nên phải bỏ luồng mà MILP không cần bỏ (sự kiện 2, 7). Ở sự kiện 9 mọi thuật toán đều bỏ hàng chục luồng; nguyên nhân chưa được tách, có thể do tập đường $K=10$, do ràng buộc không tách luồng (LP tách được), hoặc do thuật toán; chưa kiểm tra.

**Chưa làm:** (B4 đã làm ở mục 10); chỉnh ngân sách GA; `src/experiments/`.

## 10. Cập nhật 2026-10-28: B4 MILP biết lời giải cũ

**Đã làm** (82 test qua). `algorithms/milp_old.py` với hai chế độ, dựng trên `milp.solve_model` (tách từ `milp.solve`, hành vi MILP gốc không đổi) và `repair.keep_old` (tách từ `repair`):

- `fix`: giữ đường cũ còn hợp lệ và vừa dung lượng, chỉ giải MILP cho các luồng chưa có đường.
- `churn`: giải lại tất cả, mục tiêu có thêm $\lambda\cdot$churn ($\lambda$ = `params.lam`).

**Lựa chọn của tôi, cần bạn xác nhận:**
1. Làm **cả hai** phương án (a) giải lại luồng bị ảnh hưởng và (b) thêm $\lambda\cdot$churn, vì V11 nêu cả hai và chúng trả lời hai câu hỏi khác nhau (b là đối thủ khi $\lambda>0$ trong mục tiêu, a là đối thủ về tốc độ).
2. Không có warm start thật (`scipy.milp` không hỗ trợ; `highspy` là thư viện mới, chưa thêm). Thay bằng: lời giải B2 làm điểm xuất phát, trả lời giải **tốt hơn** giữa MILP và B2. Hệ quả: B4 không bao giờ tệ hơn B2 (theo `objective` có $\lambda$), kể cả khi MILP hết giờ với nghiệm kém. Nếu muốn B4 "thuần" thì bỏ bước chọn này.
3. Chế độ `fix` chỉ tối ưu luồng chưa có đường, **không dời** luồng đang giữ đường hợp lệ; vì vậy cải thiện so với B2 chỉ nhờ xếp tối ưu thay vì greedy. Có thể mở rộng "vùng lân cận" (thả thêm luồng dùng chung cạnh với luồng hỏng), chưa làm.
4. Cách tính churn trong MILP đúng với `evaluate`: đổi sang đường khác hoặc bị bỏ tính 1; luồng đã bị bỏ mà vẫn bỏ không tính; luồng có đường cũ hỏng luôn tính 1 (hằng số).
5. $\lambda$ đặt qua `params.lam`, không có tham số riêng. $\lambda=0$ thì chế độ `churn` bằng MILP từ đầu.

> **Đính chính 2026-10-28 (mục 11):** bảng dưới đây đã chạy lại. Bản trước dùng script đo bị lệch chỉ số (bỏ mất sự kiện đầu, ghép mạng $G_{t+1}$ với cận LP và nhãn sự kiện của $G_t$), nên các số cũ không dùng được.

**Số đo thử** (một seed, germany50, $\rho=0{,}4$, mức vừa, K = 662, tập đường chung $K=10$, $\lambda = 0{,}707$ = nửa cost trung bình một luồng của lời giải đầu; B4-fix đi theo chuỗi sự kiện của chính nó, ở mỗi sự kiện chạy cả bốn thuật toán từ cùng điểm; "mục tiêu/LB" là `objective` có $\lambda\cdot$churn chia cho cận dưới LP của đúng mạng đó, nên không nhỏ hơn 1; MILP 30 giây tổng):

| Sự kiện | B2 | B4-fix | B4-churn | MILP từ đầu |
|---|---|---|---|---|
| 2 đứt cạnh | 1,367; bỏ 11; churn 179 | 1,111; bỏ 0; churn 179 | 1,111; bỏ 0; churn 179 | 1,121; bỏ 0; churn 198 |
| 6 nghẽn | 1,010; bỏ 0; churn 0 | 1,010; bỏ 0; churn 0 | 1,010; bỏ 0; churn 0 | 1,039; bỏ 0; churn 72 |
| 7 nghẽn | 1,080; bỏ 1; churn 6 | 1,030; bỏ 0; churn 6 | 1,020; bỏ 0; churn 26 | 1,051; bỏ 0; churn 95 |
| 8 đứt cạnh | 1,119; bỏ 4; churn 66 | 1,070; bỏ 1; churn 66 | 1,048; bỏ 0; churn 79 | 1,091; bỏ 0; churn 186 |
| 10 nghẽn | 2,043; bỏ 50; churn 10 | 1,956; bỏ 36; churn 24 | 1,903; bỏ 43; churn 34 | 1,947; bỏ 56; churn 180 |

Thời gian phần thuật toán: B2 $\approx 0$; B4-fix $0$–$0{,}3$ s; B4-churn $0{,}3$–$5{,}0$ s; MILP từ đầu $0{,}3$–$2{,}0$ s. Dựng tập đường $4$–$6$ s cho mọi thuật toán.

Nhận xét (một chuỗi sự kiện, chưa kiểm định thống kê): (i) khi sự kiện không làm hỏng gì thêm (sự kiện 6), B2 và B4 giữ nguyên lời giải, churn bằng 0, trong khi MILP từ đầu đổi 72 đường mà mục tiêu còn cao hơn; (ii) B4-fix tốt hơn B2 rõ rệt khi có nhiều luồng cần xếp lại (sự kiện 2: 1,367 xuống 1,111 vì xếp tối ưu thay vì greedy, không bỏ luồng nào) với cùng churn và chỉ tốn tới 0,3 s; (iii) B4-churn cho mục tiêu thấp nhất ở mọi sự kiện, đổi thêm một ít đường so với B4-fix (sự kiện 7: 26 so với 6) và luôn ít hơn nhiều so với MILP từ đầu; (iv) B4-churn chậm nhất khi mạng đã yếu (5,0 s ở sự kiện 10). Đây là đối thủ mà WIR-GA phải vượt.

**Chưa làm:** warm start thật; mở rộng vùng lân cận của `fix`; chỉnh ngân sách GA; `src/experiments/`; thuật toán đề xuất WIR-GA.

## 11. Cập nhật 2026-10-28: luật đuổi của B2, gia cố, đính chính số đo

**Gia cố (theo review B2/B4):**
1. Ngưỡng đuổi luồng của B2 là **chính dung lượng** (thứ `evaluate` kiểm tra), không còn là `u·(1 − fit_tol)`; biên `fit_tol` chỉ dùng khi đặt luồng mới. Lời giải cũ hợp lệ nằm sát dung lượng không bao giờ bị đuổi oan (test `test_feasible_old_solution_on_capacity_margin_is_not_evicted`). Tải được cộng theo thứ tự luồng như `evaluate`, nên kết quả so ngưỡng khớp từng bit với `evaluate`.
2. Vòng lặp đuổi dừng khi cạnh không còn luồng (chỉ còn sai số làm tròn), tránh gọi `min()` trên tập rỗng.

**Luật đuổi (`evict_rule`, `configs/repair.yaml`).** Bốn luật, cài trong `repair.evict_overloaded`: `largest` (luồng lớn nhất), `smallest_sufficient` (luồng nhỏ nhất mà riêng nó đủ gỡ phần vượt, không có thì lớn nhất), `most_edges` (luồng đi qua nhiều cạnh quá tải nhất, rồi lớn nhất), `most_edges_sufficient` (nhiều cạnh quá tải nhất, rồi như `smallest_sufficient`).

Đo bằng `scripts/compare_evict_rules.py`, kết quả thô `results/evict_rules_20261028_100825.csv`: 6 mạng SNDlib (abilene, polska, geant, nobel-eu, france, germany50), $\rho=0{,}4$, 3 mức, 5 seed (germany50: 3), tổng 84 kịch bản, 631 sự kiện mỗi luật; mỗi luật đi theo chuỗi của chính nó từ cùng lời giải MILP; so theo cặp trên trung bình "mục tiêu/LB" của từng kịch bản ($\lambda=0$), kiểm định Wilcoxon so với `largest`:

| Luật | Trung bình mục tiêu/LB | Trung vị | Tổng luồng bỏ | Tổng churn | Tốt hơn / kém hơn / bằng `largest` | p |
|---|---|---|---|---|---|---|
| `largest` | 1,824 | 1,299 | 9138 | 30705 | | |
| `smallest_sufficient` | 1,804 | 1,374 | 9509 | 30652 | 36 / 32 / 16 | 0,93 |
| `most_edges` | 1,818 | 1,324 | 9458 | 30660 | 15 / 16 / 53 | 0,42 |
| `most_edges_sufficient` | 1,794 | 1,378 | 9768 | 30727 | 35 / 33 / 16 | 0,76 |

**Kết luận: giữ `largest`.** Không luật nào khác biệt có ý nghĩa thống kê ($p \ge 0{,}42$), số kịch bản tốt hơn và kém hơn gần cân bằng. Hai luật "sufficient" có trung bình thấp hơn khoảng 1–2% nhưng trung vị cao hơn và bỏ nhiều luồng hơn (thêm 370–630 luồng); `largest` có trung vị tốt nhất và bỏ ít luồng nhất. Churn gần như bằng nhau (chênh dưới 0,3%) vì churn chủ yếu do luồng có đường bị hỏng, không do bước đuổi. Các luật khác giữ lại làm tùy chọn cho ablation. B4 chế độ `fix` dùng cùng luật.

**Đính chính số đo.** Các script đo tạm (ngoài repo) dùng cho bảng ở mục 9, mục 10 và bản so luật đầu tiên đã viết `replay(...)[1:]`, trong khi `replay` vốn trả về $G_1..G_T$ (không có $G_0$): bỏ mất sự kiện đầu, ghép mạng $G_{t+1}$ với cận LP và nhãn của $G_t$. Đã chạy lại và thay bảng ở mục 9 và 10; kết luận định tính về B2 không đổi, kết luận về B4 thay đổi: B4-fix tốt hơn B2 rõ rệt (trước ghi "gần như trùng B2"), B4-churn chậm nhất 5,0 s (trước ghi 17,9 s). Code trong repo (`compare_evict_rules.py`, `measure_rho_events.py`, các test) dùng `replay` đúng. So luật đuổi lấy từ bản chạy bằng script trong repo.

**Thêm:** `core/candidates.add_old_paths` (bước chèn đường cũ tách khỏi `build_candidates`, để tính Yen một lần rồi chèn nhiều lời giải cũ; có test so với `build_candidates`). 89 test qua.

**Còn lại từ review B2/B4:** đã làm ở mục 12.

## 12. Cập nhật 2026-10-28: tập đường theo tập con, B4-fix gọi `keep_old` một lần

**Đã làm** (93 test qua):

1. `build_candidates(..., subset=...)` chỉ chạy Yen cho các luồng trong tập con; `CandidateSet` có thêm `subset` và `covers(ids)`. `add_old_paths` chỉ chèn đường cũ cho luồng trong tập con, và kiểm tra hợp lệ một lần cho cả danh sách (`path_validity`) thay cho từng luồng.
2. B2 (`repair.solve`) chạy `keep_old` trước rồi chỉ dựng tập đường cho các luồng chưa có đường. B4-fix làm tương tự cho các luồng tự do; B4-churn vẫn dựng tập đầy đủ vì nó định tuyến lại mọi luồng.
3. B4 gọi `keep_old` **một lần** (trước đây hai lần) và dùng lại kết quả của đánh giá lời giải B2 cho trace (bớt một lần `evaluate`).
4. Chống dùng nhầm: greedy, GA, MILP và B4-churn báo lỗi nếu nhận tập con (`base.require_full`); B2 và B4-fix báo lỗi nếu tập truyền vào không đủ cho các luồng cần định tuyến.

**Vì sao vẫn đúng quy tắc D2:** đường ứng viên của một luồng chỉ phụ thuộc mạng, cặp nguồn–đích và đường cũ của chính nó, nên các đường dựng ra giống hệt bản đầy đủ. Đã kiểm: test so từng luồng của tập con với bản đầy đủ, và test so lời giải B2, B4-fix (tập con) với khi dùng tập đầy đủ qua cả chuỗi sự kiện.

**Số đo** (một seed, germany50, $\rho=0{,}4$, mức vừa, 10 sự kiện; B2 đi theo chuỗi của chính nó; lời giải tập con và tập đầy đủ giống hệt ở cả 10 sự kiện):

| | Tổng thời gian 10 sự kiện | Sự kiện nghẽn (9, 0, 8 luồng chưa có đường) | Sự kiện đứt cạnh nặng nhất (223 luồng) |
|---|---|---|---|
| B2, tập con | 3,0 s | 0,00–0,04 s | 0,68 s |
| B2, tập đầy đủ | 14,8 s | 1,45–1,58 s | 1,63 s |
| B4-fix, tập con | 3,8 s | 0,01–0,08 s | 0,77 s |
| B4-fix, tập đầy đủ | 15,5 s | 1,45–1,58 s | 1,74 s |

Lưu ý cho `src/experiments/` (chưa làm): để đo đúng thời gian của B2 và B4-fix, **không** truyền cho chúng tập đường đầy đủ dựng sẵn (thời gian dựng tập đầy đủ sẽ bị tính vào), mà để chúng tự dựng tập con. Các thuật toán khác vẫn có thể dùng chung một tập đầy đủ dựng sẵn để tiết kiệm thời gian chạy thí nghiệm. Máy đo lần này nhanh hơn các lần trước (dựng tập đầy đủ khoảng 1,4 s thay vì 4–6 s), nên chỉ nên so tỷ lệ trong cùng một lần đo.

## 13. Cập nhật 2026-10-28: kiểm tra và sửa ba điểm bạn nêu ở B4 (và một lỗi thật ở B2)

| # | Điểm được nêu | Kết luận sau khi kiểm tra | Sửa |
|---|---|---|---|
| 1 | `meta["n_dropped"]` của B4 lấy từ lời giải B2 xuất phát, không cập nhật khi chọn nghiệm MILP | **Lỗi thật.** Tái hiện: một ca B2 bỏ 2 luồng, B4 trả nghiệm MILP chỉ bỏ 1 nhưng `meta` vẫn ghi 2 | `meta["n_dropped"]` lấy từ lời giải được trả về. Test `test_meta_n_dropped_counts_the_returned_solution` |
| 2 | Chọn MILP chỉ theo `objective`, không xét `feasible` | **Đúng là thiếu**, nhưng tiền đề "lời giải B2 luôn khả thi" **sai**: đã tái hiện được B2 trả lời giải quá tải $8{,}9\cdot10^{-16}$ (`feasible = False`), xem dưới | Chọn theo luật Deb (khả thi trước, rồi `objective`), giống GA. Test `test_choice_prefers_feasible_solution` (cả hai chế độ) |
| 3 | `if base_load` dựa vào truthiness | **Không phải lỗi** với kiểu hiện tại (`list[float]` có $m>0$ phần tử), nhưng sẽ lỗi nếu ai truyền mảng NumPy | Đổi thành `base_load is not None` |

**Lỗi thật phát hiện thêm (B2 và `_enforce_capacity` của MILP).** Sau khi đuổi/bỏ một luồng, tải của cạnh được cập nhật bằng cách **trừ dần**. Phép trừ số thực có thể cho kết quả nhỏ hơn tổng mà `evaluate` cộng lại từ đầu. Ví dụ tìm được: ba luồng $a, b, c$ trên một cạnh có dung lượng $(a+b+c)-b$; B2 đuổi $b$, tổng trừ dần bằng đúng dung lượng nên dừng, nhưng `evaluate` cộng $a+c$ ra lớn hơn dung lượng một ulp, gắn lời giải là không khả thi. Sửa: sau mỗi lần đuổi/bỏ, cộng lại tải các cạnh liên quan theo đúng thứ tự `evaluate` (`evaluate.load_in_demand_order`, cộng tuần tự, không dùng `sum()` vì `sum()` của Python 3.12 có bù sai số). Hai test hồi quy dùng đúng các bộ số tìm được.

**Kiểm chứng:** tạm đưa code về bản cũ thì cả 4 test hồi quy (n_dropped, Deb ở hai chế độ, hai ca ulp) đều fail; với bản sửa, 98 test qua.

## 14. Cập nhật 2026-10-27: nới tham số sự kiện

Đã chốt với bạn và đã ghi vào `configs/events.yaml` và các tài liệu (`HYPERPARAMETERS.md`, `docs/events/`, `README.md`, `CLAUDE.md`):

- `flow_top_frac` và `congestion_top_frac` từ 0,25 lên **0,5**; `shutdown_top_frac` giữ 0,25 (đổi sang 0,5 gần như không khác).
- $\beta$ nới thêm 0,1 cho cả ba mức: nhẹ 0,6–0,8, vừa 0,5–0,7, nặng 0,4–0,6 (trước: 0,5–0,7 / 0,4–0,6 / 0,3–0,5). Khoảng chung của dự án đổi từ 30–70% thành 40–80%.
- Lý do: ở $\rho = 0{,}4$ kịch bản mức vừa và nặng quá ngắn trên mạng nhỏ. Sau khi nới, mức nhẹ đủ 10 sự kiện ở mọi mạng đã đo; mức nặng trên `abilene`, `polska`, `nobel-us` vẫn chỉ 3–5 sự kiện vì giới hạn $m - n + 1$ cạnh có thể đứt. **Chấp nhận** kịch bản ngắn và báo cáo số sự kiện thực tế. Số đo: `EVENTS_GENERATION.md` mục 7.2.
- Không đổi: trọng số loại sự kiện, số cạnh mỗi lần, `n_events`, quy tắc chặn.
