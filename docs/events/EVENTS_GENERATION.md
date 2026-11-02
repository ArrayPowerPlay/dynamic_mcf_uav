# Cách sinh sự kiện

Tài liệu này mô tả chi tiết bộ sinh sự kiện (`src/events/generator.py`, `src/events/store.py`, `src/core/lp.py`, `scripts/make_scenarios.py`). Danh sách và xác suất từng sự kiện nằm ở `EVENTS.md`.

## 1. Mục tiêu

So sánh các thuật toán chỉ có nghĩa nếu chúng gặp **cùng** một chuỗi sự kiện. Đồng thời sự kiện phải **khó**: nhắm vào chỗ mạng đang dùng nhiều, không đánh vào chỗ không ai dùng. Hai yêu cầu này mâu thuẫn nếu "chỗ đang dùng" được đo bằng lời giải của chính thuật toán đang chạy (thuật toán dồn luồng vào ít cạnh sẽ bị nhắm nhiều hơn). Cách giải quyết:

1. "Chỗ đang dùng" được đo bằng một **lời giải tham chiếu** không thuộc thuật toán nào: nghiệm của bài LP cho phép tách luồng.
2. Chuỗi sự kiện được sinh **một lần**, ghi ra file; mọi thuật toán đọc cùng file đó.

Ví dụ: Ban tổ chức nhờ một chuyên gia độc lập chỉ ra những con đường tắc nhất, đặt chướng ngại ở đó, ghi lại danh sách chướng ngại ra giấy, rồi phát đúng tờ giấy đó cho mọi đội thi.

## 2. Một lượt sinh sự kiện

"Bước" $t$ ở đây là số thứ tự của sự kiện (1..10), không phải số vòng lặp của thuật toán hay thời gian thật. Với mỗi kịch bản (mạng, mức, seed), $T$ = `n_events`, $M$ = `max_tries` (cố định trong `configs/events.yaml`, hiện là 5):

**Chuẩn bị.** $G_0$ là mạng ban đầu. Giải $\mathrm{LP}$ trên $G_0$ được $\mathrm{LP}_0$ (cận dưới của $G_0$).

**Với mỗi $t = 1, \dots, T$:**

1. **Bốc thứ tự các loại.** Xáo ngẫu nhiên ba loại sự kiện theo trọng số của mức, được một thứ tự, ví dụ `link_failure → uav_shutdown → congestion`. Loại đứng đầu là loại "đã bốc" (`drawn_kind`); hai loại sau chỉ là dự phòng.
2. **Xét lần lượt từng loại trong thứ tự đó.** Với mỗi loại, thử tối đa $M$ lần. Mỗi lần thử gồm các bước:
   1. *Tạo sự kiện $e$:* Chọn ngẫu nhiên đối tượng theo quy tắc ở mục 4, dựa trên tải của $\mathrm{LP}_{t-1}$. Nếu loại này không còn ứng viên an toàn thì bỏ cả loại ngay (không giải $\mathrm{LP}$), sang loại kế tiếp.
   2. *Kiểm tra trùng:* Nếu $e$ giống hệt một sự kiện đã thử ở lần trước của cùng loại thì bỏ qua, không giải LP, nhưng vẫn mất một lượt trong $M$ lần.
   3. *Giải LP ứng viên* $\mathrm{LP}'$ trên mạng $G_{t-1} \oplus e$ ($G \oplus e$ là mạng $G$ sau khi áp dụng sự kiện $e$). **Đây là chỗ duy nhất tốn LP.**
   4. *Quy tắc chặn:* Nhận $e$ nếu $\mathrm{LP}$' không phải bỏ nhiều luồng hơn và không quá tải nhiều hơn so với $\mathrm{LP}_{t-1}$. Nhận thì xong lượt $t$, bỏ qua các bước còn lại. Bị từ chối thì thử lại bước 2.1 (lần thử kế tiếp, bộ đếm lần thử tăng thêm 1).

   Thử đủ $M$ lần mà không có sự kiện nào được nhận thì chuyển sang loại kế tiếp trong thứ tự.
