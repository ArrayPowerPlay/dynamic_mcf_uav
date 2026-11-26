# Topology Zoo (qua REPETITA): Cấu trúc và ý nghĩa các trường

Tài liệu mô tả dữ liệu Topology Zoo mà ta dùng, không mô tả cách chuyển sang mạng UAV (xem `DATA_PREPARATION.md` và `UAV_MODEL.md`).

## 1. Ba phiên bản liên quan, và phiên bản ta chọn

| Phiên bản | Là gì | Có dung lượng / lưu lượng? | Vai trò |
|---|---|---|---|
| **Topology Zoo gốc** | Bộ mạng truyền thông thật do Knight, Nguyen, Falkner, Bowden, Roughan thu thập (IEEE JSAC 2011), file GML | Không (chỉ một số link có tốc độ) | Nguồn gốc |
| **TopoHub** | Kho các mạng thật của Piotr Jurkiewicz (MIT), xử lý lại từ Zoo: bỏ nút không biết vị trí, thêm chiều dài link | Không | Bản ta đã tải vào `data/raw/topology_zoo/` (203 mạng), **không dùng** làm nguồn chính |
| **REPETITA** | Bộ so sánh thuật toán định tuyến (Gay, Schaus, Vissicchio), lấy mạng từ Zoo và bổ sung dung lượng, độ trễ, 5 ma trận lưu lượng | Có | **Nguồn ta chọn** (quyết định 2026-10-24) |

Lý do chọn REPETITA: Zoo không có lưu lượng và dung lượng, REPETITA đã bổ sung và công bố, nên ta ít phải tự đặt quy tắc. Ngoài ra bản của REPETITA có 260 mạng so với 203 của TopoHub.

## 2. Nguồn và giấy phép

- Bản REPETITA đọc từ bản sao GitHub `svissicchio/Repetita`, commit `9426854a948663a363b8afaad1417e95b188ec4d`. Đã tải 260 file `.graph` vào `data/raw/repetita/` và ghi sha256 vào `data/raw/MANIFEST.json` (2026-11-05); file `.demands` chỉ tải cho các mạng được chọn (`scripts/select_repetita.py`). Chưa đối chiếu với bản chính thức.
- Mã nguồn REPETITA: Apache 2.0 theo README (kho không có file LICENSE).
- Dữ liệu Topology Zoo gốc: CC BY 4.0 (ghi công, được sửa đổi, kể cả thương mại, không bắt buộc chia sẻ giống) theo kho lưu trữ chính thức `mroughan/InternetTopologyZoo`. Cần trích dẫn Knight et al. (IEEE JSAC 2011).
- Phần REPETITA bổ sung (dung lượng, độ trễ, ma trận lưu lượng): không tìm thấy giấy phép riêng.
- Đây là kết quả tra cứu từ file trên GitHub, không phải tư vấn pháp lý.
- Khi báo cáo: trích dẫn REPETITA (arXiv 1710.08665) và Topology Zoo, và nêu rõ các chỉnh sửa của ta (xem `DATA_PREPARATION.md`).

## 3. Cấu trúc dữ liệu REPETITA

Thư mục `data/` của REPETITA có 4 bộ; ta chỉ dùng **`2016TopologyZooUCL_inverseCapacity`** (260 mạng). Mỗi mạng gồm 1 file `.graph` và 5 file `.demands`:

```
Abilene.graph
Abilene.0000.demands ... Abilene.0004.demands
```

Bộ `2016TopologyZooUCL_unary` cũng có 260 mạng với **cùng dung lượng** nhưng ma trận lưu lượng **khác** (ví dụ Abilene: tương quan 0,25 giữa hai thư mục). Hai bộ khác nhau ở trọng số định tuyến, phần ta không dùng. Ma trận khác nhau về giá trị $d_k$ nhưng giống hệt về các cặp (nguồn, đích) (1300/1300 instance), tổng lưu lượng / tổng dung lượng (trung vị 0,124 ở cả hai), độ lệch của $d_k$ (1,69 và 1,70) và mức nghẽn khi đi đường ít chặng nhất (1,38 ở cả hai). Nên mỗi bộ giống một lần sinh ngẫu nhiên độc lập của cùng cách sinh (suy luận), và hai bộ tương đương về độ khó. Hai bộ còn lại (`2015DEFO`, `2016RocketFuelUCL`) không thuộc Topology Zoo và ta không dùng.

