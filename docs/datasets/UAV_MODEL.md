# Mô hình UAV: từ dữ liệu sạch đến mạng UAV

Tài liệu này mô tả cách biến dữ liệu mạng đã làm sạch thành một instance của bài toán trong `README.md`: ánh xạ khái niệm, chi phí, dung lượng và mức tải $\rho$. Việc làm sạch, lọc và chọn mạng nằm ở `DATA_PREPARATION.md`; phép chiếu tọa độ ở `PROJECTION.md`. Giá trị các siêu tham số nằm ở `docs/HYPERPARAMETERS.md`.

**Nhãn trạng thái:** **[Đang chạy]** có trong code; **[Đã chốt]** đã đồng ý, chưa cài đặt; **[Đề xuất]** chưa được duyệt; **[Mở]** chưa quyết.

## 1. Ánh xạ khái niệm

| Trong dataset | Trong bài toán UAV |
|---|---|
| Nút (router, thành phố) | Một UAV, đặt tại tọa độ thật đã thu về vùng $10\times10$ km |
| Link | Một link vô tuyến điểm-điểm giữa hai UAV, **hai chiều dùng chung một dung lượng** $u_e$ |
| Dung lượng link | $u_e$, cố định trong một instance (sự kiện có thể giảm) |
| Chi phí | $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$ cho một đơn vị lưu lượng ($\kappa$ là `cost_scale`) |
| Demand $(s,t,d)$ | Một luồng dữ liệu từ nguồn $s_k$ tới đích $t_k$ với lưu lượng $d_k$; đi trọn trên một đường đơn |
| Không có dữ liệu pin | Không mô phỏng pin; "UAV hết pin" là một sự kiện tự ngắt |

## 2. Hình học và chi phí — [Đang chạy] cho SNDlib, [Đã chốt] cho REPETITA

- **Phép chiếu (đổi ngày 2026-10-26):** azimuthal equidistant với tâm là trọng tâm các nút, dịch về gốc, rồi nhân đều sao cho cạnh dài nhất của hộp bao bằng `area_km` = 10 km (hàm `_project_km`). Cách làm từng bước nằm ở `PROJECTION.md`. Trước đó là phép chiếu equirectangular.
- $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, `cost_scale` $\kappa=1$, cộng `cost_epsilon` (`DATA_PREPARATION.md` mục 3, R4-a).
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
- **Giới hạn:** (i) 6 mạng vẫn có sai lệch trung vị trên 5% vì trải rất rộng (méo tăng theo khoảng cách tới tâm, xem `PROJECTION.md` mục 5); (ii) mới đo trên REPETITA, chưa đo trên SNDlib.
- **Vì sao bình phương khoảng cách** — [Đề xuất, suy luận]: Ni et al. (2026) dùng suy hao không gian tự do (FSPL), tỉ lệ $20\log_{10}(d)$ dB; công suất tuyến tính cần để giữ cùng mức thu do đó tỉ lệ $d^2$. Đây là suy luận của chúng ta từ công thức, không phải câu trong paper. Không paper nào ta đọc dùng đúng dạng "chi phí đơn vị lưu lượng $=\kappa d^2$". Đã quyết định (2026-10-26): giữ $d^2$ làm cấu hình chính, **không** thêm tham số mũ. Khảo sát: so với chi phí tỉ lệ $d$, nó làm khoảng một phần ba đường ngắn nhất đổi đi và đường dài hơn khoảng 22% số chặng (4,67 so với 3,83) trên 241 mạng REPETITA, nên lựa chọn này có ảnh hưởng thật.
- `area_km` và $\kappa$ chỉ nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. Hệ quả: $\lambda$ (phạt đổi đường) phải tính theo đơn vị chi phí, ví dụ bằng một tỉ lệ của chi phí trung bình một luồng.

## 3. Dung lượng

- **SNDlib — [Đang chạy]:** Lấy dung lượng của module đầu tiên trong danh sách module (nếu link không có module thì lấy dung lượng lắp sẵn); link song song được gộp và **cộng** dung lượng.
- **SNDlib — [Chốt 2026-11-05, D6a]:** Chỉ dùng module đầu tiên; dung lượng lắp sẵn và các module khác bỏ qua (trừ khi link không có module). **[Chốt 2026-11-05, D6b]** Không áp giới hạn số chặng của SNDlib (3 file); lý do ở `DECISION_LOG.md` mục 18, hạn chế L7 ở `LIMITATION.md`.
- **REPETITA — [Đã chốt]:** Dung lượng một chiều (`bw`) làm dung lượng chung của link vô hướng.

## 4. Lưu lượng

**[Đang chạy]** (SNDlib): `rho` trong `configs/uav.yaml` (mặc định $0{,}4$): mọi lưu lượng được nhân với $s = \rho / z^\star_0$ để mức đầy nhỏ nhất của link đông nhất ($z^\star$, LP cho phép tách luồng, `min_max_utilization`) đúng bằng $\rho$. Các luồng giữ đúng tỉ lệ của dữ liệu gốc (mục 5). REPETITA dùng cùng cách khi có loader.

## 5. Hiệu chuẩn lưu lượng: $\rho$ — [Đã chốt]

Một siêu tham số điều khiển độ khó của lưu lượng: $\rho$, mức tải (quyết định U1). Các luồng giữ đúng tỉ lệ của dữ liệu gốc (chốt 2026-10-26). Định nghĩa, ví dụ và các mức quét nằm ở `docs/HYPERPARAMETERS.md` mục 2.1; ở đây chỉ ghi vị trí của bước này trong quy trình.

Cách hiệu chuẩn: giải LP mức sử dụng tối đa một lần để được $z^\star_0$, rồi nhân mọi lưu lượng với $s = \rho / z^\star_0$.

LP dùng để hiệu chuẩn viết theo từng cạnh nên không phụ thuộc biểu diễn đường đi. Các mức của $\rho$: $\{0{,}4;\ 0{,}6;\ 0{,}8\}$, mức chính $0{,}4$.
