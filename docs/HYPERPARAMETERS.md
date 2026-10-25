# Siêu tham số

Trạng thái: **bản nháp để bàn sau** (ghi ngày 2026-10-24). Mọi giá trị "đề xuất" dưới đây chưa được duyệt. Mục "Đã chốt" ghi những gì bạn đã đồng ý. Số liệu đo được ghi kèm nguồn đo và giới hạn.

Tài liệu này chỉ nêu **ý nghĩa và cách chọn** các siêu tham số. Cách chuyển dataset thành mạng UAV (làm sạch, hình học, dung lượng, sự kiện, giả định) nằm ở `DATASETS_TO_UAV.md`.

## 1. Siêu tham số là gì và có 4 cách chọn

Siêu tham số là con số ta phải tự đặt trước khi chạy thí nghiệm vì dữ liệu không cho sẵn. Mỗi tham số thuộc đúng một trong bốn cách chọn:

| Cách chọn | Ý nghĩa |
|---|---|
| **Cố định** | Đổi con số không đổi kết luận (chỉ đổi đơn vị). Chọn một giá trị hợp lý và ghi rõ. |
| **Tự hiệu chuẩn** | Không chọn trực tiếp mà chọn *mục tiêu* (vd. mức đông đúc), để máy tìm con số đạt mục tiêu. |
| **Quét** | Không có "giá trị đúng". Chạy vài mức và báo cáo kết quả theo từng mức (phân tích độ nhạy). |
| **Theo dự án** | Đề bài hoặc `CLAUDE.md` đã quy định. |

Mọi giá trị phải nằm trong `configs/*.yaml`, không viết cứng trong code (theo `CLAUDE.md`).

## 2. Đã chốt

- Thêm hai siêu tham số $\rho$ (mức tải) và $\gamma$ (cỡ luồng), thay cho cách đặt tải và cắt luồng trước đây. **Cả hai đều là siêu tham số do ta đặt trực tiếp** (chốt 2026-10-24); để đặt được $\gamma$ riêng cần quy tắc nén/giãn độ chênh giữa luồng to và nhỏ. Dạng cụ thể của quy tắc (lũy thừa $p$) và cách xử lý khi không đạt $\gamma$ mục tiêu **chưa được duyệt** (mục 4).
- Số sự kiện thích ứng theo từng mạng: dừng sớm khi mạng hết sự kiện an toàn hoặc khi sự kiện làm mạng không chở nổi hết lưu lượng (quy tắc chặn, chốt 2026-10-25); `n_events` là số tối đa. Kịch bản ngắn được giữ lại và báo cáo số sự kiện thực tế.
- Các mức $\rho$ quét: $\{0{,}4;\ 0{,}6;\ 0{,}8\}$ (chốt 2026-10-25). **Mức chính của thí nghiệm động là $\rho = 0{,}4$**; $0{,}6$ và $0{,}8$ dùng cho phân tích độ nhạy. $\rho = 0{,}95$ chỉ dành cho Pha 1 (bài tĩnh), vì ở bài động không còn chỗ cho sự kiện nào.
- $\rho$ là một con số cố định cho mỗi instance, áp dụng một lần khi dựng instance (`calibrate_demands` trong `src/core/uav.py`); thuật toán không đổi nó khi chạy. Đã cài đặt, $\gamma$ thì chưa.
- Cận dưới là LP, baseline là MILP.
- Biểu diễn đường đi (danh sách Yen, $K=10$) **chưa chốt**, nên số lộ trình mỗi luồng $k$ chưa chọn.

## 3. $\rho$: mức tải

### 3.1 Hai tham số này để làm gì

Dữ liệu thô không cho biết bài toán khó đến đâu: cùng một bản đồ, lưu lượng nhân lên hay xuống thì độ khó thay đổi hẳn. $\rho$ và $\gamma$ là hai nút điều chỉnh độ khó đó, mỗi nút điều chỉnh một khía cạnh khác nhau:

