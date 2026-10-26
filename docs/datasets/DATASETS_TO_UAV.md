# Từ dataset đến mạng UAV: Cách ta mô hình hóa

Tài liệu này mô tả cách biến dữ liệu mạng viễn thông (SNDlib, Topology Zoo qua REPETITA) thành một instance của bài toán trong `README.md`. Mô tả dữ liệu gốc nằm ở `datasets/sndlib.md` và `datasets/topology_zoo.md`; giá trị các siêu tham số nằm ở `HYPERPARAMETERS.md`.

**Quy ước trạng thái.** Mỗi mục ghi rõ nó thuộc loại nào, vì code chưa theo kịp thiết kế:

| Nhãn | Nghĩa |
|---|---|
| **[Đang chạy]** | Có trong code hiện tại (`src/core/uav.py`, `src/events/generator.py`) |
| **[Đã chốt]** | Bạn đã đồng ý trong phiên làm việc 2026-10-24; **chưa cài đặt** |
| **[Đề xuất]** | Tôi đề xuất, **chưa được duyệt** |
| **[Mở]** | Chưa quyết |

## 1. Vì sao phải chuyển đổi và chỉnh dữ liệu

Hai dataset chỉ cho một phần bài toán:

- SNDlib có bản đồ, luồng và dung lượng, nhưng dung lượng là mức khởi điểm có thể mở rộng (bài toán gốc là thiết kế mạng). Lấy nguyên số liệu thì phần lớn lưu lượng không chở nổi (xem `datasets/sndlib.md` mục 7).
- Topology Zoo gốc chỉ có bản đồ. REPETITA bổ sung dung lượng và lưu lượng nhưng thiết kế cho bài toán cho phép tách luồng.

Các paper dùng hai dataset này cho bài toán định tuyến với dung lượng cố định đều tự đặt hoặc thay dung lượng và lưu lượng (Chekuri et al.; REPETITA; NCFlow, POP, Teal). Vì vậy, thang đo tổng thể của lưu lượng là một lựa chọn của ta và phải công bố rõ, hoặc quét nhiều mức. Dataset không tự quy định độ khó của bài toán.

## 2. Ánh xạ khái niệm

| Trong dataset | Trong bài toán UAV |
|---|---|
| Nút (router, thành phố) | Một UAV, đặt tại tọa độ thật đã thu về vùng $10\times10$ km |
| Link | Một link vô tuyến điểm-điểm giữa hai UAV, **hai chiều dùng chung một dung lượng** $u_e$ |
| Dung lượng link | $u_e$, cố định trong một instance (sự kiện có thể giảm) |
| Chi phí | $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$ cho một đơn vị lưu lượng ($\kappa$ là `cost_scale`) |
| Demand $(s,t,d)$ | Một luồng dữ liệu từ nguồn $s_k$ tới đích $t_k$ với lưu lượng $d_k$; đi trọn trên một đường đơn |
| Không có dữ liệu pin | Không mô phỏng pin; "UAV hết pin" là một sự kiện tự ngắt |

## 3. Quy trình chuyển đổi

**Dataset gốc**

| Bước | Nội dung |
| :--- | :--- |
| 1. Đọc | Loader $\to$ RawNetwork |
| 2. Làm sạch | (chỉ REPETITA) Bỏ nút (0,0); gộp cạnh có hướng; bỏ luồng giữa hai thành phần liên thông khác nhau |
| 3. Hình học và chi phí | Chiếu tọa độ bằng azimuthal equidistant rồi thu về 10x10 km (Phụ lục A); $\text{cost} = \kappa \cdot \text{dist}^2$ |
| 4. Dung lượng | SNDlib: module đầu; REPETITA: `bw` của một chiều |
| 5. Hiệu chuẩn lưu lượng | Đặt mức tải $\rho$ |
| 6. Tạo instance | SNDlib: 1 mỗi mạng; REPETITA: 5 mỗi mạng (một cho mỗi ma trận) |
| 7. Sinh sự kiện | Theo quy tắc ở mục 7 |

Nguyên tắc chung: **Chỉ sửa dữ liệu khi bắt buộc**. Mọi bước sửa phải có lý do ghi ở mục 9 và được nêu trong báo cáo.

## 4. Chi tiết từng bước

### 4.1 Làm sạch dữ liệu REPETITA — [Đã chốt]

