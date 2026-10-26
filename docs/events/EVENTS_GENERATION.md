# Cách sinh sự kiện

Tài liệu này mô tả chi tiết bộ sinh sự kiện (`src/events/generator.py`, `src/events/store.py`, `src/core/lp.py`, `scripts/make_scenarios.py`). Danh sách và xác suất từng sự kiện nằm ở `EVENTS.md`.

## 1. Mục tiêu

So sánh các thuật toán chỉ có nghĩa nếu chúng gặp **cùng** một chuỗi sự kiện. Đồng thời sự kiện phải **khó**: nhắm vào chỗ mạng đang dùng nhiều, không đánh vào chỗ không ai dùng. Hai yêu cầu này mâu thuẫn nếu "chỗ đang dùng" được đo bằng lời giải của chính thuật toán đang chạy (thuật toán dồn luồng vào ít cạnh sẽ bị nhắm nhiều hơn). Cách giải quyết:

1. "Chỗ đang dùng" được đo bằng một **lời giải tham chiếu** không thuộc thuật toán nào: nghiệm của bài LP cho phép tách luồng.
2. Chuỗi sự kiện được sinh **một lần**, ghi ra file; mọi thuật toán đọc cùng file đó.

Ví dụ: Ban tổ chức nhờ một chuyên gia độc lập chỉ ra những con đường tắc nhất, đặt chướng ngại ở đó, ghi lại danh sách chướng ngại ra giấy, rồi phát đúng tờ giấy đó cho mọi đội thi.

## 2. Một lượt sinh sự kiện

"Bước" $t$ ở đây là số thứ tự của sự kiện (1..10), không phải số vòng lặp của thuật toán hay thời gian thật. Với mỗi kịch bản (mạng, mức, seed), $T$ = `n_events`, $M$ = `max_tries` (cố định trong `configs/events.yaml`, hiện là 5):

**Chuẩn bị.** $G_0$ là mạng ban đầu. Giải LP trên $G_0$ được $\mathrm{LP}_0$ (cận dưới của $G_0$).

**Với mỗi $t = 1, \dots, T$:**

1. **Bốc thứ tự các loại.** Xáo ngẫu nhiên ba loại sự kiện theo trọng số của mức, được một thứ tự, ví dụ `link_failure → uav_shutdown → congestion`. Loại đứng đầu là loại "đã bốc" (`drawn_kind`); hai loại sau chỉ là dự phòng.
2. **Xét lần lượt từng loại trong thứ tự đó.** Với mỗi loại, thử tối đa $M$ lần. Mỗi lần thử gồm các bước:
   1. *Tạo sự kiện $e$:* chọn ngẫu nhiên đối tượng theo quy tắc ở mục 4, dựa trên tải của $\mathrm{LP}_{t-1}$. Nếu loại này không còn ứng viên an toàn thì bỏ cả loại ngay (không giải LP), sang loại kế tiếp.
   2. *Kiểm tra trùng:* nếu $e$ giống hệt một sự kiện đã thử ở lần trước của cùng loại thì bỏ qua, không giải LP, nhưng vẫn mất một lượt trong $M$ lần.
   3. *Giải LP ứng viên* $\mathrm{LP}'$ trên mạng $G_{t-1} \oplus e$ ($G \oplus e$ là mạng $G$ sau khi áp dụng sự kiện $e$). **Đây là chỗ duy nhất tốn LP.**
   4. *Quy tắc chặn:* nhận $e$ nếu LP' không phải bỏ nhiều luồng hơn và không quá tải nhiều hơn so với $\mathrm{LP}_{t-1}$. Nhận thì xong lượt $t$, bỏ qua các bước còn lại. Bị từ chối thì thử lại bước 2.1 (lần thử kế tiếp, bộ đếm lần thử tăng thêm 1).

   Thử đủ $M$ lần mà không có sự kiện nào được nhận thì chuyển sang loại kế tiếp trong thứ tự.
3. **Kết thúc lượt.** Nếu có sự kiện được nhận: $G_t \leftarrow G_{t-1} \oplus e$ và $\mathrm{LP}_t \leftarrow \mathrm{LP}'$ (LP của sự kiện được nhận được giữ lại, không giải lại). Nếu cả ba loại đều không nhận được sự kiện nào: **dừng sớm**, kịch bản có ít hơn $T$ sự kiện.

