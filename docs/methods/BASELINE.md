# Các thuật toán đối chuẩn (baseline)

Tài liệu này giải thích, bằng ngôn ngữ đơn giản, từng thuật toán dùng làm mốc so sánh cho đề tài *định tuyến luồng dữ liệu trên mạng relay UAV khi mạng thay đổi*. Mỗi thuật toán là một mục; đầu mỗi mục là **lý do chọn**. Tài liệu chỉ nói về ý tưởng, không nói về code. Sơ đồ từng bước và giá trị tham số: `PIPELINES.md`.

**Bức tranh chung.** Mạng gồm các UAV (nút) nối với nhau bằng các link (cạnh). Có $K$ luồng dữ liệu; mỗi luồng cần đi từ một UAV nguồn đến một UAV đích, và **phải đi trọn vẹn trên một đường duy nhất** (không được chia nhỏ). Sau mỗi sự kiện (đứt link, link nghẽn, một UAV tắt), ta phải tìm lại đường cho các luồng thật nhanh.

**Ký hiệu dùng chung** (giống như tên các "con số" trong bài toán):

- $d_k$: Lượng dữ liệu của luồng $k$ (luồng "to" hay "nhỏ").
- $u_e$: Sức chứa của link $e$ (tối đa chở được bao nhiêu). Nếu tổng $d_k$ của các luồng đi qua $e$ vượt $u_e$ thì link bị **quá tải**.
- $c_e$: Giá để chở một đơn vị dữ liệu qua link $e$ (link dài thì đắt hơn). Chi phí một luồng = $d_k \times$ (tổng giá các link trên đường của nó).
- **Bỏ luồng**: Nếu không tìm được đường thì bỏ luồng, nhưng bị phạt rất nặng (hệ số $M$ lớn) nên thuật toán chỉ bỏ khi bất khả kháng.
- **Churn**: Số luồng bị đổi đường so với lần trước. Mục tiêu cuối cùng là: *chi phí + $\lambda \times$ churn*. $\lambda$ là "mức ngại đổi đường"; Pha 1 đặt $\lambda = 0$ (không ngại). **Mọi thuật toán đều bị tính churn** trong `objective` báo cáo, vì `evaluate` luôn so lời giải với lời giải cũ, kể cả thuật toán giải từ đầu (B1, MILP, B3). Khác biệt là thuật toán giải từ đầu không đọc lời giải cũ nên không chủ động tránh churn; thuật toán dùng lời giải cũ (B2, B4, B5, WIR-GA) thì có.
- **Tập đường ứng viên**: Để so sánh công bằng, mọi thuật toán chọn đường trong cùng một nền. Với mỗi luồng, nền gồm $K_{\text{path}}$ đường đi đơn rẻ nhất (hiện đặt 10, chỉnh trong `configs/candidates.yaml`), cộng các đường mà lời giải LP dùng (D37, `lp_paths`). Thuật toán dùng lời giải cũ (B2, B4, B5, WIR-GA) được cộng thêm đường cũ nếu nó vẫn còn dùng được; thuật toán giải từ đầu (B1, MILP từ đầu, B3) không nhận đường cũ, không thấy lời giải cũ (D32).

Hai ghi chú chung: 
1. Các con số có ghi "chạy thử" là số đo thử một seed lúc cài đặt (xem `DECISION_LOG.md`). Kết quả đầy đủ của thí nghiệm chính (68 mạng test × 3 mức × 20 seed, có kiểm định thống kê) tóm tắt ở mục "Kết quả thí nghiệm chính" gần cuối file.
2. **Khả thi** nghĩa là mọi đường nối đúng nguồn-đích qua các link còn sống và không link nào quá tải.

---

## 1. Cận dưới LP (LP lower bound)

**Tại sao chọn.** Ta cần một cây thước để nói "lời giải này kém tối ưu bao nhiêu phần trăm". Bài toán thật (không tách luồng) rất khó, nên khó biết đáp án tối ưu thật. LP cho một con số *chắc chắn không thể tốt hơn*, nên làm thước đo khách quan cho mọi thuật toán khác. Nó cũng được dùng để chọn link nào bị đứt/nghẽn khi sinh sự kiện, vì không thuộc thuật toán nào được so sánh.

**Ý tưởng.** Cho phép "ăn gian": một luồng được chia nhỏ ra nhiều đường cùng lúc (như nước chảy qua nhiều ống). Khi hết ràng buộc "một đường duy nhất", bài toán trở thành quy hoạch tuyến tính (LP), giải được nhanh bằng toán học. Vì cho phép nhiều cách đi hơn nên kết quả tốt hơn hoặc bằng mọi lời giải thật.

**Cách tính.** Với mỗi luồng $k$ và link $e$, biến $f_e^k$ là lượng dữ liệu của luồng $k$ chảy qua $e$. Cần thỏa:

- Dữ liệu chảy vào = chảy ra ở mọi UAV trung gian; ở nguồn thì đi ra đủ $d_k$, ở đích thì đi vào đủ $d_k$ (nếu không đủ thì phần thiếu bị coi là bỏ, bị phạt $M$).
- Tổng dữ liệu qua link không vượt $u_e$ (nếu vượt thì phần thừa bị phạt như bỏ luồng, để LP luôn giải được).