| | Hỏi gì | Hình dung (bản đồ đường và xe tải) |
|---|---|---|
| $\rho$ | Tổng thể mạng đông đến mức nào? | Đường đông nhất đã đầy bao nhiêu phần trăm khi ta xếp xe khéo nhất |
| $\gamma$ | Luồng lớn nhất to đến mức nào so với một con đường? | Xe nặng nhất bằng bao nhiêu phần tải trọng một con đường |

Cần cả hai vì chúng gây ra hai loại khó khác nhau:

- $\rho$ cao làm bài toán **chật**: ít chỗ trống nên dễ phải bỏ luồng hoặc đi đường vòng.
- $\gamma$ lớn làm bài toán **khó xếp**: các luồng to như đồ nội thất, phải tính ghép khéo; khi các luồng nhỏ như cát thì việc không được tách luồng gần như không tốn gì, vì cát chia nhỏ tùy ý. Đã đo ở cấu hình trước đây: luồng điển hình chỉ bằng khoảng 0,6% một link, và MILP chỉ cách cận LP khoảng 0,07%, nên bài toán không tách luồng gần như giống bài toán tách luồng.

### 3.2 Định nghĩa

Xét phiên bản **cho phép tách luồng** của bài toán (LP), tìm cách định tuyến làm cho link đầy nhất đầy ít nhất có thể. Gọi $f$ là một cách định tuyến (tách luồng được) và $\mathrm{load}_e(f)$ là tổng lưu lượng nó đặt lên link $e$:

$$
z^{\star} \;=\; \min_{f,\,z}\; z
\qquad \text{với} \qquad
\begin{cases}
\text{mọi luồng } k \text{ được chở hết (đủ } d_k\text{)}, \\[2pt]
\mathrm{load}_e(f) \le z\,u_e, & \forall e \in E.
\end{cases}
$$

Khi đó $z^{\star}$ là mức sử dụng của link đầy nhất ở lời giải tốt nhất. **$\rho$ là giá trị ta muốn $z^{\star}$ đạt được.** (Đây là cách đo của REPETITA; cách đo cụ thể ghi trong bản đề xuất.)

### 3.3 Cách hiệu chuẩn

Nếu nhân mọi lưu lượng $d_k$ lên $s$ lần thì $z^{\star}$ cũng nhân lên đúng $s$ lần (bài toán tuyến tính). Nên chỉ cần giải LP **một lần** với lưu lượng hiện có để được $z^{\star}_0$, rồi nhân mọi lưu lượng với

$$
s \;=\; \frac{\rho}{z^{\star}_0}, \qquad d_k \;\leftarrow\; s\,d_k .
$$

**Ví dụ.** Mọi link có dung lượng 100. LP cho thấy với lưu lượng hiện tại, link đầy nhất dùng 25, tức $z^{\star}_0 = 0{,}25$. Muốn $\rho = 0{,}8$ thì nhân mọi lưu lượng với $s = 0{,}8 / 0{,}25 = 3{,}2$. Sau đó, ở lời giải tách luồng tốt nhất, link đầy nhất dùng đúng 80.

### 3.4 Ý nghĩa các mức

Các mức quét đã chốt cho bài động: $\rho \in \{0{,}4;\ 0{,}6;\ 0{,}8\}$, mức chính $0{,}4$ (xem mục 2). Bảng dưới là số đo MILP trước đó ở các mức tĩnh $0{,}6 / 0{,}8 / 0{,}95$; $0{,}4$ chưa đo MILP.

| $\rho$ | Hình dung | Đã đo (4 mạng SNDlib, 20 lộ trình/luồng, MILP 20 giây, một seed) |
|---|---|---|
| $0{,}6$ | Còn nhiều chỗ trống | Chưa đo |
| $0{,}8$ | Chặt vừa | MILP tối ưu trong 1,4–18,9 giây ở 3/4 mạng; mạng còn lại (`ta2`) hết giờ khi giữ nguyên tỉ lệ luồng |
| $0{,}95$ | Sắp kẹt | MILP hết giờ ở 3/4 mạng khi giữ nguyên tỉ lệ luồng, nhưng lời giải tìm được cách cận LP chỉ $\le 0{,}32\%$ |

