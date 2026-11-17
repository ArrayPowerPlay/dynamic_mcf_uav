# Độ dài link bằng khoảng cách haversine: hướng dẫn

(Tên file giữ là `PROJECTION.md` vì nhiều tài liệu khác trỏ tới nó. Từ 2026-11-07 ta **không còn chiếu tọa độ lên mặt phẳng**; xem mục 0.)

## 0. Vì sao dùng haversine, và đã thử gì

**Cần gì.** Dữ liệu cho kinh độ/vĩ độ của mỗi nút. Thứ duy nhất bài toán cần từ vị trí là **độ dài của từng link**, vì chi phí là $c_e = \kappa\,\ell_e^2 + \varepsilon$ ($\ell_e$ là độ dài link). Không thuật toán, bộ sinh sự kiện hay phép đánh giá nào đọc tọa độ phẳng (đã kiểm tra `src/` và `scripts/`). Chi phí tỉ lệ với bình phương độ dài, nên độ dài sai 5% làm chi phí sai khoảng 10%; tiêu chí chọn vì vậy là **độ dài link phải sát độ dài thật**.

**Đã thử gì.** Mốc đối chiếu là độ dài thật giữa hai thành phố (haversine, đường chim bay trên mặt cầu). Với mỗi link ta tính `|độ dài đo được − độ dài thật| / độ dài thật`, sau khi nhân cả mạng với một hệ số chung để so ngang thang. Đo trên 244 mạng REPETITA (đã bỏ nút (0, 0)), ba cách đi qua tọa độ phẳng (lần đo ngày 2026-10-26):

| Cách | Sai lệch trung vị của link (trung vị / phân vị 90 các mạng) | Link tệ nhất (trung vị / phân vị 90) | Mạng sai lệch trung vị > 5% |
|---|---|---|---|
| Equirectangular (dùng đầu tiên) | 1,2% / 4,1% | 5,7% / 22% | 19 |
| Azimuthal equidistant (dùng từ 2026-10-26 đến 2026-11-07) | 0,0% / 0,3% | 0,1% / 2,4% | 6 |
| MDS (tối thiểu hóa sai số mọi cặp nút, khởi đầu từ azimuthal) | 0,0% / 0,1% | 0,0% / 0,6% | 0 |
| **Haversine thẳng (chọn)** | 0 theo định nghĩa | 0 theo định nghĩa | 0 |

**Vì sao haversine thắng.**
- Mặt cầu không trải phẳng được mà không méo; mọi cách qua mặt phẳng chỉ **xấp xỉ** haversine. Ta đã đo: tốt nhất (MDS) vẫn sai nhẹ, azimuthal còn 6 mạng sai trên 5%. Lấy thẳng haversine thì bỏ được bước xấp xỉ.
- Tọa độ phẳng chỉ có thể dùng để vẽ hình, mà bài toán không cần. Không giữ `coords` nữa (đã xóa khỏi `Network`), vì giữ thứ không dùng chỉ thêm chỗ để sai và để giải thích.
- Công thức ngắn, không thêm thư viện, không tối ưu lặp, cùng dữ liệu luôn cho cùng kết quả (có test).

**Giới hạn.** (i) Nếu sau này cần hình học phẳng (tầm phủ sóng, UAV di chuyển, vẽ bản đồ) thì phải dựng lại tọa độ; đó là thay đổi mô hình, cần bàn riêng (`LIMITATIONS.md` M3). (ii) Chỉ đếm khoảng cách theo đường chim bay trên mặt cầu, không tính địa hình (như mọi cách ở trên).

## 1. Ý tưởng

Hình dung đo đường bay thẳng giữa hai thành phố trên quả địa cầu bằng một sợi dây căng sát mặt cầu: độ dài sợi dây là khoảng cách haversine ("great-circle", cung tròn lớn). Ta đo đúng sợi dây đó cho mỗi link, rồi nhân **mọi** độ dài với cùng một hệ số để mạng nằm gọn trong vùng thảm họa cỡ 10 km (mạng thật rộng hàng trăm đến hàng nghìn km).

## 2. Ký hiệu

| Ký hiệu | Ý nghĩa |
|---|---|
| $\varphi_i$, $\ell_i$ | Vĩ độ và kinh độ của nút $i$, **đổi sang radian** (không dùng $\lambda$ vì trùng với hệ số phạt đổi đường) |
| $\delta_{ij}$ | Góc giữa hai nút $i$, $j$ nhìn từ tâm Trái Đất (radian) |
| $\delta_{\max}$ | Góc lớn nhất giữa hai nút bất kỳ của mạng |
| $s$ | Hệ số thu tỉ lệ $= \text{area\_km} / \delta_{\max}$ (km mỗi radian) |
| $L_{ij}$ | Độ dài đã thu: $L_{ij} = s\,\delta_{ij}$ (km) |