Cực tiểu tổng ($c_e \times$ lượng dữ liệu) cộng các khoản phạt. Giá trị tối ưu gọi là $LB$ (lower bound). Khoảng cách tối ưu của một lời giải có mục tiêu $F$:
$$\mathrm{Gap}\,(\%) = 100 \cdot \frac{F - LB}{LB}$$

**Điểm mạnh.** Giải rất nhanh (vài phần mười giây); chắc chắn là cận dưới thật sự.

**Điểm yếu.** Lời giải bị chia nhỏ luồng nên không dùng được trong thực tế; không có khái niệm "đổi đường" nên không đo được churn. Gap so với cận này luôn hơi dương kể cả với lời giải tối ưu thật, vì chính luật "không tách luồng" làm tăng chi phí.

---

## 2. MILP từ đầu (From-scratch MILP)

**Tại sao chọn.** Đây là cách "toán học chính xác" quen thuộc nhất: nếu cho solver đủ thời gian thì nó trả về lời giải **tốt nhất có thể** trong danh sách đường ứng viên. Nó cho biết trần chất lượng của việc *giải lại từ đầu*, và là đối thủ để chứng minh rằng dùng lại lời giải cũ có lợi.

**Ý tưởng.** Biến bài toán chọn đường thành bài toán với các biến 0/1 ("có chọn hay không") rồi nhờ solver (HiGHS) tìm tổ hợp rẻ nhất.

**Cách hoạt động.**

- $x_{k,i} = 1$ nếu luồng $k$ chọn đường ứng viên thứ $i$, ngược lại bằng 0. $y_k = 1$ nếu bỏ luồng $k$.
- Cực tiểu: tổng chi phí các đường được chọn, cộng $M \times$ (lượng dữ liệu bị bỏ). Mô hình **không có số hạng churn** (MILP từ đầu không đọc lời giải cũ nên không tối ưu churn), nhưng `objective` báo cáo của lời giải vẫn gồm $\lambda \times$ churn do `evaluate` tính.
- Mỗi luồng chọn đúng một đường hoặc bị bỏ: $\sum_i x_{k,i} + y_k = 1$.
- Mỗi link: tổng dữ liệu các luồng đi qua $\le u_e$ (ràng buộc cứng, chừa một biên sai số rất nhỏ). Nên lời giải **không bao giờ quá tải**.
- **Lời giải khởi đầu (2026-11-05):** chạy greedy (mục 3, vài mili giây) trước, rồi giải MILP; trả lời giải **tốt hơn** giữa hai cái (luật Deb: khả thi trước, rồi `objective`). Đây là cách bắt chước "MIP start" (đưa sẵn cho solver một lời giải heuristic): solver được gọi qua `highspy`, chạy 1 luồng (I31), và code chưa đưa MIP start cho nó (`TASKS.md` I20). Nhờ vậy MILP **không bao giờ tệ hơn greedy**, kể cả khi hết giờ. `meta["picked"]` ghi bên nào thắng.
- Solver giải bằng nhánh cận (branch-and-bound). Nếu hết giờ mà chưa có nghiệm nguyên, trả nghiệm greedy.
- Mỗi lần có sự kiện thì giải lại từ đầu, không nhìn lời giải cũ (nên không tối ưu churn; churn vẫn bị tính khi chấm điểm, xem định nghĩa churn ở đầu file).

**Điểm mạnh.** Chất lượng rất cao: trong thí nghiệm chính Gap trung vị theo mạng gần 0% (0,01%), nhưng trung bình 24,1% vì một số mạng có Gap rất lớn. Luôn khả thi.

**Điểm yếu.** Bài toán khó (NP-hard) nên thời gian có thể tăng rất nhanh khi $K$ lớn hoặc mạng nghẽn, khi đó hay hết giờ. Chỉ "tối ưu" trong danh sách đường ứng viên, không phải tối ưu tuyệt đối. Giải lại từ đầu nên đổi rất nhiều đường (churn cao). Không có tính "anytime" (dừng giữa chừng không có lời giải tốt dần).

---

## 3. B1: Tham lam (Sequential Greedy)

**Tại sao chọn.** Đây là cách làm đơn giản và nhanh nhất mà một kỹ sư mạng nghĩ đến đầu tiên, nên là mốc "tối thiểu phải vượt qua". Nó cũng là nền để các thuật toán khác dựa vào: lời giải dự phòng của MILP, một cá thể đầu của GA, và bước vá đường trong B2.

**Ý tưởng.** Giống xếp đồ vào vali: xếp đồ to trước, mỗi món vào chỗ rẻ nhất còn vừa.

**Cách hoạt động.**

1. Sắp các luồng theo $d_k$ giảm dần.
2. Với từng luồng theo thứ tự, duyệt các đường ứng viên từ rẻ đến đắt, chọn đường rẻ nhất mà mọi link trên đó còn đủ chỗ cho $d_k$.
3. Không có đường nào đủ chỗ thì bỏ luồng.

Độ phức tạp khoảng $O(K \cdot K_{\text{path}} \cdot |E|)$ ($|E|$ = số link), gần như tức thời.

**Điểm mạnh.** Cực nhanh; tất định; luôn khả thi.

**Điểm yếu.** Thiển cận: luồng xếp trước chiếm chỗ rẻ mà không nghĩ đến luồng sau, nên khi mạng đông thì bỏ nhiều luồng hơn cần thiết. Tính lại từ đầu, không đọc lời giải cũ nên không tránh churn và churn cao (churn vẫn bị tính vào `objective` báo cáo).

