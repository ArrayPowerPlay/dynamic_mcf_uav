# SNDlib: Cấu trúc và ý nghĩa các trường

SNDlib (Survivable Network Design Library) là thư viện các mạng viễn thông thật, tạo ra cho bài toán **thiết kế mạng**. Tài liệu này mô tả dữ liệu, không mô tả cách ta dùng nó; phần đó nằm ở `DATA_PREPARATION.md` và `UAV_MODEL.md`. Thống kê từng mạng nằm ở `data/DATASETS.md` (sinh tự động).

Nguồn tham khảo: Orlowski, Pióro, Tomaszewski, Wessäly, *SNDlib 1.0, Survivable Network Design Library* (INOC 2007; *Networks* 55(3), 2010). Các câu về mô hình dưới đây đã đối chiếu với bản INOC 2007; các số đếm là đo trực tiếp trên file trong `data/raw/sndlib/`.

## 1. Bản sao đang dùng

| Mục | Giá trị |
|---|---|
| Thư mục | `data/raw/sndlib/*.txt`, 26 mạng |
| Nguồn thực tế | GitHub `Subramanyam-Lab/RobustOptLagrangianDual.jl`, thư mục `data/SNDLIB`, ghim commit `cd5bfcb2…` |
| Vì sao không tải từ trang chính thức | `sndlib.put.poznan.pl` trả chứng chỉ TLS của tên miền khác |
| Chưa làm | Chưa đối chiếu sha256 với bản chính thức |
| Tải | `uv run python scripts/download_data.py --only sndlib` (ghi sha256 vào `data/raw/MANIFEST.json`) |

## 2. Hai thành phần của một bài toán SNDlib

SNDlib tách một bài toán thành hai phần: **mạng** (nút, link, demand; chính là file `.txt` ta có) và **mô hình** (các lựa chọn như link có hướng hay không, luồng có được tách hay không, có yêu cầu sống sót hay không). Mô hình **không nằm trong file mạng**. Quan trọng nhất với ta là *mô hình định tuyến*: `SINGLE_PATH` (mỗi demand một đường), `CONTINUOUS` (tách tùy ý) hoặc `INTEGER` (tách theo số nguyên).

**Hệ quả cho ta:** Việc coi link vô hướng với dung lượng dùng chung hai chiều, và việc dùng định tuyến một đường (`SINGLE_PATH`), là lựa chọn của ta, không đọc ra từ file.

## 3. Bài toán gốc của SNDlib

Bài toán gốc là **chọn lắp bao nhiêu module dung lượng trên mỗi link, rồi định tuyến các demand sao cho tổng chi phí lắp đặt nhỏ nhất**. Nói cách khác, dung lượng là **biến quyết định**, không phải hằng số. Đây là điểm khác cơ bản với bài toán của ta (dung lượng cố định, tối thiểu chi phí định tuyến), nên dữ liệu thô không dùng trực tiếp được (xem mục 7).

## 4. Cấu trúc file

File văn bản. Dòng đầu là `?SNDlib native format; type: network; version: 1.0`, rồi các khối dạng `TÊN (` … `)`; dòng bắt đầu bằng `#` là ghi chú. Ví dụ rút gọn từ `abilene.txt`:

```
META (
  granularity  = 6month
  time  = 2004
  unit  = MBITPERSEC
  origin  = Yin Zhang, ..., scaled directed peak matrix, total demand 3Tbps
)

NODES (
  ATLAM5 ( -84.3833 33.75 )
  ...
)

LINKS (
  ATLAM5_ATLAng ( ATLAng ATLAM5 ) 9920.00 0.00 0.00 0.00 ( 40000.00 133.00 )
  ...
)

DEMANDS (
  IPLSng_STTLng ( IPLSng STTLng ) 1 3580.00 UNLIMITED
  ...
)

ADMISSIBLE_PATHS (
)
```

### 4.1 `META` (tùy chọn)

Các dòng `thuộc tính = giá trị` ghi nguồn gốc dữ liệu: `granularity`, `time`, `unit`, `origin`. Chỉ **3/26** file có (abilene, brain, geant). Ở abilene, đơn vị là `MBITPERSEC`.

### 4.2 `NODES`

```
<node_id> ( <longitude> <latitude> )
```

- Mỗi dòng một nút, tọa độ là kinh độ, vĩ độ (độ).
- Trong bản của ta, **cả 26 file đều có tọa độ cho mọi nút**; không có self-loop.
- SNDlib cho phép nút không có tọa độ; trong 26 file này không xảy ra.

