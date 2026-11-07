# Mô tả các sự kiện sử dụng trong bài toán

Tài liệu này trả lời câu hỏi: mạng có thể gặp những sự kiện nào, mỗi sự kiện làm gì, và khả năng gặp từng loại là bao nhiêu. Cách chọn đối tượng bị tác động (cạnh nào, UAV nào) nằm ở `EVENTS_GENERATION.md`. Mọi con số dưới đây lấy từ `configs/events.yaml`.

## 1. Ba loại sự kiện

Một **sự kiện** là một thay đổi của mạng tại thời điểm $t$. Mạng $G_{t-1}$ trước sự kiện thành $G_t$ sau sự kiện. Mỗi lượt $t$ có đúng **một** sự kiện, nhưng một sự kiện có thể tác động nhiều cạnh cùng lúc.

Ví dụ đời thường (mạng đường bộ): đứt cạnh là sập một cây cầu; nghẽn là một con đường bị ngập nên chỉ còn đi được một phần; UAV tự ngắt là một ngã tư bị đóng cửa hoàn toàn cùng mọi con đường dẫn vào nó.

| Loại | Điều xảy ra | Kích thước tác động |
|---|---|---|
| `link_failure` (đứt cạnh) | Một số cạnh biến mất hẳn. Luồng đang đi qua chúng buộc phải đổi đường. | 1–3 cạnh, tùy mức |
| `congestion` (nghẽn) | Dung lượng một số cạnh bị nhân với hệ số $\beta<1$. Cạnh vẫn còn nhưng chở được ít hơn. Nếu tải hiện tại vượt dung lượng mới thì lời giải cũ bị quá tải. | 1–3 cạnh, $\beta$ trong khoảng cho trước, tùy mức |
| `uav_shutdown` (UAV tự ngắt) | Một UAV biến mất cùng mọi cạnh nối với nó. Dùng để mô phỏng "hết pin": dataset không có dữ liệu pin nên ta không mô phỏng pin, chỉ mô phỏng việc UAV ngừng hoạt động. | Đúng 1 UAV |

Các quy tắc an toàn áp dụng cho mọi loại (chi tiết ở `EVENTS_GENERATION.md` mục 4):
- Sự kiện **không bao giờ** làm số thành phần liên thông của mạng tăng lên (không cắt mạng thành hai mảnh).
- `uav_shutdown` **không bao giờ** chọn UAV là nguồn hoặc đích của một luồng. Nếu không UAV nào đủ điều kiện thì loại sự kiện này không xảy ra trên mạng đó (hoặc ở lượt đó).
- **Quy tắc chặn** (`feasibility_guard`, `max_tries` trong `configs/events.yaml`): Sự kiện chỉ được nhận nếu sau đó LP tham chiếu không phải bỏ thêm luồng hoặc để thêm cạnh quá tải. Kịch bản có thể ngắn hơn `n_events`; số sự kiện thực tế được giữ và báo cáo (`EVENTS_GENERATION.md` mục 5.1).
- `congestion` **không nghẽn lại cạnh đã nghẽn**, nên hệ số $\beta$ không nhân dồn trên cùng một cạnh.
- Sự kiện chỉ nhắm vào cạnh hoặc UAV **đang có tải** theo lời giải LP tham chiếu, để sự kiện thật sự gây khó cho lời giải cũ.

## 2. Ba mức nhẹ / vừa / nặng

Mức độ thuộc về **cả kịch bản**, không thuộc từng loại sự kiện. Nó đặt ba thứ: xác suất bốc từng loại, số cạnh bị tác động mỗi lần, và mức giảm dung lượng.

| Tham số | Nhẹ | Vừa | Nặng |
|---|---|---|---|
| Xác suất bốc `link_failure` | 0,45 | 0,35 | 0,30 |
| Xác suất bốc `congestion` | 0,45 | 0,40 | 0,35 |
| Xác suất bốc `uav_shutdown` | 0,10 | 0,25 | 0,35 |
| Số cạnh bị đứt mỗi lần (`failure_edges`) | 1 | 1–2 | 2–3 |
| Số cạnh bị nghẽn mỗi lần (`congestion_edges`) | 1 | 1–2 | 2–3 |
| Hệ số dung lượng còn lại $\beta$ (`congestion_factor`) | 0,6–0,8 | 0,5–0,7 | 0,4–0,6 |