### 3.1 File `.graph`

```
NODES 11
label x y
0_New_York -74.00597 40.71427
1_Chicago -87.65005 41.85003
...

EDGES 28
label src dest weight bw delay
edge_0 0 1 10 9953280 1913
edge_1 1 0 10 9953280 1913
...
```

| Trường | Ý nghĩa | Ghi chú |
|---|---|---|
| `NODES n` | Số nút | |
| `label` | Tên nút, dạng `<chỉ số>_<tên>` | Chỉ số bắt đầu từ 0 |
| `x`, `y` | Kinh độ, vĩ độ (độ) | **Tọa độ (0, 0) nghĩa là chưa biết vị trí** (suy luận, xem 3.3) |
| `EDGES m` | Số cạnh **có hướng** | Mỗi link vật lý xuất hiện hai lần, `src→dest` và `dest→src` |
| `label` | Tên cạnh | |
| `src`, `dest` | Chỉ số nút đầu, nút cuối | |
| `weight` | Trọng số định tuyến IGP | Phần ta không dùng. Theo tên bộ, trong `inverseCapacity` đặt tỉ lệ nghịch với dung lượng (chưa kiểm tra) |
| `bw` | Dung lượng của cạnh có hướng | Không ghi đơn vị. Abilene: 9.953.280, trùng tốc độ OC-192 nếu tính bằng kbit/s (suy luận) |
| `delay` | Độ trễ của cạnh | Không ghi đơn vị. Tỉ lệ khá đều với khoảng cách địa lý (khoảng 1,7 mỗi km) ở cạnh có tọa độ thật |

### 3.2 File `.demands`

```
DEMANDS 110
label src dest bw
demand_0 0 1 300632
...
```

| Trường | Ý nghĩa |
|---|---|
| `DEMANDS k` | Số luồng |
| `label` | Tên luồng |
| `src`, `dest` | Chỉ số nút nguồn, đích |
| `bw` | Lưu lượng |

- Ở cả **260/260** mạng, ma trận là luồng giữa **mọi cặp** nút có thứ tự, tức N × (N − 1) luồng (Abilene: 11 × 10 = 110). Trung vị 729 luồng mỗi ma trận.
- **5 ma trận** của một mạng khác nhau thật: tương quan trung vị 0,42 giữa ma trận 0 và các ma trận còn lại; tổng lưu lượng chênh nhau trung vị 1,35 lần.
- Theo bài báo REPETITA, lưu lượng sinh bằng mô hình hấp dẫn ngẫu nhiên và được co sao cho link đầy nhất đạt 90% theo lời giải LP đa hàng hóa (ta chưa kiểm tra lại con số này trên dữ liệu).

### 3.3 Tọa độ (0, 0)

- **178/260** mạng có ít nhất một nút ở (0, 0); ở các mạng đó trung vị 20% số nút (có mạng 100%).
- (0, 0) là một điểm giữa Đại Tây Dương, nơi không có thành phố nào. Vì dữ liệu là mạng của các thành phố thật, ta suy luận đây là chỗ giữ chỗ cho "chưa biết vị trí". REPETITA không giải thích điều này.
- TopoHub xử lý các nút này bằng cách **xóa nút và các link của nó**: ở cả 129/129 mạng chung có nút (0, 0), số nút của TopoHub bằng đúng số nút REPETITA trừ đi các nút (0, 0).
- Nếu giữ điểm (0, 0), khi thu bản đồ về hộp 10×10 km, mọi nút thật bị dồn vào một góc: link thật ngắn đi trung vị 5,4 lần (phân vị 90: 18,7 lần; tệ nhất 126 lần), ở 164 mạng có một phần nút ở (0, 0).
- **9 mạng có mọi nút ở (0, 0)**, nên bỏ hết là không còn nút nào: `Cudi` (51), `Azrena` (22), `Harnet` (21), `Twaren` (20), `Uninet` (13), `Singaren` (11), `Ai3` (10), `JanetExternal` (10), `Nsfcnet` (9). Các mạng này bị xóa.