- **Bỏ nút ở tọa độ (0, 0)** cùng các link nối vào chúng (chỗ giữ chỗ cho "chưa biết vị trí"; xem `datasets/topology_zoo.md` mục 3.3). Không thêm bộ lọc nào khác: không giữ riêng mảnh liên thông lớn nhất, không loại mạng nhỏ.
- **Xóa 9 mạng** có mọi nút ở (0, 0) vì không còn nút nào (Cudi, Azrena, Harnet, Twaren, Uninet, Singaren, Ai3, JanetExternal, Nsfcnet). Còn 251 mạng.
- **R1-a:** 34 mạng bị chia nhiều mảnh vẫn giữ nguyên mọi nút. Luồng có nguồn và đích ở hai mảnh khác nhau không có đường nào, nên **không đưa vào bài toán** (trung vị 24% luồng ở các mạng đó).
- **R3-a:** Hai cạnh có hướng $(u\to v)$ và $(v\to u)$ gộp thành một link vô hướng; dung lượng một chiều là dung lượng chung. Ở cả 260 mạng hai chiều có cùng dung lượng. Hệ quả: lưu lượng hai chiều cùng đè lên một link, nên mạng chặt hơn dữ liệu gốc. 
- **R1-b (hệ quả của việc bỏ nút (0, 0), đo 2026-10-26, ma trận lưu lượng số 0):** Luồng có đầu mút là nút bị xóa cũng biến mất. Ở 169/251 mạng có luồng bị mất vì lý do này, trung vị 36% số luồng (phân vị 90: 72%). Cộng cả luồng bị cắt giữa hai mảnh (R1-a), còn 43 mạng giữ dưới 50% luồng và 22 mạng giữ dưới 25%. Tất cả 251 mạng đều liên thông trước khi bỏ nút (0, 0): 34 mạng bị chia mảnh chỉ vì phép xóa này. Đây là chi phí thật của việc xóa; cách khác (gán tọa độ cho nút bị thiếu) nằm ở mục 11.
- **R4-a:** Các nút trùng vị trí được giữ nguyên; link giữa chúng có chi phí gần 0 (cộng thêm `cost_epsilon` $=10^{-6}$ trong `configs/uav.yaml`). Với phép chiếu mới, 89/251 mạng có ít nhất một link ngắn hơn 10 m (con số cũ 91 tính theo phép chiếu cũ).
  - **Nguyên nhân (đã khảo sát 2026-10-26):** phần lớn đây là nhiều địa điểm thật (viện, khoa, trạm) cùng một thành phố, bị ghi cùng một tọa độ do dữ liệu chỉ chính xác đến mức thành phố; không phải chỗ giữ chỗ. Vì vậy "khoảng cách 0" là do độ phân giải của tọa độ, không phải do hai UAV thật sự nằm chồng lên nhau.
  - **Mạng bị ảnh hưởng nặng:** trung vị 18% số link, 10 mạng có từ 25% link trở lên, 4 mạng có hơn nửa số link (`Marnet` 22/24, `Bren` 17/25, `Rhnet` 10/14, `Switch` 24/42). Khi báo cáo cần nêu rõ, hoặc kiểm tra độ nhạy bằng cách loại 4 mạng này.

### 4.2 Hình học và chi phí — [Đang chạy] cho SNDlib, [Đã chốt] cho REPETITA

- **Phép chiếu (đổi ngày 2026-10-26):** azimuthal equidistant với tâm là trọng tâm các nút, dịch về gốc, rồi nhân đều sao cho cạnh dài nhất của hộp bao bằng `area_km` = 10 km (hàm `_project_km`). Cách làm từng bước nằm ở Phụ lục A. Trước đó là phép chiếu equirectangular.
- $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, `cost_scale` $\kappa=1$, cộng `cost_epsilon` (mục 4.1, R4-a).
- **Vì sao đổi phép chiếu.** Chi phí tỉ lệ với bình phương độ dài, nên độ dài link sai 5% làm chi phí sai khoảng 10%. Ta lấy **độ dài thật** giữa hai thành phố (công thức haversine, đường chim bay trên mặt cầu) làm mốc đối chiếu rồi đo: với mỗi link, `|độ dài trên bản đồ − độ dài thật| / độ dài thật`, sau khi nhân cả mạng với một hệ số chung để so ngang thang. Đo trên 244 mạng REPETITA (cùng bộ nút đã bỏ (0, 0)):

  | Cách | Sai lệch trung vị của link (trung vị / phân vị 90 các mạng) | Link tệ nhất (trung vị / phân vị 90) | Mạng sai lệch trung vị > 5% |
  |---|---|---|---|
  | Equirectangular (cũ) | 1,2% / 4,1% | 5,7% / 22% | 19 |
  | **Azimuthal equidistant (chọn)** | 0,0% / 0,3% | 0,1% / 2,4% | 6 |
  | MDS (tối thiểu hóa sai số mọi cặp nút, khởi đầu từ azimuthal) | 0,0% / 0,1% | 0,0% / 0,6% | 0 |

