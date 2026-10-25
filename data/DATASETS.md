# Datasets

## Nguồn và cách tải
`python scripts/download_data.py` tải về `data/raw/` (ghim theo commit, ghi sha256 vào `data/raw/MANIFEST.json`).

| Dataset | Thư mục | Nguồn thực tế | Ghi chú |
|---|---|---|---|
| SNDlib (26 mạng) | `data/raw/sndlib/*.txt` | GitHub `Subramanyam-Lab/RobustOptLagrangianDual.jl` (`data/SNDLIB`) | File gốc định dạng SNDlib native. Site chính thức `sndlib.put.poznan.pl` trả chứng chỉ TLS sai tên miền nên không tải trực tiếp được; chưa đối chiếu sha256 với bản chính thức. |
| Topology Zoo + Internet2/Abilene + GEANT | `data/raw/topology_zoo/*.gml` | GitHub `piotrjurkiewicz/topohub` (`data/topozoo`, MIT) | Đây là bản GML đã được TopoHub xử lý lại (có thêm khối `stats`, nhãn nút/tọa độ), **không** phải file gốc của topology-zoo.org (site timeout). Chưa kiểm tra chi tiết. |

## SNDlib: các trường và ý nghĩa
Mỗi mạng là một file `.txt` gồm các khối `NODES`, `LINKS`, `DEMANDS` (cùng `META` và `ADMISSIBLE_PATHS` tùy chọn). Mô tả đầy đủ: `docs/datasets/sndlib.md`.

**`NODES`**: mỗi dòng `tên ( kinh_độ vĩ_độ )`.

| Trường | Ý nghĩa |
|---|---|
| tên nút | định danh, thường là tên thành phố |
| kinh độ, vĩ độ | vị trí địa lý (độ); ta dùng để tính khoảng cách giữa các nút |

**`LINKS`**: mỗi dòng `tên ( nút_1 nút_2 ) pre_cap pre_cap_cost routing_cost setup_cost ( {dung_lượng_module giá_module}* )`. Link vô hướng, dung lượng dùng chung hai chiều.

| Trường | Ý nghĩa | Ta có dùng? |
|---|---|---|
| tên link | định danh | không |
| `nút_1`, `nút_2` | hai đầu link | có |
| `pre_cap` | dung lượng đã lắp sẵn | chỉ khi link không có module |
| `pre_cap_cost` | chi phí của phần lắp sẵn | không |
| `routing_cost` | chi phí cho mỗi đơn vị lưu lượng đi qua link | không (cost UAV tính từ khoảng cách) |
| `setup_cost` | phí cố định khi dùng link | không |
| module (dung lượng, giá) | các cỡ dung lượng có thể lắp thêm và giá của chúng | lấy dung lượng module đầu tiên làm dung lượng link; bỏ giá và các module sau |

**`DEMANDS`**: mỗi dòng `tên ( nguồn đích ) routing_unit giá_trị max_path_length`.

| Trường | Ý nghĩa | Ta có dùng? |
|---|---|---|
| `nguồn`, `đích` | hai đầu mút của luồng | có |
| `routing_unit` | luồng được định tuyến theo bội của đơn vị này (luôn bằng 1 ở 26 file) | không |
| `giá_trị` | lượng dữ liệu cần chở (đơn vị tùy mạng) | có (sau khi đổi tỉ lệ) |
| `max_path_length` | số link tối đa trên đường, hoặc `UNLIMITED` | không |

**`META`** (tùy chọn): ghi chú nguồn gốc, đơn vị, năm. **`ADMISSIBLE_PATHS`** (tùy chọn): danh sách đường được phép cho từng demand; ta bỏ qua.

Bảng "SNDlib: trường nào có ở mạng nào" bên dưới cho biết mạng nào dùng các trường tùy chọn hoặc hiếm.

## SNDlib: nhận xét chung
- Tất cả 26 file đều có tọa độ cho mọi nút; không có self-loop; không có demand nguồn = đích.
- Một số mạng có link song song (brain, giul39, janos-*, sun, ta1, zib54): khi đổi sang mạng UAV, gộp thành một link, cộng dung lượng.
- Một số mạng có nhiều demand cùng cặp (nguồn, đích) (ta1, ta2, zib54): giữ nguyên, mỗi demand là một luồng riêng.
- **Vấn đề cần xử lý:** demand lớn nhất thường vượt dung lượng một module (vd. abilene: 424969 so với 40000) nên bài toán không tách luồng vô nghiệm nếu không đổi tỉ lệ. `configs/uav.yaml` đặt `demand_scale: null` và `rho` (nhân mọi demand để mức đầy nhỏ nhất của link đông nhất khi cho tách luồng đúng bằng `rho`).

