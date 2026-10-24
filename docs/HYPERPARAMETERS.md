# Siêu tham số của bước chuyển dataset thành mạng UAV

Trạng thái: **bản nháp để bàn sau** (ghi ngày 2026-10-24). Mọi giá trị "đề xuất" dưới đây chưa được duyệt. Mục "Đã chốt" ghi những gì bạn đã đồng ý. Số liệu đo được ghi kèm nguồn đo và giới hạn.

## 1. Siêu tham số là gì và có 4 cách chọn

Siêu tham số là con số ta phải tự đặt trước khi chạy thí nghiệm vì dữ liệu không cho sẵn. Mỗi tham số thuộc đúng một trong bốn cách chọn:

| Cách chọn | Ý nghĩa |
|---|---|
| **Cố định** | Đổi con số không đổi kết luận (chỉ đổi đơn vị). Chọn một giá trị hợp lý và ghi rõ. |
| **Tự hiệu chuẩn** | Không chọn trực tiếp mà chọn *mục tiêu* (vd. mức đông đúc), để máy tìm con số đạt mục tiêu. |
| **Quét** | Không có "giá trị đúng". Chạy vài mức và báo cáo kết quả theo từng mức (phân tích độ nhạy). |
| **Theo dự án** | Đề bài hoặc `CLAUDE.md` đã quy định. |

Mọi giá trị phải nằm trong `configs/*.yaml`, không viết cứng trong code (theo `CLAUDE.md`).

## 2. Thứ tự các bước chuyển dữ liệu

1. Đọc mạng (bản đồ, dung lượng, luồng).
2. Xác định UAV nào được phép bị tắt: chỉ UAV không phải nguồn/đích của luồng nào (mục 6, đã chốt).
3. Chỉnh lưu lượng theo ρ và γ (mục 4).
4. Sinh sự kiện.

## 3. Đã chốt

- Thêm hai siêu tham số **ρ** (mức tải) và **γ** (cỡ luồng), thay cho cách đặt tải và cắt luồng trước đây. **Cả hai đều là siêu tham số do ta đặt trực tiếp** (chốt 2026-10-24); để đặt được γ riêng cần quy tắc nén/giãn độ chênh giữa luồng to và nhỏ. Dạng cụ thể của quy tắc (lũy thừa p) và cách xử lý khi không đạt γ mục tiêu **chưa được duyệt** (mục 4.4).
- Sự kiện không bao giờ làm chết nguồn hoặc đích của một luồng. Cách thực hiện (chốt 2026-10-24): **chỉ mạng nào có UAV chỉ làm trung chuyển mới bật sự kiện "UAV tự ngắt"**, mạng khác giữ nguyên và bỏ sự kiện này. Không dùng cách chia τ.
- Topology Zoo: 9 mạng REPETITA có mọi UAV ở tọa độ (0, 0) (Cudi, Azrena, Harnet, Twaren, Uninet, Singaren, Ai3, JanetExternal, Nsfcnet) bị xóa vì không còn UAV nào; còn 251 mạng.
- Sự kiện không được cắt đứt mạng; số sự kiện thích ứng theo từng mạng.
- LP làm cận dưới, MILP làm baseline.
- Nguồn dữ liệu Topology Zoo: dùng **REPETITA**, chỉ bỏ các UAV có tọa độ (0, 0) (UAV chưa biết vị trí); **không thêm bộ lọc nào khác** (không giữ mảnh liên thông lớn nhất, không loại mạng nhỏ).
- Xử lý dữ liệu REPETITA (chốt 2026-10-24):
  - R1-a: giữ mọi UAV; luồng giữa hai mảnh không có đường nối không đưa vào bài toán.
  - R2-a: dùng cả 5 ma trận lưu lượng của thư mục `inverseCapacity`; mỗi cặp (mạng, ma trận) là một instance riêng (5 instance mỗi mạng).
  - R3-a: giữ mô hình vô hướng, dùng dung lượng một chiều làm dung lượng chung (nhờ ρ nên hệ số nhân không ảnh hưởng).
  - R4-a: giữ nguyên UAV trùng vị trí (chi phí link gần 0).