### 3.5 Lưu ý quan trọng

- $\rho$ mô tả mạng ở **thời điểm đầu**. Sau các sự kiện dung lượng giảm và luồng dồn vào ít link còn lại nên mức đầy thực tế tăng rất nhanh. **Đã đo (2026-10-25, bộ sinh cũ chưa có quy tắc chặn, 4 mạng SNDlib):** mức đầy trung vị sau 10 sự kiện nhẹ / vừa / nặng là $3{,}7$ / $14$ / $255$ ở $\rho = 0{,}6$ và $1{,}8$ / $9{,}8$ / $188$ ở $\rho = 0{,}4$ (xem `docs/events/EVENTS_GENERATION.md` mục 7.1). Ước tính thô trước đây ($0{,}81$ / $0{,}94$ / $1{,}15$, giả sử dung lượng mất đều) **quá lạc quan** vì sự kiện cố ý nhắm vào link đông nhất.
- Vì vậy bộ sinh có quy tắc chặn (sự kiện làm mạng không chở nổi hết lưu lượng bị từ chối) và $\rho$ càng cao thì kịch bản càng ngắn: số sự kiện thực tế trung vị (nhẹ / vừa / nặng) là $10 / 6 / 4$ ở $\rho = 0{,}4$, $10 / 5 / 2$ ở $0{,}6$, $6 / 4 / 1$ ở $0{,}8$.
- $\rho \ge 1$ ở thời điểm đầu nghĩa là không chở hết được cả khi tách luồng; không nên dùng.
- Vì tính $\rho$ bằng LP theo từng cạnh, cách đo không phụ thuộc vào biểu diễn đường đi (danh sách Yen hay mô hình theo cạnh). Điều này quan trọng vì biểu diễn đường đi chưa chốt.

## 4. $\gamma$: cỡ luồng

### 4.1 Định nghĩa

$$
\gamma \;=\; \frac{\max_k d_k}{\operatorname{median}_{e \in E} u_e}
$$

tức là luồng lớn nhất chia cho dung lượng link trung vị (quy ước trung vị theo cách dự án vẫn dùng từ trước). Đề xuất quét $\gamma \in \{0{,}05;\ 0{,}25;\ 0{,}5\}$.

**Ví dụ.** Mọi link dung lượng 100:

| $\gamma$ | Luồng lớn nhất | Ý nghĩa |
|---|---|---|
| $0{,}05$ | $5$ | Mọi luồng rất nhỏ, 20 luồng lớn nhất mới đầy một link. Gần như cát |
| $0{,}25$ | $25$ | Bốn luồng lớn nhất đầy một link. Bắt đầu cần ghép khéo |
| $0{,}5$ | $50$ | Hai luồng lớn nhất đầy một link. Khó xếp |
| $1{,}2$ | $120$ | Lớn hơn cả một link: luồng này không có đường nào đi trọn vẹn, buộc phải bỏ |

$\gamma$ chỉ nói về **luồng lớn nhất**, không nói về phần còn lại của phân phối. Hai instance cùng $\gamma$ có thể có số luồng "to" rất khác nhau (cột "luồng $\ge 10\%$ link" trong thí nghiệm cho thấy điều đó).

**Dữ liệu tham chiếu.** REPETITA (sau khi chính họ hiệu chuẩn tải): luồng lớn nhất trung vị khoảng $0{,}27$ link trung vị, và 133/260 mạng có $\gamma \ge 0{,}25$. Luồng điển hình chỉ bằng $0{,}37\%$ link.

### 4.2 $\rho$ và $\gamma$ không độc lập

Nếu giữ nguyên tỉ lệ giữa các luồng của dữ liệu rồi chỉ nhân tất cả lên để đạt $\rho$, thì $\gamma$ không còn tự do: tăng $\rho$ làm luồng lớn nhất to lên theo. Phép đo gốc, theo cách đặt tải cũ (tải trung bình khi đi đường rẻ nhất, không cắt luồng):