- **Vì sao chọn azimuthal equidistant mà không chọn hai cách còn lại.**
  - Mặt cầu không trải phẳng được mà không méo, nên không thể đúng mọi khoảng cách; ta chỉ cần các **link** đúng, và cách này đạt gần như hoàn hảo cho mạng khu vực.
  - Công thức đóng, ngắn, không thêm thư viện, cùng dữ liệu luôn ra cùng kết quả (kiểm tra được bằng test).
  - Không dùng haversine thẳng thành chi phí vì ta vẫn cần tọa độ 2D (vẽ hình, lưu `coords`) và vẫn phải thu về 10 km; nếu chi phí lấy từ haversine còn tọa độ lấy từ cách khác thì hai thứ không khớp nhau.
  - MDS tốt hơn một chút nhưng cần tối ưu lặp, có thể kẹt ở cấu hình gập, và cho độ chính xác thừa so với nhu cầu. Chỉ giữ làm phương án dự phòng.
  - Bước thu về 10 km vẫn phải có: mạng thật rộng hàng trăm đến hàng nghìn km, còn bài toán là vùng thảm họa. Thu đều chỉ nhân mọi chi phí với một hằng số chung nên không đổi thứ hạng đường đi.
- **Giới hạn:** (i) 6 mạng vẫn có sai lệch trung vị trên 5% vì trải rất rộng (méo tăng theo khoảng cách tới tâm, xem Phụ lục A mục A.5); (ii) mới đo trên REPETITA, chưa đo trên SNDlib; (iii) **mọi số đo ở mục 8 và trong `docs/events/` được lấy với phép chiếu cũ**, chưa tính lại. Tọa độ đổi nên chi phí và nghiệm LP đổi theo chút ít.
- **Vì sao bình phương khoảng cách** — [Đề xuất, suy luận]: Ni et al. (2026) dùng suy hao không gian tự do (FSPL), tỉ lệ $20\log_{10}(d)$ dB; công suất tuyến tính cần để giữ cùng mức thu do đó tỉ lệ $d^2$. Đây là suy luận của chúng ta từ công thức, không phải câu trong paper. Không paper nào ta đọc dùng đúng dạng "chi phí đơn vị lưu lượng $=\kappa d^2$". Đã quyết định (2026-10-26): giữ $d^2$ làm cấu hình chính, **không** thêm tham số mũ. Khảo sát: so với chi phí tỉ lệ $d$, nó làm khoảng một phần ba đường ngắn nhất đổi đi và đường dài hơn khoảng 22% số chặng (4,67 so với 3,83) trên 241 mạng REPETITA, nên lựa chọn này có ảnh hưởng thật.
- `area_km` và $\kappa$ chỉ nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. Hệ quả: $\lambda$ (phạt đổi đường) phải tính theo đơn vị chi phí, ví dụ bằng một tỉ lệ của chi phí trung bình một luồng.

### 4.3 Dung lượng

- **SNDlib — [Đang chạy]:** Lấy dung lượng của module đầu tiên trong danh sách module (nếu link không có module thì lấy dung lượng lắp sẵn); link song song được gộp và **cộng** dung lượng.
- **SNDlib — [Mở]:** Có dùng dung lượng lắp sẵn và các module khác không (hiện bị bỏ qua).
- **REPETITA — [Đã chốt]:** Dung lượng một chiều (`bw`) làm dung lượng chung của link vô hướng.

### 4.4 Lưu lượng

**[Đã thay thế 2026-10-25]** Cách cũ (SNDlib): `target_util` đặt mức sử dụng trung bình khi mọi luồng đi đường rẻ nhất; sau đó cắt mỗi luồng ở `max_demand_frac` × dung lượng trung vị. Đo cho thấy phép cắt gần như không tác động (trung vị 0 luồng bị cắt, tệ nhất 9,1% luồng và 4,7% khối lượng), còn `target_util` = 0,3 làm 8/26 mạng tầm thường và MILP giải tối ưu trong tối đa 3,4 giây.