**Số lần giải LP.** Mỗi lần thử không bị bỏ qua tốn đúng một lần giải LP, kể cả lần bị từ chối. Một lượt tốn tối đa $3M$ lần giải (ba loại, mỗi loại $M$ lần), nên cả kịch bản tốn từ $T+1$ (mọi lần bốc đầu đều được nhận) đến $1 + 3MT$ lần giải LP ($= 151$ với $T = 10$, $M = 5$; thực đo chỉ khoảng 10–26 lần mỗi kịch bản). LP trên mạng gốc $G_0$ như nhau với mọi seed và mọi mức, nên `make_scenarios.py` giải một lần rồi dùng chung. Không thuật toán nào gọi LP lúc chạy thí nghiệm.

Cùng seed thì cùng kịch bản, từng bit. Ngẫu nhiên đi qua `make_rng(seed, 3, chỉ_số_mức)` nên không đụng bộ sinh ngẫu nhiên khác của dự án.

## 3. LP tham chiếu (`src/core/lp.py`)

LP là bài toán luồng chi phí nhỏ nhất nhiều mặt hàng **cho phép tách luồng**. Vì cho phép tách nên nghiệm của nó là cận dưới của bài toán không tách luồng. Viết theo từng cạnh (không dùng danh sách đường Yen), nên không phụ thuộc việc chưa chốt biểu diễn đường đi.

- **Biến:** Lượng luồng của mỗi nguồn trên mỗi cạnh có hướng. Các luồng cùng nút nguồn được gộp thành một mặt hàng (đúng với luồng tách được vì chi phí tuyến tính và không có ràng buộc riêng cho từng luồng); với mạng REPETITA có ma trận mọi cặp nút, số mặt hàng giảm từ $n^2$ xuống $n$.
- **Ràng buộc:** Bảo toàn luồng tại mỗi nút; tải trên mỗi cạnh (cộng hai chiều) không vượt dung lượng.
- **Hai van xả** để LP luôn giải được kể cả khi mạng đã hỏng nặng: Có thể **bỏ một phần luồng** (phạt `drop_penalty` mỗi đơn vị) và **vượt dung lượng một cạnh** (phạt `overload_penalty` mỗi đơn vị). Hai hệ số này lấy bằng đúng hệ số của `evaluate` (`default_params`, bằng `penalty_factor` = 10 lần chi phí đơn vị lớn nhất của đường rẻ nhất, tính trên $G_0$ và giữ cố định cả kịch bản). Nhờ vậy giá trị LP là cận dưới thật sự của `objective` do `evaluate` tính (có test kiểm tra).
- **Co về cùng thang đo:** trước khi giải, lưu lượng và dung lượng được chia cho lưu lượng trung bình mỗi cặp, rồi nhân lại. Lý do: dữ liệu SNDlib có giá trị tới $10^9$; không co thì HiGHS báo vô nghiệm sai trên mạng `brain` do sai số số học.
- **Kết quả dùng được:** `edge_load` (lượng lưu lượng qua từng cạnh, gồm cả phần vượt), `node_load` (lượng lưu lượng đi vào từng nút; với UAV trung chuyển đây chính là lượng đi qua), giá trị mục tiêu (cận dưới), lượng bỏ, lượng quá tải.

Tốc độ đo trên SNDlib (cấu hình hiện tại): một lần giải LP từ 0,00 s (`polska`) đến 0,13 s (`ta2`), 0,51 s (`brain`, 14.311 luồng). Sinh một kịch bản 10 sự kiện mất khoảng 0,1 s với mạng nhỏ (`abilene`, `polska`) và khoảng 1,1 s với `germany50`. Chưa đo trên REPETITA (chưa có loader).

## 4. Cách chọn đối tượng cho từng loại

Quy tắc chung gồm ba bước. Ví dụ với `uav_shutdown`, `shutdown_top_frac = 0,25`, mạng có 8 UAV trung chuyển:

1. **Lọc an toàn.** Giữ những ứng viên mà sự kiện không làm tăng số thành phần liên thông và đang có tải ($>10^{-6}$ lần tải lớn nhất; coi như rỗng nếu thấp hơn). Giả sử còn 6.
2. **Xếp hạng và lấy top.** Xếp theo thước đo của loại sự kiện (bên dưới), lấy $\lceil 0{,}25 \times 6\rceil = 2$ ứng viên đầu (luôn ít nhất 1; đồng hạng thì theo id).
3. **Bốc đều trong top** theo seed.

Vì sao không lấy luôn ứng viên đứng đầu? Nếu lấy luôn thì mọi seed trên cùng một mạng sẽ có cùng sự kiện đầu tiên, 30 seed chỉ cho một kịch bản. Nhóm top cho vừa đủ ngẫu nhiên để các seed khác nhau mà vẫn nhắm vào chỗ quan trọng.