---

## 4. B2: Chỉ sửa cục bộ (Repair-only)

**Tại sao chọn.** Đây là cách mà ý tưởng "dùng lại lời giải cũ" trông đơn giản nhất: giữ mọi thứ còn tốt, chỉ vá chỗ hỏng. Nó là **mốc bóc tách**: nếu thuật toán đề xuất (WIR-GA) hơn B2 thì phần hơn đến từ bước *cải thiện thêm* chứ không phải từ việc "có dùng lời giải cũ". Nó cũng có churn nhỏ nhất có thể, là mốc cho đại lượng churn.

**Ý tưởng.** Như sửa đường: chỉ vá ổ gà, không làm lại cả con đường.

**Cách hoạt động** (3 bước):

1. **Lọc:** Kiểm tra từng đường cũ trên mạng mới; đường nào đi qua link đứt hoặc UAV đã tắt thì đánh dấu hỏng, các luồng còn lại tạm giữ nguyên.
2. **Giải tỏa quá tải:** Link nào bị giảm sức chứa mà đang chở quá mức thì đuổi bớt luồng (mặc định đuổi luồng to nhất trước, để đuổi ít luồng nhất) cho đến khi hết quá tải.
3. **Vá:** Gom các luồng chưa có đường (hỏng, bị đuổi, hoặc đã bị bỏ từ trước) và xếp lại bằng cách tham lam (như B1), nhưng chỉ trên phần sức chứa còn trống sau khi trừ các luồng được giữ.

**Điểm mạnh.** Cực nhanh vì chỉ xử lý một ít luồng. Churn thấp nhất (chỉ luồng bắt buộc mới đổi). Luôn khả thi.

**Điểm yếu.** Bị "khóa" vào đường cũ: không tối ưu lại các luồng không hỏng, và không chịu dời một luồng đang ổn để nhường chỗ cho luồng bị mất đường, nên đôi khi phải bỏ luồng mà đáng lẽ không cần.

---

## 5. B3: Thuật toán di truyền từ đầu (From-scratch GA)

**Tại sao chọn.** Đề tài thuộc môn Tính toán tiến hóa, và hướng đề xuất (WIR-GA) cũng là một GA. B3 là GA "nguyên bản" không dùng lời giải cũ, để trả lời trực tiếp câu hỏi: *một GA tìm kiếm toàn cục từ đầu có đủ tốt không, hay thật sự cần xuất phát từ lời giải cũ?* WIR-GA dùng chung khung GA với B3, khác ở quần thể đầu, việc nhận thêm đường cũ và hai cơ chế riêng (xem mục "Khác biệt với WIR-GA" cuối phần này).

**Ý tưởng.** Bắt chước chọn lọc tự nhiên: giữ một nhóm lời giải (quần thể), cho chúng "lai" với nhau và "đột biến", giữ lại cái tốt, lặp qua nhiều thế hệ.

### 5.1 Một "lời giải" trông như thế nào trong bài toán UAV

Mỗi luồng $k$ đã có sẵn một danh sách $n_k$ đường ứng viên (Yen rồi đến đường LP (D37), xếp **từ rẻ đến đắt**: đường số 0 là rẻ nhất). Vì vậy một lời giải chỉ cần nói "luồng $k$ chọn đường số mấy".

- **Cá thể (nhiễm sắc thể)** là một dãy $K$ số nguyên $\mathbf g = (g_1, \dots, g_K)$, mỗi số là một **gen**.
- Gen $g_k \in \{0, \dots, n_k - 1\}$: Luồng $k$ đi theo đường ứng viên thứ $g_k$.
- Gen $g_k = n_k$ (giá trị đặc biệt): **Bỏ luồng $k$** (chịu phạt $M$).
- Giải mã: Tra danh sách ứng viên của từng luồng để ra đường thật, rồi đưa cho **hàm `evaluate` chung**. Nhờ mã hóa này, mọi cá thể luôn là "mỗi luồng đúng một đường nguyên vẹn", nên ràng buộc không tách luồng **không bao giờ bị vi phạm**; chỉ còn ràng buộc sức chứa có thể bị vi phạm.

*Ví dụ.* $K = 4$ luồng; luồng 1 có 10 đường ứng viên, luồng 2 có 7, luồng 3 có 10, luồng 4 có 3. Cá thể $\mathbf g = (0, 3, 0, 3)$ nghĩa là: luồng 1 đi đường rẻ nhất, luồng 2 đi đường thứ 4, luồng 3 đi đường rẻ nhất, luồng 4 **bị bỏ** (vì $n_4 = 3$).

### 5.2 Chấm điểm (fitness)

