# Các thuật toán đối chuẩn (baseline)

Tài liệu này giải thích, bằng ngôn ngữ đơn giản, từng thuật toán dùng làm mốc so sánh cho đề tài *định tuyến luồng dữ liệu trên mạng relay UAV khi mạng thay đổi*. Mỗi thuật toán là một mục; đầu mỗi mục là **lý do chọn**. Tài liệu chỉ nói về ý tưởng, không nói về code.

**Bức tranh chung.** Mạng gồm các UAV (nút) nối với nhau bằng các link (cạnh). Có $K$ luồng dữ liệu; mỗi luồng cần đi từ một UAV nguồn đến một UAV đích, và **phải đi trọn vẹn trên một đường duy nhất** (không được chia nhỏ). Sau mỗi sự kiện (đứt link, link nghẽn, một UAV tắt), ta phải tìm lại đường cho các luồng thật nhanh.

**Ký hiệu dùng chung** (giống như tên các "con số" trong bài toán):

- $d_k$: lượng dữ liệu của luồng $k$ (luồng "to" hay "nhỏ").
- $u_e$: sức chứa của link $e$ (tối đa chở được bao nhiêu). Nếu tổng $d_k$ của các luồng đi qua $e$ vượt $u_e$ thì link bị **quá tải**.
- $c_e$: giá để chở một đơn vị dữ liệu qua link $e$ (link dài thì đắt hơn). Chi phí một luồng = $d_k \times$ (tổng giá các link trên đường của nó).
- **Bỏ luồng**: nếu không tìm được đường thì bỏ luồng, nhưng bị phạt rất nặng (hệ số $M$ lớn) nên thuật toán chỉ bỏ khi bất khả kháng.
- **Churn**: số luồng bị đổi đường so với lần trước. Mục tiêu cuối cùng là: *chi phí + $\lambda \times$ churn*. $\lambda$ là "mức ngại đổi đường"; Pha 1 đặt $\lambda = 0$ (không ngại).
- **Tập đường ứng viên**: để so sánh công bằng, mọi thuật toán chỉ được chọn đường trong cùng một danh sách. Với mỗi luồng, danh sách gồm $K_{\text{path}}$ đường đi đơn rẻ nhất (hiện đặt 10, chỉnh trong `configs/candidates.yaml`), cộng thêm đường cũ nếu nó vẫn còn dùng được.

Hai ghi chú chung: (1) các con số thời gian và nhận xét "mạnh/yếu" dưới đây là số đo thử một seed (xem `DECISION_LOG.md`), chưa phải kết quả 20–30 seed có kiểm định thống kê; (2) **khả thi** nghĩa là mọi đường nối đúng nguồn–đích qua các link còn sống và không link nào quá tải.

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
- Cực tiểu: tổng chi phí các đường được chọn, cộng $M \times$ (lượng dữ liệu bị bỏ).
- Mỗi luồng chọn đúng một đường hoặc bị bỏ: $\sum_i x_{k,i} + y_k = 1$.
- Mỗi link: tổng dữ liệu các luồng đi qua $\le u_e$ (ràng buộc cứng, chừa một biên sai số rất nhỏ). Nên lời giải **không bao giờ quá tải**.
- **Lời giải khởi đầu (2026-11-05):** chạy greedy (mục 3, vài mili giây) trước, rồi giải MILP; trả lời giải **tốt hơn** giữa hai cái (luật Deb: khả thi trước, rồi `objective`). Đây là cách bắt chước "MIP start" (đưa sẵn cho solver một lời giải heuristic, như Gurobi hay `highspy` hỗ trợ) vì `scipy.milp` không có tính năng này. Nhờ vậy MILP **không bao giờ tệ hơn greedy**, kể cả khi hết giờ. `meta["picked"]` ghi bên nào thắng.
- Solver giải bằng nhánh cận (branch-and-bound). Nếu hết giờ mà chưa có nghiệm nguyên, trả nghiệm greedy.
- Mỗi lần có sự kiện thì giải lại từ đầu, không nhìn lời giải cũ.

**Điểm mạnh.** Chất lượng rất cao: cách cận LP chỉ từ 0% đến vài % ở tải vừa (số đo thử). Luôn khả thi.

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

**Điểm yếu.** Thiển cận: luồng xếp trước chiếm chỗ rẻ mà không nghĩ đến luồng sau, nên khi mạng đông thì bỏ nhiều luồng hơn cần thiết. Tính lại từ đầu nên churn cao.