| Mức tải cũ | Luồng lớn nhất / link trung vị (trung vị các mạng) | Phân vị 90 | Mạng có luồng lớn hơn một link |
|---|---|---|---|
| $0{,}3$ | $0{,}16$ | $0{,}52$ | 0/26 |
| $0{,}6$ | $0{,}31$ | $1{,}04$ | 4/26 |
| $0{,}8$ | $0{,}42$ | $1{,}38$ | 4/26 |

Muốn đặt $\gamma$ riêng, độc lập với $\rho$, cần một quy tắc **nén hoặc giãn** độ chênh giữa luồng to và luồng nhỏ.

### 4.3 Quy tắc lũy thừa — [Đề xuất, chưa duyệt]

Thay $d_k$ bằng $d_k^{\,p}$ rồi nhân lại cho đạt $\rho$:

$$
d_k' \;=\; s_p \, d_k^{\,p}, \qquad s_p \text{ chọn sao cho } z^{\star}(d') = \rho .
$$

- $p = 1$: giữ nguyên tỉ lệ gốc.
- $p < 1$: các luồng đều nhau hơn, luồng lớn nhất nhỏ đi so với phần còn lại, $\gamma$ giảm.
- $p > 1$: luồng to hơn nữa, luồng nhỏ nhỏ hơn nữa, $\gamma$ tăng.

**Quy trình (đề xuất):**

1. Với một giá trị $p$, tính $d_k^{\,p}$.
2. Giải LP, nhân lưu lượng cho đạt $\rho$ (mục 3.3).
3. Đo $\gamma$. Điều chỉnh $p$ (tìm kiếm trên khoảng) sao cho $\gamma$ đo được bằng $\gamma$ mục tiêu.
4. Nếu không đạt (mạng có luồng gốc gần như đều nhau, ví dụ `pioro40`), giữ instance, ghi lại $\gamma$ thật và đánh dấu "không đạt mục tiêu"; **không loại mạng**.

### 4.4 Số đo thử

4 mạng SNDlib, $\rho = 0{,}95$, 20 lộ trình/luồng, MILP 20 giây, một seed. REPETITA chưa có bộ đọc nên chưa chạy trên dữ liệu REPETITA.

| Mạng | $p$ | $\gamma$ đo được | MILP | Cách cận LP |
|---|---|---|---|---|
| `germany50` | $0{,}5$ | $0{,}09$ | hết giờ | $0{,}09\%$ |
| `germany50` | $1$ | $0{,}43$ | hết giờ | $0{,}32\%$ |
| `germany50` | $2$ | $1{,}16$ | buộc bỏ 2 luồng | không so sánh được |
| `pioro40` | $0{,}5\ /\ 1\ /\ 2$ | $0{,}01\ /\ 0{,}01\ /\ 0{,}02$ | hết giờ | $0{,}03$–$0{,}06\%$ |
| `janos-us-ca` | $0{,}5$ | $0{,}05$ | tối ưu (8 s) | $0{,}01\%$ |
| `janos-us-ca` | $1$ | $0{,}38$ | tối ưu (12 s) | $0{,}06\%$ |
| `janos-us-ca` | $2$ | $0{,}88$ | tối ưu (3,5 s) | $13{,}9\%$ |
| `ta2` | $0{,}5$ | $0{,}07$ | hết giờ | $0{,}10\%$ |
| `ta2` | $1$ | $0{,}33$ | hết giờ | $0{,}23\%$ |
| `ta2` | $2$ | $0{,}84$ | hết giờ, buộc bỏ 1 luồng | không so sánh được |

Đọc kết quả:

- Giữ nguyên tỉ lệ ($p=1$) đã cho $\gamma$ khoảng $0{,}33$–$0{,}43$ ở 3/4 mạng, và làm MILP hết giờ ở 3/4 mạng, nhưng lời giải sát cận LP.
- Giãn luồng ($p=2$) tạo ra bài toán khó thật về chất lượng (khoảng cách $14\%$ ở `janos-us-ca`) hoặc buộc phải bỏ luồng.
- Nén luồng ($p=0{,}5$) luôn dễ về chất lượng.
- Quy tắc lũy thừa không điều khiển được mọi mạng: `pioro40` gần như không đổi theo $p$.
- Khi buộc phải bỏ luồng, mục tiêu bị phạt chi phối nên khoảng cách không còn ý nghĩa.

### 4.5 Cách kiểm tra khi cài đặt (đề xuất)

- Sau hiệu chuẩn, giải lại LP mức sử dụng tối đa: kết quả phải bằng $\rho$ trong sai số nhỏ.
- $\gamma$ đo được phải bằng $\gamma$ mục tiêu, hoặc instance phải bị đánh dấu "không đạt" cùng $\gamma$ thật.
- Với $p=1$ tỉ lệ giữa các luồng phải giữ nguyên dữ liệu gốc.
- Hiệu chuẩn tái lập được với cùng seed.

## 5. Bảng siêu tham số

| Tham số | Nghĩa đơn giản | Hiện tại | Cách chọn | Giá trị đề xuất và lý do | Trạng thái |
|---|---|---|---|---|---|
| `area_km` | Cạnh vùng thảm họa (km) | $10$ | Cố định | Giữ $10$. Đổi số này nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. $10\times10$ km $=100$ km², cùng bậc với vùng thảm họa 869 km² trong Ni et al. (2026). | Đề xuất |
| `cost_scale` ($\kappa$) | Đơn giá theo khoảng cách bình phương | $1$ | Cố định | Giữ $1$, cùng lý do. Hệ quả: $\lambda$ phải tính theo đơn vị chi phí (vd. một nửa chi phí trung bình của một luồng). | Đề xuất |
| $\rho$ | Mức tải: link đầy nhất dùng bao nhiêu % dung lượng ở lời giải LP | cách đặt tải cũ (tải trung bình $0{,}3$) | Tự hiệu chuẩn + quét | Quét $0{,}6 / 0{,}8 / 0{,}95$. Đã đo: tải thấp quá dễ, tải cao làm MILP hết giờ. REPETITA dùng $0{,}9$. Chi tiết: mục 3 | Đã chốt tham số, mức chưa chốt |
| $\gamma$ | Luồng lớn nhất bằng bao nhiêu phần một link | cách cắt luồng cũ (trần $0{,}5$ link trung vị) | Quét | Đề xuất $0{,}05 / 0{,}25 / 0{,}5$. Chi tiết: mục 4. Không độc lập với $\rho$ nếu giữ tỉ lệ luồng gốc (mục 4.2) | Đã chốt tham số, mức và quy tắc nén/giãn chưa chốt |
| `num_demands` ($K$) | Số luồng | tất cả | Tự hiệu chuẩn | Được điều chỉnh để đạt $\rho$; không chọn tay. | Đề xuất |
| $k$ | Số lộ trình dự phòng mỗi luồng | $5$–$10$ | Chưa quyết | Chỉ có nghĩa nếu giữ biểu diễn "chọn trong danh sách". | **Mở** |
| `n_events` ($T$) | Số sự cố tối đa trong một kịch bản | $10$ | Theo dự án | $10$, dừng sớm nếu mạng hết sự kiện an toàn. | Đã chốt (U4) |
| Hệ số nghẽn | Đường nghẽn còn bao nhiêu % | $0{,}3$–$0{,}7$ | Theo dự án | Giữ nguyên theo yêu cầu dự án. | Theo dự án |
| Mức nhẹ / vừa / nặng | Độ mạnh của kịch bản | 3 mức | Theo dự án | Giữ 3 mức. Nên định nghĩa theo kết quả: đo được dung lượng mất sau 10 sự kiện khoảng $26\%$ / $36\%$ / $48\%$. Ni et al. dùng tỉ lệ hỏng $30$–$70\%$. | Đề xuất |
| `flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac` | Mỗi sự kiện bốc trong top bao nhiêu % ứng viên an toàn xếp theo tải LP (đứt: cạnh theo khối lượng; nghẽn: cạnh theo độ đầy; tự ngắt: UAV trung chuyển theo khối lượng đi qua) | $0{,}25$ cả ba | Quét | $0{,}25$ là con số ngẫu nhiên. Quét $0{,}1 / 0{,}25 / 0{,}5$. Đã cài đặt (không chọn cầu, không tăng số mảnh). | Đề xuất |
| Hệ số phạt bỏ luồng | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | $10\times$ | Quét | Kiểm tra kết quả không đổi khi lên $100\times$. Chưa chạy kiểm tra này. | Đề xuất |
| $\lambda$ | Phạt mỗi lần đổi đường | $0$ ở Pha 1 | Quét | Sau Pha 1: $0{,}1 / 0{,}5 / 1 / 2$ lần chi phí trung bình của một luồng. | Đề xuất |