Bán kính Trái Đất $R$ không xuất hiện: nó chỉ là một hằng số nhân, bị hệ số $s$ khử.

## 3. Các bước

**Bước 1. Góc giữa hai nút (haversine).**

$$h = \sin^2\!\frac{\varphi_j-\varphi_i}{2} + \cos\varphi_i\cos\varphi_j\,\sin^2\!\frac{\ell_j-\ell_i}{2},\qquad \delta_{ij} = 2\,\operatorname{atan2}\!\big(\sqrt{h},\ \sqrt{1-h}\big).$$

(Dạng `atan2` chính xác hơn `arcsin` khi hai nút rất gần nhau hoặc đối cực.)

**Bước 2. Hệ số thu.** Tính $\delta_{ij}$ cho mọi cặp nút, lấy $\delta_{\max}$, đặt $s = \text{area\_km}/\delta_{\max}$. Hai nút xa nhau nhất vì vậy cách nhau đúng `area_km` = 10 km.

**Bước 3. Độ dài link.** Với mỗi link $(u,v)$: $L_{uv} = s\,\delta_{uv}$.

**Bước 4. Chi phí.** $c_e = \kappa\,L_e^2 + \varepsilon$.

## 4. Ví dụ tính tay: Paris, Berlin, Rome, Madrid

Khoảng cách thật (km) giữa các cặp:

| Cặp | Thật (km) |
|---|---|
| Paris–Berlin | 877 |
| Paris–Rome | 1106 |
| Paris–Madrid | 1053 |
| Berlin–Rome | 1183 |
| Rome–Madrid | 1364 |
| Berlin–Madrid | 1868 |

Cặp xa nhất là Berlin–Madrid (1868 km), nên $s = 10/1868 \approx 0{,}00535$ (đơn vị: km đã thu mỗi km thật). Độ dài đã thu: Paris–Berlin 4,70; Paris–Rome 5,92; Paris–Madrid 5,64; Berlin–Rome 6,33; Rome–Madrid 7,30; Berlin–Madrid 10,00 km. Chi phí với $\kappa=1$ (bỏ $\varepsilon$): 22,1; 35,0; 31,8; 40,1; 53,3; 100,0.

## 5. Khi nào cần lưu ý

- Hai nút trùng tọa độ cho $L = 0$; vì vậy chi phí cộng thêm $\varepsilon$ (`cost_epsilon`) để link vẫn có chi phí dương (`DATA_PREPARATION.md` R4-a).
- Mạng chỉ có một nút, hoặc mọi nút trùng nhau: $\delta_{\max} = 0$ nên mọi độ dài bằng 0.
- Dữ liệu có nút ở (0, 0) (chỗ giữ chỗ "chưa biết vị trí") phải **bỏ trước** (`DATA_PREPARATION.md` mục 3). Nếu để lại, $\delta_{\max}$ bị kéo dài ra Đại Tây Dương, hệ số $s$ nhỏ đi, và các link thật co lại.
- $\delta_{\max}$ lấy trên mọi nút của mạng, kể cả nút cô lập. Hệ số $s$ cố định khi dựng instance; sự kiện không tính lại nó.

## 6. Cách dùng trong code

```python
from src.core.uav import link_lengths_km

length = link_lengths_km(lonlat, u, v, area_km=10.0)
# lonlat: (n, 2) mảng [kinh độ, vĩ độ] theo ĐỘ; u, v: (m,) chỉ số nút hai đầu mỗi link; length: (m,) km, cạnh dài nhất ≤ 10
```

Lưu ý:
- Thứ tự cột là **(kinh độ, vĩ độ)**, đơn vị **độ**; hàm tự đổi sang radian.
- Chỉ gọi **một lần khi dựng instance** (`build_instance`), và trong `colocated_share` khi chọn mạng.
- Bộ nhớ $O(n^2)$ cho ma trận góc (mạng lớn nhất khoảng vài trăm nút, không đáng kể).

## 7. Kiểm tra

`tests/test_core.py` có hai test: (i) `test_link_lengths_are_haversine_up_to_one_scale`: cặp xa nhất đúng 10 km, và tỉ lệ (độ dài trả về)/(haversine) của mọi cặp bằng nhau (cùng một hệ số); (ii) `test_link_lengths_degenerate`: mọi nút trùng nhau thì độ dài bằng 0.
