# Tổng quan Lý thuyết các Phương pháp Đối chuẩn (Baselines)

Tài liệu này tổng hợp cơ sở lý thuyết, mô hình toán học và nguyên lý vận hành của các phương pháp đối chuẩn (baselines) trong bài toán định tuyến luồng đa hàng hóa không tách luồng trên mạng relay UAV động (*Dynamic Unsplittable Multi-Commodity Min-Cost Flow*). Tài liệu tập trung thuần túy vào bản chất thuật toán và công thức toán học, độc lập với mã nguồn cài đặt thực tế.

---

## 1. Mô hình Toán học Tổng quát

### 1.1 Mạng truyền thông và Yêu cầu lưu lượng
Tại thời điểm $t$, trạng thái mạng relay UAV được biểu diễn bằng đồ thị vô hướng $G_t = (V_t, E_t)$, trong đó:
- $V_t$ là tập các nút UAV đang hoạt động.
- $E_t$ là tập các liên kết truyền thông vô tuyến khả dụng giữa các cặp UAV.
- Mỗi cạnh $e \in E_t$ có dung lượng băng thông khả dụng $u_e > 0$ và chi phí đơn vị $c_e \ge 0$ (tỉ lệ thuận với bình phương khoảng cách truyền dẫn: $c_e \propto \mathrm{dist}(u,v)^2$).

Tập yêu cầu lưu lượng gồm $K$ luồng (commodities). Mỗi luồng $k \in \{1, \dots, K\}$ được đặc trưng bởi bộ ba:
$$(s_k, t_k, d_k)$$
trong đó $s_k \in V_t$ là nút nguồn, $t_k \in V_t$ là nút đích, và $d_k > 0$ là lưu lượng cần truyền tải.

### 1.2 Không gian đường ứng viên và Ràng buộc Không tách luồng
Để đảm bảo khả năng so sánh công bằng trên cùng một không gian tìm kiếm:
- Với mỗi luồng $k$, một tập gồm tối đa $K_{\text{path}}$ đường đơn rẻ nhất từ $s_k$ đến $t_k$ trên $G_t$ được khởi tạo.
- Nếu đường đi ở bước trước $P_k^{t-1}$ vẫn còn nguyên vẹn trên $G_t$ và chưa nằm trong danh sách trên, nó được bổ sung vào tập ứng viên. Tập hợp kết quả được ký hiệu là $\Pi_k$.
- **Ràng buộc không tách luồng (Unsplittable flow):** Mỗi luồng $k$ phải truyền trọn vẹn trên đúng một đường đơn $P_k \in \Pi_k$, hoặc bị hủy bỏ hoàn toàn ($P_k = \emptyset$).

Tổng tải dữ liệu dồn lên cạnh $e \in E_t$ bởi một phương án định tuyến $P = (P_1, \dots, P_K)$ là:
$$\mathrm{load}_e(P) = \sum_{k:\ e \in P_k} d_k$$

Độ vi phạm dung lượng (quá tải) trên toàn mạng:
$$\mathrm{overload}(P) = \sum_{e \in E_t} \max\left(0, \mathrm{load}_e(P) - u_e\right)$$

Một lời giải $P$ được gọi là **khả thi (feasible)** khi và chỉ khi:
1. Mọi đường đi $P_k \ne \emptyset$ đều là đường đi đơn liên tục nối $s_k \to t_k$ qua các cạnh còn sống.
2. Không có cạnh nào bị quá tải: $\mathrm{overload}(P) = 0$.

### 1.3 Mục tiêu Tối ưu hóa Động
Sau mỗi sự kiện biến đổi mạng tại bước $t$ (đứt liên kết, nghẽn tải, hoặc UAV ngừng hoạt động), mạng chuyển từ $G_{t-1}$ sang $G_t$. Từ lời giải trước $S_{t-1}$, hệ thống cần xác định lời giải mới $S_t$ nhằm cực tiểu hóa hàm mục tiêu:

$$F(S_t) = \sum_{k \in \mathrm{Routed}(S_t)} d_k \sum_{e \in P_k^t} c_e + M \sum_{k \in \mathrm{Dropped}(S_t)} d_k + \lambda \cdot \mathrm{churn}(S_t, S_{t-1}) + M' \cdot \mathrm{overload}(S_t)$$

Trong đó:
- $\mathrm{Routed}(S_t) = \{k \mid P_k^t \ne \emptyset\}$ và $\mathrm{Dropped}(S_t) = \{k \mid P_k^t = \emptyset\}$.
- $M$ là hệ số phạt rất lớn cho mỗi đơn vị lưu lượng bị hủy.
- $M'$ là hệ số phạt rất lớn cho mỗi đơn vị tải vượt dung lượng ($M, M'$ đủ lớn để nghiệm tối ưu luôn ưu tiên khả thi trước khi xét chi phí).
- $\lambda \ge 0$ là trọng số đánh đổi giữa chi phí truyền thông và độ ổn định mạng.
- Đại lượng $\mathrm{churn}(S_t, S_{t-1})$ đo lường mức độ xáo trộn mạng (số luồng bị thay đổi lộ trình so với bước trước):
  $$\mathrm{churn}(S_t, S_{t-1}) = \sum_{k=1}^K \mathbb{I}\left(P_k^t \ne P_k^{t-1}\right)$$

---

## 2. Mốc Đối chuẩn Lý thuyết: Cận dưới Quy hoạch Tuyến tính (LP Lower Bound)

### 2.1 Mục đích
Thiết lập sàn chi phí lý thuyết ($LB_t$) để tính khoảng cách tối ưu ($\text{Gap}\%$) cho mọi thuật toán:
$$\mathrm{Gap}_t\,(\%) = 100 \cdot \frac{F(S_t) - LB_t}{LB_t}$$
Đồng thời cung cấp phân bổ tải tham chiếu khách quan nhằm điều hướng việc sinh các kịch bản sự cố.

### 2.2 Ý tưởng cốt lõi
Nới lỏng ràng buộc số nguyên (cho phép chia nhỏ luồng dữ liệu truyền trên nhiều đường cùng lúc - splittable flow) để chuyển bài toán tổ hợp NP-hard thành bài toán Quy hoạch tuyến tính (Linear Programming - LP) liên tục giải được trong thời gian đa thức.

### 2.3 Nguyên lý toán học
Mô hình hóa dòng đa hàng hóa liên tục theo từng cạnh:
- Biến dòng $f_e^k \ge 0$ đại diện cho lưu lượng của luồng $k$ đi qua cạnh $e$.
- Biến bù $\delta_k \ge 0$ đại diện cho phần lưu lượng luồng $k$ bị hủy ($0 \le \delta_k \le d_k$).
- Biến bù $\xi_e \ge 0$ đại diện cho lượng tải vượt dung lượng trên cạnh $e$.

$$\min \sum_{k=1}^K \sum_{e \in E_t} c_e f_e^k + M \sum_{k=1}^K \delta_k + M' \sum_{e \in E_t} \xi_e$$

Thỏa mãn các ràng buộc:
1. **Bảo toàn dòng tại mỗi nút $v \in V_t$ cho từng luồng $k$:**
   $$\sum_{e \in \delta^+(v)} f_e^k - \sum_{e \in \delta^-(v)} f_e^k = \begin{cases} d_k - \delta_k & \text{nếu } v = s_k \\ -(d_k - \delta_k) & \text{nếu } v = t_k \\ 0 & \text{ngược lại} \end{cases}$$
2. **Dung lượng cạnh có biến bù:**
   $$\sum_{k=1}^K f_e^k \le u_e + \xi_e \quad \forall e \in E_t$$

Vì bài toán nới lỏng mở rộng không gian nghiệm chứa toàn bộ các nghiệm đơn đường, giá trị tối ưu của LP luôn thỏa mãn:
$$LB_t \le F(S_t) \quad \forall S_t \text{ khả thi}$$

