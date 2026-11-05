# Phép chiếu azimuthal equidistant: hướng dẫn

## 1. Ý tưởng

Hãy hình dung màn hình radar: bạn đứng ở giữa, mỗi vật hiện ra đúng hướng và đúng khoảng cách so với bạn. Phép chiếu azimuthal equidistant ("giữ khoảng cách theo hướng từ một tâm") làm đúng như vậy cho các nút của một mạng:

- chọn một **tâm** (ở đây là trọng tâm các nút);
- với mỗi nút, lấy **khoảng cách thật tới tâm** $c$ (đo dọc mặt cầu) và **hướng la bàn tới nó** $\theta$ (tính từ hướng Bắc);
- đặt nút lên mặt phẳng ở điểm cách tâm đúng $c$ theo hướng $\theta$.

Khoảng cách từ tâm tới mỗi nút vì thế **chính xác tuyệt đối**. Khoảng cách giữa hai nút không phải tâm sẽ có sai lệch nhỏ (mục 5).

## 2. Ký hiệu

| Ký hiệu | Ý nghĩa |
|---|---|
| $\varphi_i$, $\ell_i$ | Vĩ độ và kinh độ của nút $i$, **đổi sang radian** (không dùng $\lambda$ vì trùng với hệ số phạt đổi đường) |
| $\varphi_0$, $\ell_0$ | Vĩ độ và kinh độ của tâm |
| $c_i$ | Góc giữa tâm và nút $i$ nhìn từ tâm Trái Đất (radian); nhân với $R$ ra km |
| $\theta_i$ | Hướng từ tâm tới nút $i$, tính từ hướng Bắc theo chiều kim đồng hồ |
| $R$ | Bán kính Trái Đất, 6371 km (chỉ để có đơn vị km; bị khử bởi bước thu tỉ lệ) |
| $s$ | Hệ số thu tỉ lệ về hộp `area_km` |

## 3. Các bước

**Bước 1. Tìm tâm.** Với mỗi nút lấy vectơ đơn vị trên mặt cầu $\mathbf{v}_i = (\cos\varphi_i\cos\ell_i,\ \cos\varphi_i\sin\ell_i,\ \sin\varphi_i)$. Lấy trung bình các $\mathbf{v}_i$ rồi chuẩn hóa về độ dài 1 được $\mathbf{m}$. Khi đó $\varphi_0 = \arcsin m_z$ và $\ell_0 = \operatorname{atan2}(m_y, m_x)$. (Lấy trung bình trên vectơ 3D tránh lỗi khi mạng nằm cạnh kinh tuyến 180°. Nếu các vectơ triệt tiêu nhau thì dùng nút đầu tiên làm tâm.)

**Bước 2. Với mỗi nút $i$**, đặt $\Delta = \ell_i - \ell_0$ và tính

$$a = \cos\varphi_i \sin\Delta,\qquad b = \cos\varphi_0\sin\varphi_i - \sin\varphi_0\cos\varphi_i\cos\Delta,\qquad q = \sin\varphi_0\sin\varphi_i + \cos\varphi_0\cos\varphi_i\cos\Delta$$

$$c_i = \operatorname{atan2}\!\big(\sqrt{a^2+b^2},\ q\big),\qquad \theta_i = \operatorname{atan2}(a,\ b).$$

**Bước 3. Đặt lên mặt phẳng:** $x_i = R\,c_i\sin\theta_i$, $y_i = R\,c_i\cos\theta_i$.

**Bước 4. Dịch và thu tỉ lệ.** Trừ $\min_i x_i$ khỏi mọi $x$, trừ $\min_i y_i$ khỏi mọi $y$ (để hộp bao bắt đầu ở gốc). Gọi $W$ và $H$ là bề rộng và bề cao hộp bao; nhân mọi tọa độ với $s = \text{area\_km} / \max(W, H)$.

**Bước 5. Chi phí.** $\mathrm{dist}(u,v)$ là khoảng cách Euclid thường trên mặt phẳng này, rồi $c_e = \kappa\,\mathrm{dist}^2 + \varepsilon$.

