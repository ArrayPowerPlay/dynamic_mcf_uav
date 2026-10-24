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
2. Xác định UAV nào được phép bị tắt: chỉ UAV không phải nguồn/đích của luồng nào (mục 5, đã chốt).
3. Chỉnh lưu lượng theo ρ (và γ).
4. Sinh sự kiện.

## 3. Đã chốt

- Thêm hai siêu tham số **ρ** (mức tải) và **γ** (cỡ luồng), thay `target_util` và `max_demand_frac`.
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
- Cách xử lý γ (chỉ ρ là siêu tham số hay cả ρ và γ) **vẫn mở**.
- Biểu diễn đường đi (danh sách Yen, K = 10) **chưa chốt**, nên số lộ trình mỗi luồng (k) chưa chọn.

## 4. Bảng siêu tham số

| Tham số | Nghĩa đơn giản | Hiện tại | Cách chọn | Giá trị đề xuất và lý do | Trạng thái |
|---|---|---|---|---|---|
| `area_km` | Cạnh vùng thảm họa (km) | 10 | Cố định | Giữ 10. Đổi số này nhân mọi chi phí với cùng một hệ số nên không đổi thứ hạng thuật toán. 10×10 km = 100 km², cùng bậc với vùng thảm họa 869 km² trong Ni et al. (2026). | Đề xuất |
| `cost_scale` | Đơn giá theo khoảng cách bình phương | 1 | Cố định | Giữ 1, cùng lý do. Hệ quả: λ phải tính theo đơn vị chi phí (vd. một nửa chi phí trung bình của một luồng). | Đề xuất |
| **ρ** | Mức tải: link đầy nhất dùng bao nhiêu % dung lượng ở lời giải LP | thay `target_util` = 0,3 | Tự hiệu chuẩn + quét | Quét 0,6 / 0,8 / 0,95. Đã đo: 0,3 quá dễ, 0,8 làm MILP khó. REPETITA dùng 0,9. | Đã chốt thêm tham số, mức chưa chốt |
| **γ** | Luồng lớn nhất bằng bao nhiêu phần một link | thay `max_demand_frac` = 0,5 | Quét (nếu là nút vặn) | Đề xuất 0,05 / 0,25 / 0,5. Xem mục 6: γ không độc lập với ρ nếu giữ tỉ lệ luồng gốc. | Đã chốt thêm tham số, cách xử lý chưa chốt |
| `num_demands` (K) | Số luồng | tất cả | Tự hiệu chuẩn | Là nút vặn để đạt ρ; không chọn tay. | Đề xuất |
| ~~τ~~ | Tỉ lệ UAV là đầu cuối | không dùng | — | Không còn cần vì đã chọn phương án B ở mục 5. | Bỏ |
| k | Số lộ trình dự phòng mỗi luồng | 5–10 | Chưa quyết | Chỉ có nghĩa nếu giữ biểu diễn "chọn trong danh sách". | **Mở** |
| `n_events` | Số sự cố trong một kịch bản | 10 | Theo dự án | 10, dừng sớm nếu mạng hết sự kiện an toàn. | Đã chốt (U4) |
| Hệ số nghẽn | Đường nghẽn còn bao nhiêu % | 0,3–0,7 | Theo dự án | Giữ nguyên theo yêu cầu dự án. | Theo dự án |
| Mức nhẹ / vừa / nặng | Độ mạnh của kịch bản | 3 mức | Theo dự án | Giữ 3 mức. Nên định nghĩa theo kết quả: đo được dung lượng mất sau 10 sự kiện khoảng 26% / 36% / 48%. Ni et al. dùng tỉ lệ hỏng 30–70%. | Đề xuất |
| `flow_top_frac` | Khi đứt đường, chọn trong top bao nhiêu % đường chở nhiều luồng | 0,25 | Quét | 0,25 là con số ngẫu nhiên. Quét 0,1 / 0,25 / 0,5. Cần sửa để không chọn cầu (U4). | Đề xuất |
| Hệ số phạt bỏ luồng | Phạt mỗi đơn vị luồng bỏ, gấp mấy lần đường đắt nhất | 10× | Quét | Kiểm tra kết quả không đổi khi lên 100×. Chưa chạy kiểm tra này. | Đề xuất |
| λ | Phạt mỗi lần đổi đường | 0 ở Pha 1 | Quét | Sau Pha 1: 0,1 / 0,5 / 1 / 2 lần chi phí trung bình của một luồng. | Đề xuất |

## 5. Thực hiện quy tắc "không tắt nguồn/đích" (đã chốt phương án B)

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

## 6. ρ và γ không hoàn toàn độc lập

Nếu giữ nguyên tỉ lệ giữa các luồng của dữ liệu gốc rồi nhân tất cả lên để tăng tải, luồng lớn nhất tự to lên. Đo trên SNDlib với cách tính hiện tại (tải trung bình khi đi đường rẻ nhất, không cắt luồng):

| `target_util` | Luồng lớn nhất / link trung vị (trung vị các mạng) | Phân vị 90 | Mạng có luồng lớn hơn một link |
|---|---|---|---|
| 0,3 | 0,16 | 0,52 | 0/26 |
| 0,6 | 0,31 | 1,04 | 4/26 |
| 0,8 | 0,42 | 1,38 | 4/26 |

Muốn đặt γ riêng cần thêm quy tắc nén/giãn chênh lệch giữa luồng to và nhỏ (ví dụ lấy lũy thừa của giá trị luồng). Hai cách:

- **(i)** Chỉ ρ là nút vặn; γ là số đo được báo cáo.
- **(ii)** Cả ρ và γ là nút vặn, thêm quy tắc nén/giãn (chưa thử).

## 7. Quy trình chốt các mức (sau khi duyệt)

1. **Thử nhỏ (pilot):** với 5–6 mạng đại diện và mỗi mức ρ (và γ nếu chọn (ii)), đo khoảng cách LP–MILP và thời gian MILP.
2. **Gắn nhãn dễ / vừa / khó:** khoảng cách gần 0% là dễ, khoảng 1% là vừa, vài % hoặc MILP hết giờ là khó.
3. **Ghi các mức vào `configs/*.yaml`.**
4. **Báo cáo kết quả theo từng mức**, không chọn một mức duy nhất.

## 8. Số liệu đã đo làm căn cứ

Tất cả đo trên SNDlib bằng code của repo, seed 0, trừ khi ghi khác. Script nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`.

- **Độ lớn luồng sau khi co theo `target_util` = 0,3:** luồng điển hình bằng 0,57% link trung vị; phân vị 90 là 1,9%; luồng lớn nhất (trung vị các mạng) là 15,7%; chỉ 5/26 mạng có luồng lớn nhất từ 25% link trở lên.
- **Độ khó ở 0,3:** 8/25 mạng (trừ `brain`) không bị quá tải khi đi đường rẻ nhất. 17/25 mạng còn lại cần tối ưu nhưng MILP (HiGHS, giới hạn 30 giây, 10 lộ trình mỗi luồng) giải tối ưu cả 17 trong 0,0–3,4 giây; khoảng cách so với cận LP từ 0% đến 1,6%.
- **Độ khó ở 0,8 (4 mạng):** MILP hết 60 giây vẫn chưa chứng minh được tối ưu; lời giải tốt nhất cách cận LP ≤ 1,14%.
- **Lộ trình dự phòng:** sau 10 sự kiện mức vừa, trung vị 23,6% luồng còn liên thông nhưng cả 10 lộ trình lập từ đầu đều hỏng (tệ nhất 38,4%). Ở tải đông, k = 10 kém k = 30 tới 39% (germany50, tải 0,8; phần chênh gồm cả phạt bỏ luồng, chưa tách riêng).
- **Dữ liệu thô SNDlib (không co):** 19/25 mạng phải bỏ phần lớn lưu lượng vì dung lượng không đủ; chỉ 6/25 vừa vặn. Ví dụ `abilene`: tổng lưu lượng gấp 5 lần tổng dung lượng, và gấp 17 lần nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường.
- **Thí nghiệm γ (4 mạng SNDlib, ρ theo định nghĩa REPETITA, 20 lộ trình/luồng, MILP giới hạn 20 giây):** giữ tỉ lệ luồng gốc (p = 1) cho γ khoảng 0,33–0,43 ở 3/4 mạng (`pioro40`: 0,01); ở ρ = 0,95 MILP hết giờ ở 3/4 mạng nhưng lời giải cách cận LP ≤ 0,32%. Giãn luồng (p = 2) cho γ 0,7–1,2, khoảng cách LP–MILP 8–14% ở `janos-us-ca`, và buộc bỏ 1–2 luồng ở `germany50`, `ta2`. Nén (p = 0,5) luôn dễ (khoảng cách ≤ 0,1%).
- **Sự kiện (5 seed):** sau 10 sự kiện mức vừa, trung vị 18,7% luồng có đầu mút bị tắt và 6,0% bị cắt rời (tệ nhất 56,7%). Dung lượng còn lại khoảng 74% / 64% / 52% (nhẹ / vừa / nặng).

## 9. Giới hạn và điều chưa kiểm chứng

- Mọi phép đo chạy một seed (trừ phần sự kiện: 5 seed) và trong phạm vi 10 lộ trình mỗi luồng.
- Cách nén/giãn cho γ (cách ii) chưa thử; cách chỉnh đồng thời ρ và γ chưa chạy.
- Số liệu τ đo trên SNDlib, chưa đo trên mạng Zoo.
- Số sự kiện thực hiện được dưới quy tắc không cắt đứt chỉ đo khi yêu cầu mọi nút liên thông.
- Hệ số phạt bỏ luồng 10× → 100× chưa kiểm tra.
- Đơn vị và nguồn gốc cột độ trễ của REPETITA chưa rõ; dữ liệu REPETITA lấy từ bản sao GitHub `svissicchio/Repetita` (commit `9426854a`), chưa đối chiếu bản chính thức, chưa kiểm tra giấy phép dữ liệu.

## 10. Ghi chú giấy phép dữ liệu REPETITA (tra cứu 2026-10-24)

- Mã nguồn REPETITA: Apache 2.0 theo README (kho tải về không có file LICENSE).
- Dữ liệu Topology Zoo gốc: CC BY 4.0 theo kho lưu trữ chính thức `mroughan/InternetTopologyZoo` (ghi công, được sửa đổi, kể cả thương mại, không bắt buộc chia sẻ giống). Cần trích dẫn Knight et al., IEEE JSAC 2011.
- Phần REPETITA bổ sung (dung lượng, độ trễ, ma trận lưu lượng): không tìm thấy giấy phép riêng.
- Trong báo cáo: trích dẫn REPETITA (arXiv 1710.08665) và Topology Zoo; nêu rõ các chỉnh sửa (bỏ UAV ở (0, 0), đổi sang vô hướng, co lưu lượng theo ρ).
- Đây là kết quả tra cứu từ file trên GitHub, không phải tư vấn pháp lý; chưa liên hệ tác giả.