- Biểu diễn đường đi (danh sách Yen, K = 10) **chưa chốt**, nên số lộ trình mỗi luồng (k) chưa chọn.

## 4. ρ và γ: mô tả chi tiết

### 4.1 Hai tham số này để làm gì

Dữ liệu thô không cho biết bài toán khó đến đâu: cùng một bản đồ, lưu lượng nhân lên hay xuống thì độ khó thay đổi hẳn. ρ và γ là hai nút điều chỉnh độ khó đó, mỗi nút điều chỉnh một khía cạnh khác nhau:

| | Hỏi gì | Hình dung (bản đồ đường và xe tải) |
|---|---|---|
| **ρ** | Tổng thể mạng đông đến mức nào? | Đường đông nhất đã đầy bao nhiêu phần trăm khi ta xếp xe khéo nhất |
| **γ** | Luồng lớn nhất to đến mức nào so với một con đường? | Xe nặng nhất bằng bao nhiêu phần tải trọng một con đường |

Cần cả hai vì chúng gây ra hai loại khó khác nhau:

- ρ cao làm bài toán **chật**: ít chỗ trống nên dễ phải bỏ luồng hoặc đi đường vòng.
- γ lớn làm bài toán **khó xếp**: các luồng to như đồ nội thất, phải tính ghép khéo; khi các luồng nhỏ như cát thì việc không được tách luồng gần như không tốn gì, vì cát chia nhỏ tùy ý. Đã đo ở cấu hình trước đây: luồng điển hình chỉ bằng khoảng 0,6% một link, và MILP chỉ cách cận LP khoảng 0,07%, nên bài toán không tách luồng gần như giống bài toán tách luồng.

### 4.2 ρ: mức tải

**Định nghĩa.** Xét phiên bản **cho phép tách luồng** của bài toán (LP), tìm cách định tuyến làm cho link đầy nhất đầy ít nhất có thể:

$$
z^{\star} = \min z \quad \text{sao cho} \quad \text{mọi luồng được chở hết},\ \ \mathrm{load}_e \le z \cdot u_e \ \ \forall e \in E
$$

Khi đó $z^{\star}$ là mức sử dụng của link đầy nhất ở lời giải tốt nhất. **ρ là giá trị ta muốn $z^{\star}$ đạt được.** (Đây là cách đo của REPETITA; cách đo cụ thể ghi trong bản đề xuất.)

**Cách hiệu chuẩn.** Nếu nhân mọi lưu lượng $d_k$ lên $s$ lần thì $z^{\star}$ cũng nhân lên đúng $s$ lần (bài toán tuyến tính). Nên chỉ cần giải LP **một lần** với lưu lượng hiện có để được $z^{\star}_0$, rồi nhân mọi lưu lượng với $s = \rho / z^{\star}_0$.

**Ví dụ.** Mọi link có dung lượng 100. LP cho thấy với lưu lượng hiện tại, link đầy nhất dùng 25, tức $z^{\star}_0 = 0{,}25$. Muốn $\rho = 0{,}8$ thì nhân mọi lưu lượng với $0{,}8 / 0{,}25 = 3{,}2$. Sau đó, ở lời giải tách luồng tốt nhất, link đầy nhất dùng đúng 80.

**Ý nghĩa các mức (đề xuất quét 0,6 / 0,8 / 0,95).**

| ρ | Hình dung | Đã đo (4 mạng SNDlib, 20 lộ trình/luồng, MILP 20 giây, một seed) |
|---|---|---|
| 0,6 | Còn nhiều chỗ trống | Chưa đo |
| 0,8 | Chặt vừa | MILP tối ưu trong 1,4–18,9 giây ở 3/4 mạng; mạng còn lại (`ta2`) hết giờ khi giữ nguyên tỉ lệ luồng |
| 0,95 | Sắp kẹt | MILP hết giờ ở 3/4 mạng khi giữ nguyên tỉ lệ luồng, nhưng lời giải tìm được cách cận LP chỉ ≤ 0,32% |