### 4.3 `LINKS`

```
<link_id> ( <source> <target> ) <pre_installed_capacity> <pre_installed_capacity_cost> <routing_cost> <setup_cost> ( {<module_capacity> <module_cost>}* )
```

| Trường | Ý nghĩa | Ghi chú (đo trên 26 file) |
|---|---|---|
| `link_id` | Tên link | |
| `source`, `target` | Hai đầu link | Với link vô hướng thứ tự không quan trọng |
| `pre_installed_capacity` | Dung lượng đã lắp sẵn | > 0 ở **4/26** file |
| `pre_installed_capacity_cost` | Chi phí của phần lắp sẵn | |
| `routing_cost` | Chi phí định tuyến cho một đơn vị lưu lượng đi qua link | > 0 ở **3/26** file, còn lại bằng 0 |
| `setup_cost` | Phí cố định khi dùng link | > 0 ở **3/26** file |
| Danh sách module | Các cặp (dung lượng, giá) có thể lắp thêm | **17/26** file có link với hơn một module; **1/26** file có link không có module nào |

- Cho phép **link song song** (nhiều link giữa cùng hai nút); 7/26 mạng có (brain, giul39, janos-us, janos-us-ca, sun, ta1, zib54).
- Ví dụ một link của abilene: `ATLAM5_ATLAng ( ATLAng ATLAM5 ) 9920.00 0.00 0.00 0.00 ( 40000.00 133.00 )`. Đọc là: link nối hai nút `ATLAng` và `ATLAM5`, đã lắp sẵn dung lượng 9920, và có thể lắp thêm một module dung lượng 40000 với giá 133. Cả 15 link abilene đều có đúng một module 40000 (giá mỗi link một khác); 14 link có dung lượng lắp sẵn 9920, một link có 2480.

### 4.4 `DEMANDS`

```
<demand_id> ( <source> <target> ) <routing_unit> <demand_value> <max_path_length>
```

| Trường | Ý nghĩa | Ghi chú |
|---|---|---|
| `source`, `target` | Hai đầu mút của demand | Có thể nhiều demand cùng cặp (ta1, ta2, zib54) |
| `routing_unit` | Đơn vị định tuyến: demand được định tuyến theo bội của đơn vị này | Luôn bằng **1** trong 26 file |
| `demand_value` | Lưu lượng cần chở | Đơn vị phụ thuộc mạng (abilene: Mbit/s) |
| `max_path_length` | Giới hạn số link trên đường (hop); `UNLIMITED` nếu không giới hạn | Có giới hạn ở **3/26** file |

- Số demand rất khác nhau giữa các mạng: từ 22 (di-yuan) đến 14.311 (brain).
- Ở **21/26** mạng, mọi nút đều là nguồn hoặc đích của ít nhất một demand.
- `abilene`: 132 demand = 12 × 11, tức demand giữa mọi cặp nút, mỗi chiều một demand riêng (ma trận có hướng).

### 4.5 `ADMISSIBLE_PATHS` (tùy chọn)

```
<demand_id> ( {<path_id> ( <link_id>+ )}+ )
```

Danh sách đường được phép cho từng demand (dùng khi mô hình đường là `EXPLICIT_LIST`). Cả 26 file có khối này nhưng **chỉ 2 file không rỗng** (pioro40, polska). Loader của ta bỏ qua khối này.

### 4.6 Mạng nào dùng trường nào

* `pre_cap > 0`, `routing_cost > 0`, `setup_cost > 0`: Số link có giá trị dương trên tổng số link. 
* `module/link`: Số module ít nhất và nhiều nhất trên một link (0 nghĩa là có link không có module). 
* `-`: Mạng không dùng trường đó. 

Số liệu được đo trực tiếp trên file trong `data/raw/sndlib/`.