Số cạnh trong một lần là số nguyên bốc đều trong khoảng. Hệ số $\beta$ bốc đều trong khoảng, mỗi cạnh một giá trị riêng. Cả hai bốc theo seed của kịch bản.

Các thông số chung (cho cả ba mức):

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `n_events` | 10 | Số sự kiện tối đa mỗi kịch bản (có thể ít hơn do hết sự kiện an toàn hoặc do quy tắc chặn) |
| `feasibility_guard` | `true` | Bật quy tắc chặn sự kiện làm mạng vô nghiệm |
| `max_tries` | 5 | Số lần bốc lại mỗi loại khi quy tắc chặn từ chối |
| `flow_top_frac` | 0,5 | Đứt cạnh: chọn trong 50% cạnh chở nhiều nhất |
| `congestion_top_frac` | 0,5 | Nghẽn: chọn trong 50% cạnh đầy nhất |
| `shutdown_top_frac` | 0,25 | Tự ngắt: chọn trong 25% UAV trung chuyển bận nhất |

## 3. "Xác suất" nghĩa là gì

Trọng số trong bảng ở mục 2 là **xác suất bốc** loại sự kiện cho mỗi lượt $t$. Nó chưa phải xác suất loại đó **thực sự xảy ra**, vì loại được bốc có thể không có mục tiêu an toàn (ví dụ UAV nào tắt cũng làm mạng tách đôi, hoặc mạng không có UAV trung chuyển).

Khi đó bộ sinh thử loại tiếp theo trong thứ tự ưu tiên, **cho cùng lượt $t$**. Thứ tự này được bốc có trọng số không lặp: loại đầu theo xác suất ở bảng, loại thứ hai theo xác suất ở bảng sau khi bỏ loại đầu và chuẩn hóa lại. Mỗi sự kiện trong file kịch bản ghi cả `drawn_kind` (loại đã bốc) và `kind` (loại thực sự xảy ra).

**Trường hợp thường gặp nhất: mạng không có UAV trung chuyển** (đo được: 5/26 mạng SNDlib có; REPETITA ma trận mọi cặp nút thì không mạng nào có). Khi đó `uav_shutdown` luôn bị thay, và xác suất thực sự là:

| Mức | `link_failure` | `congestion` | `uav_shutdown` |
|---|---|---|---|
| Nhẹ | $0{,}45 + 0{,}10\cdot\frac{0{,}45}{0{,}90} = 0{,}500$ | $0{,}500$ | 0 |
| Vừa | $0{,}35 + 0{,}25\cdot\frac{0{,}35}{0{,}75} \approx 0{,}467$ | $\approx 0{,}533$ | 0 |
| Nặng | $0{,}30 + 0{,}35\cdot\frac{0{,}30}{0{,}65} \approx 0{,}462$ | $\approx 0{,}538$ | 0 |

(Đã kiểm tra bằng mô phỏng 100.000 lần bốc với trọng số mức vừa: `link_failure` ra 0,464, sát giá trị tính 0,467.) Với mạng có UAV trung chuyển, xác suất thực sự gần bảng ở mục 2 nhưng vẫn lệch nhẹ ở những lượt mà UAV nào cũng không an toàn, và ở những lượt mà không cạnh nào còn an toàn để đứt (khi đó loại bị thay đổi theo cùng cách).

Hệ quả cho báo cáo: kết quả nên được phân tích theo **loại thực sự xảy ra**, và nên nêu số lần mỗi loại xảy ra. Các mạng không có UAV trung chuyển không có sự kiện `uav_shutdown`, nên không so sánh được khả năng chịu loại sự kiện này trên chúng.

## 4. Một ví dụ thật

Mạng `sun`, mức nặng, seed 0 (sinh bằng `scripts/make_scenarios.py`). Sự kiện 1 là `uav_shutdown` trúng UAV số 23, có tải LP là khoảng 71,7 đơn vị lưu lượng đi qua nó. Các sự kiện sau là `congestion` và `link_failure` trên mạng đã mất UAV 23. Cận dưới LP đi từ khoảng 17.888 ở $G_0$ lên khoảng 31.780 ở $G_{10}$, tức là mạng sau 10 sự kiện đắt hơn khoảng 1,8 lần (số đo lại ngày 2026-11-07 sau khi đổi sang haversine) (xem lưu ý về lưu lượng bị bỏ ở `EVENTS_GENERATION.md` mục 7).