3. **Kết thúc lượt.** Nếu có sự kiện được nhận: $G_t \leftarrow G_{t-1} \oplus e$ và $\mathrm{LP}_t \leftarrow \mathrm{LP}'$ ($\mathrm{LP}$ của sự kiện được nhận được giữ lại, không giải lại). Nếu cả ba loại đều không nhận được sự kiện nào: **Dừng sớm**, kịch bản có ít hơn $T$ sự kiện.

**Số lần giải LP.** Mỗi lần thử không bị bỏ qua tốn đúng một lần giải LP, kể cả lần bị từ chối. Một lượt tốn tối đa $3M$ lần giải (ba loại, mỗi loại $M$ lần), nên cả kịch bản tốn từ $T+1$ (mọi lần bốc đầu đều được nhận) đến $1 + 3MT$ lần giải LP ($= 151$ với $T = 10$, $M = 5$; thực đo chỉ khoảng 10–26 lần mỗi kịch bản). LP trên mạng gốc $G_0$ như nhau với mọi seed và mọi mức, nên `make_scenarios.py` giải một lần rồi dùng chung. Không thuật toán nào gọi LP lúc chạy thí nghiệm.

Cùng seed thì cùng kịch bản. Ngẫu nhiên đi qua `make_rng(seed, 3, chỉ_số_mức)` nên không đụng bộ sinh ngẫu nhiên khác của dự án.

## 3. LP tham chiếu (`src/core/lp.py`)

LP là bài toán luồng chi phí nhỏ nhất nhiều mặt hàng **cho phép tách luồng**. Vì cho phép tách nên nghiệm của nó là cận dưới của bài toán không tách luồng. Viết theo từng cạnh (không dùng danh sách đường Yen), nên không phụ thuộc việc chưa chốt biểu diễn đường đi.

- **Biến:** Lượng luồng của mỗi nguồn trên mỗi cạnh có hướng. Các luồng cùng nút nguồn được gộp thành một mặt hàng (đúng với luồng tách được vì chi phí tuyến tính và không có ràng buộc riêng cho từng luồng); với mạng REPETITA có ma trận mọi cặp nút, số mặt hàng giảm từ $n^2$ xuống $n$.
- **Ràng buộc:** Bảo toàn luồng tại mỗi nút; tải trên mỗi cạnh (cộng hai chiều) không vượt dung lượng.
- **Hai van xả** để LP luôn giải được kể cả khi mạng đã hỏng nặng: Có thể **bỏ một phần luồng** (phạt `drop_penalty` mỗi đơn vị) và **vượt dung lượng một cạnh** (phạt `overload_penalty` mỗi đơn vị). Hai hệ số này lấy bằng đúng hệ số của `evaluate` (`default_params`, bằng `penalty_factor` = 10 lần chi phí đơn vị lớn nhất của đường rẻ nhất, tính trên $G_0$ và giữ cố định cả kịch bản). Nhờ vậy giá trị LP là cận dưới thật sự của `objective` do `evaluate` tính (có test kiểm tra).
- **Co về cùng thang đo:** không co thì HiGHS báo vô nghiệm sai do sai số số học, chỉ xảy ra trên mạng `brain` (dung lượng cỡ $2\cdot10^9$, lưu lượng mỗi cặp cỡ $5\cdot10^5$); 25 mạng còn lại giải được cả khi không co (đo bằng cách so 5 hệ số co khác nhau, đáp án lệch cỡ $10^{-15}$). Gọi $V_{st}$ là tổng lưu lượng của cặp $(s,t)$, $\mathcal{P}$ là tập các cặp có lưu lượng, $u_e$ là dung lượng cạnh $e$. Hệ số co là lưu lượng trung bình mỗi cặp:

  $$\sigma = \frac{1}{|\mathcal{P}|} \sum_{(s,t) \in \mathcal{P}} V_{st}$$

  Trước khi giải, chia lưu lượng và dung lượng cho $\sigma$:

  $$\tilde{V}_{st} = \frac{V_{st}}{\sigma}, \qquad \tilde{u}_e = \frac{u_e}{\sigma}$$

  Giải LP trên $(\tilde{V}, \tilde{u})$ (chi phí đơn vị $c_e$ giữ nguyên), được lượng luồng $\tilde{x}_e$ và giá trị mục tiêu $\tilde{z}$. Sau đó nhân lại để về đơn vị gốc:

  $$x_e = \sigma\,\tilde{x}_e, \qquad z = \sigma\,\tilde{z}$$

  Phép co không đổi nghiệm tối ưu: mọi ràng buộc (bảo toàn luồng, $\sum x \le u_e$) và mục tiêu $\sum_e c_e x_e$ đều tuyến tính thuần nhất theo $(V, u)$, nên nhân cả hai với cùng một số dương chỉ nhân nghiệm và mục tiêu với số đó. Lượng bỏ và lượng quá tải cũng nhân lại cùng $\sigma$.