## 6. Quy trình chốt các mức (sau khi duyệt)

1. **Thử nhỏ (pilot):** với 5–6 mạng đại diện và mỗi cặp mức $(\rho, \gamma)$, đo khoảng cách LP–MILP và thời gian MILP.
2. **Gắn nhãn dễ / vừa / khó:** khoảng cách gần $0\%$ là dễ, khoảng $1\%$ là vừa, vài $\%$ hoặc MILP hết giờ là khó.
3. **Ghi các mức vào `configs/*.yaml`.**
4. **Báo cáo kết quả theo từng mức**, không chọn một mức duy nhất.

## 7. Số liệu đã đo làm căn cứ

Tất cả đo trên SNDlib bằng code của repo, seed 0, trừ khi ghi khác. Script nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`. Số đo về dữ liệu thô và sự kiện nằm ở `DATASETS_TO_UAV.md` mục 8.

- **Độ lớn luồng sau khi co theo cách đặt tải cũ (tải trung bình $0{,}3$):** luồng điển hình bằng $0{,}57\%$ link trung vị; phân vị 90 là $1{,}9\%$; luồng lớn nhất (trung vị các mạng) là $15{,}7\%$; chỉ 5/26 mạng có luồng lớn nhất từ $25\%$ link trở lên.
- **Độ khó ở $0{,}3$:** 8/25 mạng (trừ `brain`) không bị quá tải khi đi đường rẻ nhất. 17/25 mạng còn lại cần tối ưu nhưng MILP (HiGHS, giới hạn 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong $0{,}0$–$3{,}4$ giây; khoảng cách so với cận LP từ $0\%$ đến $1{,}6\%$.
- **Độ khó ở $0{,}8$ (4 mạng):** MILP hết 60 giây vẫn chưa chứng minh được tối ưu; lời giải tốt nhất cách cận LP $\le 1{,}14\%$.
- **Số lộ trình $k$:** ở tải đông, $k=10$ kém $k=30$ tới $39\%$ (`germany50`, tải $0{,}8$; phần chênh gồm cả phạt bỏ luồng, chưa tách riêng).
- **Thí nghiệm $\gamma$ (4 mạng SNDlib, $\rho$ theo định nghĩa REPETITA, 20 lộ trình/luồng, MILP giới hạn 20 giây):** xem mục 4.4.

## 8. Giới hạn và điều chưa kiểm chứng

- Mọi phép đo chạy một seed và trong phạm vi 10 lộ trình mỗi luồng.
- Quy tắc nén/giãn cho $\gamma$ mới thử trong thí nghiệm 4 mạng (mục 4.4); chưa chạy trên dữ liệu REPETITA, chưa duyệt dạng cuối.
- Mức $\rho$ đã đo trên kịch bản sau sự kiện chỉ với 4 mạng SNDlib và 10 seed (mục 3.5); chưa đo trên REPETITA và chưa đo MILP ở $\rho = 0{,}4$.
- Hệ số phạt bỏ luồng $10\times \to 100\times$ chưa kiểm tra.