---

## 4. B2: Chỉ sửa cục bộ (Repair-only)

**Tại sao chọn.** Đây là cách mà ý tưởng "dùng lại lời giải cũ" trông đơn giản nhất: giữ mọi thứ còn tốt, chỉ vá chỗ hỏng. Nó là **mốc bóc tách**: nếu thuật toán đề xuất (WIR-GA) hơn B2 thì phần hơn đến từ bước *cải thiện thêm* chứ không phải từ việc "có dùng lời giải cũ". Nó cũng có churn nhỏ nhất có thể, là mốc cho đại lượng churn.

**Ý tưởng.** Như sửa đường: chỉ vá ổ gà, không làm lại cả con đường.

**Cách hoạt động** (3 bước):

1. **Lọc:** kiểm tra từng đường cũ trên mạng mới; đường nào đi qua link đứt hoặc UAV đã tắt thì đánh dấu hỏng, các luồng còn lại tạm giữ nguyên.
2. **Giải tỏa quá tải:** link nào bị giảm sức chứa mà đang chở quá mức thì đuổi bớt luồng (mặc định đuổi luồng to nhất trước, để đuổi ít luồng nhất) cho đến khi hết quá tải.
3. **Vá:** gom các luồng chưa có đường (hỏng, bị đuổi, hoặc đã bị bỏ từ trước) và xếp lại bằng cách tham lam (như B1), nhưng chỉ trên phần sức chứa còn trống sau khi trừ các luồng được giữ.

**Điểm mạnh.** Cực nhanh vì chỉ xử lý một ít luồng. Churn thấp nhất (chỉ luồng bắt buộc mới đổi). Luôn khả thi.

**Điểm yếu.** Bị "khóa" vào đường cũ: không tối ưu lại các luồng không hỏng, và không chịu dời một luồng đang ổn để nhường chỗ cho luồng bị mất đường, nên đôi khi phải bỏ luồng mà đáng lẽ không cần.

---

## 5. B3: Thuật toán di truyền từ đầu (From-scratch GA)

**Tại sao chọn.** Đề tài thuộc môn Tính toán tiến hóa, và hướng đề xuất (WIR-GA) cũng là một GA. B3 là GA "nguyên bản" không dùng lời giải cũ, để trả lời trực tiếp câu hỏi: *một GA tìm kiếm toàn cục từ đầu có đủ tốt không, hay thật sự cần xuất phát từ lời giải cũ?*

**Ý tưởng.** Bắt chước chọn lọc tự nhiên: giữ một nhóm lời giải (quần thể), cho chúng "lai" với nhau và "đột biến", giữ lại cái tốt, lặp qua nhiều thế hệ.

**Cách hoạt động.**

- **Mã hóa:** một cá thể là danh sách $K$ số nguyên; số thứ $k$ cho biết luồng $k$ chọn đường ứng viên nào (hoặc một giá trị đặc biệt nghĩa là bỏ luồng).
- **So sánh hai cá thể (luật Deb):** cá thể khả thi luôn thắng cá thể không khả thi; cùng loại thì cá thể có mục tiêu thấp hơn thắng.
- **Quần thể đầu:** các cá thể ngẫu nhiên nhưng thiên về đường rẻ, cộng với một cá thể lấy từ B1.
- **Mỗi thế hệ:** chọn cha mẹ bằng đấu loại nhỏ (tournament), lai ghép đều với xác suất 0,9, đột biến vài gen mỗi cá thể (chọn lại đường thiên về rẻ, hoặc bỏ luồng), giữ lại 2 cá thể tốt nhất (elitism).
- **Bộ nhớ đệm:** cá thể đã chấm điểm rồi thì không chấm lại, để tiết kiệm ngân sách.
- **Ngân sách:** giới hạn số lần chấm điểm (hiện 5000) và thời gian (30 giây), dùng chung với các GA khác để so sánh công bằng.

**Điểm mạnh.** Có tính *anytime*: dừng lúc nào cũng có lời giải khả thi tốt nhất đến lúc đó. Thoát được cực trị địa phương tốt hơn tham lam.

**Điểm yếu.** Mỗi lần chấm điểm tốn $O(K)$, nên mạng lớn thì ngân sách 5000 lần là ít, cải thiện chậm. Bắt đầu ngẫu nhiên nên churn rất cao.

---