- **Kết quả dùng được:** `edge_load` (lượng lưu lượng qua từng cạnh, gồm cả phần vượt), `node_load` (lượng lưu lượng đi vào từng nút; với UAV trung chuyển đây chính là lượng đi qua), giá trị mục tiêu (cận dưới), lượng bỏ, lượng quá tải.

Tốc độ đo trên SNDlib (cấu hình hiện tại): một lần giải LP từ 0,00 s (`polska`) đến 0,13 s (`ta2`), 0,51 s (`brain`, 14.311 luồng). Sinh một kịch bản 10 sự kiện mất khoảng 0,1 s với mạng nhỏ (`abilene`, `polska`) và khoảng 1,1 s với `germany50`. Chưa đo trên REPETITA (chưa có loader).

## 4. Cách chọn đối tượng cho từng loại

Quy tắc chung gồm ba bước. Ví dụ với `uav_shutdown`, `shutdown_top_frac = 0,25`, mạng có 8 UAV trung chuyển:

1. **Lọc an toàn.** Giữ những ứng viên mà sự kiện không làm tăng số thành phần liên thông và đang có tải (tải lớn hơn $10^{-6}$ nhân với tải lớn nhất trong mạng; thấp hơn thì coi như rỗng, để bỏ qua sai số làm tròn của LP). Giả sử còn 6.
2. **Xếp hạng và lấy top.** Xếp theo thước đo của loại sự kiện (bên dưới), lấy $\lceil 0{,}25 \times 6\rceil = 2$ ứng viên đầu (luôn ít nhất 1; đồng hạng thì theo id).
3. **Bốc đều trong top** theo seed.

Vì sao không lấy luôn ứng viên đứng đầu? Nếu lấy luôn thì mọi seed trên cùng một mạng sẽ có cùng sự kiện đầu tiên, 30 seed chỉ cho một kịch bản. Nhóm top cho vừa đủ ngẫu nhiên để các seed khác nhau mà vẫn nhắm vào chỗ quan trọng.

Lọc an toàn trước, lấy top sau, để nhóm top không bị toàn ứng viên không an toàn rồi bỏ cả nhóm.

| Loại | Ứng viên | An toàn là | Thước đo xếp hạng | Số lượng |
|---|---|---|---|---|
| `link_failure` | Cạnh dùng được | Không phải cầu (đứt không tăng số mảnh) | `edge_load` (khối lượng LP qua cạnh) | 1–3 theo mức; chọn lần lượt, sau mỗi cạnh lọc lại an toàn trên mạng đã mất cạnh đó; nếu hết ứng viên giữa chừng thì đứt ít hơn số muốn |
| `congestion` | Cạnh dùng được có tải | Không cần (nghẽn không cắt mạng) | `edge_load / capacity` (độ đầy) | 1–3 theo mức (không lặp), $\beta$ bốc đều trong khoảng |
| `uav_shutdown` | UAV còn sống, **không phải nguồn hay đích của luồng nào**, có tải | Không phải điểm khớp (tắt không tăng số mảnh) | `node_load` | Đúng 1 |