- **Fitness** của một cá thể = `objective` do hàm `evaluate` chung trả về (chi phí các đường + $M \times$ dữ liệu bị bỏ + phạt quá tải + $\lambda \times$ churn). Càng nhỏ càng tốt. Chỉ có một hàm tính, không tính ở chỗ khác.
- **Sửa khả thi trước khi chấm (Đã chốt 2026-11-17, D35).** Trước khi chấm, mỗi cá thể được sửa bằng đúng các bước của B2: đuổi luồng khỏi cạnh quá tải (`evict_overloaded`, luật `evict_rule` của `configs/repair.yaml`), rồi xếp các luồng chưa có đường (bị đuổi hoặc gen "bỏ luồng") vào đường ứng viên rẻ nhất còn chỗ, không có thì bỏ (`greedy_route`). Gen của cá thể được thay bằng gen đã sửa (kiểu Lamarck). Vì vậy **mọi cá thể được chấm đều không quá tải**, và GA không bao giờ trả lời giải quá tải.
- **Lý do:** phạt quá tải và phạt bỏ luồng bằng nhau trên mỗi đơn vị, nên nếu chỉ phạt thì GA thích quá tải nhẹ hơn bỏ một luồng (lỗi R1, `DECISION_LOG.md` mục 7). Bản GA cũ sửa R1 bằng luật Deb (khả thi trước), nhưng luật Deb xung đột với log anytime và test hợp đồng của lớp `Algorithm` (cả hai coi "tốt nhất" là `objective` nhỏ nhất). Khi mọi cá thể đã khả thi thì xếp theo `objective` cũng chính là luật Deb. Chạy thử geant mức nặng 2 seed: không sửa thì 5/20 sự kiện quá tải và bỏ 332 luồng-sự kiện (gap 33,7%); có sửa thì 20/20 khả thi, bỏ 4 (bằng MILP), gap 29,7%.
- Cá thể được xếp hạng theo `objective` của lời giải đã sửa. Chromosome đã gặp được lưu vào bộ nhớ đệm (khóa là gen trước khi sửa); gặp lại thì không sửa và không chấm lại (không tốn `self.score`).
- B3 **không đọc lời giải cũ** và cũng **không nhận đường cũ** trong danh sách ứng viên: B3 chỉ nhận danh sách Yen ∪ LP không có đường cũ (D32, D37, xem `PATH_REPRESENTATION.md`).

### 5.3 Quần thể đầu

Quần thể đầu gồm **1 cá thể từ B1 (tham lam)** và 99 cá thể ngẫu nhiên (`pop_size` = 100, đã chỉnh, `HYPERPARAMETERS.md` mục 5.2), và vì kết quả trả về là cá thể tốt nhất đã gặp nên B3 không tệ hơn B1. Mỗi gen ngẫu nhiên rút một **thứ hạng chi phí** theo phân phối hình học (`cheap_bias` = 0,5): đường rẻ nhất có xác suất 1/2, đường rẻ thứ hai 1/4, ...; thứ hạng vượt danh sách thì lấy đường đắt nhất. Rút theo thứ hạng chứ không theo vị trí trong danh sách, vì với WIR-GA đường cũ được chèn ở cuối danh sách dù rẻ hay đắt (với B3 danh sách đã xếp từ rẻ đến đắt nên hai cách như nhau). Lý do: đường rẻ thường là đường đúng; rút đều thì cá thể rất tệ.

### 5.4 Vòng lặp tiến hóa

Mỗi thế hệ (code: `src/algorithms/ga_base.py`, tham số: `configs/ga.yaml`):

1. **Giữ tinh hoa:** 2 cá thể có `objective` nhỏ nhất được chép nguyên sang thế hệ sau (`n_elite` = 2).
2. **Chọn cha mẹ (tournament):** với mỗi con, bốc ngẫu nhiên 3 cá thể, lấy cá thể tốt nhất làm cha; làm lại lần nữa để có mẹ (`tournament` = 3).
3. **Lai đều (uniform crossover):** với xác suất 0,9, mỗi gen của con lấy ngẫu nhiên từ cha hoặc mẹ; ngược lại con chép cha (`crossover_prob` = 0,9). Lai đều hợp với bài này vì gen của các luồng gần như độc lập.
4. **Đột biến:** mỗi gen đổi với xác suất `mutation_genes / K` (trung bình 2 gen mỗi con), giá trị mới rút thiên về đường rẻ như quần thể đầu, hoặc bỏ luồng với xác suất 0,02 (`mutation_drop_prob`).
5. **Sửa rồi chấm điểm** các con chưa gặp (tối đa 98) qua `self.score` (mục 5.2); con đã gặp lấy điểm từ bộ nhớ đệm, con chưa kịp chấm khi hết giờ bị coi là tệ nhất. Quần thể mới = 2 tinh hoa + 98 con.

**Điều kiện dừng:** chỉ một, là hết `time_limit` (trạng thái luôn là `time_limit`); GA luôn dùng hết ngân sách, như các thuật toán tìm kiếm khác (`DECISION_LOG.md` mục 47). Không có điều kiện dừng khi trì trệ hay khi hết cá thể mới. Lần chạy bị cắt theo giờ nên số thế hệ phụ thuộc tốc độ máy: cùng seed chỉ cho cùng kết quả đến số thế hệ đã đạt. **Quy tắc ân hạn:** cá thể đầu tiên (cá thể greedy) luôn được dựng, sửa và chấm dù việc đó tốn hơn `time_limit`, để lúc nào cũng có một lời giải trả về (giống MILP luôn chạy greedy trước); hết giờ sau bước này thì không sinh thêm cá thể nào. Bước này chỉ mất vài chục ms, nhỏ so với ngân sách 30 s. Các con số trên lấy từ bản GA cũ của nhóm (`DECISION_LOG.md` mục 6); `pop_size` và `mutation_genes` đã chỉnh 2026-11-24 (100 và 2, `DECISION_LOG.md` mục 58), các số còn lại cố định (`HYPERPARAMETERS.md` mục 5).

