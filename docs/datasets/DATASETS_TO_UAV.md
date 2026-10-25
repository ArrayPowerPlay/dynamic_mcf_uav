# Từ dataset đến mạng UAV: cách ta mô hình hóa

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
| Link | Một link vô tuyến điểm–điểm giữa hai UAV, **hai chiều dùng chung một dung lượng** $u_e$ |
| Dung lượng link | $u_e$, cố định trong một instance (sự kiện có thể giảm) |
| Chi phí | $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$ cho một đơn vị lưu lượng ($\kappa$ là `cost_scale`) |
| Demand $(s,t,d)$ | Một luồng dữ liệu từ nguồn $s_k$ tới đích $t_k$ với lưu lượng $d_k$; đi trọn trên một đường đơn |
| Không có dữ liệu pin | Không mô phỏng pin; "UAV hết pin" là một sự kiện tự ngắt |

Ký hiệu: $\kappa$ là hệ số chi phí, **không** phải $\gamma$. $\gamma$ dành cho cỡ luồng (mục 6).

## 3. Quy trình chuyển đổi

```
dataset gốc
  1. đọc                      loader -> RawNetwork
  2. làm sạch                 (chỉ REPETITA) bỏ nút (0,0); gộp cạnh có hướng; bỏ luồng giữa hai mảnh
  3. hình học và chi phí      chiếu tọa độ về 10x10 km; cost = kappa * dist^2
  4. dung lượng               SNDlib: module đầu; REPETITA: bw của một chiều
  5. hiệu chuẩn lưu lượng     đặt mức tải rho và cỡ luồng gamma
  6. tạo instance             SNDlib: 1 mỗi mạng; REPETITA: 5 mỗi mạng (một cho mỗi ma trận)
  7. sinh sự kiện             theo quy tắc ở mục 7
```

Nguyên tắc chung: **chỉ sửa dữ liệu khi bắt buộc**. Mọi bước sửa phải có lý do ghi ở mục 9 và được nêu trong báo cáo.

## 4. Chi tiết từng bước

### 4.1 Làm sạch dữ liệu REPETITA — [Đã chốt]

- **Bỏ nút ở tọa độ (0, 0)** cùng các link nối vào chúng (chỗ giữ chỗ cho "chưa biết vị trí"; xem `datasets/topology_zoo.md` mục 3.3). Không thêm bộ lọc nào khác: không giữ riêng mảnh liên thông lớn nhất, không loại mạng nhỏ.
- **Xóa 9 mạng** có mọi nút ở (0, 0) vì không còn nút nào (Cudi, Azrena, Harnet, Twaren, Uninet, Singaren, Ai3, JanetExternal, Nsfcnet). Còn 251 mạng.
- **R1-a:** 34 mạng bị chia nhiều mảnh vẫn giữ nguyên mọi nút. Luồng có nguồn và đích ở hai mảnh khác nhau không có đường nào, nên **không đưa vào bài toán** (trung vị 24% luồng ở các mạng đó).
- **R3-a:** hai cạnh có hướng $(u\to v)$ và $(v\to u)$ gộp thành một link vô hướng; dung lượng một chiều là dung lượng chung. Ở cả 260 mạng hai chiều có cùng dung lượng. Hệ quả: lưu lượng hai chiều cùng đè lên một link, nên mạng chặt hơn dữ liệu gốc. Vì ta hiệu chuẩn lưu lượng theo $\rho$, hệ số nhân của dung lượng (c hay 2c) không ảnh hưởng độ khó.
- **R4-a:** các nút trùng vị trí được giữ nguyên; link giữa chúng có chi phí gần 0 (code cộng sẵn $10^{-6}$). 91/251 mạng có ít nhất một link như vậy.

### 4.2 Hình học và chi phí — [Đang chạy] cho SNDlib, [Đã chốt] cho REPETITA