### 2.4 Lý do chọn
Là tiêu chuẩn vàng trong lý thuyết tối ưu hóa tổ hợp; đảm bảo quá trình đánh giá có một thước đo tuyệt đối độc lập với hiệu năng của các thuật toán heuristic.

### 2.5 Điểm mạnh
- Giải được trong thời gian đa thức, tốc độ thực thi rất nhanh (vài phần mười giây).
- Đảm bảo hội tụ về nghiệm tối ưu toàn cục của bài toán nới lỏng.

### 2.6 Điểm yếu
- Lời giải phân số (fractional flow) vi phạm ràng buộc kỹ thuật của mạng UAV thực tế.
- Không chứa khái niệm lộ trình đơn nhất nên không thể định nghĩa và đo lường chi phí xáo trộn ($\mathrm{churn}$).

---

## 3. Baseline Quy hoạch Nguyên Nhị phân giải từ đầu (From-scratch MILP)

### 3.1 Mục đích
Tìm kiếm nghiệm tối ưu chính xác tuyệt đối (exact optimum) của bài toán định tuyến không tách luồng trên không gian đường ứng viên khi giải lại từ đầu; thiết lập mốc trần về chất lượng giải pháp tĩnh.

### 3.2 Ý tưởng cốt lõi
Mô hình hóa bài toán chọn đường tổ hợp dưới dạng quy hoạch nguyên nhị phân theo chỉ số đường (Path-indexed Binary Integer Programming), giải quyết độc lập tại mỗi thời điểm mà không quan tâm đến trạng thái lịch sử.

### 3.3 Nguyên lý toán học
Định nghĩa biến quyết định:
- $x_{k, i} \in \{0, 1\}$: nhận giá trị 1 nếu luồng $k$ được định tuyến trên đường ứng viên $P_{k, i} \in \Pi_k$, ngược lại bằng 0.
- $y_k \in [0, 1]$: biến liên tục đại diện cho việc hủy bỏ luồng $k$ (tự động nhận giá trị nguyên $\{0, 1\}$ tại các đỉnh cực biên).

Hàm mục tiêu:
$$\min \sum_{k=1}^K \sum_{i=1}^{|\Pi_k|} d_k c(P_{k, i}) x_{k, i} + M \sum_{k=1}^K d_k y_k$$
trong đó $c(P_{k, i}) = \sum_{e \in P_{k, i}} c_e$ là chi phí truyền thông đơn vị trên đường $P_{k, i}$.

Hệ ràng buộc:
1. **Ràng buộc chọn duy nhất một đường hoặc hủy luồng:**
   $$\sum_{i=1}^{|\Pi_k|} x_{k, i} + y_k = 1 \quad \forall k \in \{1, \dots, K\}$$
2. **Ràng buộc cứng về dung lượng cạnh (không sử dụng biến bù quá tải):**
   $$\sum_{k=1}^K \sum_{i:\ e \in P_{k, i}} d_k x_{k, i} \le u_e (1 - \epsilon) \quad \forall e \in E_t$$
   với $\epsilon > 0$ là biên dung sai số học nhỏ nhằm chống sai số làm tròn khi kiểm tra tính khả thi.

Thuật toán giải bài toán bằng phương pháp Nhánh và Cận (Branch-and-Bound / Branch-and-Cut). Nếu hết giới hạn thời gian tổng mà solver chưa tìm ra nghiệm nguyên, hệ thống kích hoạt cơ chế dự phòng bằng thuật toán tham lam để đảm bảo luôn cung cấp một lời giải khả thi.

### 3.4 Lý do chọn
Là đại diện tiêu biểu nhất của trường phái tối ưu hóa toán học chính xác; cho biết mức độ tối ưu cao nhất có thể đạt được trong tập ứng viên.