### 5.5 Ngân sách và kết quả

- **Ngân sách:** 30 giây (`time_limit`), mọi thuật toán dùng chung. Số lần chấm điểm chỉ ghi lại (`n_evals`), không giới hạn. Thời gian dựng tập đường không tính vào thời gian của thuật toán (ghi ở cột `path_set_time`).
- **Kết quả trả về:** cá thể tốt nhất đã gặp. Mọi lần chấm đều qua `self.score` nên lịch sử "tốt nhất theo thời gian" (anytime) được ghi lại.
- **Mỗi sự kiện chạy lại từ đầu** (quần thể đầu được dựng lại, không mang từ sự kiện trước sang).

### 5.6 Khác biệt với WIR-GA (để tránh nhầm)

Mọi thuật toán xuất phát từ **cùng một lời giải ban đầu S₀** (MILP, tính một lần cho mỗi mạng, `DATA_LAYOUT.md` B.6). Từ sự kiện 1 trở đi, mỗi lần giải GA dựng quần thể mới: **B3 dựng lại từ đầu** (1 cá thể B1 + ngẫu nhiên, bỏ qua lời giải cũ), **WIR-GA dựng quanh lời giải cũ đã sửa** (kiểu B2).

B3 và WIR-GA dùng **cùng** lớp `GeneticAlgorithm` (`src/algorithms/ga_base.py`): cùng mã hóa, bước sửa khả thi từng cá thể (D35), chọn lọc, lai, tham số và ngân sách (`time_limit`). WIR-GA khác B3 ở: (1) quần thể đầu (lời giải cũ đã sửa, bộ nhớ của sự kiện trước, các bản nhiễu của nó); (2) tập đường (D32): WIR-GA nhận thêm đường cũ còn hợp lệ, B3 chỉ có Yen ∪ LP; (3) hai cơ chế cải tiến của WIR-GA: đột biến tập trung vào luồng bị sự kiện làm hỏng và hàng xóm của chúng (I), và bước sửa ưu tiên đuổi luồng vừa đổi gen. Cả ba đều bật/tắt riêng được, và tắt hết (kèm `anchor: none`, `warm_start: false`, `impact_weight: [1, 1]`, `revert_prob: 0`, `prefer_changed: false`) thì WIR-GA là B3. Vì vậy phần nào của WIR-GA có ích được đọc từ ablation (`WIR_GA.md` mục 8), không phải từ giả định rằng chỉ có quần thể đầu khác nhau.

Mô tả đầy đủ WIR-GA (neo B2, đột biến theo tầng, bộ nhớ, ablation): `docs/methods/WIR_GA.md`.

**Điểm mạnh.** Có tính *anytime*: dừng lúc nào cũng có lời giải khả thi tốt nhất đến lúc đó. Thoát được cực trị địa phương tốt hơn tham lam, vì có thể dời nhiều luồng cùng lúc để nhường chỗ cho nhau.

**Điểm yếu.** Mỗi lần chấm điểm tốn $O(K)$, nên mạng lớn thì số lần chấm điểm làm được trong 30 s ít, cải thiện chậm (không gian tìm kiếm có tới $\prod_k (n_k+1)$ cá thể). Bắt đầu ngẫu nhiên nên churn rất cao.

---

## 6. B4: MILP biết lời giải cũ (Old-solution-aware MILP)

**Tại sao chọn.** Đây là **đối thủ mạnh nhất** của hướng đề xuất. WIR-GA dùng ý tưởng "xuất phát từ lời giải cũ"; B4 cho cách làm tương tự nhưng bằng tối ưu chính xác. Nếu WIR-GA không cạnh tranh nổi với B4 thì khó nói nó có giá trị. B4 cũng là baseline duy nhất có xét $\lambda \cdot$ churn **trong mô hình tối ưu** (tức là chủ động tránh đổi đường khi giải).

> **Lưu ý:** Câu trên chỉ nói về mô hình bên trong thuật toán. Khi chấm điểm, `evaluate` vẫn tính churn cho **mọi** thuật toán như nhau (kể cả B1, MILP, B3 không đọc lời giải cũ), nên so sánh `objective` vẫn công bằng. Khác biệt chỉ là B4 chủ động giảm churn lúc giải, còn các thuật toán giải từ đầu thì không (xem định nghĩa churn ở đầu file).

**Ý tưởng.** Cho MILP "nhớ" lời giải cũ và tối ưu toàn cục có phạt đổi đường.

- Giải MILP cho tất cả $K$ luồng, nhưng "thưởng" cho việc giữ đường cũ: nếu luồng $k$ chọn đúng đường cũ thì chi phí của lựa chọn đó giảm $\lambda$. Tương tự, luồng đã bị bỏ mà tiếp tục bị bỏ thì không tính là "đổi". Nhờ vậy mục tiêu của mô hình bằng đúng mục tiêu đánh giá, không cần thêm biến phụ.
- Khi $\lambda = 0$ (Pha 1), mô hình tối ưu của B4 giống MILP từ đầu ở mục 2, nhưng B4 vẫn khác ở hai chỗ: tập đường có thêm đường cũ (D32), và lời giải dự phòng là B2 thay vì greedy (D33). B4 có ý nghĩa riêng chủ yếu ở Pha 2 ($\lambda > 0$).