Với `congestion`, ưu tiên cạnh gần đầy để sự kiện có tác động thật: Lời giải cũ trên cạnh đó dễ bị quá tải ngay, buộc thuật toán phải sửa. Sự kiện nghẽn ngẫu nhiên đều (cách cũ) có thể trúng cạnh rỗng và không làm gì.

Quy tắc "số mảnh không tăng" bao luôn hai quy tắc đã chốt từ trước (không đứt cầu, không tắt điểm khớp). Nếu mạng ban đầu đã có nhiều mảnh (REPETITA, theo quyết định R1-a), mỗi mảnh được bảo vệ riêng: không sự kiện nào tách thêm mảnh.

Nếu mạng còn $\le 2$ UAV sống thì không tắt thêm.

## 5. Khi loại đã bốc không làm được

Nếu loại được bốc không có ứng viên an toàn (ví dụ UAV nào cũng là điểm khớp), bộ sinh **thử loại tiếp theo trong thứ tự đã bốc cho cùng lượt $t$**. Nó không nhảy sang lượt $t+1$ và không dừng cả kịch bản. Chỉ khi cả ba loại đều không làm được thì kịch bản **dừng sớm** (ít hơn `n_events` sự kiện). `congestion` gần như luôn làm được miễn là còn cạnh có tải, nên dừng sớm hiếm.

### 5.1 Quy tắc chặn sự kiện làm mạng vô nghiệm (`feasibility_guard`)

Một sự kiện bốc ra chỉ được nhận nếu, trên mạng sau sự kiện, LP không phải bỏ thêm luồng hoặc để thêm cạnh quá tải so với trước sự kiện (dung sai $10^{-6}$ tổng khối lượng). Nếu bị từ chối, bộ sinh bốc lại (tối đa `max_tries` lần, bỏ qua sự kiện trùng hệt lần trước), rồi mới thử loại tiếp theo của cùng lượt. Hết cách thì kịch bản dừng sớm.

Lý do (đã chốt 2026-10-25): Luồng bị bỏ vì mạng không còn chỗ cũng là nhiễu giống như luồng mất đầu mút; chi phí LP lúc đó chủ yếu là tiền phạt nên gap mất nghĩa. Hệ quả là kịch bản có thể ngắn hơn `n_events`.

Quy tắc phụ cho `congestion`: **Không nghẽn lại cạnh đã bị nghẽn** (so dung lượng hiện tại với dung lượng ban đầu), để các hệ số $\beta$ không nhân dồn vào cùng một cạnh. Đo trước khi có quy tắc này: một cạnh bị nghẽn hai lần còn 32% dung lượng.

**Hệ quả:** Tỷ lệ các loại thực sự xảy ra lệch khỏi trọng số trong config (xem `EVENTS.md` mục 3). File kịch bản ghi cả loại đã bốc và loại thực sự xảy ra để báo cáo độ lệch này.

## 6. File kịch bản (`src/events/store.py`)

Mỗi kịch bản là một file JSON:

```
data/scenarios/<dataset>/<instance>/<mức>_seed<k>.json
        dataset  = sndlib | topology_zoo
        instance = tên mạng (REPETITA: sẽ là mạng + ma trận lưu lượng)
```

Nội dung:
- `events`: Danh sách sự kiện, mỗi sự kiện có `kind` (loại thực sự xảy ra), `drawn_kind` (loại đã bốc), `edges`, `nodes`, `factors` (hệ số $\beta$, chỉ nghẽn), `loads` (tải LP của từng đối tượng lúc chọn, để kiểm tra).
- `lp_bounds`: Cận dưới LP của $G_0, G_1, \dots, G_T$ (dùng để tính gap, khỏi giải lại).
- `drop_penalty`, `overload_penalty`: Hệ số phạt mà cận dưới được tính cùng. **Chương trình thí nghiệm phải dùng đúng hai giá trị này khi gọi `evaluate`** thì gap mới nhất quán.
- `meta`: Ảnh chụp cấu hình lúc sinh (`events.yaml`, `uav.yaml`, seed dựng instance), để phát hiện file cũ.

