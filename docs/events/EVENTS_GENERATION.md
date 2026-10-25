# Cách sinh sự kiện

Tài liệu này mô tả chi tiết bộ sinh sự kiện (`src/events/generator.py`, `src/events/store.py`, `src/core/lp.py`, `scripts/make_scenarios.py`). Danh sách và xác suất từng sự kiện nằm ở `EVENTS.md`.

## 1. Mục tiêu

So sánh các thuật toán chỉ có nghĩa nếu chúng gặp **cùng** một chuỗi sự kiện. Đồng thời sự kiện phải **khó**: nhắm vào chỗ mạng đang dùng nhiều, không đánh vào chỗ không ai dùng. Hai yêu cầu này mâu thuẫn nếu "chỗ đang dùng" được đo bằng lời giải của chính thuật toán đang chạy (thuật toán dồn luồng vào ít cạnh sẽ bị nhắm nhiều hơn). Cách giải quyết:

1. "Chỗ đang dùng" được đo bằng một **lời giải tham chiếu** không thuộc thuật toán nào: nghiệm của bài LP cho phép tách luồng.
2. Chuỗi sự kiện được sinh **một lần**, ghi ra file; mọi thuật toán đọc cùng file đó.

Ví dụ: ban tổ chức nhờ một chuyên gia độc lập chỉ ra những con đường tắc nhất, đặt chướng ngại ở đó, ghi lại danh sách chướng ngại ra giấy, rồi phát đúng tờ giấy đó cho mọi đội thi.

## 2. Một lượt sinh sự kiện

"Bước" $t$ ở đây là số thứ tự của sự kiện (1..10), không phải số vòng lặp của thuật toán hay thời gian thật. Với mỗi kịch bản (mạng, mức, seed):

```
G_0 = mạng ban đầu
LP_0 = giải LP trên G_0                       -> cận dưới của G_0
với t = 1, 2, ..., n_events:
    bốc thứ tự các loại sự kiện theo trọng số của mức (loại đầu = loại "đã bốc")
    với từng loại theo thứ tự:
        thử tạo sự kiện trên G_{t-1} dựa vào tải của LP_{t-1}
        nếu có sự kiện an toàn -> dừng thử
    nếu không loại nào tạo được: dừng sớm
    G_t = G_{t-1} sau sự kiện
    LP_t = giải LP trên G_t                    -> cận dưới của G_t, dùng cho lượt t+1
```

Một kịch bản có tối đa $T+1$ lần giải LP ($T$ = số sự kiện). LP trên mạng gốc $G_0$ như nhau với mọi seed và mọi mức, nên `make_scenarios.py` giải một lần rồi dùng chung. Không thuật toán nào gọi LP lúc chạy thí nghiệm.

Cùng seed thì cùng kịch bản, từng bit. Ngẫu nhiên đi qua `make_rng(seed, 3, chỉ_số_mức)` nên không đụng bộ sinh ngẫu nhiên khác của dự án.

## 3. LP tham chiếu (`src/core/lp.py`)

LP là bài toán luồng chi phí nhỏ nhất nhiều mặt hàng **cho phép tách luồng**. Vì cho phép tách nên nghiệm của nó là cận dưới của bài toán không tách luồng. Viết theo từng cạnh (không dùng danh sách đường Yen), nên không phụ thuộc việc chưa chốt biểu diễn đường đi.

