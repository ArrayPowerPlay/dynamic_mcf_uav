# Datasets: thống kê sinh tự động

File này do `scripts/describe_data.py` sinh ra, không sửa tay. Nguồn, định dạng và ý nghĩa các trường nằm ở `docs/datasets/sndlib.md` và `docs/datasets/topology_zoo.md`; cách đổi sang mạng UAV nằm ở `docs/datasets/DATA_PREPARATION.md` và `docs/datasets/UAV_MODEL.md`. Tải dữ liệu: `python scripts/download_data.py`.

## SNDlib: Thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": Tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.

| Mạng | Nút | Link gốc | Link UAV | K | Σ Demand gốc | Max demand gốc | Dung lượng module 0 | Max util(SP) | Over(SP) |
|---|---|---|---|---|---|---|---|---|---|
| abilene | 12 | 15 | 15 | 132 | 3e+06 | 4.25e+05 | 4e+04 | 0.65 | 0 |
| atlanta | 15 | 22 | 22 | 210 | 1.367e+05 | 7275 | 1000 | 0.79 | 0 |
| brain | 161 | 332 | 166 | 14311 | 1.232e+10 | 6.911e+07 | 1e+09 | 0.98 | 0 |
| cost266 | 37 | 57 | 57 | 1332 | 6.796e+05 | 5626 | 7560 | 0.84 | 0 |
| dfn-bwin | 10 | 45 | 45 | 90 | 5.484e+05 | 5.592e+04 | 8e+04 | 1.61 | 6.31e+04 |
| dfn-gwin | 11 | 47 | 47 | 110 | 3771 | 109 | 155 | 1.86 | 453 |
| di-yuan | 11 | 42 | 42 | 22 | 53 | 5 | 1 | 2.36 | 8.68 |
| france | 25 | 45 | 45 | 300 | 9.983e+04 | 1808 | 2500 | 1.37 | 1.15e+03 |
| geant | 22 | 36 | 36 | 462 | 3e+06 | 2.412e+05 | 4e+04 | 0.81 | 0 |
| germany50 | 50 | 88 | 88 | 662 | 2365 | 76 | 40 | 1.40 | 42.5 |
| giul39 | 39 | 172 | 86 | 1471 | 7366 | 12 | 160 | 2.51 | 2.17e+03 |
| india35 | 35 | 80 | 80 | 595 | 3292 | 10 | 600 | 2.15 | 4.04e+03 |
| janos-us-ca | 39 | 122 | 61 | 1482 | 2.032e+06 | 1.041e+05 | 1008 | 1.06 | 119 |
| janos-us | 26 | 84 | 42 | 650 | 8e+04 | 1516 | 64 | 1.15 | 19.6 |
| newyork | 16 | 49 | 49 | 240 | 1774 | 42 | 1000 | 2.63 | 6.1e+03 |
| nobel-eu | 28 | 41 | 41 | 378 | 1898 | 54 | 20 | 0.68 | 0 |
| nobel-germany | 17 | 26 | 26 | 121 | 660 | 50 | 20 | 1.23 | 15.8 |
| nobel-us | 14 | 21 | 21 | 91 | 5420 | 324 | 20 | 1.15 | 2.99 |
| norway | 27 | 51 | 51 | 702 | 5348 | 14 | 1000 | 1.31 | 442 |
| pdh | 11 | 34 | 34 | 24 | 4621 | 384 | 30 | 1.79 | 46.7 |
| pioro40 | 40 | 89 | 89 | 780 | 1.16e+05 | 200 | 155 | 1.81 | 288 |
| polska | 12 | 18 | 18 | 66 | 9943 | 198 | 155 | 0.84 | 0 |
| sun | 27 | 102 | 51 | 67 | 476 | 14 | 40 | 1.08 | 6.43 |
| ta1 | 24 | 55 | 51 | 396 | 1.013e+07 | 8.197e+05 | 5.04e+05 | 2.80 | 1.87e+06 |
| ta2 | 65 | 108 | 108 | 1869 | 3.142e+07 | 8.967e+05 | 5.04e+05 | 2.63 | 5.54e+06 |
| zib54 | 54 | 81 | 80 | 1501 | 1.223e+04 | 484 | 2016 | 1.42 | 2.13e+03 |

## Topology Zoo / Internet2 / GEANT

Nguồn chính của Topology Zoo là **REPETITA** (bộ `inverseCapacity`, 260 mạng, 251 dùng được sau khi xóa 9 mạng trống): có sẵn dung lượng và lưu lượng. **260 file `.graph` đã tải vào `data/raw/repetita/` (`.demands` chỉ tải cho các mạng được chọn), loader ở `src/core/loaders/repetita.py`**; thống kê REPETITA nằm ở `docs/datasets/topology_zoo.md` mục 4.

Các file GML đang có trong `data/raw/topology_zoo/` là bản **TopoHub** (203 mạng), chỉ để tham khảo, chưa được xử lý và không dùng làm nguồn chính. Chỉ có bản đồ (nút, tọa độ, chiều dài link), không có dung lượng hay lưu lượng. Số nút: nhỏ nhất 3, trung vị 22, lớn nhất 143; số link: nhỏ nhất 2, trung vị 28, lớn nhất 181.

Internet2 và GEANT trong bản này (Internet2 là tên khác của Abilene). SNDlib cũng có `abilene` và `geant` (bảng trên), là các bản đang dùng.

| File GML | Nút | Link |
|---|---|---|
| Abilene | 11 | 14 |
| Geant2001 | 27 | 38 |
| Geant2009 | 34 | 52 |
| Geant2010 | 37 | 56 |
| Geant2012 | 37 | 58 |