## 6. B4: MILP biết lời giải cũ (Old-solution-aware MILP)

**Tại sao chọn.** Đây là **đối thủ mạnh nhất** của hướng đề xuất. WIR-GA dùng ý tưởng "xuất phát từ lời giải cũ"; B4 cho cách làm tương tự nhưng bằng tối ưu chính xác. Nếu WIR-GA không cạnh tranh nổi với B4 thì khó nói nó có giá trị. B4 cũng là baseline duy nhất có xét $\lambda \cdot$ churn trong mô hình.

**Ý tưởng.** Cho MILP "nhớ" lời giải cũ, theo hai cách (hai chế độ).

**Chế độ `fix` (cố định và sửa tối ưu).**

- Giống bước 1–2 của B2: giữ các đường cũ còn dùng được và đủ sức chứa, ghi nhận phần tải đã chiếm.
- Chỉ dùng MILP (như mục 2) cho các luồng **chưa có đường**, trên phần sức chứa còn lại.
- Bài toán nhỏ nên rất nhanh, churn nhỏ. Khác B2 ở chỗ xếp các luồng thiếu đường *tối ưu* chứ không tham lam.

> **Cập nhật 2026-11-08:** chế độ `fix` vẫn còn trong code nhưng **không chạy trong thí nghiệm** (`DECISION_LOG.md` mục 30): nó chỉ khác B2 ở chỗ xếp luồng mất đường bằng MILP thay vì tham lam, và vai trò đã được B2, B5 và B4 `churn` bao. Khi nói "B4" trong bài báo là nói chế độ `churn`.

**Chế độ `churn` (tối ưu toàn cục có phạt đổi đường).**

- Giải MILP cho tất cả $K$ luồng, nhưng "thưởng" cho việc giữ đường cũ: nếu luồng $k$ chọn đúng đường cũ thì chi phí của lựa chọn đó giảm $\lambda$. Tương tự, luồng đã bị bỏ mà tiếp tục bị bỏ thì không tính là "đổi". Nhờ vậy mục tiêu của mô hình bằng đúng mục tiêu đánh giá, không cần thêm biến phụ.
- Khi $\lambda = 0$ (Pha 1), chế độ này trùng hoàn toàn với MILP từ đầu ở mục 2; nó chỉ có ý nghĩa riêng ở Pha 2 ($\lambda > 0$).

**Khởi động ấm (warm-start).** Thư viện hiện dùng không nạp được nghiệm xuất phát trực tiếp, nên làm cách khác: tính trước nghiệm B2, chạy MILP, rồi chọn nghiệm tốt hơn theo luật Deb trong hai nghiệm (MILP hoặc B2). Do đó B4 **không bao giờ tệ hơn B2**, kể cả khi MILP hết giờ.

**Điểm mạnh.** Kỳ vọng cho mục tiêu (chi phí + churn) tốt nhất trong các baseline; kiểm soát churn tốt (số đo thử: `fix` rất ít, `churn` cân bằng). Chưa kiểm chứng bằng nhiều seed.

**Điểm yếu.** Chế độ `churn` chậm khi mạng suy yếu nặng (số đo thử tới khoảng 5 giây). Không có tính anytime.

---

## 7. B5: Sửa xong rồi leo đồi (Repair + Local Search) — *mới thêm, chưa cài đặt*

**Tại sao chọn.** Câu hỏi của đề tài là "sửa lời giải cũ rồi để GA cải thiện thêm có tốt hơn không". B2 chỉ sửa mà không cải thiện, B4 cải thiện rất mạnh nhưng bằng toán học chính xác (đắt). Còn thiếu một bước trung gian: **sửa rồi cải thiện bằng cách đơn giản, không phải tiến hóa**. Nếu thiếu mốc này thì có thể bị phản biện: "GA hơn B2 chỉ vì *bất kỳ* cách cải thiện nào cũng hơn B2, chưa chứng minh được tiến hóa có ích". B5 trả lời câu hỏi đó: nếu WIR-GA hơn B5 trong cùng ngân sách thì phần tiến hóa mới có giá trị thật.

**Ý tưởng.** Bắt đầu từ nghiệm của B2, rồi lặp lại việc thử "nhấc một luồng ra, đặt lại chỗ rẻ hơn" (kỹ thuật *rip-up-and-reroute*), như người xếp lại đồ trong vali để dồn được thêm chỗ.