Lọc an toàn trước, lấy top sau, để nhóm top không bị toàn ứng viên không an toàn rồi bỏ cả nhóm.

| Loại | Ứng viên | An toàn là | Thước đo xếp hạng | Số lượng |
|---|---|---|---|---|
| `link_failure` | cạnh dùng được | không phải cầu (đứt không tăng số mảnh) | `edge_load` (khối lượng LP qua cạnh) | 1–3 theo mức; chọn lần lượt, sau mỗi cạnh lọc lại an toàn trên mạng đã mất cạnh đó; nếu hết ứng viên giữa chừng thì đứt ít hơn số muốn |
| `congestion` | cạnh dùng được có tải | không cần (nghẽn không cắt mạng) | `edge_load / capacity` (độ đầy) | 1–3 theo mức (không lặp), $\beta$ bốc đều trong khoảng |
| `uav_shutdown` | UAV còn sống, **không phải nguồn hay đích của luồng nào**, có tải | không phải điểm khớp (tắt không tăng số mảnh) | `node_load` | đúng 1 |

Với `congestion`, ưu tiên cạnh gần đầy làm sự kiện "có cắn": lời giải cũ trên cạnh đó dễ bị quá tải ngay, buộc thuật toán phải sửa. Sự kiện nghẽn ngẫu nhiên đều (cách cũ) có thể trúng cạnh rỗng và không làm gì.

Quy tắc "số mảnh không tăng" bao luôn hai quy tắc đã chốt từ trước (không đứt cầu, không tắt điểm khớp). Nếu mạng ban đầu đã có nhiều mảnh (REPETITA, theo quyết định R1-a), mỗi mảnh được bảo vệ riêng: không sự kiện nào tách thêm mảnh.

Nếu mạng còn $\le 2$ UAV sống thì không tắt thêm.

## 5. Khi loại đã bốc không làm được

Nếu loại được bốc không có ứng viên an toàn (ví dụ UAV nào cũng là điểm khớp), bộ sinh **thử loại tiếp theo trong thứ tự đã bốc cho cùng lượt $t$**. Nó không nhảy sang lượt $t+1$ và không dừng cả kịch bản. Chỉ khi cả ba loại đều không làm được thì kịch bản **dừng sớm** (ít hơn `n_events` sự kiện). `congestion` gần như luôn làm được miễn là còn cạnh có tải, nên dừng sớm hiếm.

### 5.1 Quy tắc chặn sự kiện làm mạng vô nghiệm (`feasibility_guard`)

Một sự kiện bốc ra chỉ được nhận nếu, trên mạng sau sự kiện, LP không phải bỏ thêm luồng hoặc để thêm cạnh quá tải so với trước sự kiện (dung sai $10^{-6}$ tổng khối lượng). Nếu bị từ chối, bộ sinh bốc lại (tối đa `max_tries` lần, bỏ qua sự kiện trùng hệt lần trước), rồi mới thử loại tiếp theo của cùng lượt. Hết cách thì kịch bản dừng sớm.

Lý do (đã chốt 2026-10-25): luồng bị bỏ vì mạng không còn chỗ cũng là nhiễu giống như luồng mất đầu mút; chi phí LP lúc đó chủ yếu là tiền phạt nên gap mất nghĩa. So sánh với "không bị làm nhiễu" thì kịch bản có thể ngắn hơn `n_events`; **kịch bản ngắn được giữ lại và báo cáo số sự kiện thực tế** (không loại khỏi thống kê).

So với điều kiện "mức đầy $z^\star \le 1$" của LP cực tiểu hóa mức đầy lớn nhất ($\rho$ trong `HYPERPARAMETERS.md`): hai điều kiện tương đương về ý nghĩa (chở hết được khi cho tách luồng), nhưng quy tắc chặn dùng chính LP chi phí đã giải sẵn nên không tốn thêm phép giải. Lưu ý: $z^\star \le 1$ chỉ đảm bảo chở được khi **tách luồng**; bài toán **không tách luồng** vẫn có thể vô nghiệm ở sát $z^\star \approx 1$ (có thể xảy ra, chưa đo).

Quy tắc phụ cho `congestion`: **không nghẽn lại cạnh đã bị nghẽn** (so dung lượng hiện tại với dung lượng ban đầu), để các hệ số $\beta$ không nhân dồn vào cùng một cạnh. Đo trước khi có quy tắc này: một cạnh bị nghẽn hai lần còn 32% dung lượng.

Hệ quả: tỷ lệ các loại thực sự xảy ra lệch khỏi trọng số trong config (xem `EVENTS.md` mục 3). File kịch bản ghi cả loại đã bốc và loại thực sự xảy ra để báo cáo độ lệch này.