## 4. Ví dụ tính tay: Paris, Berlin, Rome, Madrid

Tâm (trọng tâm) rơi ở khoảng $46{,}15^\circ$N, $5{,}84^\circ$E.

| Thành phố | (kinh độ, vĩ độ) | $R\,c$ (km) | $\theta$ | $x$ (km) | $y$ (km) |
|---|---|---|---|---|---|
| Paris | (2,35; 48,86) | 399 | −39,8° | −256 | 307 |
| Berlin | (13,40; 52,52) | 894 | 34,9° | 511 | 733 |
| Rome | (12,50; 41,90) | 711 | 129,3° | 551 | −450 |
| Madrid | (−3,70; 40,42) | 1000 | −126,2° | −807 | −590 |

Hộp bao rộng $W = 551-(-807) = 1358$ km, cao $H = 733-(-590) = 1323$ km, nên $s = 10/1358 \approx 0{,}00736$. Tọa độ sau cùng (km): Paris (4,06; 6,60), Berlin (9,71; 9,74), Rome (10,00; 1,03), Madrid (0,00; 0,00).

Kiểm tra độ dài link so với haversine (chia khoảng cách trên bản đồ cho $s$ để quy về km thật):

| Cặp | Thật (km) | Từ bản đồ (km) | Lệch |
|---|---|---|---|
| Paris–Berlin | 877 | 877 | 0,0% |
| Paris–Rome | 1106 | 1105 | −0,1% |
| Paris–Madrid | 1053 | 1053 | 0,0% |
| Berlin–Rome | 1183 | 1183 | +0,1% |
| Rome–Madrid | 1364 | 1365 | 0,0% |
| Berlin–Madrid | 1868 | 1867 | −0,1% |

## 5. Khi nào bị méo

Khoảng cách theo **hướng ra xa tâm** luôn đúng. Khoảng cách **vòng quanh tâm** bị kéo giãn $c/\sin c$ lần (vòng tròn bán kính $c$ trên mặt cầu có chu vi $2\pi\sin c$, nhưng trên mặt phẳng là $2\pi c$):

| Nút cách tâm | $c$ (radian) | Kéo giãn |
|---|---|---|
| 600 km | 0,1 | 0,2% |
| 3200 km | 0,5 | 4,3% |
| 9600 km | 1,5 | 50% |

Vì vậy mạng trong một nước hay một châu lục gần như không méo, còn mạng trải khắp địa cầu thì có. Không phép chiếu nào trải phẳng mặt cầu mà tránh được điều này.

## 6. Cách dùng trong code

```python
from src.core.uav import _project_km

xy = _project_km(lonlat, area_km=10.0)  # lonlat: (n, 2) mảng [kinh độ, vĩ độ] theo ĐỘ; xy: (n, 2) km, trong [0, 10]
```

Lưu ý:
- Thứ tự cột là **(kinh độ, vĩ độ)**, đơn vị **độ**; hàm tự đổi sang radian.
- **Bỏ nút (0, 0) trước khi gọi** (`DATA_PREPARATION.md` mục 3). Nếu để lại, trọng tâm bị kéo về Đại Tây Dương và các nút thật bị dồn lại.
- Chỉ gọi **một lần khi dựng instance** (`build_instance`). Tọa độ cố định suốt kịch bản; sự kiện không tính lại tâm hay hộp.
- Chỉ có một nút, hoặc mọi nút trùng nhau: cả hộp suy biến, hàm trả về tọa độ 0.

## 7. Kiểm tra

`tests/test_core.py` có hai test: (i) `test_project_km_keeps_link_lengths_and_box`: tọa độ nằm trong hộp, cạnh dài nhất đúng 10 km, và tỉ lệ (độ dài bản đồ)/(độ dài haversine) của mọi cặp lệch nhau dưới 10%; (ii) `test_project_km_distances_to_centre_are_exact`: khoảng cách từ tâm tới các nút đúng tỉ lệ với haversine.
