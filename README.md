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
\min_{P_1 \in \Pi_1,\ \dots,\ P_K \in \Pi_K} \sum_{k=1}^{K} d_k \sum_{e \in P_k} c_e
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
| `link_failure` | xóa 1–3 cạnh, chọn trong các cạnh đang chở nhiều lưu lượng theo LP tham chiếu, trừ cạnh cầu (xóa nó sẽ cắt đứt mạng) |
| `congestion` | 1–3 cạnh giảm dung lượng, $u_e \leftarrow \beta u_e$ với $\beta \in [0.3, 0.7]$, chọn trong các cạnh đầy nhất theo LP tham chiếu |
| `uav_shutdown` | một UAV **trung chuyển** tự ngắt: xóa UAV đó cùng mọi cạnh nối với nó. Chỉ chọn UAV không phải nguồn hoặc đích của luồng nào và không phải điểm khớp. Mạng không có UAV như vậy thì không có loại sự kiện này |

Mỗi kịch bản có tối đa $T=10$ sự kiện, dừng sớm nếu mạng không còn sự kiện nào an toàn, với ba mức nhẹ / vừa / nặng. Kịch bản được sinh một lần và lưu thành file, mọi thuật toán dùng chung (xem `docs/events/`).

Sau mỗi sự kiện, từ lời giải cũ $S_{t-1}$ cần lời giải mới $S_t$ cho $G_t$:

$$
\min_{S_t} \mathrm{cost}(S_t) + \lambda \cdot \mathrm{churn}(S_t, S_{t-1}) + M \sum_{k \in \mathrm{Drop}(S_t)} d_k
$$

trong đó:

- $\mathrm{churn}(S_t,S_{t-1})$ = số luồng $k$ có $P_k^{t} \ne P_k^{t-1}$, tức là số luồng bị đổi đường; $\lambda \ge 0$ (với Pha 1, $\lambda = 0$).
- $\mathrm{Drop}(S_t)$ là tập luồng bị bỏ, $M$ là hệ số phạt rất lớn. Sự kiện không bao giờ làm chết nguồn hoặc đích và không làm mất liên thông một cặp nút còn liên thông, nên mọi luồng luôn còn ít nhất một đường; việc bỏ luồng chỉ là lối thoát khi thuật toán không tìm được lời giải thỏa dung lượng.
- $S_t$ **hợp lệ** (feasible) khi mọi $P_k$ là đường đơn chỉ đi qua cạnh còn dùng được và $\mathrm{overload}=0$.

## 3. Chuyển dataset thành mạng UAV

Hai dataset: **SNDlib** (26 mạng) và **Topology Zoo** lấy qua bộ **REPETITA** (260 mạng, 251 sau khi xóa 9 mạng không còn UAV nào). Mô tả dữ liệu: `docs/datasets/sndlib.md`, `docs/datasets/topology_zoo.md`. Cách chuyển và các giả định: `docs/DATASETS_TO_UAV.md`. Chi tiết siêu tham số: `docs/HYPERPARAMETERS.md`.

> **Trạng thái.** Mới cài đặt phần chuyển SNDlib theo cách đầu tiên của dự án. Bộ đọc REPETITA, hiệu chuẩn mức tải $\rho$ và cỡ luồng $\gamma$ **đã chốt nhưng chưa cài đặt**. Bộ sinh sự kiện mới (chọn theo tải LP, an toàn liên thông, lưu file kịch bản) đã cài đặt và chạy trên SNDlib (`docs/events/`); bảng đối chiếu ở `docs/DATASETS_TO_UAV.md` mục 10.

### 3.1 Cách chuyển

- **UAV và link.** Mỗi nút là một UAV; tọa độ (lon, lat) được chiếu về vùng $10\times 10$ km. Mỗi link là một đường điểm–điểm, hai chiều dùng chung dung lượng.
- **Chi phí.** $c_e = \kappa \cdot \mathrm{dist}(u,v)^2$, với $\mathrm{dist}$ tính bằng km và $\kappa$ là `cost_scale`. Dạng bình phương lấy từ suy hao không gian tự do (công suất cần tỉ lệ $d^2$); đây là suy luận của nhóm.
- **Dung lượng.** SNDlib: module đầu tiên, link song song được gộp và cộng dung lượng. REPETITA: dung lượng một chiều làm dung lượng chung của link vô hướng.
- **Làm sạch REPETITA.** Bỏ các nút ở tọa độ $(0,0)$ (chưa biết vị trí) cùng link của chúng; giữ nguyên mọi thứ còn lại. Luồng có hai đầu ở hai mảnh không nối nhau không đưa vào bài toán.
- **Lưu lượng.** Hiệu chuẩn bằng hai siêu tham số $\rho$ và $\gamma$ (xem 3.2).
- **Instance.** SNDlib: 1 instance mỗi mạng. REPETITA: mỗi trong 5 ma trận lưu lượng là một instance riêng. 5 instance cùng mạng không độc lập, nên kiểm định thống kê phải ghép cặp hoặc gom theo mạng.
- **Pin.** Các dataset không có dữ liệu pin, nên không mô phỏng pin: "UAV hết pin" được mô hình hóa là sự kiện một UAV trung chuyển tự ngắt.