Quy ước:
- **Không ghi đè.** `save_scenario` báo lỗi nếu file đã có; `make_scenarios.py` bỏ qua file đã có. Đổi cấu hình thì xóa tay thư mục cũ hoặc đổi `scenario_dir`.
- Thuật toán chỉ đọc (`load_scenario`), rồi dựng chuỗi mạng bằng `replay(network, scenario.events)`.

Tạo bằng một lệnh:

```
uv run python scripts/make_scenarios.py --dataset sndlib --n-seeds 30
# tùy chọn: --instances abilene geant   --severities light heavy   --first-seed 0
```

`--n-seeds` bắt buộc ghi rõ (số seed chưa chốt). `--dataset topology_zoo` hiện báo lỗi vì loader REPETITA chưa có; khi có, file sẽ nằm ở `data/scenarios/topology_zoo/`.

## 7. Kiểm thử và số đo

Test (`tests/test_lp.py`, `tests/test_events.py`) kiểm tra:
- LP: giá trị và tải trên mạng vuông tính tay (không tách, tách luồng, thiếu dung lượng nên bỏ luồng, nút đích đã chết), đầu vào rỗng, và giá trị LP $\le$ `objective` của lời giải "đường rẻ nhất".
- Sự kiện: cùng seed cùng kịch bản, khác seed khác kịch bản; số thành phần liên thông không tăng; `uav_shutdown` chỉ trúng UAV trung chuyển; mạng mọi nút đều là đầu mút (Abilene) không bao giờ có `uav_shutdown` và loại đã bốc bị thay trong cùng lượt; đối tượng bị trúng luôn có tải $>0$; $\beta$ nằm trong khoảng của mức; không có luồng thì không có sự kiện; file kịch bản đọc lại giống hệt và không bị ghi đè.

### 7.1 Đo ngày 2026-10-25: $\rho$ và độ nặng sự kiện

Script: `scripts/measure_rho_events.py`; dữ liệu thô: `results/rho_events_*.csv`. Mạng: `abilene`, `sun`, `polska`, `nobel-us` (SNDlib). $z^\star_t$ là mức đầy nhỏ nhất của link đông nhất ở $G_t$ khi chở hết lưu lượng và cho tách luồng; $z^\star_t > 1$ nghĩa là buộc phải bỏ luồng.

**Trước khi có quy tắc chặn** (5 seed × 4 mạng = 20 kịch bản mỗi ô, 10 sự kiện): $z^\star_T$ trung vị rất lớn ở mọi $\rho$.

| $\rho$ | Nhẹ | Vừa | Nặng |
|---|---|---|---|
| 0,4 | 1,8 | 9,8 | 188 |
| 0,6 | 3,7 | 14 | 255 |
| 0,8 | 4,8 | 14 | 308 |

Nguyên nhân: (1) đứt cạnh nhân $z^\star$ lên khoảng 1,4 (nhẹ) đến 1,9 (nặng) mỗi lần vì mạng thưa dồn luồng sang vài cạnh còn lại; nghẽn nhân 1,1–1,4; tắt UAV gần như không đổi; (2) cùng một cạnh bị nghẽn nhiều lần nên các $\beta$ nhân dồn.

**Sau khi có quy tắc chặn và không nghẽn lặp** (10 seed × 4 mạng = 40 kịch bản mỗi ô, **cấu hình cũ trước 2026-10-27**: `flow_top_frac` = `congestion_top_frac` = 0,25 và $\beta$ cũ 0,5–0,7 / 0,4–0,6 / 0,3–0,5; số mới ở 7.2). Mọi $G_t$ đều có $z^\star \le 1$.

