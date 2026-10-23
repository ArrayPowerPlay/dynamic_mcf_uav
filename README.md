# Dynamic multi-commodity flow cho mạng relay UAV

Sau thiên tai, một đội UAV làm trạm chuyển tiếp (relay) để chuyền dữ liệu đa chặng từ đội cứu hộ, camera, cảm biến về trung tâm chỉ huy. Mạng thay đổi theo thời gian (đứt link, nghẽn, UAV tự ngắt); cần tính lại đường đi nhanh và ít xáo trộn.

## 1. Bài toán tĩnh: unsplittable multi-commodity min-cost flow

**Input**

- Đồ thị vô hướng $G=(V,E)$: $V$ là các UAV, $E$ là các link. Mỗi cạnh $e\in E$ có dung lượng $u_e>0$ (dùng chung cho hai chiều) và chi phí $c_e\ge 0$ cho mỗi đơn vị lưu lượng.
- Tập luồng (commodity) $\mathcal{K}$, $|\mathcal{K}|=K$. Luồng $k\in\mathcal{K}$ gồm nguồn $s_k$, đích $t_k$ và lưu lượng $d_k>0$.

**Output**: với mỗi luồng $k$, đúng một đường đơn $P_k$ từ $s_k$ tới $t_k$, biểu diễn bằng tập cạnh $P_k \subseteq E$. Ở bài toán tĩnh mọi luồng đều phải được định tuyến; việc bỏ luồng chỉ xuất hiện ở bài toán động (mục 2).

**Biến quyết định**: gọi $\mathcal{P}_k$ là tập các đường đơn từ $s_k$ tới $t_k$ trong $G$. Với mỗi luồng $k$ và mỗi đường $p\in\mathcal{P}_k$:

$$
x_{k,p} = 1 \text{ nếu luồng } k \text{ đi theo đường } p, \quad x_{k,p} = 0 \text{ nếu không.}
$$

**Mô hình**

$$
\min \sum_{k \in \mathcal{K}} \sum_{p \in \mathcal{P}_k} x_{k,p} \, d_k \sum_{e \in p} c_e
$$

với các ràng buộc

$$
\sum_{p \in \mathcal{P}_k} x_{k,p} = 1 \qquad \forall k \in \mathcal{K}
$$

$$
\mathrm{load}_e = \sum_{k \in \mathcal{K}} \sum_{p \in \mathcal{P}_k : \, e \in p} x_{k,p} \, d_k \le u_e \qquad \forall e \in E
$$

$$
x_{k,p} \in \lbrace 0, 1 \rbrace \qquad \forall k \in \mathcal{K}, \; \forall p \in \mathcal{P}_k
$$

1. **Không tách luồng**: ràng buộc thứ nhất và điều kiện nhị phân buộc mỗi luồng đi trọn trên đúng một đường $P_k$.
2. **Dung lượng**: tải $\mathrm{load}_e$ của mỗi cạnh không vượt $u_e$.

Khi đã chọn $P_k$ cho mọi luồng, hàm mục tiêu là $\sum_k d_k \sum_{e\in P_k} c_e$ và $\mathrm{load}_e = \sum_{k:\, e\in P_k} d_k$.

Lượng vi phạm dung lượng (dùng trong `evaluate`, lời giải thỏa ràng buộc khi nó bằng 0):

$$
\mathrm{overload} = \sum_{e \in E} \max\left(0, \mathrm{load}_e - u_e\right)
$$

Bài toán là NP-hard. Bản cho phép tách luồng ($x_{k,p}\in[0,1]$, hay luồng chia được trên nhiều đường) là một LP giải được trong thời gian đa thức, chỉ dùng làm cận dưới.

## 2. Bài toán động

Mạng $G_t=(V_t,E_t)$ đổi theo chuỗi $T$ sự kiện $\varepsilon_1,\dots,\varepsilon_T$, trong đó $G_t$ là $G_{t-1}$ sau khi áp dụng $\varepsilon_t$ ($G_0$ là mạng ban đầu). Dung lượng ở bước $t$ ký hiệu $u_e^t$.

| Sự kiện | Tác động lên $G_t$ |
|---|---|
| `link_failure` | xóa một số cạnh, chọn trong các cạnh đang chở nhiều luồng |
| `congestion` | 1–3 cạnh giảm dung lượng, $u_e^t = \beta \, u_e^{t-1}$ với $\beta \in [0.3, 0.7]$ |
| `uav_shutdown` | một UAV chọn ngẫu nhiên tự ngắt: xóa UAV đó cùng mọi cạnh nối với nó |

Lời giải $S_t$ gán cho mỗi luồng $k$ một đường $P_k^t$ trong $G_t$, hoặc $P_k^t=\varnothing$ nếu luồng bị bỏ. Gọi $\mathcal{D}(S_t)=\lbrace k : P_k^t=\varnothing \rbrace$ là tập luồng bị bỏ. Sau mỗi sự kiện, từ lời giải cũ $S_{t-1}$ cần lời giải mới $S_t$:

$$
\min_{S_t} \; \mathrm{cost}(S_t) + \lambda \cdot \mathrm{churn}(S_t, S_{t-1}) + M \sum_{k \in \mathcal{D}(S_t)} d_k
$$

trong đó:

- $\mathrm{cost}(S_t) = \sum_{k \notin \mathcal{D}(S_t)} d_k \sum_{e \in P_k^t} c_e$ chỉ tính các luồng còn được định tuyến.
- $\mathrm{churn}(S_t,S_{t-1})$ là số luồng $k$ có $P_k^{t} \ne P_k^{t-1}$ (kể cả luồng bị bỏ hoặc được định tuyến lại); $\lambda \ge 0$ (với Pha 1, $\lambda = 0$).
- $M$ là hệ số phạt rất lớn. Luồng có nguồn hoặc đích đã chết, hoặc không còn đường, được phép bỏ.
- $S_t$ **hợp lệ** (feasible) khi mọi $P_k^t \ne \varnothing$ là đường đơn từ $s_k$ tới $t_k$ chỉ đi qua cạnh còn dùng được của $G_t$, và tải không vượt dung lượng: $\mathrm{load}_e \le u_e^t$ với mọi $e$ (tức $\mathrm{overload}=0$).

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
