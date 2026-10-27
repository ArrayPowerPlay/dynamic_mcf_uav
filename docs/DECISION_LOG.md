# Nhật ký quyết định và việc cần làm tiếp

Ghi lại những gì đã chốt và những gì còn phải làm sau các phiên làm việc về mô hình hóa và chuyển dataset sang UAV. Cập nhật lần cuối: 2026-10-27.

Tài liệu liên quan: `README.md` (phát biểu bài toán), `docs/datasets/` (mô tả dataset và cách chuyển), `docs/HYPERPARAMETERS.md` (siêu tham số), `docs/PROJECT_ARCHITECTURE.md` (kiến trúc code).

Quy ước trạng thái: **Chốt** = bạn đã đồng ý; **Đề xuất** = tôi đề xuất, chưa được duyệt; **Mở** = chưa quyết; **Chưa kiểm chứng** = còn cần đo hoặc đối chiếu.

## 1. Việc cần làm tiếp

### 1.1 Cần bạn quyết định hoặc duyệt trước

| # | Việc | Ghi chú |
|---|---|---|
| D1 | **Duyệt kế hoạch viết bộ đọc REPETITA** sinh 5 instance mỗi mạng | Bạn đã chọn "lập kế hoạch" trong Lavish; kế hoạch chi tiết (các bước, kiểm thử, rủi ro) tôi chưa gửi. Theo `CLAUDE.md`, thay đổi lớn cần duyệt kế hoạch trước khi code |
| D2 | **Chốt biểu diễn đường đi** | Danh sách Yen $K=10$ dùng chung (theo `CLAUDE.md`) hay mô hình theo từng cạnh. Quyết định này kéo theo số lộ trình mỗi luồng $k$ và cách viết baseline MILP. Đã đo: $k=10$ đủ khi mạng thoáng, chưa đủ khi mạng đông |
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