| Mạng | META | pre_cap > 0 | routing_cost > 0 | setup_cost > 0 | module/link | max_path_length | ADMISSIBLE_PATHS |
|---|---|---|---|---|---|---|---|
| abilene | có | 15/15 | 0/15 | 0/15 | 1-1 | - | - |
| atlanta | - | 19/22 | 22/22 | 0/22 | 2-2 | - | - |
| brain | có | 0/332 | 0/332 | 0/332 | 2-2 | - | - |
| cost266 | - | 0/57 | 57/57 | 0/57 | 3-3 | - | - |
| dfn-bwin | - | 0/45 | 0/45 | 0/45 | 55-55 | - | - |
| dfn-gwin | - | 2/47 | 0/47 | 0/47 | 0-2 | có | - |
| di-yuan | - | 0/42 | 0/42 | 0/42 | 6-6 | - | - |
| france | - | 0/45 | 0/45 | 45/45 | 1-1 | - | - |
| geant | có | 0/36 | 0/36 | 0/36 | 1-1 | - | - |
| germany50 | - | 0/88 | 0/88 | 0/88 | 1-1 | - | - |
| giul39 | - | 0/172 | 0/172 | 0/172 | 3-3 | - | - |
| india35 | - | 0/80 | 0/80 | 0/80 | 1-1 | - | - |
| janos-us-ca | - | 0/122 | 0/122 | 0/122 | 1-1 | - | - |
| janos-us | - | 0/84 | 0/84 | 0/84 | 1-1 | - | - |
| newyork | - | 0/49 | 49/49 | 0/49 | 2-2 | - | - |
| nobel-eu | - | 0/41 | 0/41 | 0/41 | 39-40 | - | - |
| nobel-germany | - | 0/26 | 0/26 | 0/26 | 40-40 | - | - |
| nobel-us | - | 0/21 | 0/21 | 0/21 | 40-40 | - | - |
| norway | - | 0/51 | 0/51 | 0/51 | 2-2 | - | - |
| pdh | - | 0/34 | 0/34 | 0/34 | 3-3 | - | - |
| pioro40 | - | 0/89 | 0/89 | 89/89 | 2-2 | - | có |
| polska | - | 0/18 | 0/18 | 18/18 | 2-2 | - | có |
| sun | - | 0/102 | 0/102 | 0/102 | 1-1 | - | - |
| ta1 | - | 0/55 | 0/55 | 0/55 | 11-11 | có | - |
| ta2 | - | 71/108 | 0/108 | 0/108 | 11-11 | có | - |
| zib54 | - | 0/81 | 0/81 | 0/81 | 1-1 | - | - |

## 5. Quy mô các mạng

Từ 10 nút (dfn-bwin) đến 161 nút (brain); trung vị 25,5 nút và 48 link (sau khi gộp link song song). 

**Bảng đầy đủ:** `data/DATASETS.md`.

## 6. Trường nào ta đọc, trường nào bỏ

Loader `src/core/loaders/sndlib.py` đọc `NODES`, `LINKS`, `DEMANDS` và bỏ `META`, `ADMISSIBLE_PATHS`.

| Thông tin | Đọc vào `RawNetwork`? | Dùng khi chuyển sang UAV? |
|---|---|---|
| Tọa độ nút | Có | Có (haversine, thu về 10 km, tính độ dài link) |
| Hai đầu link | Có | Có |
| Dung lượng lắp sẵn | Có | Chỉ khi link không có module |
| Module đầu tiên (dung lượng) | Có | Có (làm dung lượng link) |
| Các module còn lại, giá module | Có | Không |
| `routing_cost`, `setup_cost`, giá lắp sẵn | Không | Không |
| `demand_value`, hai đầu demand | Có | Có |
| `routing_unit`, `max_path_length` | Không | Không |

Các quyết định về trường bị bỏ qua đã chốt: chỉ dùng module đầu tiên (D6a) và không áp giới hạn số chặng `max_path_length` (D6b, `DECISION_LOG.md` mục 18); xem `UAV_MODEL.md` mục 3.

## 7. Vì sao dữ liệu thô không dùng thẳng được

Đo bằng cách lấy dung lượng là module đầu tiên và giữ nguyên `demand_value` (không co, không cắt):

- **15/26** mạng có ít nhất một demand lớn hơn link lớn nhất, nên bài toán một đường vô nghiệm.
- Ở 25 mạng đã chạy (trừ brain), chỉ 6 mạng chở được hết lưu lượng; 19 mạng phải bỏ phần lớn lưu lượng ngay cả khi cho phép tách luồng.
- Ví dụ `abilene`: Tổng lưu lượng 3.000.000, tổng dung lượng 600.000, và nếu tính cả việc mỗi luồng chiếm dung lượng ở từng link trên đường thì cần gấp khoảng 17 lần dung lượng có sẵn.

**Lý do:** Dung lượng trong SNDlib là mức khởi điểm có thể mở rộng thêm bằng cách lắp nhiều module, không phải trần cứng.
