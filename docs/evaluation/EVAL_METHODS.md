# Tiêu chí đánh giá thuật toán

Tài liệu trả lời hai câu hỏi:

1. Mỗi tiêu chí thầy yêu cầu (objective, runtime, robustness, feasibility, scalability, sensitivity) được đánh giá bằng độ đo nào?
2. Độ đo đó hoạt động thế nào, tức là nó tính ra sao và con số nói lên điều gì?

Mọi đại lượng gốc (cost, overload, số luồng bị bỏ, churn, feasible) đều lấy từ hàm `evaluate` trong `src/core/evaluate.py`; tài liệu này chỉ nói cách **tổng hợp** chúng.

## 0. Bối cảnh đo

- Một **kịch bản** gồm mạng ban đầu $G_0$ và tối đa 10 sự kiện; sau sự kiện $t$ ta có mạng $G_t$.
- Sau mỗi sự kiện, thuật toán được gọi một lần và trả về lời giải $S_t$ (mỗi luồng một đường, hoặc bị bỏ). Đây là **một lượt đo**.
- Mỗi kịch bản chạy với 20–30 seed khác nhau. Mọi thuật toán chạy trên **cùng** các kịch bản và cùng ngân sách (thời gian hoặc số lần gọi fitness).

Cách gộp: tính độ đo ở từng sự kiện, lấy trung bình trên các sự kiện của một kịch bản, rồi tổng hợp qua các seed.

## 1. Objective: chất lượng lời giải

**Câu hỏi:** lời giải tốn kém đến đâu so với mức tốt nhất có thể?

**Độ đo chính: Gap so với cận dưới LP**

$$
\mathrm{Gap}_t\,(\%) = 100 \cdot \frac{F_t - LB_t}{LB_t}
$$

- $F_t$: mục tiêu của lời giải tại sự kiện $t$ = chi phí định tuyến + phạt luồng bị bỏ + phạt quá tải (lấy `objective` của `evaluate` với $\lambda = 0$; lời giải hợp lệ thì phạt quá tải bằng 0).
- $LB_t$: giá trị tối ưu của LP cho phép tách luồng trên $G_t$ (lưu sẵn trong file kịch bản, `lp_bounds[t]`).

**Cách hoạt động.** Bài toán thật bắt mỗi luồng đi trọn trên một đường. LP được phép chia luồng ra nhiều đường, tức là có nhiều lựa chọn hơn, nên chi phí của nó **không bao giờ cao hơn** lời giải thật. Vì thế $LB_t$ là "sàn": không thuật toán nào xuống dưới được. Gap cho biết lời giải còn cách sàn bao xa.

> Ví dụ: $LB_t = 100$, thuật toán đạt $F_t = 103$ thì Gap $= 3\%$. Gap $= 0\%$ nghĩa là chắc chắn tối ưu. Gap lớn chưa chắc là thuật toán kém, vì tối ưu thật có thể nằm trên sàn một khoảng.

Báo cáo: **Mean Gap** (trung bình qua sự kiện rồi qua seed). Gap không chứa churn vì LP không có khái niệm đổi đường; churn đo riêng ở mục 3.

## 2. Runtime: thời gian tính

**Câu hỏi:** sau một sự kiện, bao lâu thì có lại lời giải dùng được?

**Độ đo chính:**

- $T_{\text{feas}}$: thời gian từ lúc gọi thuật toán đến khi có lời giải **khả thi** đầu tiên (định nghĩa ở mục 4).
- **Tỉ lệ đạt (%)**: phần trăm lượt đo có $T_{\text{feas}}$ trong giới hạn thời gian.
- **Median $T_{\text{feas}}$ (giây)**: trung vị trên các lượt đạt.

Phụ: $T_{1\%}$ là thời gian đến khi Gap $\le 1\%$, đo tốc độ đạt chất lượng cao.

**Cách hoạt động.** Thuật toán tiến hóa là thuật toán *anytime*: nó luôn có một lời giải tốt nhất hiện tại và cải thiện dần. Muốn đo $T_{\text{feas}}$ thì mỗi lần lời giải tốt nhất thay đổi, ghi lại (thời gian, mục tiêu, khả thi hay không), rồi đọc ra thời điểm đầu tiên đạt điều kiện.

Phải báo cáo **hai** con số vì một con số dễ gây hiểu lầm:

> Ví dụ: 30 lượt. Thuật toán A đạt 30/30, median 2 s. Thuật toán B đạt 10/30, median 0,5 s trên 10 lượt đạt. Nếu chỉ nhìn thời gian, B trông nhanh hơn; thật ra B thất bại 2/3 số lần. Lượt không đạt ghi `NR` và vẫn tính vào mẫu số của tỉ lệ đạt.

Dùng trung vị thay cho trung bình vì một vài lượt rất chậm sẽ kéo trung bình lệch đi.

Thời gian tính cả phần chuẩn bị riêng của thuật toán sau sự kiện (ví dụ dựng mô hình MILP). **Không** tính thời gian cập nhật tập đường Yen (dùng chung cho mọi thuật toán, D21) và không tính thời gian giải LP cận dưới (đã có sẵn trong file kịch bản). Thời gian cập nhật tập đường được ghi riêng ở cột `path_set_time` (D24).

## 3. Robustness: độ bền vững

**Câu hỏi:** kết quả có ổn định qua nhiều kịch bản và loại sự kiện khác nhau không, và đường đi có bị xáo trộn nhiều không?

**Độ đo chính:**

| Khía cạnh | Độ đo | Tính thế nào |
|---|---|---|
| Ổn định chất lượng | **SD của Gap** qua các seed, và **P90 Gap** | P90 = giá trị mà 90% lượt đo có Gap thấp hơn |
| Ổn định đường đi | **Churn rate (%)** | $100 \cdot \text{churn}_t / K$, với churn là số luồng đổi đường so với lời giải trước |

**Cách hoạt động.**

- **SD và P90** nhìn vào **trường hợp xấu**, không chỉ trung bình.

  > Ví dụ: A và B cùng Mean Gap $= 2\%$. A luôn 2%; B một nửa số lần 0%, nửa còn lại 4%. SD của A là 0 còn của B lớn hơn, và P90 của B là 4%. A bền vững hơn dù trung bình bằng nhau.

- **Churn** đo mức xáo trộn: mỗi lần đổi đường, dữ liệu của luồng đó phải chuyển sang UAV khác, nên đổi càng ít càng tốt. Nhưng có những luồng **buộc** phải đổi vì đường cũ đi qua link hoặc UAV vừa hỏng. Vì vậy tách:
  - churn **bắt buộc** = số luồng có đường cũ bị hỏng;
  - churn **tự nguyện** = churn − churn bắt buộc.

  > Ví dụ: $K = 100$ luồng, sự kiện làm hỏng đường của 10 luồng, thuật toán đổi đường 25 luồng. Churn rate $= 25\%$, trong đó 10 bắt buộc và 15 tự nguyện. Thuật toán sửa cục bộ lý tưởng có churn tự nguyện gần 0.

Kết quả nên tách theo loại sự kiện (đứt link, nghẽn, UAV tự ngắt) và theo mức nhẹ / vừa / nặng, để thấy thuật toán yếu ở loại nào.

## 4. Feasibility: tính khả thi

**Câu hỏi:** lời giải có thỏa ràng buộc của mạng và có chở hết lưu lượng không?

Một lời giải **khả thi đầy đủ** khi cả ba điều kiện đúng:

1. Mỗi đường đi đúng từ nguồn tới đích, là đường đơn, chỉ dùng link và UAV còn sống (`n_invalid = 0`).
2. Không link nào vượt dung lượng (`overload = 0`).
3. Không luồng nào bị bỏ (`n_dropped = 0`).

**Độ đo chính: FFR (Full Feasibility Rate)**

$$
\mathrm{FFR}\,(\%) = 100 \cdot \frac{\text{số lượt đo thỏa cả 3 điều kiện}}{\text{tổng số lượt đo}}
$$

Phụ: **FR** (chỉ điều kiện 1 và 2, đúng như `feasible` của `evaluate`) và **lưu lượng bị bỏ (%)**.

**Cách hoạt động.** `evaluate` cho phép bỏ luồng (chịu phạt rất nặng) mà vẫn gọi lời giải là `feasible`. Nếu chỉ dùng FR thì một thuật toán bỏ hết mọi luồng vẫn đạt FR 100%. FFR chặn kẽ hở đó.

> Ví dụ: 30 lượt đo. 28 lượt không quá tải và không có đường sai, nhưng 3 trong số đó phải bỏ luồng. FR $= 28/30 = 93\%$, FFR $= 25/30 = 83\%$.

`overload` cho biết vi phạm **bao nhiêu** chứ không chỉ có hay không: tổng phần tải vượt dung lượng trên mọi link. Lời giải cuối cùng phải có overload bằng 0.