**Nghiệm xuất phát (MIP start).** Cần phân biệt: *lời giải cũ* (nghiệm của sự kiện trước, dùng để tính churn) và *nghiệm xuất phát* (một lời giải khả thi đưa cho bộ giải). Code chưa đưa nghiệm xuất phát cho HiGHS (`highspy`), nên làm cách khác: dựng trước nghiệm **B2**, chạy MILP, rồi chọn nghiệm tốt hơn theo luật Deb giữa MILP và B2. Do đó B4 **không bao giờ tệ hơn B2**, kể cả khi MILP hết giờ. Chọn B2 (không chọn B1 như MILP từ đầu) vì B5 và WIR-GA cũng xuất phát từ B2, và để B4 không bị yếu giả tạo khi hết giờ (D33).

**Điểm mạnh.** Kiểm soát churn tốt nhờ phạt $\lambda \cdot$ churn ngay trong mô hình: trong thí nghiệm chính churn thấp hơn hẳn MILP từ đầu (trung bình theo mạng 10,7% so với 15,4% số luồng), Gap gần bằng (24,5% so với 24,1%; trung vị 0,39% so với 0,01%).

**Điểm yếu.** Có lúc chậm: trong thí nghiệm chính mỗi sự kiện mất trung bình 1,8 s (95% số sự kiện dưới 9,2 s), 677/33.815 sự kiện hết 30 s; ở mạng lớn `brain` ($K$ = 14.311) lời giải khả thi đầu tiên mất trung vị 5,2 s. Không có tính anytime.

---

## 7. B5: Sửa xong rồi leo đồi (Repair + Local Search)

**Tại sao chọn.** Câu hỏi của đề tài là "sửa lời giải cũ rồi để GA cải thiện thêm có tốt hơn không". B2 chỉ sửa mà không cải thiện, B4 cải thiện rất mạnh nhưng bằng toán học chính xác (đắt). Còn thiếu một bước trung gian: **sửa rồi cải thiện bằng cách đơn giản, không phải tiến hóa**. Nếu thiếu mốc này thì có thể bị phản biện: "GA hơn B2 chỉ vì *bất kỳ* cách cải thiện nào cũng hơn B2, chưa chứng minh được tiến hóa có ích". B5 trả lời câu hỏi đó: nếu WIR-GA hơn B5 trong cùng ngân sách thì phần tiến hóa mới có giá trị thật.

**Ý tưởng.** Bắt đầu từ nghiệm của B2, rồi lặp lại việc thử "nhấc một luồng ra, đặt lại chỗ rẻ hơn" (kỹ thuật *rip-up-and-reroute*), như người xếp lại đồ trong vali để dồn được thêm chỗ.

**Cách hoạt động** (đã cài 2026-11-23, code `src/algorithms/repair_ls.py`, tên đăng ký `repair_ls`, tham số `configs/repair_ls.yaml`):

1. **Xuất phát:** nghiệm B2 (`keep_old` + `route_unrouted`), chấm qua `self.score`. Bước này luôn chạy dù vượt `time_limit` (quy tắc ân hạn, như cá thể đầu của GA), nên lúc nào cũng có lời giải trả về.
2. **Một vòng** thử lần lượt mọi luồng $k$ theo thứ tự `order` (mặc định `largest`: $d_k$ giảm dần, hòa thì theo chỉ số; `random`: xáo lại mỗi vòng bằng `self.rng`). Với luồng $k$ (kể cả luồng đang bị bỏ): gỡ nó khỏi đường hiện tại, rồi chọn trong các đường ứng viên **còn đủ chỗ** đường có $d_k \cdot c(P) + \lambda \cdot [P \ne \text{đường cũ của } k]$ nhỏ nhất. Đây là phần của mục tiêu phụ thuộc vào đường của riêng $k$, nên khi $\lambda > 0$ luồng có thể được đưa về đường cũ. Đường hiện tại thắng khi hòa, nên không đổi đường khi không có lợi. Đủ chỗ kiểm như greedy (tải $+ d_k \le u_e (1 - \texttt{fit\_tol})$), chỉ trên các cạnh mà đường hiện tại của $k$ chưa dùng. Không bao giờ chọn bỏ luồng, vì phạt $M$ lớn hơn chi phí mọi đường.
3. **Nhận hay hoàn:** nếu đường chọn được khác đường hiện tại thì lời giải thử được chấm qua `self.score`. Chỉ giữ nếu nó khả thi và `objective` **giảm hẳn** (giảm hơn `improve_tol` $= 10^{-9}$ tương đối), không thì hoàn lại. Giữ ngay khi có cải thiện (*first improvement*).
4. **Nhường chỗ** (`make_room: true`, thêm 2026-11-23): nếu $k$ đang bị bỏ và không đường ứng viên nào còn đủ chỗ, thử lần lượt các đường của $k$ từ rẻ đến đắt (bỏ qua đường mà riêng $k$ đã vượt sức chứa). Với mỗi đường: đặt $k$ vào, đuổi các luồng chắn đường khỏi cạnh quá tải (`evict_overloaded`, luật `evict_rule`, luôn đuổi luồng khác trước $k$), rồi xếp lại mọi luồng chưa có đường bằng greedy (`greedy_route`, như bước 3 của B2). Lời giải thử được chấm và giữ theo đúng luật ở bước 3; đường đầu tiên được giữ thì dừng thử cho $k$. Đây là bước "nhấc luồng chắn ra, xếp lại" mà bước 2 không làm được: luồng chắn có thể phải sang đường *đắt hơn*, nên nếu chỉ dời riêng nó thì mục tiêu tăng; gộp với việc xếp được $k$ (bớt phạt $M d_k$) thì mục tiêu giảm. `make_room: false` là bản chỉ dời một luồng (dùng để so sánh).
5. **Dừng:** khi cả một vòng không giữ được bước nào (trạng thái `local_optimum`), hoặc hết `time_limit` (`time_limit`).