**Lưu ý quan trọng.**

- ρ mô tả mạng ở **thời điểm đầu**. Sau các sự kiện dung lượng giảm (đo ở SNDlib: dung lượng còn lại khoảng 74% / 64% / 52% sau 10 sự kiện mức nhẹ / vừa / nặng), mức sử dụng thực tế tăng lên. **Ước tính thô** (giả sử dung lượng mất đều, thực tế không đều): ρ = 0,6 thành khoảng 0,81 / 0,94 / 1,15 sau sự kiện, ρ = 0,8 thành khoảng 1,08 / 1,25 / 1,54. Giá trị trên 1 nghĩa là không thể chở hết ngay cả khi tách luồng, nên một phần luồng buộc bị bỏ. Vì vậy các mức ρ cao có thể không hợp với kịch bản nhiều sự kiện nặng; đây là điều cần cân nhắc khi chốt các mức, chưa được đo.
- ρ ≥ 1 ở thời điểm đầu nghĩa là không chở hết được cả khi tách luồng; không nên dùng.
- Vì tính ρ bằng LP theo từng cạnh, cách đo không phụ thuộc vào biểu diễn đường đi (danh sách Yen hay mô hình theo cạnh), điều này quan trọng vì biểu diễn đường đi chưa chốt.

### 4.3 γ: cỡ luồng

**Định nghĩa.**

$$
\gamma = \frac{\max_k d_k}{\operatorname{median}_e u_e}
$$

tức là luồng lớn nhất chia cho dung lượng link trung vị (quy ước trung vị theo cách dự án vẫn dùng từ trước).

**Ví dụ.** Mọi link dung lượng 100:

| γ | Luồng lớn nhất | Ý nghĩa |
|---|---|---|
| 0,05 | 5 | Mọi luồng rất nhỏ, 20 luồng lớn nhất mới đầy một link. Gần như cát |
| 0,25 | 25 | Bốn luồng lớn nhất đầy một link. Bắt đầu cần ghép khéo |
| 0,5 | 50 | Hai luồng lớn nhất đầy một link. Khó xếp |
| 1,2 | 120 | Lớn hơn cả một link: luồng này không có đường nào đi trọn vẹn, buộc phải bỏ |

γ chỉ nói về **luồng lớn nhất**, không nói về phần còn lại của phân phối. Hai instance cùng γ có thể có số luồng "to" rất khác nhau (cột "luồng ≥ 10% link" trong thí nghiệm cho thấy điều đó).

**Dữ liệu tham chiếu.** REPETITA (sau khi chính họ hiệu chuẩn tải): luồng lớn nhất trung vị khoảng 0,27 link trung vị, và 133/260 mạng có γ từ 0,25 trở lên. Luồng điển hình chỉ bằng 0,37% link.

### 4.4 ρ và γ không độc lập, và cách xử lý (đã chốt: cả hai là siêu tham số)

Nếu giữ nguyên tỉ lệ giữa các luồng của dữ liệu rồi chỉ nhân tất cả lên để đạt ρ, thì γ không còn tự do: tăng ρ làm luồng lớn nhất to lên theo. Muốn đặt γ riêng, độc lập với ρ, cần một quy tắc **nén hoặc giãn** độ chênh giữa luồng to và luồng nhỏ.

**[Đề xuất, chưa duyệt] quy tắc lũy thừa.** Thay $d_k$ bằng $d_k^{\,p}$ rồi nhân lại cho đạt ρ:

- $p = 1$: giữ nguyên tỉ lệ gốc.
- $p < 1$: các luồng đều nhau hơn, luồng lớn nhất nhỏ đi so với phần còn lại, γ giảm.
- $p > 1$: luồng to hơn nữa, luồng nhỏ nhỏ hơn nữa, γ tăng.

