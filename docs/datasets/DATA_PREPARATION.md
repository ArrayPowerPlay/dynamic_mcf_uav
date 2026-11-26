# Xử lý dữ liệu: từ file gốc đến danh sách instance

Tài liệu này mô tả cách ta làm sạch, lọc và chọn dữ liệu mạng (SNDlib, Topology Zoo qua REPETITA) trước khi biến thành mạng UAV. Mô tả dữ liệu gốc nằm ở `sndlib.md` và `topology_zoo.md`. Cách biến dữ liệu sạch thành mạng UAV (chi phí, dung lượng, mức tải $\rho$) nằm ở `UAV_MODEL.md`; phép chiếu tọa độ ở `PROJECTION.md`; sự kiện ở `docs/events/EVENTS_GENERATION.md`. Hạn chế của từng quyết định: `docs/project/LIMITATIONS.md`.

**Nhãn trạng thái:** **[Đang chạy]** có trong code; **[Đã chốt]** đã đồng ý, chưa cài đặt; **[Đề xuất]** chưa được duyệt; **[Mở]** chưa quyết.

## 1. Vì sao phải chuyển đổi và chỉnh dữ liệu

Hai dataset chỉ cho một phần bài toán:

- SNDlib có bản đồ, luồng và dung lượng, nhưng dung lượng là mức khởi điểm có thể mở rộng (bài toán gốc là thiết kế mạng). Lấy nguyên số liệu thì phần lớn lưu lượng không chở nổi (xem `sndlib.md` mục 7).
- Topology Zoo gốc chỉ có bản đồ. REPETITA bổ sung dung lượng và lưu lượng nhưng thiết kế cho bài toán cho phép tách luồng.

Các paper dùng hai dataset này cho bài toán định tuyến với dung lượng cố định đều tự đặt hoặc thay dung lượng và lưu lượng (Chekuri et al.; REPETITA; NCFlow, POP, Teal). Vì vậy, thang đo tổng thể của lưu lượng là một lựa chọn của ta và phải công bố rõ, hoặc quét nhiều mức. Dataset không tự quy định độ khó của bài toán.

## 2. Quy trình chuyển đổi

**Dataset gốc**

| Bước | Nội dung | Mô tả ở |
| :--- | :--- | :--- |
| 1. Đọc | Loader $\to$ RawNetwork | `sndlib.md`, `topology_zoo.md` |
| 2. Làm sạch | (chỉ REPETITA) Bỏ nút (0,0); gộp cạnh có hướng; bỏ luồng giữa hai thành phần liên thông khác nhau | mục 3 |
| 3. Hình học và chi phí | Độ dài link = khoảng cách haversine, thu để hai nút xa nhất cách 10 km (`PROJECTION.md`); $\text{cost} = \kappa \cdot L^2$ | `UAV_MODEL.md` mục 2; `PROJECTION.md` |
| 4. Dung lượng | SNDlib: module đầu; REPETITA: `bw` của một chiều | `UAV_MODEL.md` mục 3 |
| 5. Hiệu chuẩn lưu lượng | Đặt mức tải $\rho$ | `UAV_MODEL.md` mục 4–5 |
| 6. Tạo instance | SNDlib: 1 mỗi mạng; REPETITA: 1 mỗi mạng được chọn (một ma trận chọn ngẫu nhiên; mục 4) | mục 4–5 |
| 7. Sinh sự kiện | Theo các quy tắc an toàn đã chốt | `docs/events/EVENTS_GENERATION.md` mục 9 |

Nguyên tắc chung: **Chỉ sửa dữ liệu khi bắt buộc**. Mọi bước sửa phải có lý do ghi ở `docs/project/LIMITATIONS.md` và được nêu trong báo cáo.

## 3. Làm sạch dữ liệu REPETITA — [Đang chạy] (`src/core/loaders/repetita.py`)