### 3.5 Điểm mạnh
- Chất lượng lời giải đạt mức tối ưu tuyệt đối trong không gian đường ứng viên ($\text{Gap}$ xấp xỉ 0% khi mạng chịu tải vừa).
- Tuyệt đối không xảy ra quá tải ($\mathrm{overload} = 0$).

### 3.6 Điểm yếu
- Độ phức tạp thời gian hàm mũ (NP-hard): khi số lượng luồng $K$ lớn hoặc mạng nghẽn tải cao, solver thường xuyên bị quá thời gian cho phép mà không chứng minh được tính tối ưu.
- Gây xáo trộn mạng rất lớn ($\mathrm{churn}$ cao) do tái cấu trúc lộ trình toàn mạng từ đầu.
- Không cung cấp tiến trình nghiệm liên tục theo thời gian (thiếu đặc tính anytime).

---

## 4. Baseline B1: Tham lam Tuần tự từ đầu (Sequential Greedy)

### 4.1 Mục đích
Cung cấp mốc đối chuẩn heuristic cổ điển có tốc độ tính toán nhanh nhất; làm nền tảng sinh nghiệm khởi tạo (seed) cho thuật toán tiến hóa và nghiệm dự phòng (fallback) cho quy hoạch nguyên.

### 4.2 Ý tưởng cốt lõi
Vận dụng nguyên lý giải bài toán xếp ba-lô và đóng gói (Bin Packing): ưu tiên phân bổ tài nguyên cho các luồng có kích thước lớn trước để tối ưu hóa không gian mạng; mỗi luồng được gán vào đường rẻ nhất còn đủ chỗ.

### 4.3 Nguyên lý thuật toán
1. **Xếp thứ tự ưu tiên:** Sắp xếp toàn bộ $K$ luồng theo thứ tự lưu lượng giảm dần:
   $$d_{\pi(1)} \ge d_{\pi(2)} \ge \dots \ge d_{\pi(K)}$$
2. **Khởi tạo trạng thái:** Tải ban đầu trên mọi cạnh bằng 0: $\mathrm{load}_e = 0, \forall e \in E_t$.
3. **Phân bổ tuần tự:** Với mỗi luồng $k$ theo thứ tự ưu tiên:
   - Quét tập đường ứng viên $\Pi_k$ theo thứ tự chi phí đơn vị tăng dần.
   - Tìm đường $P^* \in \Pi_k$ rẻ nhất thỏa mãn điều kiện khả dụng dung lượng trên mọi cạnh thuộc đường:
     $$\mathrm{load}_e + d_k \le u_e (1 - \epsilon) \quad \forall e \in P^*$$
   - Nếu tìm thấy $P^*$: gán $P_k = P^*$ và cập nhật tải $\mathrm{load}_e \leftarrow \mathrm{load}_e + d_k, \forall e \in P^*$.
   - Nếu không có đường nào thỏa mãn: đánh dấu hủy luồng ($P_k = \emptyset$) để bảo vệ an toàn dung lượng mạng.

### 4.4 Lý do chọn
Là heuristic trực diện, chuẩn mực và phổ biến nhất trong kỹ thuật mạng để giải quyết bài toán định tuyến có ràng buộc dung lượng với chi phí tính toán thấp nhất.

### 4.5 Điểm mạnh
- Tốc độ thực thi cực nhanh (gần như tức thời, độ phức tạp $O(K \cdot K_{\text{path}} \cdot |E|)$).
- Thuật toán tất định, đảm bảo tính khả thi đầy đủ (không bao giờ quá tải).

### 4.6 Điểm yếu
- Ra quyết định mang tính thiển cận (myopic): các luồng được duyệt trước chiếm giữ tài nguyên mà không tính đến bài toán tổng thể, đẩy các luồng sau vào thế nghẽn và buộc phải hủy bỏ $\implies$ chất lượng nghiệm kém ở tải cao.
- Độ xáo trộn mạng đạt mức tối đa do tính toán lại từ đầu.

---

## 5. Baseline B2: Khôi phục Cục bộ Thuần túy (Local Repair-only)