## SNDlib: thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.
| mạng | nút | link gốc | link UAV | K | Σ demand gốc | max demand gốc | dung lượng module 0 | max util(SP) | over(SP) |
|---|---|---|---|---|---|---|---|---|---|
| abilene | 12 | 15 | 15 | 132 | 3e+06 | 4.25e+05 | 4e+04 | 0.62 | 0 |
| atlanta | 15 | 22 | 22 | 210 | 1.367e+05 | 7275 | 1000 | 0.69 | 0 |
| brain | 161 | 332 | 166 | 14311 | 1.232e+10 | 6.911e+07 | 1e+09 | 0.98 | 0 |
| cost266 | 37 | 57 | 57 | 1332 | 6.796e+05 | 5626 | 7560 | 0.84 | 0 |
| dfn-bwin | 10 | 45 | 45 | 90 | 5.484e+05 | 5.592e+04 | 8e+04 | 1.61 | 6.31e+04 |
| dfn-gwin | 11 | 47 | 47 | 110 | 3771 | 109 | 155 | 2.00 | 474 |
| di-yuan | 11 | 42 | 42 | 22 | 53 | 5 | 1 | 3.03 | 7.01 |
| france | 25 | 45 | 45 | 300 | 9.983e+04 | 1808 | 2500 | 1.70 | 3.39e+03 |
| geant | 22 | 36 | 36 | 462 | 3e+06 | 2.412e+05 | 4e+04 | 0.81 | 0 |
| germany50 | 50 | 88 | 88 | 662 | 2365 | 76 | 40 | 1.39 | 41.1 |
| giul39 | 39 | 172 | 86 | 1471 | 7366 | 12 | 160 | 1.52 | 372 |
| india35 | 35 | 80 | 80 | 595 | 3292 | 10 | 600 | 2.51 | 5.59e+03 |
| janos-us-ca | 39 | 122 | 61 | 1482 | 2.032e+06 | 1.041e+05 | 1008 | 1.06 | 120 |
| janos-us | 26 | 84 | 42 | 650 | 8e+04 | 1516 | 64 | 0.99 | 0 |
| newyork | 16 | 49 | 49 | 240 | 1774 | 42 | 1000 | 1.78 | 2.84e+03 |
| nobel-eu | 28 | 41 | 41 | 378 | 1898 | 54 | 20 | 0.62 | 0 |
| nobel-germany | 17 | 26 | 26 | 121 | 660 | 50 | 20 | 1.23 | 15.8 |
| nobel-us | 14 | 21 | 21 | 91 | 5420 | 324 | 20 | 1.15 | 2.99 |
| norway | 27 | 51 | 51 | 702 | 5348 | 14 | 1000 | 1.06 | 131 |
| pdh | 11 | 34 | 34 | 24 | 4621 | 384 | 30 | 1.79 | 46.7 |
| pioro40 | 40 | 89 | 89 | 780 | 1.16e+05 | 200 | 155 | 0.91 | 0 |
| polska | 12 | 18 | 18 | 66 | 9943 | 198 | 155 | 0.84 | 0 |
| sun | 27 | 102 | 51 | 67 | 476 | 14 | 40 | 1.16 | 21.6 |
| ta1 | 24 | 55 | 51 | 396 | 1.013e+07 | 8.197e+05 | 5.04e+05 | 1.54 | 1.46e+06 |
| ta2 | 65 | 108 | 108 | 1869 | 3.142e+07 | 8.967e+05 | 5.04e+05 | 2.71 | 2.95e+06 |
| zib54 | 54 | 81 | 80 | 1501 | 1.223e+04 | 484 | 2016 | 1.57 | 1.05e+04 |

## SNDlib: trường nào có ở mạng nào
`pre_cap > 0`, `routing_cost > 0`, `setup_cost > 0`: số link có giá trị dương trên tổng số link. `module/link`: số module ít nhất và nhiều nhất trên một link (0 nghĩa là có link không có module). `-`: mạng không dùng trường đó.

| mạng | META | pre_cap > 0 | routing_cost > 0 | setup_cost > 0 | module/link | max_path_length | ADMISSIBLE_PATHS |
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

## Topology Zoo / Internet2 / GEANT
203 file GML đã tải về, **chưa được xử lý**: cần bạn xem trước rồi mới viết loader (`src/core/loaders/topology_zoo.py`). Các file không có demand và (thường) không có dung lượng, nên cần sinh demand/dung lượng theo seed.