| $\rho$ | Mức | Số sự kiện thực tế (trung bình / trung vị / nhỏ nhất) | $z^\star_T$ trung vị | Dung lượng còn lại ở $G_T$ |
|---|---|---|---|---|
| 0,4 | Nhẹ | 8,8 / 10 / 4 | 0,92 | 72% |
| 0,4 | Vừa | 6,5 / 6 / 2 | 0,90 | 70% |
| 0,4 | Nặng | 4,4 / 4 / 1 | 0,92 | 67% |
| 0,6 | Nhẹ | 9,0 / 10 / 4 | 0,98 | 75% |
| 0,6 | Vừa | 5,5 / 5 / 2 | 0,96 | 78% |
| 0,6 | Nặng | 2,9 / 2 / 1 | 0,95 | 80% |
| 0,8 | Nhẹ | 6,0 / 6 / 2 | 0,98 | 86% |
| 0,8 | Vừa | 4,0 / 4 / 1 | 0,98 | 86% |
| 0,8 | Nặng | 1,9 / 1 / 0 | 0,94 | 90% |

Nhận xét:
- Ở $\rho = 0{,}4$ (mức chính của thí nghiệm động) số sự kiện trung vị 10 / 6 / 4 đạt mục tiêu đặt trước (khoảng 8 / 5 / 3), nên lúc đó kết luận là chưa cần làm nhẹ. Kết luận này đã bị thay ở 7.2: đo trên 7 mạng cho thấy mạng nhỏ vẫn quá ngắn. Tỉ lệ `link_failure` vẫn chiếm 34–52% sự kiện thực tế ở $\rho = 0{,}4$ (giảm còn 18–29% ở $\rho = 0{,}8$ vì đứt cạnh hay bị từ chối).
- Quy tắc chặn đẩy mọi kịch bản tới sát $z^\star \approx 1$ trước khi dừng, nên **mức độ nặng thể hiện ở số sự kiện và độ gắt của từng bước**, không ở trạng thái cuối ($z^\star_T$ và dung lượng còn lại gần như bằng nhau giữa ba mức). Cần nói rõ điều này trong báo cáo.
- Mạng thưa chịu ít sự kiện hơn: ở $\rho = 0{,}4$ số sự kiện nhẹ trung vị `abilene` 6,5 và `sun` 10; `abilene` ở $\rho = 0{,}8$ chỉ còn 1–3.
- Số sự kiện thực tế không đơn điệu theo $\rho$ ở từng mạng (ví dụ `abilene` nhẹ: 6,5 ở $\rho = 0{,}4$ nhưng 10 ở $\rho = 0{,}6$): quy tắc chặn chọn lọc kiểu sự kiện, và LP dùng tải khác nhau tùy $\rho$. Chưa phân tích sâu; với 10 seed cũng có nhiễu.

Ngoài ra, ở mạng `brain` với cấu hình hiện tại, ngay $G_0$ LP đã phải bỏ khoảng 14% lưu lượng: Một UAV có một link duy nhất (dung lượng $2\cdot10^9$) lại là nguồn của luồng tổng $2{,}07\cdot10^9$. Đây là tính chất của việc chuyển dữ liệu hiện tại, không phải lỗi của LP.

### 7.2 Đo ngày 2026-10-27: nới `*_top_frac` và $\beta$

Cấu hình mới: `flow_top_frac` = `congestion_top_frac` = 0,5, `shutdown_top_frac` = 0,25, $\beta$ nhẹ 0,6–0,8, vừa 0,5–0,7, nặng 0,4–0,6. Mạng: 7 mạng SNDlib, 10 seed, $\rho = 0{,}4$, mỗi ô 10 kịch bản. Chương trình đo nằm ngoài repo (scratchpad của phiên làm việc), chưa đưa vào `scripts/`.