- Chiếu (kinh độ, vĩ độ) bằng phép chiếu equirectangular, dịch về gốc, rồi nhân tỉ lệ sao cho cạnh dài nhất của hộp bao bằng `area_km` = 10 km (hàm `_project_km`).
- $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, `cost_scale` $\kappa=1$.
- **Vì sao bình phương khoảng cách** — [Đề xuất, suy luận]: Ni et al. (2026) dùng suy hao không gian tự do (FSPL), tỉ lệ $20\log_{10}(d)$ dB; công suất tuyến tính cần để giữ cùng mức thu do đó tỉ lệ $d^2$. Đây là suy luận của chúng ta từ công thức, không phải câu trong paper. Không paper nào ta đọc dùng đúng dạng "chi phí đơn vị lưu lượng $=\kappa d^2$".
- `area_km` và $\kappa$ chỉ nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. Hệ quả: $\lambda$ (phạt đổi đường) phải tính theo đơn vị chi phí, ví dụ bằng một tỉ lệ của chi phí trung bình một luồng.

### 4.3 Dung lượng

- **SNDlib — [Đang chạy]:** lấy dung lượng của module đầu tiên trong danh sách module (nếu link không có module thì lấy dung lượng lắp sẵn); link song song được gộp và **cộng** dung lượng.
- **SNDlib — [Mở]:** có dùng dung lượng lắp sẵn và các module khác không (hiện bị bỏ qua).
- **REPETITA — [Đã chốt]:** dung lượng một chiều (`bw`) làm dung lượng chung của link vô hướng.

### 4.4 Lưu lượng

**[Đã thay thế 2026-10-25]** Cách cũ (SNDlib): `target_util` đặt mức sử dụng trung bình khi mọi luồng đi đường rẻ nhất; sau đó cắt mỗi luồng ở `max_demand_frac` × dung lượng trung vị. Đo cho thấy phép cắt gần như không tác động (trung vị 0 luồng bị cắt, tệ nhất 9,1% luồng và 4,7% khối lượng), còn `target_util` = 0,3 làm 8/26 mạng tầm thường và MILP giải tối ưu trong tối đa 3,4 giây.

**[Đang chạy]** (SNDlib): `rho` trong `configs/uav.yaml` (mặc định $0{,}4$): mọi lưu lượng được nhân với $s = \rho / z^\star_0$ để mức đầy nhỏ nhất của link đông nhất ($z^\star$, LP cho phép tách luồng, `min_max_utilization`) đúng bằng $\rho$. Không còn cắt luồng; $\gamma$ chưa cài (mục 5).

**[Đã chốt]** (cả hai dataset): thay hai tham số trên bằng $\rho$ và $\gamma$ (mục 5).

## 5. Hiệu chuẩn lưu lượng: $\rho$ và $\gamma$ — [Đã chốt] tham số, [Đề xuất] cách tính

Hai siêu tham số điều khiển độ khó của instance (quyết định U1, và cách (ii) của câu γ: **cả hai đều là siêu tham số**): $\rho$ là mức tải, $\gamma$ là cỡ luồng. Định nghĩa, ý nghĩa, ví dụ, số đo thử và các mức đề xuất nằm ở `HYPERPARAMETERS.md` mục 3–5; ở đây chỉ ghi vị trí của bước này trong quy trình.

Quy trình hiệu chuẩn (**[Đề xuất, chưa duyệt]**):

1. Với một giá trị $p$, thay $d_k$ bằng $d_k^{\,p}$ để nén hoặc giãn độ chênh giữa luồng to và nhỏ.
2. Giải LP mức sử dụng tối đa để nhân mọi luồng cho đạt $\rho$, rồi đo $\gamma$.
3. Tìm $p$ sao cho $\gamma$ đo được bằng $\gamma$ mục tiêu.
4. Nếu không đạt (xảy ra với mạng có luồng gốc gần như đều nhau), vẫn giữ instance và ghi lại $\gamma$ thật đạt được; **không loại mạng**. Cách xử lý này chưa được bạn duyệt.