Khác bản dự kiến: (1) bản dự kiến giữ thay đổi khi mục tiêu "không tệ hơn". Bản cài chỉ giữ khi mục tiêu giảm hẳn, vì hai lý do: thuật toán chắc chắn dừng (mỗi bước giữ lại làm mục tiêu giảm, mà số lời giải là hữu hạn), và không phát sinh churn vô ích giữa các đường cùng giá. (2) Có thêm bước nhường chỗ (bước 4), vì bản chỉ dời một luồng gần như không hơn B2 (`DECISION_LOG.md` mục 57). Mọi bước giữ lại đều khả thi, nên B5 không bao giờ quá tải. **Từ cùng một lời giải cũ, B5 không bao giờ tệ hơn B2** (có test). Qua cả chuỗi sự kiện thì B5 có thể tệ hơn B2 ở một vài sự kiện, vì mỗi thuật toán đi theo chuỗi lời giải cũ của riêng mình.

**Độ phức tạp.** Mỗi vòng thử $K$ luồng. Chọn đường cho một luồng tốn $O(n_k \cdot L)$ ($L$ là độ dài đường). Mỗi lần thử được chấm bằng `evaluate`, tốn $O(\sum_k |P_k|)$. Mỗi lần thử nhường chỗ (đuổi, xếp lại bằng greedy, chấm) tốn $O(K \log K + \sum_k n_k L)$, tối đa $n_k$ lần cho mỗi luồng đang bị bỏ. Một vòng tối đa $O(K \cdot \sum_k |P_k| + D \cdot n_{\max} (K \log K + \sum_k n_k L))$ với $D$ là số luồng đang bị bỏ. Số vòng bị chặn vì mục tiêu giảm hẳn sau mỗi bước giữ lại; thực tế chỉ vài vòng.

**Số đo thử** (lúc cài đặt, trước thí nghiệm chính; 2026-11-23; một seed, mức nặng, `time_limit` 5 s; mỗi thuật toán đi theo chuỗi lời giải cũ của riêng nó; tổng qua 10 sự kiện):

| Mạng, $\lambda$ | B2: Gap TB, bỏ luồng | B5: Gap TB, bỏ luồng, thời gian max | B4: Gap TB, bỏ luồng |
|---|---|---|---|
| geant, $\lambda = 0$ | 26,8%, 74 | 15,5%, 13, 1,0 s | 0,05%, 0 |
| germany50, $\lambda = 0$ | 88,4%, 400 | 52,3%, 147, 1,6 s | 0,05%, 0 |
| geant, $\lambda = \bar c$ | 42,3%, 74 | 30,9%, 3, 0,4 s | 15,3%, 0 |
| germany50, $\lambda = \bar c$ | 96,1%, 400 | 61,1%, 202, 2,7 s | 9,8%, 0 |

Bản chỉ dời một luồng (tương đương `make_room: false`, lần chạy thử trước đó trên cùng kịch bản) gần như trùng B2 (germany50, $\lambda = 0$: Gap 91,6%, bỏ 398 luồng; geant: 27,9%, 106). Mọi lượt B5 dừng ở `local_optimum`. Trên abilene cả ba thuật toán trùng nhau.

**Điểm mạnh.** Rẻ (thí nghiệm chính: trung vị 0,004 s, trung bình 0,57 s mỗi sự kiện; chỉ 99/33.815 sự kiện hết 30 s) và đơn giản; luôn khả thi; có tính anytime; không đổi đường của luồng khi việc đổi không có lợi; dùng đúng tập đường ứng viên và ngân sách như WIR-GA. Bớt được nhiều luồng bị bỏ của B2 (thí nghiệm chính: tỉ lệ khối lượng bị bỏ 1,4% so với 2,6%).

**Điểm yếu.** Vẫn kẹt ở cực trị địa phương: bước 2 chỉ dời một luồng, bước 4 chỉ xếp lại các luồng bị đuổi bằng greedy và chỉ được kích hoạt bởi luồng đang bị bỏ; vẫn còn xa B4 (thí nghiệm chính: Gap trung vị theo mạng 13,4% so với 0,39%). Với $\lambda = \bar c$, dời một luồng đang chạy hiếm khi bù được $\lambda$, nên phần cải thiện gần như chỉ đến từ bước 4. B5 thường dừng ở cực trị địa phương trước khi hết 30 s, nên không tận dụng hết ngân sách như GA. Kết quả phụ thuộc thứ tự thử luồng.

---

## Bảng so sánh tổng hợp