### 5.1 Mục đích
Đánh giá năng lực của phương pháp tiếp cận "chỉ sửa chữa cục bộ những thành phần bị hỏng" mà không tối ưu hóa lại; cung cấp mốc bóc tách (ablation baseline) cốt lõi để chứng minh giá trị gia tăng của các cơ chế tìm kiếm tiến hóa tiếp sau.

### 5.2 Ý tưởng cốt lõi
Khai thác triệt để tính kế thừa trạng thái theo thời gian: bảo tồn tối đa các đường đi đang hoạt động tốt từ lời giải trước $S_{t-1}$; chỉ can thiệp và tái định tuyến cho các luồng bị ảnh hưởng trực tiếp bởi sự cố hư hỏng hoặc quá tải.

### 5.3 Nguyên lý thuật toán
Thuật toán vận hành qua ba giai đoạn liên tiếp:
1. **Giai đoạn 1 (Lọc đường hợp lệ):**
   Kiểm tra tính liên thông hình học của từng đường $P_k^{t-1} \in S_{t-1}$ trên đồ thị mới $G_t$. Các đường đi qua cạnh bị đứt hoặc nút UAV ngừng hoạt động bị đánh dấu là hỏng. Tập luồng còn đường hợp lệ được tạm thời giữ lại.
2. **Giai đoạn 2 (Giải tỏa quá tải - Eviction):**
   Trên các cạnh có dung lượng bị suy giảm dẫn đến tải vượt mức ($load_e > u_e$), tiến hành loại bỏ bớt luồng cho tới khi cạnh trở về trạng thái an toàn ($load_e \le u_e$). Luồng bị loại bỏ được chọn theo quy tắc ưu tiên (mặc định ưu tiên luồng có lưu lượng $d_k$ lớn nhất để giải phóng nhiều dung lượng nhất với số luồng bị ngắt ít nhất). Sau mỗi lần loại bỏ, tải các cạnh liên quan được tính toán lại tuần tự theo đúng thứ tự chỉ số luồng để triệt tiêu hoàn toàn sai số tích lũy số thực.
3. **Giai đoạn 3 (Định tuyến bù cục bộ):**
   Gom toàn bộ các luồng chưa có đường (gồm luồng bị đứt, luồng bị trục xuất và các luồng đã bị hủy từ bước trước) thành tập cần giải quyết. Áp dụng thuật toán tham lam tuần tự để định tuyến tập luồng này trên đồ thị dung lượng còn dư sau khi đã khấu trừ tải của các luồng giữ lại:
   $$u'_e = u_e - \sum_{k \in \mathrm{Kept},\ e \in P_k^{t-1}} d_k$$

### 5.4 Lý do chọn
Đại diện cho giải pháp phản ứng nhanh (reactive recovery) phổ biến trong vận hành mạng thực tế; cung cấp cận dưới về mức độ xáo trộn mạng ($\mathrm{churn}$ tự nguyện bằng 0).

### 5.5 Điểm mạnh
- Thời gian phản ứng siêu tốc vì không gian bài toán thu nhỏ chỉ còn một phần nhỏ số luồng bị hỏng.
- Mức độ xáo trộn mạng thấp nhất toàn hệ thống (chỉ đổi đường với những luồng bắt buộc phải đổi).
- Đảm bảo tính khả thi đầy đủ.

### 5.6 Điểm yếu
- Bị khóa cứng trong cấu trúc lộ trình cũ: không thể tối ưu hóa lại chi phí cho các luồng không hỏng và không thể chủ động điều chuyển một luồng hợp lệ để nhường đường cho một luồng quan trọng hơn bị mất đường.

---

## 6. Baseline B3: Thuật toán Di truyền giải từ đầu (From-scratch Genetic Algorithm)

### 6.1 Mục đích
Đại diện cho trường phái tối ưu hóa tiến hóa (Evolutionary Computation) giải từ đầu không dùng lịch sử; làm đối thủ so sánh trực tiếp để chứng minh sự cần thiết của tối ưu hóa động có kế thừa thông tin.