**[Đang chạy]** (SNDlib): `rho` trong `configs/uav.yaml` (mặc định $0{,}4$): mọi lưu lượng được nhân với $s = \rho / z^\star_0$ để mức đầy nhỏ nhất của link đông nhất ($z^\star$, LP cho phép tách luồng, `min_max_utilization`) đúng bằng $\rho$. Không còn cắt luồng (mục 5).

**[Đã chốt]** (cả hai dataset): Thay hai tham số trên bằng một tham số $\rho$ (mục 5).

## 5. Hiệu chuẩn lưu lượng: $\rho$ — [Đã chốt]

Một siêu tham số điều khiển độ khó của lưu lượng: $\rho$, mức tải (quyết định U1). Các luồng giữ đúng tỉ lệ của dữ liệu gốc (chốt 2026-10-26). Định nghĩa, ví dụ và các mức quét nằm ở `HYPERPARAMETERS.md` mục 3; ở đây chỉ ghi vị trí của bước này trong quy trình.

Cách hiệu chuẩn: giải LP mức sử dụng tối đa một lần để được $z^\star_0$, rồi nhân mọi lưu lượng với $s = \rho / z^\star_0$.

LP dùng để hiệu chuẩn viết theo từng cạnh (không phụ thuộc danh sách đường), vì biểu diễn đường đi chưa chốt. Các mức của $\rho$: $\{0{,}4;\ 0{,}6;\ 0{,}8\}$, mức chính $0{,}4$.

## 6. Instance và thống kê — [Đã chốt]

- SNDlib: 1 instance mỗi mạng (26).
- REPETITA: Mỗi cặp (mạng, ma trận lưu lượng) là một instance riêng, đặt tên dạng `Abilene#0` … `Abilene#4`: 5 instance mỗi mạng, tối đa $251\times5=1255$. Dùng thư mục `inverseCapacity`.
- **5 instance của một mạng chung bản đồ nên không độc lập.** Kiểm định thống kê phải so sánh theo cặp trên từng mạng hoặc gom theo mạng, không coi 1255 là 1255 mẫu độc lập.
- Sự kiện có seed riêng; tổng số lần chạy = số instance × số seed sự kiện × số mức độ nặng nhẹ, rất lớn, nên khi chạy thử cần chọn tập con mạng.

## 7. Sự kiện — [Đã chốt] quy tắc, [Đang chạy] phiên bản cũ

Ba loại sự kiện (xem `README.md` mục 2): `link_failure`, `congestion`, `uav_shutdown`. Mỗi kịch bản có tối đa $T=10$ sự kiện, ba mức nhẹ / vừa / nặng; hệ số nghẽn 0,3–0,7 theo yêu cầu dự án.

Quy tắc đã chốt:

1. **Không bao giờ tắt UAV là nguồn hoặc đích của một luồng.** Cách thực hiện (câu 3, phương án B): chỉ mạng nào có UAV *chỉ làm trung chuyển* (không phải nguồn/đích của luồng nào) mới bật loại `uav_shutdown`, và chỉ chọn trong các UAV đó; mạng khác giữ nguyên dữ liệu và **không có** loại sự kiện này.
   - Đo ở SNDlib: Chỉ 5/26 mạng có UAV trung chuyển (brain 33, ta2 23, zib54 12, sun 3, ta1 5). 21/26 mạng không có.
   - Ở REPETITA: (luồng giữa mọi cặp nút) **Không mạng nào** có UAV trung chuyển, nên `uav_shutdown` không bao giờ xảy ra.
2. **Sự kiện không được cắt đứt mạng** (U4): Không xóa cạnh cầu, không tắt điểm khớp, theo nghĩa không làm mất liên thông một cặp nút hiện còn liên thông. Mạng đã bị chia sẵn (R1-a) thì không làm chia thêm.
3. **Số sự kiện thích ứng:** Dừng sớm khi mạng hết sự kiện an toàn, thay vì ép đủ 10.
4. Báo cáo kết quả **tách theo loại sự kiện**, vì các mạng khác nhau có tập loại sự kiện khác nhau.

### 7.1 Vì sao chọn phương án B cho quy tắc không tắt nguồn/đích

Vấn đề: Ở **21/26** mạng SNDlib, mọi UAV đều là nguồn hoặc đích của ít nhất một luồng. Ba cách đã cân nhắc:

| Cách | Mô tả | Hệ quả |
|---|---|---|
| A. Chia $\tau$ cho mọi mạng | Chọn ngẫu nhiên tỉ lệ $\tau$ số UAV làm đầu cuối; giữ luồng giữa các đầu cuối; chỉ tắt UAV còn lại | Mọi mạng thử được "tự ngắt", nhưng bớt phần lớn luồng |
| B. Chỉ bật ở mạng có UAV trung chuyển thật | Mạng nào có UAV không phải nguồn/đích thì bật "tự ngắt"; mạng khác giữ nguyên, bỏ sự kiện này | Không đổi dữ liệu, nhưng chỉ 5/26 mạng SNDlib thử được "tự ngắt" |
| C. Kết hợp | B làm thí nghiệm chính, A làm thí nghiệm riêng | Phức tạp nhất, nhiều bằng chứng nhất |

**Đã chốt: B.** Hệ quả cần chấp nhận: "UAV tự ngắt" chỉ thử được ở 5/26 mạng SNDlib và ở không mạng REPETITA nào (luồng giữa mọi cặp UAV nên không có UAV chỉ trung chuyển). Khi báo cáo phải tách kết quả theo loại sự kiện.

Số UAV chỉ trung chuyển ở 5 mạng SNDlib (đếm trên `data/raw/sndlib`):

| Mạng | Số UAV | UAV chỉ trung chuyển | Tắt được mà không chia cắt mạng |
|---|---|---|---|
| `brain` | 161 | 33 (20%) | 24 |
| `ta2` | 65 | 23 (35%) | 23 |
| `zib54` | 54 | 12 (22%) | 12 |
| `sun` | 27 | 3 (11%) | 3 |
| `ta1` | 24 | 5 (21%) | 5 |

Số liệu của cách A (không dùng nữa), đo trên 26 mạng, 20 lần chọn ngẫu nhiên mỗi mạng:

| $\tau$ | Luồng còn lại (trung vị) | Số UAV trung chuyển (trung vị) | Mạng còn $\ge 50$ luồng |
|---|---|---|---|
| 0,3 | 8% | 18 | 10/26 |
| 0,5 | 24% | 13 | 17/26 |
| 0,7 | 49% | 8 | 20/26 |

### 7.2 Hiện trạng code

Phiên bản đang chạy (`generator.py`) chưa có hai quy tắc đầu: `uav_shutdown` chọn ngẫu nhiên đều bất kỳ UAV còn sống, `link_failure` chọn trong 25% cạnh chở nhiều luồng nhất mà không tránh cạnh cầu.

## 8. Chỉ số kết quả thử nghiệm liên quan