LP dùng để hiệu chuẩn nên viết theo từng cạnh (không phụ thuộc danh sách đường), vì biểu diễn đường đi chưa chốt — [Đề xuất]. Các mức cụ thể của $\rho$ và $\gamma$ chưa chốt.

## 6. Instance và thống kê — [Đã chốt]

- SNDlib: 1 instance mỗi mạng (26).
- REPETITA: mỗi cặp (mạng, ma trận) là một instance riêng, đặt tên dạng `Abilene#0` … `Abilene#4`: 5 instance mỗi mạng, tối đa $251\times5=1255$. Dùng thư mục `inverseCapacity`.
- **5 instance của một mạng chung bản đồ nên không độc lập.** Kiểm định thống kê phải so sánh theo cặp trên từng mạng hoặc gom theo mạng, không coi 1255 là 1255 mẫu độc lập.
- Sự kiện có seed riêng; tổng số lần chạy = số instance × số seed sự kiện × số mức độ nặng nhẹ, rất lớn, nên khi chạy thử cần chọn tập con mạng.

## 7. Sự kiện — [Đã chốt] quy tắc, [Đang chạy] phiên bản cũ

Ba loại sự kiện (xem `README.md` mục 2): `link_failure`, `congestion`, `uav_shutdown`. Mỗi kịch bản có tối đa $T=10$ sự kiện, ba mức nhẹ / vừa / nặng; hệ số nghẽn 0,3–0,7 theo yêu cầu dự án.

Quy tắc đã chốt:

1. **Không bao giờ tắt UAV là nguồn hoặc đích của một luồng.** Cách thực hiện (câu 3, phương án B): chỉ mạng nào có UAV *chỉ làm trung chuyển* (không phải nguồn/đích của luồng nào) mới bật loại `uav_shutdown`, và chỉ chọn trong các UAV đó; mạng khác giữ nguyên dữ liệu và **không có** loại sự kiện này.
   - Đo ở SNDlib: chỉ 5/26 mạng có UAV trung chuyển (brain 33, ta2 23, zib54 12, sun 3, ta1 5). 21/26 mạng không có.
   - Ở REPETITA (luồng giữa mọi cặp nút) **không mạng nào** có UAV trung chuyển, nên `uav_shutdown` không bao giờ xảy ra.
2. **Sự kiện không được cắt đứt mạng** (U4): không xóa cạnh cầu, không tắt điểm khớp, theo nghĩa không làm mất liên thông một cặp nút hiện còn liên thông. Mạng đã bị chia sẵn (R1-a) thì không làm chia thêm.
3. **Số sự kiện thích ứng:** dừng sớm khi mạng hết sự kiện an toàn, thay vì ép đủ 10.
4. Báo cáo kết quả **tách theo loại sự kiện**, vì các mạng khác nhau có tập loại sự kiện khác nhau.

### 7.1 Vì sao chọn phương án B cho quy tắc không tắt nguồn/đích

Vấn đề: ở **21/26** mạng SNDlib, mọi UAV đều là nguồn hoặc đích của ít nhất một luồng. Ba cách đã cân nhắc:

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