- **Bỏ nút ở tọa độ (0, 0)** cùng các link nối vào chúng (chỗ giữ chỗ cho "chưa biết vị trí"; xem `topology_zoo.md` mục 3.3). Không thêm bộ lọc nào khác: không giữ riêng mảnh liên thông lớn nhất, không loại mạng nhỏ.
- **Xóa 9 mạng** có mọi nút ở (0, 0) vì không còn nút nào (Cudi, Azrena, Harnet, Twaren, Uninet, Singaren, Ai3, JanetExternal, Nsfcnet). Còn 251 mạng.
- **R1-a:** 34 mạng bị chia nhiều mảnh vẫn giữ nguyên mọi nút. Luồng có nguồn và đích ở hai mảnh khác nhau không có đường nào, nên **không đưa vào bài toán** (trung vị 24% luồng ở các mạng đó).
- **R3-a:** Hai cạnh có hướng $(u\to v)$ và $(v\to u)$ gộp thành một link vô hướng; dung lượng một chiều là dung lượng chung. Ở cả 260 mạng hai chiều có cùng dung lượng. Hệ quả: lưu lượng hai chiều cùng đè lên một link, nên mạng chặt hơn dữ liệu gốc. 
- **R1-b (hệ quả của việc bỏ nút (0, 0), đo 2026-10-26, ma trận lưu lượng số 0):** Luồng có đầu mút là nút bị xóa cũng biến mất. Ở 169/251 mạng có luồng bị mất vì lý do này, trung vị 36% số luồng (phân vị 90: 72%). Cộng cả luồng bị cắt giữa hai mảnh (R1-a), còn 43 mạng giữ dưới 50% luồng và 22 mạng giữ dưới 25%. Tất cả 251 mạng đều liên thông trước khi bỏ nút (0, 0): 34 mạng bị chia mảnh chỉ vì phép xóa này. Đây là chi phí thật của việc xóa; cách khác (gán tọa độ cho nút bị thiếu) đã cân nhắc và bị loại (D14, 2026-11-05).
- **R4-a:** Các nút trùng vị trí được giữ nguyên; link giữa chúng có chi phí gần 0 (cộng thêm `cost_epsilon` $=10^{-6}$ trong `configs/uav.yaml`). Với haversine (đo lại 2026-11-07), 91/251 mạng có ít nhất một link ngắn hơn 10 m (trước đó, với azimuthal: 89).
  - **Nguyên nhân (đã khảo sát 2026-10-26):** phần lớn đây là nhiều địa điểm thật (viện, khoa, trạm) cùng một thành phố, bị ghi cùng một tọa độ do dữ liệu chỉ chính xác đến mức thành phố; không phải chỗ giữ chỗ. Vì vậy "khoảng cách 0" là do độ phân giải của tọa độ, không phải do hai UAV thật sự nằm chồng lên nhau.
  - **Mạng bị ảnh hưởng nặng:** trung vị 18% số link, 10 mạng có từ 25% link trở lên, 4 mạng có hơn nửa số link (`Marnet` 22/24, `Bren` 17/25, `Rhnet` 10/14, `Switch` 24/42). Các mạng kiểu này không vào tập chọn (D25, mục 4 bước 5): mạng bị bốc mà có từ 25% link ngắn hơn 30 m đã được thay.

## 4. Lọc và chọn mạng REPETITA bằng script — [Đang chạy 2026-11-05: `scripts/select_repetita.py`, đã ghi `data/raw/repetita/SELECTION.json`]

REPETITA có 251 mạng dùng được, mỗi mạng 5 ma trận lưu lượng: quá nhiều để chạy 20 seed × 3 mức. Một script lọc ngay khi tải, để chỉ lưu các file cần dùng (`TASKS.md` I1, D20):

1. Tải toàn bộ file `.graph` ở commit đã ghim (`9426854a`, thư mục `2016TopologyZooUCL_inverseCapacity`); các file này nhỏ.
2. Với mỗi mạng: bỏ nút (0, 0) (mục 3), đếm số luồng còn lại sau khi bỏ luồng giữa hai mảnh (R1-a).
3. Loại: 9 mạng trống (mục 3); mạng có hơn 2000 luồng sau bước 2 (chốt 2026-11-05, D22: loại hẳn, không rút gọn; mạng lớn được xét riêng ở thí nghiệm scalability, xem `DECISION_LOG.md` mục 23); các bản chụp trùng lặp của cùng một mạng (phương án (b), chốt 2026-11-05: nhóm các bản theo tên `<mạng><năm/tháng>`; trong mỗi nhóm, xét các bản theo thứ tự ngẫu nhiên (luồng 5) và bỏ bản nào có tập link giống một bản đã giữ từ 90% trở lên, tính theo chỉ số Jaccard; so link theo tọa độ hai đầu thay vì tên nút, vì tên nút có thể đổi giữa các năm).
4. Chia mạng còn lại theo cỡ (số luồng $K$: nhỏ $<200$, vừa $200$–$999$, lớn $1000$–$2000$), bốc ngẫu nhiên một số mạng mỗi cỡ (chốt 2026-11-05: 25 / 30 / 10, tổng 65 mạng; sẵn có sau lọc: 56 / 101 / 24), rồi bốc **1 ma trận** cho mỗi mạng được chọn. Mọi phép bốc dùng luồng ngẫu nhiên riêng `make_rng(seed, 5)` (luồng 2 = chọn tập luồng, 3 = sự kiện, 4 = thuật toán), nên không trùng với seed sự kiện hay seed GA.
5. **Thay mạng có nhiều link gần miễn phí (D25, chốt 2026-11-05).** Sau khi bốc xong, mạng nào có từ 25% số link ngắn hơn 30 m (sau khi thu để hai nút xa nhất cách 10 km; tức chi phí gần 0, xem R4-a) bị thay bằng một mạng khác cùng cỡ, bốc từ các mạng chưa được chọn và dưới ngưỡng. Mạng không vi phạm giữ nguyên, cùng ma trận. Phép thay dùng luồng ngẫu nhiên riêng (`make_rng(seed, 7)` chọn mạng, `make_rng(seed, 8)` chọn ma trận), nên không làm đổi các lần bốc khác. Ngưỡng 25% và 30 m nằm trong `configs/repetita.yaml`. Đổi sang haversine (2026-11-07) chỉ đổi tỉ lệ link gần miễn phí của 2 mạng trong 251 (`BeyondTheNetwork`, `Iij`), không mạng nào vượt hay tụt qua ngưỡng 25%, nên `SELECTION.json` giữ nguyên. Kết quả: 6 mạng bị thay (xem `DECISION_LOG.md` mục 26), 59 mạng còn lại không đổi; mọi mạng được chọn đều dưới ngưỡng (cao nhất 19%).
6. Chỉ tải file `.demands` của các ma trận được chọn. Ghi danh sách chọn (mạng, ma trận, số luồng, tỉ lệ link gần miễn phí), lý do loại từng mạng và các mạng bị thay (`replaced_colocated`) vào `data/raw/repetita/SELECTION.json`; ghi sha256 mọi file đã tải vào `data/raw/MANIFEST.json`.