**[Đề xuất, chưa duyệt] quy trình.**

1. Với một giá trị $p$, tính $d_k^{\,p}$.
2. Giải LP, nhân lưu lượng cho đạt ρ (mục 4.2).
3. Đo γ. Điều chỉnh $p$ (tìm kiếm trên khoảng) sao cho γ đo được bằng γ mục tiêu.
4. Nếu không đạt (mạng có luồng gốc gần như đều nhau, ví dụ `pioro40`), giữ instance, ghi lại γ thật và đánh dấu "không đạt mục tiêu"; **không loại mạng**.

### 4.5 Số đo thử (4 mạng SNDlib, ρ = 0,95, 20 lộ trình/luồng, MILP 20 giây, một seed)

REPETITA chưa có bộ đọc nên chưa chạy trên dữ liệu REPETITA.

| Mạng | p | γ đo được | MILP | Cách cận LP |
|---|---|---|---|---|
| `germany50` | 0,5 | 0,09 | hết giờ | 0,09% |
| `germany50` | 1 | 0,43 | hết giờ | 0,32% |
| `germany50` | 2 | 1,16 | buộc bỏ 2 luồng | không so sánh được |
| `pioro40` | 0,5 / 1 / 2 | 0,01 / 0,01 / 0,02 | hết giờ | 0,03–0,06% |
| `janos-us-ca` | 0,5 | 0,05 | tối ưu (8 s) | 0,01% |
| `janos-us-ca` | 1 | 0,38 | tối ưu (12 s) | 0,06% |
| `janos-us-ca` | 2 | 0,88 | tối ưu (3,5 s) | 13,9% |
| `ta2` | 0,5 | 0,07 | hết giờ | 0,10% |
| `ta2` | 1 | 0,33 | hết giờ | 0,23% |
| `ta2` | 2 | 0,84 | hết giờ, buộc bỏ 1 luồng | không so sánh được |

Đọc kết quả:

- Giữ nguyên tỉ lệ ($p=1$) đã cho γ khoảng 0,33–0,43 ở 3/4 mạng, và làm MILP hết giờ ở 3/4 mạng, nhưng lời giải sát cận LP.
- Giãn luồng ($p=2$) tạo ra bài toán khó thật về chất lượng (khoảng cách 14% ở `janos-us-ca`) hoặc buộc phải bỏ luồng.
- Nén luồng ($p=0{,}5$) luôn dễ về chất lượng.
- Quy tắc lũy thừa không điều khiển được mọi mạng: `pioro40` gần như không đổi theo $p$.
- Khi buộc phải bỏ luồng, mục tiêu bị phạt chi phối nên khoảng cách không còn ý nghĩa.

### 4.6 Cách kiểm tra khi cài đặt (đề xuất)

- Sau hiệu chuẩn, giải lại LP mức sử dụng tối đa: kết quả phải bằng ρ trong sai số nhỏ.
- γ đo được phải bằng γ mục tiêu, hoặc instance phải bị đánh dấu "không đạt" cùng γ thật.
- Với $p=1$ tỉ lệ giữa các luồng phải giữ nguyên dữ liệu gốc.
- Hiệu chuẩn tái lập được với cùng seed.

## 5. Bảng siêu tham số