| Mạng | Số sự kiện thực tế trung bình (nhẹ / vừa / nặng) | Trước khi nới | $z^\star_T$ trung vị (nhẹ / vừa / nặng) |
|---|---|---|---|
| `abilene` | 10 / 6,2 / 3,1 | 6,9 / 4,5 / 3,6 | 0,93 / 0,88 / 0,80 |
| `polska` | 10 / 8,7 / 4,8 | 9,1 / 6,2 / 4,1 | 0,86 / 0,94 / 0,94 |
| `nobel-us` | 10 / 8,2 / 4,2 | 9,1 / 6,2 / 2,6 | 0,96 / 0,95 / 0,91 |
| `geant` | 10 / 9,9 / 9,2 | 10 / 10 / 7,0 | 0,60 / 0,93 / 0,91 |
| `sun` | 10 / 9,6 / 8,7 | 9,9 / 9,6 / 7,2 | 0,83 / 0,93 / 0,94 |
| `ta1` | 10 / 10 / 10 | 10 / 10 / 9,0 | 0,64 / 0,73 / 0,85 |
| `zib54` | 10 / 10 / 10 | 10 / 10 / 9,6 | 0,66 / 0,73 / 0,89 |

Nhận xét:
- Mức nhẹ đủ 10 sự kiện ở mọi mạng. Mức nặng trên mạng nhỏ (`abilene`, `polska`, `nobel-us`) vẫn chỉ được 3–5 sự kiện. **Đã chọn chấp nhận** (2026-10-27): giữ kịch bản ngắn và báo cáo số sự kiện thực tế của từng mạng.
- Nguyên nhân là cấu trúc đồ thị: không được đứt cạnh cầu, nên tổng số cạnh có thể đứt trong cả kịch bản không vượt $m - n + 1$ ($m$ cạnh, $n$ nút): `abilene` 4, `polska` 7, `nobel-us` 8, `brain` 6. Mức nặng kỳ vọng đứt khoảng 7–8 cạnh. Nới $\beta$ hay `*_top_frac` không gỡ được giới hạn này.
- $z^\star_T$ vẫn thường trên 0,9 ở mức vừa và nặng: mạng sát bão hòa ở cuối kịch bản, nên bài toán không tách luồng có thể vô nghiệm ở đó (chưa đo).
- Nâng `shutdown_top_frac` từ 0,25 lên 0,5 cho kết quả giống hệt trên `sun`, `abilene`, `polska`, `nobel-us`, `geant`; chỉ `ta1`, `zib54` đổi chút ít. Nâng mọi `*_top_frac` lên 1,0 làm sự kiện gần như vô hại (mức phá lời giải cũ trung vị còn 0–3%) mà $z^\star_T$ vẫn 0,8–0,97.
- Chưa đo `ta2` và `brain`.

## 8. Giả định và giới hạn

- Mức độ "đau" của một cạnh hay UAV được đo bằng nghiệm LP, vốn cho phép tách luồng. Nó khác tải của lời giải không tách luồng, nhưng khác đều với mọi thuật toán nên không ảnh hưởng đến công bằng; vẫn nên ghi vào mục giả định mô hình của báo cáo (U7).
- Sự kiện đến sau khi thuật toán trả lời xong ở lượt trước, không đến giữa lúc thuật toán đang chạy. Thời gian chạy đo riêng.
- `*_top_frac` chưa có cơ sở riêng: `flow_top_frac` và `congestion_top_frac` đã nâng từ 0,25 lên 0,5 (2026-10-27) vì 0,25 làm kịch bản quá ngắn trên mạng nhỏ; `shutdown_top_frac` giữ 0,25 (đổi sang 0,5 gần như không khác). Đề xuất quét 0,1 / 0,25 / 0,5 trong phần độ nhạy.
- Mới chạy với SNDlib. Topology Zoo (REPETITA) chờ loader.
- Thuật toán nào dùng chính LP này làm một phần của chính nó (ví dụ MILP làm baseline) vẫn công bằng, vì LP chỉ chọn sự kiện, không tính điểm; nhưng cần ghi rõ trong báo cáo.
