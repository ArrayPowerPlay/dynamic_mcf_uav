# Datasets

## Nguồn và cách tải
`python scripts/download_data.py` tải về `data/raw/` (ghim theo commit, ghi sha256 vào `data/raw/MANIFEST.json`).

| Dataset | Thư mục | Nguồn thực tế | Ghi chú |
|---|---|---|---|
| SNDlib (26 mạng) | `data/raw/sndlib/*.txt` | GitHub `Subramanyam-Lab/RobustOptLagrangianDual.jl` (`data/SNDLIB`) | File gốc định dạng SNDlib native. Site chính thức `sndlib.put.poznan.pl` trả chứng chỉ TLS sai tên miền nên không tải trực tiếp được; chưa đối chiếu sha256 với bản chính thức. |
| Topology Zoo + Internet2/Abilene + GEANT | `data/raw/topology_zoo/*.gml` | GitHub `piotrjurkiewicz/topohub` (`data/topozoo`, MIT) | Đây là bản GML đã được TopoHub xử lý lại (có thêm khối `stats`, nhãn nút/tọa độ), **không** phải file gốc của topology-zoo.org (site timeout). Chưa kiểm tra chi tiết. |

## SNDlib: định dạng
- `NODES`: tên nút + (lon, lat). `LINKS`: vô hướng, `pre_cap`, các module (dung lượng, giá). `DEMANDS`: (nguồn, đích, giá trị).
- Tất cả 26 file đều có tọa độ cho mọi nút; không có self-loop; không có demand nguồn = đích.
- Một số mạng có link song song (brain, giul39, janos-*, sun, ta1, zib54): khi đổi sang mạng UAV, gộp thành một link, cộng dung lượng.
- Một số mạng có nhiều demand cùng cặp (nguồn, đích) (ta1, ta2, zib54): giữ nguyên, mỗi demand là một luồng riêng.
- **Vấn đề cần xử lý:** demand lớn nhất thường vượt dung lượng một module (vd. abilene: 424969 so với 40000) nên bài toán không tách luồng vô nghiệm nếu không đổi tỉ lệ. `configs/uav.yaml` đặt `demand_scale: null` (tự co để tải trung bình dưới định tuyến đường rẻ nhất = `target_util`) và cắt mỗi demand tối đa `max_demand_frac` × dung lượng trung vị.

## SNDlib: thống kê (sau khi chuyển sang mạng UAV, seed 0, cấu hình `configs/uav.yaml`)
Cột "over(SP)": tổng quá tải khi mọi luồng đi đường rẻ nhất (bỏ qua dung lượng); `> 0` nghĩa là bài toán thật sự cần tối ưu.
| mạng | nút | link gốc | link UAV | K | Σ demand gốc | max demand gốc | dung lượng module 0 | max util(SP) | over(SP) |
|---|---|---|---|---|---|---|---|---|---|
| abilene | 12 | 15 | 15 | 132 | 3e+06 | 4.25e+05 | 4e+04 | 0.68 | 0 |
| atlanta | 15 | 22 | 22 | 210 | 1.367e+05 | 7275 | 1000 | 0.95 | 0 |
| brain | 161 | 332 | 166 | 14311 | 1.232e+10 | 6.911e+07 | 1e+09 | 4.15 | 2.56e+10 |
| cost266 | 37 | 57 | 57 | 1332 | 6.796e+05 | 5626 | 7560 | 0.95 | 0 |
| dfn-bwin | 10 | 45 | 45 | 90 | 5.484e+05 | 5.592e+04 | 8e+04 | 2.74 | 3.03e+05 |
| dfn-gwin | 11 | 47 | 47 | 110 | 3771 | 109 | 155 | 1.91 | 392 |
| di-yuan | 11 | 42 | 42 | 22 | 53 | 5 | 1 | 1.85 | 1.77 |
| france | 25 | 45 | 45 | 300 | 9.983e+04 | 1808 | 2500 | 1.69 | 3.29e+03 |
| geant | 22 | 36 | 36 | 462 | 3e+06 | 2.412e+05 | 4e+04 | 1.09 | 3.53e+03 |
| germany50 | 50 | 88 | 88 | 662 | 2365 | 76 | 40 | 1.48 | 68.3 |
| giul39 | 39 | 172 | 86 | 1471 | 7366 | 12 | 160 | 1.22 | 108 |
| india35 | 35 | 80 | 80 | 595 | 3292 | 10 | 600 | 1.57 | 1.39e+03 |
| janos-us-ca | 39 | 122 | 61 | 1482 | 2.032e+06 | 1.041e+05 | 1008 | 1.57 | 2.26e+03 |
| janos-us | 26 | 84 | 42 | 650 | 8e+04 | 1516 | 64 | 1.03 | 3.3 |
| newyork | 16 | 49 | 49 | 240 | 1774 | 42 | 1000 | 1.37 | 845 |
| nobel-eu | 28 | 41 | 41 | 378 | 1898 | 54 | 20 | 0.92 | 0 |
| nobel-germany | 17 | 26 | 26 | 121 | 660 | 50 | 20 | 0.91 | 0 |
| nobel-us | 14 | 21 | 21 | 91 | 5420 | 324 | 20 | 0.77 | 0 |
| norway | 27 | 51 | 51 | 702 | 5348 | 14 | 1000 | 0.99 | 0 |
| pdh | 11 | 34 | 34 | 24 | 4621 | 384 | 30 | 1.58 | 26.2 |
| pioro40 | 40 | 89 | 89 | 780 | 1.16e+05 | 200 | 155 | 1.23 | 82 |
| polska | 12 | 18 | 18 | 66 | 9943 | 198 | 155 | 0.72 | 0 |
| sun | 27 | 102 | 51 | 67 | 476 | 14 | 40 | 1.33 | 79.6 |
| ta1 | 24 | 55 | 51 | 396 | 1.013e+07 | 8.197e+05 | 5.04e+05 | 1.40 | 1.03e+06 |
| ta2 | 65 | 108 | 108 | 1869 | 3.142e+07 | 8.967e+05 | 5.04e+05 | 2.78 | 3.14e+06 |
| zib54 | 54 | 81 | 80 | 1501 | 1.223e+04 | 484 | 2016 | 1.07 | 1.1e+03 |

## Topology Zoo / Internet2 / GEANT
203 file GML đã tải về, **chưa được xử lý**: cần bạn xem trước rồi mới viết loader (`src/core/loaders/topology_zoo.py`). Các file không có demand và (thường) không có dung lượng, nên cần sinh demand/dung lượng theo seed.