| | Cận LP | MILP từ đầu | B1 Greedy | B2 Repair | B3 GA từ đầu | B4 MILP biết lời giải cũ | B5 Repair + LS |
|---|---|---|---|---|---|---|---|
| Loại | Tối ưu nới lỏng (chia luồng) | Tối ưu chính xác | Heuristic | Heuristic sửa cục bộ | Tiến hóa | Tối ưu chính xác có nhớ | Heuristic cải thiện |
| Là lời giải dùng được | Không | Có | Có | Có | Có | Có | Có |
| Chất lượng mục tiêu | Sàn tuyệt đối | Rất cao | Thấp | Khá | Khá–Tốt | Rất cao (gần MILP) | Giữa B2 và B4 |
| Tốc độ mỗi sự kiện (trung bình, thí nghiệm chính) | vài phần mười giây (số đo thử) | 2,0 s | 0,002 s | 0,003 s | 30 s (hết ngân sách) | 1,8 s | 0,57 s |
| Churn | Không áp dụng | Cao | Cao | Thấp nhất | Cao | Thấp | Thấp |
| Anytime | Không | Không | Không | Không | **Có** | Không | **Có** |
| Dùng lời giải cũ | Không | Không | Không | Có (giữ đường sống) | Không | Có (giữ + phạt churn) | Có (xuất phát từ B2) |
| Vai trò | Thước đo gap | Mốc trần tĩnh | Mốc tối thiểu, nền cho cái khác | Mốc bóc tách | Đối chứng tiến hóa từ đầu | Đối thủ mạnh nhất | Đối chứng "cải thiện không tiến hóa" |

> **Bảng kết quả chính (D30, 2026-11-08):** B2, B3, MILP từ đầu, B4, B5, WIR-GA. **Phụ lục:** B1 greedy. Cận dưới LP chỉ dùng để tính Gap.

> Tốc độ, chất lượng và churn lấy từ thí nghiệm chính (mục dưới), trừ các ô ghi "số đo thử".

## Kết quả thí nghiệm chính

68 mạng test × 3 mức sự kiện × 20 seed, $\lambda = 1\times\bar c$, 30 s mỗi sự kiện (33.815 sự kiện mỗi thuật toán). Số tính từ mọi lượt chạy trong `results/main/` theo luật gộp của `configs/stats.yaml` (bản `milp`/`milp_old` chạy lại thay bản cũ, bỏ 8 CSV hỏng); bảng đầy đủ ở `results/main/analysis_20261223_000920/summary/`; tính lại bằng `uv run python scripts/analyze_results.py --experiment main`. Không thiếu kịch bản nào.

| | B1 (phụ lục) | B2 | B5 | MILP từ đầu | B4 | B3 | WIR-GA |
|---|---|---|---|---|---|---|---|
| Gap, trung bình theo mạng (%) | 106,0 | 70,0 | 44,9 | 24,1 | 24,5 | 31,2 | 28,6 |
| Gap, trung vị theo mạng (%) | 28,48 | 27,15 | 13,43 | 0,01 | 0,39 | 1,50 | 1,52 |
| Churn, trung bình theo mạng (% số luồng) | 16,2 | 10,2 | 10,6 | 15,4 | 10,7 | 16,1 | 10,7 |
| FFR, theo sự kiện (%) | 50,8 | 59,0 | 71,0 | 96,4 | 95,9 | 88,5 | 90,0 |
| Thời gian chạy trung bình (s) | 0,002 | 0,003 | 0,57 | 1,97 | 1,82 | 30,0 | 30,0 |

"Trung bình/trung vị theo mạng": mỗi mạng một số (trung bình sự kiện, rồi seed, rồi 3 mức), mạng nào cũng nặng bằng nhau. FFR tính trên mọi sự kiện gộp lại. B1 không nằm trong các kiểm định dưới đây.

Kiểm định (Friedman rồi Wilcoxon ghép theo 68 mạng, hiệu chỉnh Holm, $\alpha = 0{,}05$), WIR-GA so với từng baseline:

- **Gap:** WIR-GA thấp hơn B2 và B5; **cao hơn** MILP và B4; không khác B3 có ý nghĩa (p sau Holm 0,097).
- **Churn:** WIR-GA thấp hơn B3 và MILP; cao hơn B2 một chút; không khác B4, B5 có ý nghĩa.
- **$T_{\text{feas}}$:** WIR-GA nhanh hơn B2, B3, B5; không khác MILP, B4 có ý nghĩa. ($T_{\text{feas}}$ tính tới lời giải không bỏ luồng nào; không đạt thì tính bằng 30 s, nên B2, B5 bị tính nặng ở các sự kiện phải bỏ luồng.)

---

## Ghi chú: ablation (không phải baseline)

Ablation là việc **tự tắt một bộ phận của thuật toán đề xuất (WIR-GA)** để xem bộ phận đó có ích không. Đã chạy hai lần: 8 biến thể trên 11 mạng độ nhạy, rồi 5 biến thể trên 42 mạng test (bảng và kết quả ở `WIR_GA.md` mục 8). Ví dụ:

- WIR-GA **bỏ neo** (`no_anchor`: lời giải đã sửa kiểu B2 không được đưa vào quần thể) — kiểm tra neo có ích không.
- WIR-GA tắt hết (`b3_like`, tức B3 trong tập đường có đường cũ) — kiểm tra việc dùng lời giải cũ có ích không.

Khác nhau cơ bản: *baseline* là đối thủ bên ngoài (B1–B5), còn *ablation* là các phiên bản "thiếu một phần" của chính WIR-GA.