| Tham số | Nghĩa đơn giản | Hiện tại | Cách chọn | Giá trị đề xuất và lý do | Trạng thái |
|---|---|---|---|---|---|
| `area_km` | Cạnh vùng thảm họa (km) | 10 | Cố định | Giữ 10. Đổi số này nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. 10×10 km = 100 km², cùng bậc với vùng thảm họa 869 km² trong Ni et al. (2026). | Đề xuất |
| `cost_scale` | Đơn giá theo khoảng cách bình phương | 1 | Cố định | Giữ 1, cùng lý do. Hệ quả: λ phải tính theo đơn vị chi phí (vd. một nửa chi phí trung bình của một luồng). | Đề xuất |
| **ρ** | Mức tải: link đầy nhất dùng bao nhiêu % dung lượng ở lời giải LP | cách đặt tải cũ (tải trung bình 0,3) | Tự hiệu chuẩn + quét | Quét 0,6 / 0,8 / 0,95. Đã đo: tải thấp quá dễ, tải cao làm MILP hết giờ. REPETITA dùng 0,9. Chi tiết: mục 4.2 | Đã chốt tham số, mức chưa chốt |
| **γ** | Luồng lớn nhất bằng bao nhiêu phần một link | cách cắt luồng cũ (trần 0,5 link trung vị) | Quét | Đề xuất 0,05 / 0,25 / 0,5. Chi tiết: mục 4.3. Không độc lập với ρ nếu giữ tỉ lệ luồng gốc (mục 4.4) | Đã chốt tham số, mức và quy tắc nén/giãn chưa chốt |
| `num_demands` (K) | Số luồng | tất cả | Tự hiệu chuẩn | Được điều chỉnh để đạt ρ; không chọn tay. | Đề xuất |
| k | Số lộ trình dự phòng mỗi luồng | 5–10 | Chưa quyết | Chỉ có nghĩa nếu giữ biểu diễn "chọn trong danh sách". | **Mở** |
| `n_events` | Số sự cố trong một kịch bản | 10 | Theo dự án | 10, dừng sớm nếu mạng hết sự kiện an toàn. | Đã chốt (U4) |
| Hệ số nghẽn | Đường nghẽn còn bao nhiêu % | 0,3–0,7 | Theo dự án | Giữ nguyên theo yêu cầu dự án. | Theo dự án |
| Mức nhẹ / vừa / nặng | Độ mạnh của kịch bản | 3 mức | Theo dự án | Giữ 3 mức. Nên định nghĩa theo kết quả: đo được dung lượng mất sau 10 sự kiện khoảng 26% / 36% / 48%. Ni et al. dùng tỉ lệ hỏng 30–70%. | Đề xuất |
| `flow_top_frac` | Khi đứt đường, chọn trong top bao nhiêu % đường chở nhiều luồng | 0,25 | Quét | 0,25 là con số ngẫu nhiên. Quét 0,1 / 0,25 / 0,5. Cần sửa để không chọn cầu (U4). | Đề xuất |
| Hệ số phạt bỏ luồng | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | 10× | Quét | Kiểm tra kết quả không đổi khi lên 100×. Chưa chạy kiểm tra này. | Đề xuất |
| λ | Phạt mỗi lần đổi đường | 0 ở Pha 1 | Quét | Sau Pha 1: 0,1 / 0,5 / 1 / 2 lần chi phí trung bình của một luồng. | Đề xuất |

## 6. Thực hiện quy tắc "không tắt nguồn/đích" (đã chốt phương án B)

Quy tắc đã chốt: UAV là nguồn hoặc đích của một luồng thì không bị sự kiện "tự ngắt" chọn. Vấn đề: ở **21/26** mạng SNDlib, mọi UAV đều là nguồn hoặc đích của ít nhất một luồng.

| Cách | Mô tả | Hệ quả |
|---|---|---|
| A. Chia τ cho mọi mạng | Chọn ngẫu nhiên τ số UAV làm đầu cuối; giữ luồng giữa các đầu cuối; chỉ tắt UAV còn lại. | Mọi mạng thử được "tự ngắt", nhưng bớt phần lớn luồng. |
| B. Chỉ bật ở mạng có UAV trung chuyển thật (đề xuất của bạn) | Mạng nào có UAV không phải nguồn/đích thì bật "tự ngắt"; mạng khác giữ nguyên, bỏ sự kiện này. | Không đổi dữ liệu, nhưng chỉ 5/26 mạng SNDlib thử được "tự ngắt". |
| C. Kết hợp | B làm thí nghiệm chính, A làm thí nghiệm riêng. | Phức tạp nhất, nhiều bằng chứng nhất. |