### 3.2 Siêu tham số

Siêu tham số là con số ta tự đặt trước khi chạy vì dữ liệu không cho sẵn. Hai tham số quyết định độ khó của bài toán:

- **Mức tải $\rho$.** Mức sử dụng của link đầy nhất ở lời giải tối ưu của LP cho phép tách luồng (cách đo của REPETITA). $\rho$ gần 0 là đường thoáng, gần 1 là sắp kẹt. Lưu lượng được nhân lên hoặc xuống cho đạt đúng $\rho$.
- **Cỡ luồng $\gamma$.** Luồng lớn nhất chia cho dung lượng link trung vị. $\gamma$ nhỏ nghĩa là các luồng nhỏ như cát nên việc không được tách luồng ít tốn kém; $\gamma$ lớn nghĩa là có luồng chiếm cả một phần đáng kể link nên việc xếp luồng khó hơn.

Hai tham số đều được đặt trực tiếp. Nếu giữ nguyên tỉ lệ giữa các luồng của dữ liệu thì tăng $\rho$ làm luồng lớn nhất to lên theo, nên để đặt $\gamma$ riêng cần một quy tắc nén hoặc giãn độ chênh giữa luồng to và nhỏ. Dạng cụ thể (lũy thừa $p$ của giá trị luồng) mới là đề xuất, chưa duyệt.

| Tham số | Ý nghĩa | Cách chọn | Giá trị |
|---|---|---|---|
| $\rho$ | Mức tải | Quét | Đề xuất 0,6 / 0,8 / 0,95 (chưa chốt) |
| $\gamma$ | Cỡ luồng | Quét | Đề xuất 0,05 / 0,25 / 0,5 (chưa chốt) |
| $p$ | Mũ nén/giãn độ chênh giữa các luồng | Tìm sao cho đạt $\gamma$ mục tiêu | Đề xuất, chưa duyệt |
| $\kappa$ (`cost_scale`) | Đơn giá chi phí theo khoảng cách bình phương | Cố định | 1 |
| `area_km` | Cạnh vùng thảm họa (km) | Cố định | 10 |
| $T$ (`n_events`) | Số sự kiện tối đa mỗi kịch bản | Theo yêu cầu dự án | 10 |
| $\beta$ | Phần dung lượng còn lại khi nghẽn | Theo yêu cầu dự án | 0,3 đến 0,7 |
| `flow_top_frac`, `congestion_top_frac`, `shutdown_top_frac` | Mỗi sự kiện chọn trong top bao nhiêu phần ứng viên an toàn xếp theo tải LP (đứt: cạnh theo tải; nghẽn: cạnh theo độ đầy; tự ngắt: UAV trung chuyển theo tải) | Quét | Hiện 0,25 cả ba; đề xuất quét 0,1 / 0,25 / 0,5 |
| $M$ | Hệ số phạt bỏ luồng | Quét | Hiện gấp 10 lần chi phí đơn vị lớn nhất; cần kiểm tra độ nhạy |
| $\lambda$ | Phạt mỗi lần đổi đường | Quét | 0 ở Pha 1 |

Bốn cách chọn một siêu tham số:

- **Cố định:** đổi giá trị chỉ đổi đơn vị, không đổi kết luận (`area_km` và $\kappa$ chỉ nhân mọi chi phí với cùng một hệ số).
- **Quét:** không có giá trị đúng; chạy vài mức và báo cáo kết quả theo từng mức.
- **Theo yêu cầu dự án:** đề bài hoặc `CLAUDE.md` đã quy định.
- **Tự hiệu chuẩn:** chọn mục tiêu rồi để máy tìm giá trị đạt mục tiêu; $\rho$ được hiệu chuẩn theo cách này (nhân lưu lượng cho đến khi LP báo đúng mức tải).

Mọi giá trị đặt trong `configs/*.yaml`, không viết cứng trong code.

## 4. Cấu trúc

```
configs/        uav.yaml, events.yaml
scripts/        download_data.py, describe_data.py, make_scenarios.py
data/raw/       dataset gốc (MANIFEST.json có sha256)    data/DATASETS.md
docs/           PROJECT_ARCHITECTURE.md, HYPERPARAMETERS.md, DATASETS_TO_UAV.md, datasets/, events/, references/
src/core/       network.py  loaders/  uav.py  paths.py  evaluate.py  lp.py  utils.py
src/events/     generator.py (sinh và áp dụng sự kiện), store.py (file kịch bản)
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