## 4. Thống kê (REPETITA, bộ `inverseCapacity`)

| Đại lượng | Giá trị |
|---|---|
| Số mạng | 260 (251 sau khi xóa 9 mạng trống) |
| Số nút | 4–197, trung vị 27,5 |
| Số link vô hướng | Trung vị khoảng 35 |
| Dung lượng | 161/260 mạng có mọi link bằng nhau; hai chiều của mỗi link luôn bằng nhau (260/260) |
| Cỡ luồng so với link trung vị | Luồng điển hình 0,37%, phân vị 90 là 2,6%; luồng lớn nhất trung vị các mạng là 27%; 133/260 mạng có luồng lớn nhất từ 25% link trở lên |
| Sau khi bỏ nút (0, 0) | 217 mạng vẫn liên thông, 34 mạng bị chia nhiều mảnh (33 trong số đó có mảnh chỉ 1–2 nút); ở 34 mạng này trung vị 24% số cặp nút bị cắt khỏi nhau (phân vị 90: 67%, tệ nhất 93%) |
| Nút trùng vị trí | Sau khi bỏ (0, 0), 91/251 mạng có ít nhất một link ngắn hơn 10 m; trong các mạng đó trung vị 18% số link thuộc loại này |

## 5. Bản TopoHub trong `data/raw/topology_zoo/` (tham khảo)

File GML, 203 mạng, tất cả vô hướng, không link song song, không self-loop:

```
graph [
  name "abilene"
  directed 0
  stats [ nodes 11  links 14  demands 110  min_degree 2 ... diameter_hops 5 ... ]
  node [ id 0  label "New York"  lon -74.01  lat 40.71 ]
  edge [ source 0  target 1  dist 1146.16 ]
]
```

| Trường | Ý nghĩa |
|---|---|
| `stats` | Thống kê TopoHub tính sẵn (số nút, số link, bậc, đường kính, độ dài đường ngắn nhất...). `demands` chỉ là **số cặp** (Abilene: 110 = 11 × 10), không phải lưu lượng |
| `node.id`, `label`, `lon`, `lat` | Chỉ số, tên, kinh độ, vĩ độ. Mọi nút đều có tọa độ; không có nút ở (0, 0) |
| `edge.source`, `target` | Hai đầu link |
| `edge.dist` | Chiều dài link tính bằng km |

Không có dung lượng, tốc độ link hay lưu lượng. 80/203 mạng có ít nhất hai nút trùng tọa độ. Bản này có 203 mạng, **tất cả đều có mặt trong REPETITA** (cùng tên); REPETITA có thêm 57 mạng nữa. Với các mạng chung có nút (0, 0) ở REPETITA, TopoHub đã xóa các nút đó.

## 6. Trường ta đọc, trường ta bỏ (đã cài trong loader)

| Thông tin REPETITA | Dùng khi chuyển sang UAV? |
|---|---|
| Tọa độ `x`, `y` (trừ nút ở (0, 0), bị bỏ) | Có (haversine, thu về 10 km, tính độ dài link) |
| Hai đầu cạnh | Có (gộp hai cạnh có hướng thành một link vô hướng) |
| `bw` của cạnh | Có (một chiều làm dung lượng chung của link) |
| `weight` | Không |
| `delay` | Không |
| Luồng `src`, `dest`, `bw` | Có, nhưng chỉ của **1 ma trận** bốc ngẫu nhiên cho mỗi mạng được chọn (`DATA_PREPARATION.md` mục 4; cách cũ dùng cả 5 ma trận đã bỏ) |

Loader REPETITA đã viết (`src/core/loaders/repetita.py`, 2026-11-05) theo bảng trên. Khi hai chiều của một link khác dung lượng, loader lấy giá trị nhỏ hơn (cả 260 mạng đều bằng nhau nên chưa xảy ra). Có 88/260 mạng có link song song (nhiều cạnh cùng cặp nút); loader ghép các cạnh theo thứ tự dung lượng thành các link song song, và `build_instance` cộng dung lượng chúng lại.
