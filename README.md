# Dynamic multi-commodity flow cho mạng relay UAV

Sau thiên tai, một đội UAV làm trạm chuyển tiếp để chuyền dữ liệu đa chặng từ đội cứu hộ/camera/cảm biến về trung tâm chỉ huy. Mạng thay đổi theo thời gian (đứt link, nghẽn, UAV hết pin); cần tính lại đường đi nhanh, ít xáo trộn.

## 1. Bài toán tĩnh: unsplittable multi-commodity min-cost flow

**Input**
- Đồ thị vô hướng G = (V, E): V là các UAV, E là các link. Mỗi cạnh e có dung lượng u_e > 0 (dùng chung cho hai chiều) và chi phí c_e cho mỗi đơn vị lưu lượng.
- Tập K luồng; luồng k gồm nguồn s_k, đích t_k, lưu lượng d_k > 0.
- (Tùy chọn) pin B_v của mỗi UAV.

**Output**: với mỗi luồng k, một đường đơn P_k từ s_k tới t_k (hoặc "bỏ luồng").

**Ràng buộc**
1. Không tách luồng: mỗi luồng đi trọn trên đúng một đường đơn P_k.
2. Dung lượng: với mọi e, load_e = Σ_{k: e∈P_k} d_k ≤ u_e. Lượng vi phạm: overload = Σ_e max(0, load_e − u_e).

**Mục tiêu**: min Σ_k d_k · Σ_{e∈P_k} c_e. Bài toán NP-hard; bản cho phép tách luồng (LP) chỉ dùng làm cận dưới.

## 2. Bài toán động
Mạng G_t = (V_t, E_t) đổi theo chuỗi T sự kiện:

| Sự kiện | Tác động |
|---|---|
| `link_failure` | xóa cạnh (chọn trong các cạnh đang chở nhiều luồng) |
| `congestion` | 1–3 cạnh giảm dung lượng còn 30–70% |
| `uav_depleted` | xóa UAV có pin thấp nhất và mọi cạnh nối với nó |

Sau mỗi sự kiện, từ lời giải cũ S_{t−1} cần lời giải mới S_t cho G_t:

min  cost(S_t) + λ · churn(S_t, S_{t−1})   (+ phạt rất lớn cho mỗi luồng bị bỏ)

- churn = số luồng có đường khác lời giải trước. λ = 0 ở Pha 1.
- Luồng mà nguồn/đích đã chết hoặc không còn đường được phép bỏ.
- Lời giải hợp lệ (feasible): mọi đường đơn, chỉ đi qua cạnh còn dùng được, và overload = 0.

## 3. Chuyển dataset thành mạng UAV
SNDlib (và sau này Topology Zoo, Internet2/GEANT) → mạng UAV (`src/core/uav.py`, `configs/uav.yaml`): mỗi nút là một UAV, tọa độ chiếu về vùng 10×10 km, cost cạnh = khoảng cách² (km²), dung lượng = module 1 của SNDlib, pin ngẫu nhiên theo seed, demand co lại cho vừa dung lượng. Chi tiết và thống kê: `data/DATASETS.md`.

## 4. Cấu trúc
```
configs/        uav.yaml, events.yaml
scripts/        download_data.py, describe_data.py
data/raw/       dataset gốc (MANIFEST.json có sha256)   data/DATASETS.md
src/core/       network.py  loaders/  uav.py  paths.py  evaluate.py  utils.py
src/events/     generator.py (sinh và áp dụng sự kiện)
src/algorithms/ (chưa làm)   src/experiments/ (chưa làm)
tests/          pytest
```

## 5. Cách chạy
```
uv sync
uv run python scripts/download_data.py      # tải dataset
uv run python scripts/describe_data.py      # tạo data/DATASETS.md
uv run pytest
```