## 6. File kịch bản (`src/events/store.py`)

Mỗi kịch bản là một file JSON:

```
data/scenarios/<dataset>/<instance>/<mức>_seed<k>.json
        dataset  = sndlib | topology_zoo
        instance = tên mạng (REPETITA: sẽ là mạng + ma trận lưu lượng)
```

Nội dung:
- `events`: danh sách sự kiện, mỗi sự kiện có `kind` (loại thực sự xảy ra), `drawn_kind` (loại đã bốc), `edges`, `nodes`, `factors` (hệ số $\beta$, chỉ nghẽn), `loads` (tải LP của từng đối tượng lúc chọn, để kiểm tra).
- `lp_bounds`: cận dưới LP của $G_0, G_1, \dots, G_T$ (dùng để tính gap, khỏi giải lại).
- `drop_penalty`, `overload_penalty`: hệ số phạt mà cận dưới được tính cùng. **Chương trình thí nghiệm phải dùng đúng hai giá trị này khi gọi `evaluate`** thì gap mới nhất quán.
- `meta`: ảnh chụp cấu hình lúc sinh (`events.yaml`, `uav.yaml`, seed dựng instance), để phát hiện file cũ.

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

**Sau khi có quy tắc chặn và không nghẽn lặp** (10 seed × 4 mạng = 40 kịch bản mỗi ô, cấu hình `configs/events.yaml` hiện tại, chưa đổi `*_top_frac`, $\beta$ hay trọng số). Mọi $G_t$ đều có $z^\star \le 1$.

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
- Ở $\rho = 0{,}4$ (mức chính của thí nghiệm động) số sự kiện trung vị 10 / 6 / 4 đạt mục tiêu đặt trước (khoảng 8 / 5 / 3), nên **chưa cần làm nhẹ** `*_top_frac`, $\beta$ hay trọng số. Tỉ lệ `link_failure` vẫn chiếm 34–52% sự kiện thực tế ở $\rho = 0{,}4$ (giảm còn 18–29% ở $\rho = 0{,}8$ vì đứt cạnh hay bị từ chối).
- Quy tắc chặn đẩy mọi kịch bản tới sát $z^\star \approx 1$ trước khi dừng, nên **mức độ nặng thể hiện ở số sự kiện và độ gắt của từng bước**, không ở trạng thái cuối ($z^\star_T$ và dung lượng còn lại gần như bằng nhau giữa ba mức). Cần nói rõ điều này trong báo cáo.
- Mạng thưa chịu ít sự kiện hơn: ở $\rho = 0{,}4$ số sự kiện nhẹ trung vị `abilene` 6,5 và `sun` 10; `abilene` ở $\rho = 0{,}8$ chỉ còn 1–3.
- Số sự kiện thực tế không đơn điệu theo $\rho$ ở từng mạng (ví dụ `abilene` nhẹ: 6,5 ở $\rho = 0{,}4$ nhưng 10 ở $\rho = 0{,}6$): quy tắc chặn chọn lọc kiểu sự kiện, và LP dùng tải khác nhau tùy $\rho$. Chưa phân tích sâu; với 10 seed cũng có nhiễu.

Ngoài ra, ở mạng `brain` với cấu hình hiện tại, ngay $G_0$ LP đã phải bỏ khoảng 14% lưu lượng: một UAV có một link duy nhất (dung lượng $2\cdot10^9$) lại là nguồn của luồng tổng $2{,}07\cdot10^9$. Đây là tính chất của việc chuyển dữ liệu hiện tại, không phải lỗi của LP.

## 8. Giả định và giới hạn

- Mức độ "đau" của một cạnh hay UAV được đo bằng nghiệm LP, vốn cho phép tách luồng. Nó khác tải của lời giải không tách luồng, nhưng khác đều với mọi thuật toán nên không ảnh hưởng đến công bằng; vẫn nên ghi vào mục giả định mô hình của báo cáo (U7).
- Sự kiện đến sau khi thuật toán trả lời xong ở lượt trước, không đến giữa lúc thuật toán đang chạy. Thời gian chạy đo riêng.
- `*_top_frac = 0,25` chưa có cơ sở riêng; đề xuất quét 0,1 / 0,25 / 0,5 trong phần độ nhạy.
- Mới chạy với SNDlib. Topology Zoo (REPETITA) chờ loader.
- Thuật toán nào dùng chính LP này làm một phần của chính nó (ví dụ MILP làm baseline) vẫn công bằng, vì LP chỉ chọn sự kiện, không tính điểm; nhưng cần ghi rõ trong báo cáo.