Với $\rho=0{,}3$ (cấu hình cũ; hiện là $0{,}4$) và phép chiếu cũ, 17/25 mạng SNDlib đã chạy cần tối ưu thật và MILP (HiGHS, 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong 0,0–3,4 giây; khoảng cách so với cận LP từ 0% đến 1,6%. `brain` chưa chạy. Đây là lý do cần $\rho$ cao hơn và $\gamma$ lớn hơn.

Các số đo khác về dữ liệu và sự kiện (SNDlib, code của repo, seed 0, trừ khi ghi khác; script nằm ngoài repo, chưa đưa vào `scripts/`):

- **Dữ liệu thô SNDlib (không co):** 19/25 mạng phải bỏ phần lớn lưu lượng vì dung lượng không đủ; chỉ 6/25 vừa vặn. Ví dụ `abilene`: tổng lưu lượng gấp 5 lần tổng dung lượng, và gấp 17 lần nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường.
- **Sự kiện (5 seed):** Sau 10 sự kiện mức vừa, trung vị 18,7% luồng có đầu mút bị tắt và 6,0% bị cắt rời (tệ nhất 56,7%). Dung lượng còn lại khoảng 74% / 64% / 52% (nhẹ / vừa / nặng); dung lượng mất khoảng 26% / 36% / 48%.
- **Lộ trình dự phòng:** Sau 10 sự kiện mức vừa, trung vị 23,6% luồng còn liên thông nhưng cả 10 lộ trình lập từ đầu đều hỏng (tệ nhất 38,4%).

## 9. Giả định và hạn chế (cần nêu trong báo cáo)

1. **Chi phí $\kappa d^2$** là suy luận từ FSPL (mục 4.2), không có nguồn trực tiếp.
2. **Pin:** Không mô phỏng; "hết pin" là sự kiện ngẫu nhiên. Ni et al. cũng coi giới hạn pin là bước kiểm tra khả thi riêng, không đưa vào mô hình định tuyến.
3. **Link điểm–điểm trên topology viễn thông có sẵn**, không dựng lại theo bán kính sóng. Nếu dựng đồ thị đĩa đơn vị với tầm bằng link dài nhất, số cặp nút trong tầm gấp khoảng 3,4 lần (SNDlib) đến 6,6 lần (Zoo bản TopoHub) số link thật.
4. **Dữ liệu được chỉnh:** SNDlib co lưu lượng (15/26 mạng có luồng lớn hơn link lớn nhất); REPETITA bỏ nút (0, 0), gộp cạnh có hướng, bỏ luồng giữa các mảnh, hiệu chuẩn lại lưu lượng theo $\rho$. CC BY 4.0 yêu cầu nêu các thay đổi.
5. **Sự kiện nhẹ hơn thảm họa thật** vì không tắt nguồn/đích và không cắt đứt mạng.
6. **Link vô hướng dùng chung hai chiều** làm mạng chặt hơn dữ liệu REPETITA gốc.
7. Nút trùng vị trí giữ nguyên nên một phần link có chi phí gần 0; nguyên nhân là tọa độ chỉ chính xác đến mức thành phố (mục 4.1, R4-a), nên chi phí tổng ở các mạng như `Marnet`, `Bren`, `Rhnet`, `Switch` thấp hơn thực tế.
8. 5 instance cùng mạng không độc lập (mục 6).
9. Bỏ nút (0, 0) làm mất luồng có đầu mút ở các nút đó (R1-b): trung vị 36% số luồng ở 169 mạng.
10. Phép chiếu azimuthal chỉ gần đúng ở mạng trải rất rộng (Phụ lục A mục A.5).

Giới hạn của các số đo ở trên:

- Mọi phép đo chạy một seed (trừ phần sự kiện: 5 seed) và trong phạm vi 10 lộ trình mỗi luồng.
- Số liệu $\tau$ đo trên SNDlib, chưa đo trên mạng Zoo.
- Số sự kiện thực hiện được dưới quy tắc không cắt đứt chỉ đo khi yêu cầu mọi nút liên thông.
- Đơn vị và nguồn gốc cột độ trễ của REPETITA chưa rõ. Dữ liệu REPETITA lấy từ bản sao GitHub `svissicchio/Repetita` (commit `9426854a`), chưa đối chiếu bản chính thức. Giấy phép: xem `datasets/topology_zoo.md` mục 2; khi báo cáo phải trích dẫn REPETITA (arXiv 1710.08665) và Topology Zoo, và nêu rõ các chỉnh sửa (bỏ UAV ở (0, 0), đổi sang vô hướng, co lưu lượng theo $\rho$ và $\gamma$).

## 10. Hiện trạng code so với thiết kế

| Hạng mục | Code hiện tại | Thiết kế đã chốt |
|---|---|---|
| Loader REPETITA | Chưa có | Đọc `.graph` / `.demands`, bỏ nút (0, 0), gộp cạnh, 5 instance mỗi mạng |
| Tải REPETITA | `scripts/download_data.py` chưa có nguồn này | Thêm nguồn ghim commit, ghi sha256 vào MANIFEST |
| Phép chiếu | Azimuthal equidistant (đã cài, 2026-10-26) | Giữ nguyên; tọa độ hiện chỉ dùng cho SNDlib |
| Lưu lượng | $\rho$ (đã cài, thay `target_util` + `max_demand_frac`) | Giữ nguyên, chỉ $\rho$ |
| Hiệu chuẩn bằng LP | `min_max_utilization` + `calibrate_demands` (cho $\rho$) | Giữ nguyên |
| `uav_shutdown` | Chọn UAV bất kỳ | Chỉ UAV trung chuyển; mạng không có thì bỏ loại này |
| `link_failure` | Cạnh bất kỳ trong 25% đông nhất | Không chọn cạnh cầu |
| Số sự kiện | Cố định 10 | Dừng sớm khi hết sự kiện an toàn |
| Cận dưới LP, baseline MILP | Chưa có | Cận dưới LP và MILP (U8) |

## 11. Còn mở

- Có nên gán tọa độ cho nút ở (0, 0) thay vì xóa không (R1-b): ví dụ đặt ở trung bình tọa độ các nút lân cận đã biết. Được: giữ liên thông ở cả 251 mạng, giữ lại luồng (hiện mất trung vị 36% ở 169 mạng), không có mảnh cụt 1–2 nút. Mất: tọa độ là tự suy ra nên đi ngược nguyên tắc "chỉ sửa dữ liệu khi bắt buộc"; 9 mạng toàn (0, 0) vẫn phải xóa. Chưa quyết, cần bạn duyệt.
- Kế hoạch viết bộ đọc REPETITA (cần bạn duyệt theo `CLAUDE.md`).
- Biểu diễn đường đi (danh sách Yen $K=10$ hay mô hình theo từng cạnh) chưa chốt.
- SNDlib: dùng dung lượng lắp sẵn và nhiều module, giới hạn hop (3 file), luồng không tự đi nổi thì loại hay cắt.

## Phụ lục A. Hướng dẫn dùng azimuthal equidistant

Phụ lục này giải thích phép chiếu mà `_project_km` (`src/core/uav.py`) cài đặt, đủ để tự tính lại bằng tay hoặc viết lại.

### A.1 Ý tưởng

Hãy hình dung màn hình radar: bạn đứng ở giữa, mỗi vật hiện ra đúng hướng và đúng khoảng cách so với bạn. Phép chiếu azimuthal equidistant ("giữ khoảng cách theo hướng từ một tâm") làm đúng như vậy cho các nút của một mạng:

- chọn một **tâm** (ở đây là trọng tâm các nút);
- với mỗi nút, lấy **khoảng cách thật tới tâm** $c$ (đo dọc mặt cầu) và **hướng la bàn tới nó** $\theta$ (tính từ hướng Bắc);
- đặt nút lên mặt phẳng ở điểm cách tâm đúng $c$ theo hướng $\theta$.

Khoảng cách từ tâm tới mỗi nút vì thế **chính xác tuyệt đối**. Khoảng cách giữa hai nút không phải tâm sẽ có sai lệch nhỏ (mục A.5).

### A.2 Ký hiệu

| Ký hiệu | Ý nghĩa |
|---|---|
| $\varphi_i$, $\ell_i$ | Vĩ độ và kinh độ của nút $i$, **đổi sang radian** (không dùng $\lambda$ vì trùng với hệ số phạt đổi đường) |
| $\varphi_0$, $\ell_0$ | Vĩ độ và kinh độ của tâm |
| $c_i$ | Góc giữa tâm và nút $i$ nhìn từ tâm Trái Đất (radian); nhân với $R$ ra km |
| $\theta_i$ | Hướng từ tâm tới nút $i$, tính từ hướng Bắc theo chiều kim đồng hồ |
| $R$ | Bán kính Trái Đất, 6371 km (chỉ để có đơn vị km; bị khử bởi bước thu tỉ lệ) |
| $s$ | Hệ số thu tỉ lệ về hộp `area_km` |

### A.3 Các bước

**Bước 1. Tìm tâm.** Với mỗi nút lấy vectơ đơn vị trên mặt cầu $\mathbf{v}_i = (\cos\varphi_i\cos\ell_i,\ \cos\varphi_i\sin\ell_i,\ \sin\varphi_i)$. Lấy trung bình các $\mathbf{v}_i$ rồi chuẩn hóa về độ dài 1 được $\mathbf{m}$. Khi đó $\varphi_0 = \arcsin m_z$ và $\ell_0 = \operatorname{atan2}(m_y, m_x)$. (Lấy trung bình trên vectơ 3D tránh lỗi khi mạng nằm cạnh kinh tuyến 180°. Nếu các vectơ triệt tiêu nhau thì dùng nút đầu tiên làm tâm.)

**Bước 2. Với mỗi nút $i$**, đặt $\Delta = \ell_i - \ell_0$ và tính

$$a = \cos\varphi_i \sin\Delta,\qquad b = \cos\varphi_0\sin\varphi_i - \sin\varphi_0\cos\varphi_i\cos\Delta,\qquad q = \sin\varphi_0\sin\varphi_i + \cos\varphi_0\cos\varphi_i\cos\Delta$$

$$c_i = \operatorname{atan2}\!\big(\sqrt{a^2+b^2},\ q\big),\qquad \theta_i = \operatorname{atan2}(a,\ b).$$

**Bước 3. Đặt lên mặt phẳng:** $x_i = R\,c_i\sin\theta_i$, $y_i = R\,c_i\cos\theta_i$.

**Bước 4. Dịch và thu tỉ lệ.** Trừ $\min_i x_i$ khỏi mọi $x$, trừ $\min_i y_i$ khỏi mọi $y$ (để hộp bao bắt đầu ở gốc). Gọi $W$ và $H$ là bề rộng và bề cao hộp bao; nhân mọi tọa độ với $s = \text{area\_km} / \max(W, H)$.

**Bước 5. Chi phí.** $\mathrm{dist}(u,v)$ là khoảng cách Euclid thường trên mặt phẳng này, rồi $c_e = \kappa\,\mathrm{dist}^2 + \varepsilon$.

### A.4 Ví dụ tính tay: Paris, Berlin, Rome, Madrid

Tâm (trọng tâm) rơi ở khoảng $46{,}15^\circ$N, $5{,}84^\circ$E.

| Thành phố | (kinh độ, vĩ độ) | $R\,c$ (km) | $\theta$ | $x$ (km) | $y$ (km) |
|---|---|---|---|---|---|
| Paris | (2,35; 48,86) | 399 | −39,8° | −256 | 307 |
| Berlin | (13,40; 52,52) | 894 | 34,9° | 511 | 733 |
| Rome | (12,50; 41,90) | 711 | 129,3° | 551 | −450 |
| Madrid | (−3,70; 40,42) | 1000 | −126,2° | −807 | −590 |

Hộp bao rộng $W = 551-(-807) = 1358$ km, cao $H = 733-(-590) = 1323$ km, nên $s = 10/1358 \approx 0{,}00736$. Tọa độ sau cùng (km): Paris (4,06; 6,60), Berlin (9,71; 9,74), Rome (10,00; 1,03), Madrid (0,00; 0,00).

Kiểm tra độ dài link so với haversine (chia khoảng cách trên bản đồ cho $s$ để quy về km thật):

| Cặp | Thật (km) | Từ bản đồ (km) | Lệch |
|---|---|---|---|
| Paris–Berlin | 877 | 877 | 0,0% |
| Paris–Rome | 1106 | 1105 | −0,1% |
| Paris–Madrid | 1053 | 1053 | 0,0% |
| Berlin–Rome | 1183 | 1183 | +0,1% |
| Rome–Madrid | 1364 | 1365 | 0,0% |
| Berlin–Madrid | 1868 | 1867 | −0,1% |

### A.5 Khi nào bị méo

Khoảng cách theo **hướng ra xa tâm** luôn đúng. Khoảng cách **vòng quanh tâm** bị kéo giãn $c/\sin c$ lần (vòng tròn bán kính $c$ trên mặt cầu có chu vi $2\pi\sin c$, nhưng trên mặt phẳng là $2\pi c$):

| Nút cách tâm | $c$ (radian) | Kéo giãn |
|---|---|---|
| 600 km | 0,1 | 0,2% |
| 3200 km | 0,5 | 4,3% |
| 9600 km | 1,5 | 50% |

Vì vậy mạng trong một nước hay một châu lục gần như không méo, còn mạng trải khắp địa cầu thì có. Không phép chiếu nào trải phẳng mặt cầu mà tránh được điều này.

### A.6 Cách dùng trong code

```python
from src.core.uav import _project_km

xy = _project_km(lonlat, area_km=10.0)  # lonlat: (n, 2) mảng [kinh độ, vĩ độ] theo ĐỘ; xy: (n, 2) km, trong [0, 10]
```

Lưu ý:
- Thứ tự cột là **(kinh độ, vĩ độ)**, đơn vị **độ**; hàm tự đổi sang radian.
- **Bỏ nút (0, 0) trước khi gọi** (mục 4.1). Nếu để lại, trọng tâm bị kéo về Đại Tây Dương và các nút thật bị dồn lại.
- Chỉ gọi **một lần khi dựng instance** (`build_instance`). Tọa độ cố định suốt kịch bản; sự kiện không tính lại tâm hay hộp.
- Chỉ có một nút, hoặc mọi nút trùng nhau: cả hộp suy biến, hàm trả về tọa độ 0.

### A.7 Kiểm tra

`tests/test_core.py` có hai test: (i) `test_project_km_keeps_link_lengths_and_box`: tọa độ nằm trong hộp, cạnh dài nhất đúng 10 km, và tỉ lệ (độ dài bản đồ)/(độ dài haversine) của mọi cặp lệch nhau dưới 10%; (ii) `test_project_km_distances_to_centre_are_exact`: khoảng cách từ tâm tới các nút đúng tỉ lệ với haversine.