**Cách hoạt động** (thiết kế dự kiến, chi tiết sẽ chốt khi cài):

1. Lấy nghiệm của B2 làm điểm xuất phát.
2. Lặp: chọn một luồng (kể cả luồng đang bị bỏ), gỡ nó khỏi đường hiện tại, rồi đặt lại vào đường ứng viên tốt nhất còn đủ chỗ. Nếu mục tiêu không tệ hơn (có tính $\lambda \cdot$ churn) thì giữ thay đổi; ngược lại hoàn lại.
3. Dừng khi một vòng không còn cải thiện, hoặc hết ngân sách (số lần chấm điểm hoặc thời gian).

Dùng đúng tập đường ứng viên và đúng ngân sách như WIR-GA. Phần lớn có sẵn: `keep_old` và `route_unrouted` (bước sửa của B2), `greedy_route(order=..., base=...)` (đặt lại một luồng) và hàm `evaluate` chung.

**Điểm mạnh (dự kiến).** Rất rẻ và đơn giản; luôn khả thi nếu chỉ chấp nhận thay đổi khả thi; có tính anytime; không thay đổi đường cho luồng mà việc đổi không có lợi.

**Điểm yếu (dự kiến).** Dễ kẹt ở cực trị địa phương (chỉ dời một luồng mỗi lần); kết quả phụ thuộc thứ tự thử luồng.

---

## Bảng so sánh tổng hợp

| | Cận LP | MILP từ đầu | B1 Greedy | B2 Repair | B3 GA từ đầu | B4 MILP biết lời giải cũ | B5 Repair + LS (dự kiến) |
|---|---|---|---|---|---|---|---|
| Loại | Tối ưu nới lỏng (chia luồng) | Tối ưu chính xác | Heuristic | Heuristic sửa cục bộ | Tiến hóa | Tối ưu chính xác có nhớ | Heuristic cải thiện |
| Là lời giải dùng được | Không | Có | Có | Có | Có | Có | Có |
| Chất lượng mục tiêu | Sàn tuyệt đối | Rất cao | Thấp | Khá | Khá–Tốt | Kỳ vọng tốt nhất (chưa kiểm chứng) | Kỳ vọng khá–tốt |
| Tốc độ (số đo thử, 1 seed) | ~0,3 s | 1–30 s | ≤ 0,02 s | ≤ 0,04 s | 5–30 s | `fix` nhanh, `churn` đến vài giây | Nhanh |
| Churn | Không áp dụng | Rất cao | Cực cao | Thấp nhất | Rất cao | Rất thấp (`fix`) / thấp (`churn`) | Thấp |
| Anytime | Không | Không | Không | Không | **Có** | Không | **Có** |
| Dùng lời giải cũ | Không | Không | Không | Có (giữ đường sống) | Không | Có (giữ + phạt churn) | Có (xuất phát từ B2) |
| Vai trò | Thước đo gap | Mốc trần tĩnh | Mốc tối thiểu, nền cho cái khác | Mốc bóc tách | Đối chứng tiến hóa từ đầu | Đối thủ mạnh nhất | Đối chứng "cải thiện không tiến hóa" |

> **Bảng kết quả chính (D30, 2026-11-08):** B2, B3, MILP từ đầu, B4 `churn`, B5, WIR-GA. **Phụ lục:** B1 greedy. Cận dưới LP chỉ dùng để tính Gap. B4 `fix` không chạy.

> Các con số trong bảng lấy từ số đo thử một seed trên vài mạng SNDlib (`DECISION_LOG.md` mục 4, 9, 10), chưa phải kết quả 20–30 seed. Các chữ "kỳ vọng", "dự kiến" cần được kiểm chứng ở giai đoạn thí nghiệm chính thức.

---

## Ghi chú: ablation (không phải baseline)

Ablation là việc **tự tắt một bộ phận của thuật toán đề xuất (WIR-GA)** để xem bộ phận đó có ích không. Dự kiến gồm:

- WIR-GA **bỏ bước sửa** (GA xuất phát từ lời giải cũ nhưng chưa vá chỗ hỏng) — kiểm tra bước sửa có ích không.
- WIR-GA so với B3 (cùng GA nhưng không dùng lời giải cũ) — kiểm tra việc dùng lời giải cũ có ích không.

Khác nhau cơ bản: *baseline* là đối thủ bên ngoài (B1–B5), còn *ablation* là các phiên bản "thiếu một phần" của chính WIR-GA.