- **Biến:** lượng luồng của mỗi nguồn trên mỗi cạnh có hướng. Các luồng cùng nút nguồn được gộp thành một mặt hàng (đúng với luồng tách được vì chi phí tuyến tính và không có ràng buộc riêng cho từng luồng); với mạng REPETITA có ma trận mọi cặp nút, số mặt hàng giảm từ $n^2$ xuống $n$.
- **Ràng buộc:** bảo toàn luồng tại mỗi nút; tải trên mỗi cạnh (cộng hai chiều) không vượt dung lượng.
- **Hai van xả** để LP luôn giải được kể cả khi mạng đã hỏng nặng: có thể **bỏ một phần luồng** (phạt `drop_penalty` mỗi đơn vị) và **vượt dung lượng một cạnh** (phạt `overload_penalty` mỗi đơn vị). Hai hệ số này lấy bằng đúng hệ số của `evaluate` (`default_params`, bằng `penalty_factor` = 10 lần chi phí đơn vị lớn nhất của đường rẻ nhất, tính trên $G_0$ và giữ cố định cả kịch bản). Nhờ vậy giá trị LP là cận dưới thật sự của `fitness` do `evaluate` tính (có test kiểm tra).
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
- LP: giá trị và tải trên mạng vuông tính tay (không tách, tách luồng, thiếu dung lượng nên bỏ luồng, nút đích đã chết), đầu vào rỗng, và giá trị LP $\le$ `fitness` của lời giải "đường rẻ nhất".
- Sự kiện: cùng seed cùng kịch bản, khác seed khác kịch bản; số thành phần liên thông không tăng; `uav_shutdown` chỉ trúng UAV trung chuyển; mạng mọi nút đều là đầu mút (Abilene) không bao giờ có `uav_shutdown` và loại đã bốc bị thay trong cùng lượt; đối tượng bị trúng luôn có tải $>0$; $\beta$ nằm trong khoảng của mức; không có luồng thì không có sự kiện; file kịch bản đọc lại giống hệt và không bị ghi đè.

Phát hiện cần biết khi chỉnh tham số (đo bằng code của repo, 5 seed, 4 mạng SNDlib, cấu hình dữ liệu **hiện tại** `target_util = 0,3`, chỉ ở $G_T$ sau tất cả sự kiện; LP phát hiện khối lượng không chở nổi kể cả khi cho phép tách luồng):

| Mạng | Mức nhẹ | Mức vừa | Mức nặng |
|---|---|---|---|
| `abilene` | 29–61% | 52–69% | 72–80% |
| `sun` | 0–37% | 0–55% | 42–61% |
| `polska` | 0–22% | 43–60% | 71–81% |
| `nobel-us` | 0–25% | 30–51% | 71–80% |

(tỉ lệ khối lượng lưu lượng bị bỏ ở $G_T$, nhỏ nhất–lớn nhất trong 5 seed.) Bộ sinh cũ (đếm số luồng theo đường rẻ nhất, cho phép cắt cầu) cho 16–97% trên cùng các mạng (cùng 5 seed), nên cách mới không khắc nghiệt hơn. Dù vậy, ở mức vừa và nặng thì sau 10 sự kiện gần nửa lưu lượng không còn chở được, nên cận dưới bị chi phối bởi khoản phạt bỏ luồng và gap mất ý nghĩa (đã ghi ở `docs/HYPERPARAMETERS.md` mục 4.4). Nguyên nhân chính nhiều khả năng là mức tải hiện tại của dữ liệu (chưa hiệu chuẩn $\rho$), không phải riêng bộ sinh. Cần chỉnh lại độ nặng (số sự kiện, $\beta$, số cạnh mỗi lần, `*_top_frac`) cùng lúc với hiệu chuẩn $\rho$; **chưa chỉnh**, `configs/events.yaml` vẫn giữ giá trị cũ.

Ngoài ra, ở mạng `brain` với cấu hình hiện tại, ngay $G_0$ LP đã phải bỏ khoảng 14% lưu lượng: một UAV có một link duy nhất (dung lượng $2\cdot10^9$) lại là nguồn của luồng tổng $2{,}07\cdot10^9$. Đây là tính chất của việc chuyển dữ liệu hiện tại, không phải lỗi của LP.

## 8. Giả định và giới hạn

- Mức độ "đau" của một cạnh hay UAV được đo bằng nghiệm LP, vốn cho phép tách luồng. Nó khác tải của lời giải không tách luồng, nhưng khác đều với mọi thuật toán nên không ảnh hưởng đến công bằng; vẫn nên ghi vào mục giả định mô hình của báo cáo (U7).
- Sự kiện đến sau khi thuật toán trả lời xong ở lượt trước, không đến giữa lúc thuật toán đang chạy. Thời gian chạy đo riêng.
- `*_top_frac = 0,25` chưa có cơ sở riêng; đề xuất quét 0,1 / 0,25 / 0,5 trong phần độ nhạy.
- Mới chạy với SNDlib. Topology Zoo (REPETITA) chờ loader.
- Thuật toán nào dùng chính LP này làm một phần của chính nó (ví dụ MILP làm baseline) vẫn công bằng, vì LP chỉ chọn sự kiện, không tính điểm; nhưng cần ghi rõ trong báo cáo.