**Đã chốt: B.** Hệ quả cần chấp nhận: "UAV tự ngắt" chỉ thử được ở 5/26 mạng SNDlib, và ở không mạng REPETITA nào (luồng giữa mọi cặp UAV nên không có UAV chỉ trung chuyển). Khi báo cáo cần tách kết quả theo loại sự kiện.

Số liệu (SNDlib, đếm trên `data/raw/sndlib`):

| Mạng | Số UAV | UAV chỉ trung chuyển | Tắt được mà không chia cắt mạng |
|---|---|---|---|
| `brain` | 161 | 33 (20%) | 24 |
| `ta2` | 65 | 23 (35%) | 23 |
| `zib54` | 54 | 12 (22%) | 12 |
| `sun` | 27 | 3 (11%) | 3 |
| `ta1` | 24 | 5 (21%) | 5 |

Số liệu cũ cho cách A (không dùng nữa), đo trên 26 mạng (20 lần chọn ngẫu nhiên mỗi mạng):

| τ | Luồng còn lại (trung vị) | Số UAV trung chuyển (trung vị) | Mạng còn ≥ 50 luồng |
|---|---|---|---|
| 0,3 | 8% | 18 | 10/26 |
| 0,5 | 24% | 13 | 17/26 |
| 0,7 | 49% | 8 | 20/26 |

Dữ liệu REPETITA (luồng giữa mọi cặp UAV) không có UAV trung chuyển nào, nên cách B không thử được "tự ngắt" trên các mạng Zoo đó.

## 7. Ghi chú đo về sự phụ thuộc giữa ρ và γ

Phép đo gốc, theo cách đặt tải cũ (tải trung bình khi đi đường rẻ nhất, không cắt luồng), cho thấy nếu giữ nguyên tỉ lệ giữa các luồng thì tăng tải làm luồng lớn nhất to lên theo:

| Mức tải cũ | Luồng lớn nhất / link trung vị (trung vị các mạng) | Phân vị 90 | Mạng có luồng lớn hơn một link |
|---|---|---|---|
| 0,3 | 0,16 | 0,52 | 0/26 |
| 0,6 | 0,31 | 1,04 | 4/26 |
| 0,8 | 0,42 | 1,38 | 4/26 |

Giải thích đầy đủ và cách xử lý (cách ii đã chốt) nằm ở mục 4.4.

## 8. Quy trình chốt các mức (sau khi duyệt)

1. **Thử nhỏ (pilot):** với 5–6 mạng đại diện và mỗi cặp mức (ρ, γ), đo khoảng cách LP–MILP và thời gian MILP.
2. **Gắn nhãn dễ / vừa / khó:** khoảng cách gần 0% là dễ, khoảng 1% là vừa, vài % hoặc MILP hết giờ là khó.
3. **Ghi các mức vào `configs/*.yaml`.**
4. **Báo cáo kết quả theo từng mức**, không chọn một mức duy nhất.

## 9. Số liệu đã đo làm căn cứ

