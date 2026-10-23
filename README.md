# Dynamic multi-commodity flow cho mạng relay UAV

Sau thiên tai, một đội UAV làm trạm chuyển tiếp (relay) để chuyền dữ liệu đa chặng từ đội cứu hộ, camera, cảm biến về trung tâm chỉ huy. Mạng thay đổi theo thời gian (đứt link, nghẽn, UAV tự ngắt); cần tính lại đường đi nhanh và ít xáo trộn.

## 1. Bài toán tĩnh: unsplittable multi-commodity min-cost flow

**Input**

- Đồ thị vô hướng $G=(V,E)$: $V$ là các UAV, $E$ là các link. Mỗi cạnh $e\in E$ có dung lượng $u_e>0$ (dùng chung cho hai chiều) và chi phí $c_e\ge 0$ cho mỗi đơn vị lưu lượng.
- Tập $K$ luồng (commodity). Luồng $k$ gồm nguồn $s_k$, đích $t_k$ và lưu lượng $d_k>0$.

**Output**: với mỗi luồng $k$, một đường đơn $P_k$ từ $s_k$ tới $t_k$ (tập cạnh), hoặc "bỏ luồng".

**Biến quyết định**: chọn $P_k \in \Pi_k$, với $\Pi_k$ là tập các đường đơn từ $s_k$ tới $t_k$ trong $G$.

**Mô hình**: với một cách chọn đường $P=(P_1,\dots,P_K)$, tải trên cạnh $e$ là

$$
\mathrm{load}_e(P) = \sum_{k:\ e \in P_k} d_k
$$

Bài toán:

$$
\min_{P_1 \in \Pi_1,\ \dots,\ P_K \in \Pi_K} \; \sum_{k=1}^{K} d_k \sum_{e \in P_k} c_e
$$

$$
\text{sao cho} \qquad \mathrm{load}_e(P) \le u_e \qquad \forall e \in E
$$

1. **Không tách luồng**: mỗi luồng đi trọn trên đúng một đường đơn $P_k \in \Pi_k$.
2. **Dung lượng**: tải mỗi cạnh không vượt $u_e$.

Lượng vi phạm dung lượng (dùng trong `evaluate`); lời giải thỏa ràng buộc khi và chỉ khi nó bằng 0:

$$
\mathrm{overload}(P) = \sum_{e \in E} \max\left(0, \mathrm{load}_e(P) - u_e\right)
$$

Bài toán là NP-hard. Bản cho phép tách luồng là một LP giải được trong thời gian đa thức, chỉ dùng làm cận dưới.

## 2. Bài toán động

Mạng $G_t=(V_t,E_t)$ đổi theo chuỗi $T$ sự kiện $\varepsilon_1,\dots,\varepsilon_T$, trong đó $G_t$ là $G_{t-1}$ sau khi áp dụng $\varepsilon_t$:

| Sự kiện | Tác động lên $G_t$ |
|---|---|
| `link_failure` | xóa một số cạnh, chọn trong các cạnh đang chở nhiều luồng |
| `congestion` | 1–3 cạnh giảm dung lượng, $u_e \leftarrow \beta u_e$ với $\beta \in [0.3, 0.7]$ |
| `uav_shutdown` | một UAV chọn ngẫu nhiên tự ngắt: xóa UAV đó cùng mọi cạnh nối với nó |

Sau mỗi sự kiện, từ lời giải cũ $S_{t-1}$ cần lời giải mới $S_t$ cho $G_t$:

$$
\min_{S_t} \mathrm{cost}(S_t) + \lambda \cdot \mathrm{churn}(S_t, S_{t-1}) + M \sum_{k \in \mathrm{Drop}(S_t)} d_k
$$

trong đó:

- $\mathrm{churn}(S_t,S_{t-1})$ = số luồng $k$ có $P_k^{t} \ne P_k^{t-1}$, tức là số luồng bị đổi đường; $\lambda \ge 0$ (với Pha 1, $\lambda = 0$).
- $\mathrm{Drop}(S_t)$ là tập luồng bị bỏ, $M$ là hệ số phạt rất lớn. Luồng có nguồn hoặc đích đã chết, hoặc không còn đường, được phép bỏ.
- $S_t$ **hợp lệ** (feasible) khi mọi $P_k$ là đường đơn chỉ đi qua cạnh còn dùng được và $\mathrm{overload}=0$.

## 3. Chuyển dataset thành mạng UAV

SNDlib (sau này thêm Topology Zoo, Internet2/GEANT) được chuyển thành mạng UAV bởi `src/core/uav.py` với tham số trong `configs/uav.yaml`:

- Mỗi nút là một UAV; tọa độ (lon, lat) được chiếu về vùng $10\times 10$ km.
- Chi phí cạnh $c_e = \gamma \cdot \mathrm{dist}(u,v)^2$, với $\mathrm{dist}(u,v)$ là khoảng cách hai UAV tính bằng km và $\gamma$ là `cost_scale`.
- Dung lượng $u_e$ lấy theo module đầu tiên của SNDlib; các link song song được gộp, cộng dung lượng.
- Lưu lượng $d_k$ được co lại sao cho mức sử dụng trung bình khi định tuyến đường rẻ nhất bằng `target_util`, rồi cắt ở `max_demand_frac` $\times$ dung lượng trung vị.
- Các dataset không có dữ liệu pin, nên không mô phỏng pin: "UAV hết pin" được mô hình hóa là một sự kiện ngẫu nhiên khiến một UAV tự ngắt.

Chi tiết và thống kê từng mạng: `data/DATASETS.md`.

## 4. Cấu trúc

```
configs/        uav.yaml, events.yaml
scripts/        download_data.py, describe_data.py
data/raw/       dataset gốc (MANIFEST.json có sha256)    data/DATASETS.md
src/core/       network.py  loaders/  uav.py  paths.py  evaluate.py  utils.py
src/events/     generator.py (sinh và áp dụng sự kiện)
src/algorithms/ (chưa làm)     src/experiments/ (chưa làm)
tests/          pytest
```

## 5. Cách chạy

```
uv sync
uv run python scripts/download_data.py      # tải dataset
uv run python scripts/describe_data.py      # tạo data/DATASETS.md
uv run pytest
```