Với $\rho=0{,}3$ (cấu hình hiện tại), 17/25 mạng SNDlib đã chạy cần tối ưu thật và MILP (HiGHS, 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong 0,0–3,4 giây; khoảng cách so với cận LP từ 0% đến 1,6%. `brain` chưa chạy. Đây là lý do cần $\rho$ cao hơn và $\gamma$ lớn hơn.

Các số đo khác về dữ liệu và sự kiện (SNDlib, code của repo, seed 0, trừ khi ghi khác; script nằm ngoài repo, chưa đưa vào `scripts/`):

- **Dữ liệu thô SNDlib (không co):** 19/25 mạng phải bỏ phần lớn lưu lượng vì dung lượng không đủ; chỉ 6/25 vừa vặn. Ví dụ `abilene`: tổng lưu lượng gấp 5 lần tổng dung lượng, và gấp 17 lần nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường.
- **Sự kiện (5 seed):** sau 10 sự kiện mức vừa, trung vị 18,7% luồng có đầu mút bị tắt và 6,0% bị cắt rời (tệ nhất 56,7%). Dung lượng còn lại khoảng 74% / 64% / 52% (nhẹ / vừa / nặng); dung lượng mất khoảng 26% / 36% / 48%.
- **Lộ trình dự phòng:** sau 10 sự kiện mức vừa, trung vị 23,6% luồng còn liên thông nhưng cả 10 lộ trình lập từ đầu đều hỏng (tệ nhất 38,4%).

## 9. Giả định và hạn chế (cần nêu trong báo cáo)

1. **Chi phí $\kappa d^2$** là suy luận từ FSPL (mục 4.2), không có nguồn trực tiếp.
2. **Pin:** không mô phỏng; "hết pin" là sự kiện ngẫu nhiên. Ni et al. cũng coi giới hạn pin là bước kiểm tra khả thi riêng, không đưa vào mô hình định tuyến.
3. **Link điểm–điểm trên topology viễn thông có sẵn**, không dựng lại theo bán kính sóng. Nếu dựng đồ thị đĩa đơn vị với tầm bằng link dài nhất, số cặp nút trong tầm gấp khoảng 3,4 lần (SNDlib) đến 6,6 lần (Zoo bản TopoHub) số link thật.
4. **Dữ liệu được chỉnh:** SNDlib co lưu lượng (15/26 mạng có luồng lớn hơn link lớn nhất); REPETITA bỏ nút (0, 0), gộp cạnh có hướng, bỏ luồng giữa các mảnh, hiệu chuẩn lại lưu lượng theo $\rho$ và $\gamma$. CC BY 4.0 yêu cầu nêu các thay đổi.
5. **Sự kiện nhẹ hơn thảm họa thật** vì không tắt nguồn/đích và không cắt đứt mạng.
6. **Link vô hướng dùng chung hai chiều** làm mạng chặt hơn dữ liệu REPETITA gốc.
7. Quy tắc nén/giãn luồng (lũy thừa $p$) do ta đặt; không có nguồn.
8. Nút trùng vị trí giữ nguyên nên một phần link có chi phí gần 0.
9. 5 instance cùng mạng không độc lập (mục 6).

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
| Lưu lượng | $\rho$ (đã cài, thay `target_util` + `max_demand_frac`); $\gamma$ chưa | $\rho$ và $\gamma$ |
| Hiệu chuẩn bằng LP | `min_max_utilization` + `calibrate_demands` (cho $\rho$) | Thêm $\gamma$ (quy tắc nén/giãn, chưa duyệt) |
| `uav_shutdown` | Chọn UAV bất kỳ | Chỉ UAV trung chuyển; mạng không có thì bỏ loại này |
| `link_failure` | Cạnh bất kỳ trong 25% đông nhất | Không chọn cạnh cầu |
| Số sự kiện | Cố định 10 | Dừng sớm khi hết sự kiện an toàn |
| Cận dưới LP, baseline MILP | Chưa có | Cận dưới LP và MILP (U8) |

## 11. Còn mở

- Giá trị cụ thể của $\rho$ và $\gamma$; quy tắc nén/giãn cuối cùng; việc xử lý khi không đạt $\gamma$ mục tiêu.
- Kế hoạch viết bộ đọc REPETITA (cần bạn duyệt theo `CLAUDE.md`).
- Biểu diễn đường đi (danh sách Yen $K=10$ hay mô hình theo từng cạnh) chưa chốt.
- SNDlib: dùng dung lượng lắp sẵn và nhiều module, giới hạn hop (3 file), luồng không tự đi nổi thì loại hay cắt.