Tất cả đo trên SNDlib bằng code của repo, seed 0, trừ khi ghi khác. Script nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`.

- **Độ lớn luồng sau khi co theo cách đặt tải cũ (tải trung bình 0,3):** luồng điển hình bằng 0,57% link trung vị; phân vị 90 là 1,9%; luồng lớn nhất (trung vị các mạng) là 15,7%; chỉ 5/26 mạng có luồng lớn nhất từ 25% link trở lên.
- **Độ khó ở 0,3:** 8/25 mạng (trừ `brain`) không bị quá tải khi đi đường rẻ nhất. 17/25 mạng còn lại cần tối ưu nhưng MILP (HiGHS, giới hạn 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong 0,0–3,4 giây; khoảng cách so với cận LP từ 0% đến 1,6%.
- **Độ khó ở 0,8 (4 mạng):** MILP hết 60 giây vẫn chưa chứng minh được tối ưu; lời giải tốt nhất cách cận LP ≤ 1,14%.
- **Lộ trình dự phòng:** sau 10 sự kiện mức vừa, trung vị 23,6% luồng còn liên thông nhưng cả 10 lộ trình lập từ đầu đều hỏng (tệ nhất 38,4%). Ở tải đông, k = 10 kém k = 30 tới 39% (germany50, tải 0,8; phần chênh gồm cả phạt bỏ luồng, chưa tách riêng).
- **Dữ liệu thô SNDlib (không co):** 19/25 mạng phải bỏ phần lớn lưu lượng vì dung lượng không đủ; chỉ 6/25 vừa vặn. Ví dụ `abilene`: tổng lưu lượng gấp 5 lần tổng dung lượng, và gấp 17 lần nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường.
- **Thí nghiệm γ (4 mạng SNDlib, ρ theo định nghĩa REPETITA, 20 lộ trình/luồng, MILP giới hạn 20 giây):** giữ tỉ lệ luồng gốc (p = 1) cho γ khoảng 0,33–0,43 ở 3/4 mạng (`pioro40`: 0,01); ở ρ = 0,95 MILP hết giờ ở 3/4 mạng nhưng lời giải cách cận LP ≤ 0,32%. Giãn luồng (p = 2) cho γ 0,7–1,2, khoảng cách LP–MILP 8–14% ở `janos-us-ca`, và buộc bỏ 1–2 luồng ở `germany50`, `ta2`. Nén (p = 0,5) luôn dễ (khoảng cách ≤ 0,1%).
- **Sự kiện (5 seed):** sau 10 sự kiện mức vừa, trung vị 18,7% luồng có đầu mút bị tắt và 6,0% bị cắt rời (tệ nhất 56,7%). Dung lượng còn lại khoảng 74% / 64% / 52% (nhẹ / vừa / nặng).

## 10. Giới hạn và điều chưa kiểm chứng

- Mọi phép đo chạy một seed (trừ phần sự kiện: 5 seed) và trong phạm vi 10 lộ trình mỗi luồng.
- Quy tắc nén/giãn cho γ mới thử trong thí nghiệm 4 mạng (mục 4.5); chưa chạy trên dữ liệu REPETITA, chưa duyệt dạng cuối.
- Số liệu τ đo trên SNDlib, chưa đo trên mạng Zoo.
- Số sự kiện thực hiện được dưới quy tắc không cắt đứt chỉ đo khi yêu cầu mọi nút liên thông.
- Hệ số phạt bỏ luồng 10× → 100× chưa kiểm tra.
- Đơn vị và nguồn gốc cột độ trễ của REPETITA chưa rõ; dữ liệu REPETITA lấy từ bản sao GitHub `svissicchio/Repetita` (commit `9426854a`), chưa đối chiếu bản chính thức, chưa kiểm tra giấy phép dữ liệu.

## 11. Ghi chú giấy phép dữ liệu REPETITA (tra cứu 2026-10-24)

- Mã nguồn REPETITA: Apache 2.0 theo README (kho tải về không có file LICENSE).
- Dữ liệu Topology Zoo gốc: CC BY 4.0 theo kho lưu trữ chính thức `mroughan/InternetTopologyZoo` (ghi công, được sửa đổi, kể cả thương mại, không bắt buộc chia sẻ giống). Cần trích dẫn Knight et al., IEEE JSAC 2011.
- Phần REPETITA bổ sung (dung lượng, độ trễ, ma trận lưu lượng): không tìm thấy giấy phép riêng.
- Trong báo cáo: trích dẫn REPETITA (arXiv 1710.08665) và Topology Zoo; nêu rõ các chỉnh sửa (bỏ UAV ở (0, 0), đổi sang vô hướng, co lưu lượng theo ρ).
- Đây là kết quả tra cứu từ file trên GitHub, không phải tư vấn pháp lý; chưa liên hệ tác giả.
