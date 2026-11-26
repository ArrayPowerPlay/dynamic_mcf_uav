# Mô hình UAV: từ dữ liệu sạch đến mạng UAV

Tài liệu này mô tả cách biến dữ liệu mạng đã làm sạch thành một instance của bài toán trong `README.md` ở thư mục gốc: ánh xạ khái niệm, chi phí, dung lượng và mức tải $\rho$. Việc làm sạch, lọc và chọn mạng nằm ở `DATA_PREPARATION.md`; cách tính độ dài link ở `PROJECTION.md`. Giá trị các siêu tham số nằm ở `docs/methods/HYPERPARAMETERS.md`.

**Nhãn trạng thái:** **[Đang chạy]** có trong code; **[Đã chốt]** đã đồng ý, chưa cài đặt; **[Đề xuất]** chưa được duyệt; **[Mở]** chưa quyết.

## 1. Ánh xạ khái niệm

| Trong dataset | Trong bài toán UAV |
|---|---|
| Nút (router, thành phố) | Một UAV, đặt tại vị trí thật; chỉ độ dài link (haversine, thu để hai nút xa nhất cách $10$ km) được dùng |
| Link | Một link vô tuyến điểm-điểm giữa hai UAV, **hai chiều dùng chung một dung lượng** $u_e$ |
| Dung lượng link | $u_e$, cố định trong một instance (sự kiện có thể giảm) |
| Chi phí | $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$ cho một đơn vị lưu lượng ($\kappa$ là `cost_scale`) |
| Demand $(s,t,d)$ | Một luồng dữ liệu từ nguồn $s_k$ tới đích $t_k$ với lưu lượng $d_k$; đi trọn trên một đường đơn |
| Không có dữ liệu pin | Không mô phỏng pin; "UAV hết pin" là một sự kiện tự ngắt |

## 2. Hình học và chi phí — [Đang chạy] cho cả SNDlib và REPETITA

- **Độ dài link (đổi ngày 2026-11-07):** haversine, tức khoảng cách đường chim bay trên mặt cầu giữa hai nút, nhân mọi độ dài với một hệ số chung sao cho hai nút xa nhau nhất cách nhau đúng `area_km` = 10 km (hàm `link_lengths_km`). **Không còn tọa độ phẳng** (`Network.coords` đã bỏ). Cách tính từng bước và lý do nằm ở `PROJECTION.md`. Trước đó: equirectangular, rồi azimuthal equidistant (2026-10-26 đến 2026-11-07).
- $c_e = \kappa \cdot L_e^2$ với $L_e$ là độ dài đã thu của link, `cost_scale` $\kappa=1$, cộng `cost_epsilon` (`DATA_PREPARATION.md` mục 3, R4-a).
- **Vì sao haversine.** Chi phí tỉ lệ với bình phương độ dài, nên độ dài sai 5% làm chi phí sai khoảng 10%. Mọi cách đi qua mặt phẳng chỉ xấp xỉ haversine (đo trên 244 mạng REPETITA: equirectangular sai lệch trung vị 1,2%, 19 mạng sai trên 5%; azimuthal 0,0%, 6 mạng sai trên 5%; MDS 0,0%, 0 mạng), còn bài toán chỉ cần độ dài link và không đọc tọa độ ở đâu cả. Bảng đầy đủ: `PROJECTION.md` mục 0.
- **Hệ quả:** `Network` không còn trường `coords`; hình vẽ mạng (nếu cần) phải tự chiếu riêng.
- **Giới hạn:** thu về 10 km bằng một hệ số chung nên không đổi thứ hạng đường đi; nếu sau này cần hình học phẳng (tầm phủ sóng, UAV di chuyển) thì phải dựng lại tọa độ (`LIMITATIONS.md` M3, L6).
- **Vì sao bình phương khoảng cách** — [Đề xuất, suy luận]: Ni et al. (2026) dùng suy hao không gian tự do (FSPL), tỉ lệ $20\log_{10}(d)$ dB; công suất tuyến tính cần để giữ cùng mức thu do đó tỉ lệ $d^2$. Đây là suy luận của chúng ta từ công thức, không phải câu trong paper. Không paper nào ta đọc dùng đúng dạng "chi phí đơn vị lưu lượng $=\kappa d^2$". Đã quyết định (2026-10-26): giữ $d^2$ làm cấu hình chính, **không** thêm tham số mũ. Khảo sát: so với chi phí tỉ lệ $d$, nó làm khoảng một phần ba đường ngắn nhất đổi đi và đường dài hơn khoảng 22% số chặng (4,67 so với 3,83) trên 241 mạng REPETITA, nên lựa chọn này có ảnh hưởng thật.
- `area_km` và $\kappa$ chỉ nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. Hệ quả: $\lambda$ (phạt đổi đường) phải tính theo đơn vị chi phí, ví dụ bằng một tỉ lệ của chi phí trung bình một luồng.

## 3. Dung lượng

- **SNDlib — [Đang chạy]:** Lấy dung lượng của module đầu tiên trong danh sách module (nếu link không có module thì lấy dung lượng lắp sẵn); link song song được gộp và **cộng** dung lượng.
- **SNDlib — [Chốt 2026-11-05, D6a]:** Chỉ dùng module đầu tiên; dung lượng lắp sẵn và các module khác bỏ qua (trừ khi link không có module). **[Chốt 2026-11-05, D6b]** Không áp giới hạn số chặng của SNDlib (3 file); lý do ở `DECISION_LOG.md` mục 18, hạn chế L7 ở `LIMITATIONS.md`.
- **REPETITA — [Đang chạy]:** Dung lượng một chiều (`bw`) làm dung lượng chung của link vô hướng.

## 4. Lưu lượng

**[Đang chạy]** (SNDlib và REPETITA): `rho` trong `configs/uav.yaml` (mặc định $0{,}4$): mọi lưu lượng được nhân với $s = \rho / z^\star_0$ để mức đầy nhỏ nhất của link đông nhất ($z^\star$, LP cho phép tách luồng, `min_max_utilization`) đúng bằng $\rho$. Các luồng giữ đúng tỉ lệ của dữ liệu gốc (mục 5). REPETITA dùng cùng cách (loader đã cài 2026-11-05).

## 5. Hiệu chuẩn lưu lượng: $\rho$ — [Đã chốt]

Một siêu tham số điều khiển độ khó của lưu lượng: $\rho$, mức tải (quyết định U1). Các luồng giữ đúng tỉ lệ của dữ liệu gốc (chốt 2026-10-26). Định nghĩa, ví dụ và các mức quét nằm ở `docs/methods/HYPERPARAMETERS.md` mục 2.1; ở đây chỉ ghi vị trí của bước này trong quy trình.

Cách hiệu chuẩn: giải LP mức sử dụng tối đa một lần để được $z^\star_0$, rồi nhân mọi lưu lượng với $s = \rho / z^\star_0$.

LP dùng để hiệu chuẩn viết theo từng cạnh nên không phụ thuộc biểu diễn đường đi. Các mức của $\rho$: $\{0{,}4;\ 0{,}6;\ 0{,}8\}$, mức chính $0{,}4$.