### 6.2 Ý tưởng cốt lõi
Khám phá không gian tìm kiếm tổ hợp bằng một quần thể các giải pháp, mô phỏng quá trình chọn lọc tự nhiên, lai ghép và đột biến để cải thiện dần chất lượng định tuyến qua các thế hệ.

### 6.3 Nguyên lý thuật toán
- **Biểu diễn nhiễm sắc thể:** Cá thể được mã hóa bằng vector số nguyên độ dài $K$:
  $$\mathbf{g} = (g_1, g_2, \dots, g_K)$$
  trong đó $g_k \in \{0, \dots, |\Pi_k|-1\}$ chỉ định luồng $k$ chọn đường ứng viên thứ $g_k$, hoặc $g_k \ge |\Pi_k|$ đại diện cho quyết định hủy luồng.
- **Đánh giá theo Luật Khả thi Deb (Deb's Feasibility Rule):**
  Khi so sánh hai cá thể $A$ và $B$, cá thể $A$ thắng $B$ ($A \prec_{\text{Deb}} B$) khi và chỉ khi:
  $$(\neg \mathrm{feasible}(A), F(A)) < (\neg \mathrm{feasible}(B), F(B))$$
  Quy tắc này đảm bảo cá thể khả thi luôn được ưu tiên hơn cá thể không khả thi; giữa hai cá thể cùng loại, cá thể có hàm mục tiêu thấp hơn sẽ chiến thắng (loại bỏ hoàn toàn bẫy chấp nhận quá tải nhỏ thay vì hủy luồng).
- **Toán tử di truyền:**
  - *Khởi tạo quần thể:* Các cá thể ngẫu nhiên có xu hướng lệch về đường chi phí thấp (phân phối hình học), cộng thêm một cá thể khởi tạo từ thuật toán tham lam B1.
  - *Chọn lọc:* Chọn lọc giải đấu (Tournament Selection).
  - *Lai ghép:* Lai ghép đều (Uniform Crossover) với xác suất cao ($p_c \approx 0.9$).
  - *Đột biến:* Đột biến từng gen với xác suất nghịch đảo quy mô mạng ($p_m \approx 2/K$), bốc lại chỉ số đường thiên lệch về đường rẻ hoặc chuyển thành trạng thái hủy luồng.
  - *Duy trì tinh hoa (Elitism):* Giữ lại các cá thể tốt nhất thế hệ sang thế hệ sau.
  - *Bộ nhớ đệm (Cache):* Lưu trữ các nhiễm sắc thể đã đánh giá theo mã băm để tiết kiệm ngân sách đánh giá hàm thích nghi.

### 6.4 Lý do chọn
Là phương pháp metaheuristic tiêu chuẩn và phổ biến nhất trong tính toán tiến hóa cho bài toán dòng đa hàng hóa; kiểm chứng xem khả năng tìm kiếm toàn cục từ đầu có đủ bù đắp cho việc thiếu thông tin lịch sử hay không.

### 6.5 Điểm mạnh
- Sở hữu đặc tính *anytime*: có thể dừng thuật toán ở bất kỳ thời điểm nào và luôn thu được lời giải khả thi tốt nhất tính đến thời điểm đó.
- Khả năng vượt thoát cực trị địa phương tốt hơn các giải thuật tham lam.

### 6.6 Điểm yếu
- Chi phí đánh giá hàm thích nghi rất tốn kém khi số luồng $K$ lớn ($O(K)$ cho mỗi lần đánh giá).
- Tốc độ hội tụ chậm trên mạng quy mô lớn; mức độ xáo trộn mạng rất cao do cơ chế ngẫu nhiên hóa từ đầu.

---

## 7. Baseline B4: Quy hoạch Nguyên Nhị phân Động (Old-solution-aware Dynamic MILP)

### 7.1 Mục đích
Là **đối thủ cạnh tranh cổ điển mạnh nhất (strongest classical rival)** đối với các thuật toán tiến hóa động; thiết lập giới hạn trần về chất lượng giải pháp trong bài toán động khi xét đồng thời chi phí truyền thông và chi phí xáo trộn mạng ($\lambda > 0$).

### 7.2 Ý tưởng cốt lõi
Tích hợp trực tiếp trạng thái mạng lịch sử $S_{t-1}$ và số hạng phạt xáo trộn $\lambda \cdot \mathrm{churn}$ vào mô hình quy hoạch toán học, kết hợp với cơ chế mô phỏng khởi động ấm (warm-start emulation) từ nghiệm sửa chữa nhanh B2.

### 7.3 Nguyên lý toán học và Thuật toán
Thuật toán vận hành linh hoạt theo hai chế độ tiếp cận:

#### Chế độ 1: Cố định và Sửa chữa Tối ưu (Fix mode)
- Kế thừa giai đoạn 1 và 2 của thuật toán khôi phục cục bộ B2 để cố định các đường đi cũ còn hợp lệ và vừa dung lượng.
- Khóa trước lượng tải của các luồng giữ lại: $\mathrm{base\_load}_e = \sum_{k \in \mathrm{Kept},\ e \in P_k^{t-1}} d_k$.
- Thiết lập mô hình quy hoạch nguyên chỉ cho tập các luồng chưa có đường ($k \in \mathrm{Free}$) trên phần dung lượng còn dư:
  $$\min \sum_{k \in \mathrm{Free}} \sum_{i=1}^{|\Pi_k|} d_k c(P_{k, i}) x_{k, i} + M \sum_{k \in \mathrm{Free}} d_k y_k$$
  $$\text{s.t.} \quad \sum_{k \in \mathrm{Free}} \sum_{i:\ e \in P_{k, i}} d_k x_{k, i} \le u_e (1 - \epsilon) - \mathrm{base\_load}_e \quad \forall e \in E_t$$
- Chế độ này giải quyết bài toán với kích thước biến và ràng buộc thu hẹp đáng kể, đạt tốc độ rất nhanh với độ xáo trộn mạng tối thiểu.

#### Chế độ 2: Tối ưu hóa Toàn cục có Phạt Churn (Churn mode)
- Giải bài toán trên toàn bộ $K$ luồng. Để mô hình hóa số hạng $\lambda \cdot \mathrm{churn}$ mà không cần thêm biến phụ, thuật toán điều chỉnh trực tiếp hệ số chi phí của biến nhị phân:
  - Nếu luồng $k$ chọn đường trùng với đường cũ ($P_{k, i} = P_k^{t-1}$): chi phí được giảm trừ một lượng đúng bằng $\lambda$ (tiết kiệm chi phí đổi đường).
  - Nếu luồng $k$ ở bước trước đã bị hủy ($P_k^{t-1} = \emptyset$) và bước này tiếp tục bị hủy ($y_k = 1$): chi phí phạt hủy luồng được giảm trừ một lượng đúng bằng $\lambda$ (tiết kiệm chi phí đổi trạng thái).
- Hàm mục tiêu của mô hình toán học tương đương chính xác với hàm mục tiêu đánh giá tổng thể $F(S_t)$ (sai khác một hằng số độc lập với quyết định).

#### Cơ chế Mô phỏng Khởi động ấm (Warm-start Emulation)
Do các bộ giải quy hoạch nguyên tiêu chuẩn khó nạp trực tiếp nghiệm xuất phát nguyên trong môi trường liên kết, thuật toán vận hành cơ chế mồi hai bước:
1. Tính toán trước nghiệm $S_{\text{B2}}$ bằng giải thuật khôi phục cục bộ làm nghiệm mốc an toàn ban đầu.
2. Cho solver tối ưu hóa mô hình quy hoạch nguyên với giới hạn thời gian.
3. Khi kết thúc, so sánh nghiệm của solver ($S_{\text{MILP}}$) với nghiệm mốc ($S_{\text{B2}}$) theo **Luật Deb**:
   $$S_t^* = \begin{cases} S_{\text{MILP}} & \text{nếu } (\neg \mathrm{feasible}(S_{\text{MILP}}), F(S_{\text{MILP}})) \le (\neg \mathrm{feasible}(S_{\text{B2}}), F(S_{\text{B2}})) \\ S_{\text{B2}} & \text{ngược lại} \end{cases}$$
Cơ chế này bảo đảm B4 không bao giờ tệ hơn giải thuật khôi phục cục bộ B2 ngay cả khi solver bị hết thời gian hoặc gặp sự cố số học.

### 7.4 Lý do chọn
Làm mốc trần về chất lượng giải pháp động để kiểm chứng xem liệu thuật toán tiến hóa động có thể cạnh tranh được với bộ giải toán học chính xác khi bài toán có xét đến chi phí xáo trộn hay không.

### 7.5 Điểm mạnh
- Cho chất lượng giải pháp (hàm mục tiêu kết hợp chi phí và churn) tốt nhất trong toàn bộ các phương pháp đối chuẩn.
- Khống chế độ xáo trộn mạng xuất sắc (chế độ `fix` có churn tối thiểu; chế độ `churn` cân bằng hoàn hảo giữa chi phí và độ ổn định).
- Bảo đảm an toàn tuyệt đối, không bao giờ kém hơn phương pháp khôi phục cục bộ.

### 7.6 Điểm yếu
- Ở chế độ toàn cục (`churn`), thời gian tính toán vẫn tăng cao khi mạng suy thoái nặng.
- Thiếu đặc tính cải thiện dần liên tục (anytime) của giải thuật tiến hóa.

---

## 8. Bảng So sánh Lý thuyết Tổng hợp

| Tiêu chuẩn So sánh | Cận dưới LP | MILP từ đầu | B1: Greedy | B2: Repair-only | B3: GA từ đầu | B4: MILP động |
|---|---|---|---|---|---|---|
| **Bản chất giải thuật** | Tối ưu nới lỏng | Tối ưu chính xác tĩnh | Heuristic tuần tự | Heuristic phục hồi cục bộ | Metaheuristic tiến hóa | Tối ưu chính xác động |
| **Tính khả thi thực tế** | Không (tách luồng) | Khả thi | Khả thi | Khả thi | Khả thi | Khả thi |
| **Chất lượng mục tiêu** | Tuyệt đối (sàn) | Rất cao | Thấp | Khá | Khá - Tốt | **Tốt nhất** |
| **Độ phức tạp thời gian** | Đa thức | Hàm mũ | Tuyến tính/Gần tuyến tính | Tuyến tính cục bộ | Phụ thuộc số thế hệ | Hàm mũ thu hẹp |
| **Thời gian phản ứng** | Rất nhanh ($\sim 0.1\text{s}$) | Chậm ($\sim 1 - 30\text{s}$) | Siêu tốc ($\le 0.02\text{s}$) | Siêu tốc ($\le 0.04\text{s}$) | Chậm ($\sim 5 - 30\text{s}$) | Nhanh (`fix`) / Vừa (`churn`) |
| **Mức xáo trộn (Churn)** | Không áp dụng | Rất cao | Cực đại | **Tối thiểu** | Rất cao | Rất thấp (`fix`) / Thấp (`churn`) |
| **Đặc tính Anytime** | Không | Không | Không | Không | **Có** | Không |
| **Khai thác Lời giải cũ** | Không | Không | Không | Kế thừa đường sống | Không | Kế thừa đường & Phạt Churn |
| **Vai trò trong Nghiên cứu** | Đo Optimality Gap | Mốc tối đa tĩnh | Heuristic khởi tạo | Baseline bóc tách (Ablation) | Đối chứng tiến hóa tĩnh | Đối thủ cạnh tranh chính |