Tham số (seed, ngưỡng, số mạng mỗi cỡ, bật/tắt bỏ trùng lặp) nằm trong `configs/repetita.yaml`. Chạy lại script cho đúng kết quả cũ.

Vì sao chỉ 1 ma trận mỗi mạng (thay quyết định cũ R2-a dùng cả 5): 5 ma trận cùng một bản đồ nên không độc lập, và kiểm định vốn gom kết quả theo mạng, nên thêm ma trận gần như không thêm thông tin thống kê mà nhân thời gian chạy lên 5 lần.

## 5. Instance và thống kê — [Đang chạy]

- SNDlib: 1 instance mỗi mạng (26).
- REPETITA (2026-11-05): 1 instance cho mỗi mạng được chọn ở mục 4, đặt tên `<mạng>#<số ma trận>` (ví dụ `Abilene#3`). Dùng thư mục `inverseCapacity`. Thay cách cũ (5 instance mỗi mạng, tối đa 1255).
- Các bản chụp của cùng một mạng ở các năm khác nhau (ví dụ `Garr2011xx`) chung phần lớn bản đồ nên không độc lập; bản giống bản đã giữ từ 90% trở lên bị bỏ (mục 4).
- Sự kiện có seed riêng; tổng số lần chạy = số instance × số seed sự kiện × số mức độ nặng nhẹ, rất lớn, nên khi chạy thử cần chọn tập con mạng.

## 6. Số đo về dữ liệu

Số đo về dữ liệu (SNDlib, code của repo, seed 0; script nằm ngoài repo, chưa đưa vào `scripts/`). Số đo về sự kiện nằm ở `docs/events/EVENTS_GENERATION.md` mục 7.

- **Dữ liệu thô SNDlib (không co):** 19/25 mạng phải bỏ phần lớn lưu lượng vì dung lượng không đủ; chỉ 6/25 vừa vặn. Ví dụ `abilene`: tổng lưu lượng gấp 5 lần tổng dung lượng, và gấp 17 lần nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường.
- **Thời gian dựng tập đường Yen $K=10$** ($\rho=0{,}4$, ở $G_0$, đo 2026-11-04): `ta2` (1869 luồng) 8,6 s; `brain` (14.311 luồng) 92 s. LP của `brain` chở hết lưu lượng và giải trong 3 s.

## 7. Giới hạn của các số đo và việc còn mở

Giả định và hạn chế của từng quyết định xử lý dữ liệu (L2–L11) nằm ở `docs/project/LIMITATIONS.md`. Ở đây chỉ ghi giới hạn của chính các số đo:

- Các số đo ở mục 6 chạy một seed.
- Số liệu $\tau$ đo trên SNDlib, chưa đo trên mạng Zoo.
- Số sự kiện thực hiện được dưới quy tắc không cắt đứt chỉ đo khi yêu cầu mọi nút liên thông.
- Đơn vị và nguồn gốc cột độ trễ của REPETITA chưa rõ. Dữ liệu REPETITA lấy từ bản sao GitHub `svissicchio/Repetita` (commit `9426854a`), chưa đối chiếu bản chính thức. Giấy phép: xem `topology_zoo.md` mục 2; khi báo cáo phải trích dẫn REPETITA (arXiv 1710.08665) và Topology Zoo, và nêu rõ các chỉnh sửa (bỏ UAV ở (0, 0), đổi sang vô hướng, co lưu lượng theo $\rho$). Giấy phép CC BY 4.0 yêu cầu nêu các thay đổi.

Các việc chọn dữ liệu đã chốt hết (số mạng REPETITA mỗi cỡ 25 / 30 / 10, tập chỉnh/độ nhạy/test ở D10, sửa ở D31, 10 seed cho độ nhạy/ablation). Việc còn chờ về dữ liệu (V6–V10) nằm ở `docs/project/TASKS.md` (D20); phần mạng quá lớn đã chốt ở `DECISION_LOG.md` mục 23 (D22–D24).