## 5. Scalability: khả năng mở rộng

**Câu hỏi:** mạng và số luồng lớn lên thì thời gian tăng nhanh thế nào, chất lượng có giữ được không?

**Độ đo chính:** đồ thị **median $T_{\text{feas}}$ theo số luồng $K$** trên trục log–log, kèm FFR và tỉ lệ `NR` của từng mạng. Từ đồ thị tính **số mũ thực nghiệm** $b$:

$$
\log T = a + b \log K
$$

**Cách hoạt động.** Chạy cùng thuật toán trên một dãy mạng từ nhỏ đến lớn (ví dụ SNDlib: `polska` $K = 66$, `geant` $K = 462$, `germany50` $K = 662$, `ta2` $K = 1869$). Nếu $T \approx c \cdot K^b$ thì trên trục log–log đây là một đường thẳng có độ dốc $b$.

> Ví dụ: $K$ tăng gấp đôi mà thời gian tăng gấp 4 thì $b = 2$ (bậc hai). $b \approx 1$ là tăng tuyến tính, tốt. $b$ đo được nên khớp với độ phức tạp lý thuyết viết trong báo cáo.

Phải xem cùng FFR và `NR`: thuật toán chạy nhanh trên mạng lớn nhưng thường không tìm được lời giải khả thi thì không được coi là mở rộng tốt.

## 6. Sensitivity: độ nhạy với tham số

**Câu hỏi:** đổi một tham số thì kết quả thay đổi nhiều hay ít?

**Cách làm: One-Factor-at-a-Time (OFAT).** Giữ mọi tham số ở mức chính, mỗi lần chỉ đổi **một** tham số, chạy lại trên cùng bộ seed.

| Tham số | Các mức |
|---|---|
| Mức tải $\rho$ | $0{,}4$ (chính) / $0{,}6$ / $0{,}8$ |
| Mức sự kiện | nhẹ / vừa / nặng |
| Trọng số churn $\lambda$ | ví dụ $0$ / $0{,}1$ / $0{,}5$ / $1$ / $2$ lần chi phí trung bình một luồng |
| Tham số thuật toán | kích thước quần thể, số đường ứng viên mỗi luồng, ngân sách thời gian... |

**Độ đo chính:**

$$
\Delta\mathrm{Gap} = \text{Mean Gap}_{\text{mức mới}} - \text{Mean Gap}_{\text{mức chính}}
$$

tính bằng **điểm phần trăm**. Phụ: $\Delta$FFR, $\Delta T_{\text{feas}}$, $\Delta$churn tùy tham số.

**Cách hoạt động.** Vẽ độ đo theo từng mức của tham số. Đường càng phẳng thì thuật toán càng ít nhạy với tham số đó, tức là không cần tinh chỉnh kỹ.

> Ví dụ: Gap 1% ở $\rho = 0{,}4$ lên 3% ở $\rho = 0{,}8$ thì $\Delta\mathrm{Gap} = +2$ điểm phần trăm (không phải "+200%").

Riêng $\lambda$ cố ý đánh đổi chi phí lấy ít churn, nên vẽ **đường cost–churn** (mỗi $\lambda$ một điểm) thay vì chỉ nhìn $\Delta$Gap.

## 7. Tóm tắt

| Tiêu chí | Độ đo chính | Hướng tốt | Ý nghĩa ngắn |
|---|---|---|---|
| Objective | Mean Gap (%) | ↓ | Cách cận dưới LP bao xa |
| Runtime | Tỉ lệ đạt + median $T_{\text{feas}}$ | ↑ / ↓ | Bao lâu có lại lời giải dùng được, và có thường thất bại không |
| Robustness | SD Gap, P90 Gap; churn rate | ↓ | Ổn định qua kịch bản; ít xáo trộn đường |
| Feasibility | FFR (%) | ↑ | Hợp lệ, không quá tải, không bỏ luồng |
| Scalability | $T_{\text{feas}}$ theo $K$ (số mũ $b$) + FFR | $b$ nhỏ | Mạng lớn hơn thì chậm đi bao nhiêu |
| Sensitivity | $\Delta$Gap | gần 0 | Kết quả có phụ thuộc mạnh vào tham số không |

Không đánh giá một thuật toán chỉ bằng một con số: Gap thấp nhưng FFR thấp, hoặc nhanh nhưng hay `NR`, đều chưa phải là tốt.
