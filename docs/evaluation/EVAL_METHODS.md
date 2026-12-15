# Tiêu chí đánh giá thuật toán

Tài liệu trả lời hai câu hỏi:

1. Mỗi tiêu chí thầy yêu cầu (objective, runtime, robustness, feasibility, scalability, sensitivity) được đánh giá bằng độ đo nào?
2. Độ đo đó hoạt động thế nào, tức là nó tính ra sao và con số nói lên điều gì?

Mọi đại lượng gốc (cost, overload, số luồng bị bỏ, churn, feasible) đều lấy từ hàm `evaluate` trong `src/core/evaluate.py`; tài liệu này chỉ nói cách **tổng hợp** chúng.

## 0. Bối cảnh đo

- Một **kịch bản** gồm mạng ban đầu $G_0$ và tối đa 10 sự kiện; sau sự kiện $t$ ta có mạng $G_t$.
- Sau mỗi sự kiện, thuật toán được gọi một lần và trả về lời giải $S_t$ (mỗi luồng một đường, hoặc bị bỏ). Đây là **một lượt đo**.
- $K$ là số luồng của mạng đó, tức số cặp nguồn–đích cần chuyền dữ liệu cùng lúc (không nhầm với `k_paths` = 10, số đường ứng viên cho mỗi luồng).
- Mỗi kịch bản chạy với 20 seed khác nhau (D13; thí nghiệm chính 5 máy × 4 seed). Mọi thuật toán chạy trên **cùng** các kịch bản và cùng ngân sách thời gian (`time_limit`); số lần gọi fitness chỉ được ghi lại để thống kê.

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

**Lấy từ CSV (chốt 2026-11-26).** Cột `ratio` = `objective / lp_bound` mà `objective` có cả $\lambda \cdot \text{churn}$, nên `ratio` **không** phải Gap của bài. Gap tính lại: $100 \cdot \big((\texttt{objective} - \texttt{lam} \cdot \texttt{churn}) / \texttt{lp\_bound} - 1\big)$ (`DATA_LAYOUT.md` mục B.8). Kết quả cuối **luôn báo Gap không phạt**. Riêng bảng hạng khi chỉnh tham số (`HYPERPARAMETERS.md` mục 5.2) chấm theo mục tiêu đầy đủ có phạt churn, đúng thứ thuật toán tối ưu; lựa chọn này được giữ và ghi ở `LIMITATIONS.md` mục E14.

## 2. Runtime: thời gian tính

**Câu hỏi:** sau một sự kiện, bao lâu thì có lại lời giải dùng được?

**Độ đo chính:**

- $T_{\text{feas}}$: thời gian từ lúc gọi thuật toán đến khi có lời giải **khả thi đầy đủ** đầu tiên (không đường hỏng, không quá tải, không bỏ luồng; định nghĩa ở mục 4).
- **Tỉ lệ đạt (%)**: phần trăm lượt đo có $T_{\text{feas}}$ không vượt quá giới hạn thời gian $T_{\max}$ của một lần gọi `solve()`. $T_{\max} = 30$ giây (`time_limit` trong `configs/experiments.yaml`, dùng chung cho mọi thuật toán). Hết $T_{\max}$ mà chưa có lời giải khả thi đầy đủ thì lượt đó ghi `NR`.
- **Median $T_{\text{feas}}$ (giây)**: trung vị trên các lượt đạt.

Phụ: $T_{1\%}$ là thời gian từ lúc gọi thuật toán đến khi **lần đầu** có lời giải khả thi đầy đủ với **mục tiêu** $\le 1{,}01 \times LB$ (chốt 2026-11-26, theo code: mục tiêu có cả $\lambda \cdot$ churn, nên chặt hơn Gap ở mục 1, vốn không có phần phạt churn; xem `LIMITATIONS.md` E17). Nếu $T_{\text{feas}}$ trả lời "bao lâu có lời giải *dùng được*" thì $T_{1\%}$ trả lời "bao lâu có lời giải *gần tối ưu*".

> Ví dụ: $LB_t = 100$. Thuật toán ghi lại quá trình: ở giây 0,2 có lời giải khả thi với mục tiêu $F = 130$ ($F/LB = 1{,}30$); giây 1,5 có $F = 108$; giây 6 có $F = 100{,}8$ ($F/LB = 1{,}008 \le 1{,}01$). Ở đây $F$ đã gồm phần phạt churn; để đơn giản ví dụ giả sử $\lambda = 0$. Khi đó $T_{\text{feas}} = 0{,}2$ s còn $T_{1\%} = 6$ s. Thuật toán sửa cục bộ có thể có $T_{\text{feas}}$ rất nhỏ nhưng không bao giờ xuống Gap 1% (ghi `NR`); GA thì chậm hơn lúc đầu nhưng tiếp tục cải thiện nên có thể đạt 1%.

Quy ước: $T_{1\%}$ cũng dùng giới hạn $T_{\max}$ và cũng ghi `NR` khi không đạt; báo cáo kèm tỉ lệ đạt riêng của nó. $T_{1\%}$ phải đọc ra từ quá trình cải thiện dần nên **chỉ báo cáo cho thuật toán *anytime*** (GA, sửa rồi leo đồi). **Không** dùng cho MILP: MILP của dự án chỉ trả kết quả lúc dừng (code gọi HiGHS qua `highspy` nhưng chưa gắn callback), nên thời gian giải xong chỉ là cận trên của $T_{1\%}$ thật và so với GA sẽ bất công. Với MILP chỉ so $T_{\text{feas}}$ và Gap cuối trong cùng $T_{\max}$.

**Cách hoạt động.** Thuật toán tiến hóa là thuật toán *anytime*: nó luôn có một lời giải tốt nhất hiện tại và cải thiện dần. Muốn đo $T_{\text{feas}}$ thì mỗi lần lời giải tốt nhất thay đổi, ghi lại (thời gian, mục tiêu, khả thi hay không), rồi đọc ra thời điểm đầu tiên đạt điều kiện.

Phải báo cáo **hai** con số vì một con số dễ gây hiểu lầm:

> Ví dụ: 30 lượt. Thuật toán A đạt 30/30, median 2 s. Thuật toán B đạt 10/30, median 0,5 s trên 10 lượt đạt. Nếu chỉ nhìn thời gian, B trông nhanh hơn; thật ra B thất bại 2/3 số lần. Lượt không đạt ghi `NR` và vẫn tính vào mẫu số của tỉ lệ đạt.

Dùng trung vị thay cho trung bình vì một vài lượt rất chậm sẽ kéo trung bình lệch đi.

**Chỉ số dùng cho kiểm định thống kê.** Hai con số trên chỉ để mô tả. Bước kiểm định dùng một chỉ số riêng, **$T_{\text{feas}}$ chặn ở $T_{\max}$**: lượt `NR` được gán đúng $T_{\max} = 30$ s, rồi lấy trung bình để gộp lên block (`STATISTICAL_TESTING_PLAN.md` mục 1). Đây là một metric được định nghĩa riêng chứ không phải thời gian thật của lượt `NR`; dữ liệu thô vẫn để trống.

Thời gian tính cả phần chuẩn bị riêng của thuật toán sau sự kiện (ví dụ dựng mô hình MILP). **Không** tính thời gian cập nhật tập đường Yen (dùng chung cho mọi thuật toán, D21) và không tính thời gian giải LP cận dưới (đã có sẵn trong file kịch bản). Thời gian cập nhật tập đường được ghi riêng ở cột `path_set_time` (D24).

## 3. Robustness: độ bền vững

**Câu hỏi:** khi gặp nhiều kịch bản và nhiều loại sự kiện khác nhau, thuật toán có cho kết quả **đều tay** không, và có **xáo trộn mạng** quá mức không?

"Bền vững" ở đây có hai nghĩa độc lập nên có hai nhóm độ đo:

| Nghĩa | Độ đo | Hỏi gì |
|---|---|---|
| (A) Chất lượng ổn định | **SD của Gap** và **P90 Gap** | Có lúc nào thuật toán cho kết quả tệ bất ngờ không? |
| (B) Đường đi ổn định | **Churn rate (%)** | Mỗi lần có sự kiện, bao nhiêu luồng phải đổi đường? |

> Ví dụ so sánh: hai tài xế cùng đi trung bình 30 phút. Một người luôn 30 phút; người kia lúc 10 phút, lúc 50 phút. Trung bình giống nhau nhưng người đầu "bền vững" hơn. Đó là nhóm (A). Còn nhóm (B) giống chuyện: khi một con đường bị chặn, ta chỉ đổi lộ trình của những xe bị ảnh hưởng, hay đổi lộ trình của cả đội xe?

### (A) SD và P90 của Gap

**Dữ liệu đầu vào.** Gap (mục 1) của **từng lượt đo**, tức mỗi cặp (sự kiện, seed) cho một con số Gap. Với một thuật toán, ta có một danh sách nhiều Gap như vậy. Mean Gap chỉ cho biết giá trị giữa danh sách; SD và P90 cho biết danh sách đó **trải rộng** thế nào.

- **SD**: Độ lệch chuẩn của các Gap. Nhỏ là các lượt đo giống nhau, lớn là lúc tốt lúc xấu.
- **P90 (phân vị 90)**: Sắp Gap từ nhỏ đến lớn, P90 là giá trị mà **90% lượt đo thấp hơn nó** (chỉ 10% lượt tệ nhất vượt qua). Nó trả lời: "trong 10 lần thì 9 lần tốt nhất cũng chỉ tệ tới mức này".

**Vì sao chọn P90.** Ta cần một con số nói về "đuôi xấu". Giá trị lớn nhất (max) thì bị đúng một lượt xấu nhất quyết định, nên đổi theo từng lần chạy. Trung vị thì không nhìn thấy đuôi. P90 nằm giữa: thấy được đuôi mà vẫn ổn định, vì dựa trên cả mẫu lớn (mạng × mức × seed × sự kiện). Con số 90 là quy ước phổ biến (cũng hay thấy P95), không có lý do toán học bắt buộc. Vì ta lưu Gap của từng lượt đo, có thể tính thêm P95 hoặc max bất cứ lúc nào.

> Ví dụ: 10 lượt đo, Gap (%):
> - Thuật toán A: 2, 2, 2, 2, 2, 2, 2, 2, 2, 2. Mean $= 2$, SD $= 0$, P90 $= 2$.
> - Thuật toán B: 0, 0, 0, 0, 0, 4, 4, 4, 4, 4. Mean $= 2$, SD $= 2$, P90 $= 4$.
>
> Mean giống nhau, nhưng nếu hệ thống cứu hộ cần "không bao giờ quá tệ" thì A đáng tin hơn. Nếu chỉ báo cáo Mean thì không thấy sự khác biệt này.

Cách đọc: SD và P90 **thấp** là tốt. P90 hữu ích hơn SD khi có vài lượt cực xấu, vì nó trực tiếp nói "trường hợp xấu thường gặp là bao nhiêu".

### (B) Churn: bao nhiêu luồng bị đổi đường

**Đo gì.** Sau mỗi sự kiện, trong $K$ luồng có bao nhiêu phần trăm phải **đổi sang đường khác** so với lời giải ngay trước đó của chính thuật toán đó. Chỉ có một độ đo chính:

$$
\text{Churn rate}_t\,(\%) = 100 \cdot \frac{\text{churn}_t}{K}
$$

$\text{churn}_t$ là số luồng có đường khác lời giải trước (khớp `evaluate`). Luồng đang có đường mà bị bỏ, hoặc đang bị bỏ mà có đường lại, cũng tính là đổi.

**Vì sao đo.** Mỗi luồng đổi đường nghĩa là dữ liệu phải chuyển sang chuỗi UAV khác: có thể mất gói tin, phải cấu hình lại relay, tốn năng lượng. Đây cũng là câu hỏi nghiên cứu của dự án: sửa lời giải cũ có ít xáo trộn hơn giải lại từ đầu không? (Ở Pha 1, $\lambda = 0$ nên thuật toán không bị phạt vì churn, nhưng ta vẫn đo để so sánh.)

Lưu ý (D32): thuật toán giải từ đầu không có đường cũ trong tập đường của mình, nên nếu đường cũ còn hợp lệ nhưng nằm ngoài top-10 Yen thì nó không chọn lại được, và việc đổi đường đó vẫn tính vào churn. Đây là hành vi thật của giải lại từ đầu, không phải lỗi đo.

> Ví dụ (giả sử cả ba có cùng lời giải cũ): $K = 100$ luồng, sự kiện làm hỏng đường của 10 luồng (luồng nào cũng buộc phải đổi).
>
> | Thuật toán | Luồng đổi đường | Churn rate |
> |---|---|---|
> | Sửa cục bộ | 10 | 10% |
> | Sửa rồi GA cải thiện | 18 | 18% |
> | Giải lại từ đầu | 70 | 70% |
>
> Giải lại từ đầu xáo trộn thêm 60 luồng đang chạy tốt. Sửa cục bộ ít đổi nhất nhưng có thể có Gap cao hơn. Vì vậy churn luôn phải đọc **cùng với Gap**: đổi thêm một chút để Gap giảm có thể đáng, đổi nhiều mà Gap không giảm thì không.

### Cách báo cáo

Tách kết quả theo **loại sự kiện** (đứt link, nghẽn, UAV tự ngắt) và theo **mức** nhẹ / vừa / nặng. Lý do: một thuật toán có thể rất ổn khi nghẽn nhẹ nhưng tệ khi mất UAV, và nếu gộp chung thì điểm yếu đó bị che đi.

## 4. Feasibility: tính khả thi

**Câu hỏi:** lời giải có thỏa ràng buộc của mạng và có chở hết lưu lượng không?

Một lời giải **khả thi đầy đủ** khi cả ba điều kiện đúng:

1. Mỗi đường đi đúng từ nguồn tới đích, là đường đơn, chỉ dùng link và UAV còn sống (`n_invalid = 0`).
2. Không link nào vượt dung lượng (`overload = 0`).
3. Không luồng nào bị bỏ (`n_dropped = 0`).

**Độ đo chính: FFR (Full Feasibility Rate)**

$$
\mathrm{FFR}\,(\%) = 100 \cdot \frac{N_{\text{ok}}}{N_{\text{all}}}
$$

với $N_{\text{ok}}$ là số lượt đo thỏa cả 3 điều kiện và $N_{\text{all}}$ là tổng số lượt đo.

Phụ: **FR** (chỉ điều kiện 1 và 2, đúng như `feasible` của `evaluate`) và **lưu lượng bị bỏ (%)**, tính theo **khối lượng** $d_k$ chứ không theo số luồng:

$$
\text{Lưu lượng bị bỏ}\,(\%) = 100 \cdot \frac{\sum_{k \text{ bị bỏ}} d_k}{\sum_{k} d_k}
$$

> Ví dụ: 100 luồng, một luồng video chỉ huy chiếm 50% tổng khối lượng. Bỏ luồng đó thì theo số luồng chỉ là 1%, theo khối lượng là 50%. Với bài toán cứu hộ, mất luồng lớn nặng hơn mất luồng nhỏ nên ta đo theo khối lượng. Trên dữ liệu máy 5 (seed 16–19), $\text{B2}$ bỏ 2,15% số luồng nhưng 2,39% khối lượng; MILP bỏ 0,12% số luồng nhưng 0,34% khối lượng: những luồng bị bỏ thường là luồng lớn.

Số luồng bị bỏ (% số luồng) vẫn được ghi cạnh đó (`dropped_flows`) để đối chiếu.

**Lấy khối lượng bị bỏ từ CSV (chốt 2026-11-26, không cần chạy lại).** CSV có `n_dropped` nhưng không có cột khối lượng. `evaluate` cộng vào `objective` đúng phần phạt theo khối lượng (`src/core/evaluate.py`): $\texttt{objective} = \texttt{cost} + M_d \cdot V_{\text{bỏ}} + \texttt{lam} \cdot \texttt{churn} + M_o \cdot \texttt{overload}$, với $V_{\text{bỏ}}$ là khối lượng các luồng bị bỏ hoặc có đường sai, $M_d$ là `drop_penalty` và $M_o$ là `overload_penalty`. Suy ra:

$$
V_{\text{bỏ}} = \frac{\texttt{objective} - \texttt{cost} - \texttt{lam} \cdot \texttt{churn} - M_o \cdot \texttt{overload}}{M_d}
$$

- Mọi số ở vế phải có trong CSV, trừ $M_d$ và $M_o$: hai số này cố định cho cả kịch bản, nằm trong file kịch bản (`drop_penalty`, `overload_penalty`). Tổng $\sum_k d_k$ lấy từ mạng dựng lại bằng `build_scenario_instance` (cùng cách bộ chạy dựng).
- Dòng không bỏ và không có đường sai (`n_dropped = 0`, `n_invalid = 0`) cho đúng 0, không cần đọc file kịch bản. Sai số làm tròn nhỏ dưới 0 được cắt về 0.
- Luồng có đường sai (`n_invalid > 0`) cũng bị phạt như bỏ nên được tính vào $V_{\text{bỏ}}$; trong mọi dòng đã chạy tới nay `n_invalid` và `overload` đều bằng 0.
- **Đã kiểm tra (2026-11-26):** chạy lại cả 7 thuật toán (B1, B2, MILP, B4, B5, B3, WIR-GA) trên 7 kịch bản, so với khối lượng thật tính thẳng từ lời giải: sai số tương đối cỡ $10^{-16}$ ở cả 7 thuật toán (có cả trường hợp bỏ nhiều luồng, tới 49% khối lượng). Áp công thức lên cả 67.218 dòng của `results/main/`: không dòng nào âm, bằng 0 đúng khi `n_dropped = 0`, và luôn nằm giữa $n_{\text{bỏ}} \cdot \min d_k$ và $n_{\text{bỏ}} \cdot \max d_k$. Test: `tests/test_aggregate.py` (so với `evaluate` trên mạng thật).
- **Điều kiện để công thức đúng:** không đổi cách tính `objective` trong `evaluate`, không bỏ các cột `objective`, `cost`, `lam`, `churn`, `overload`, `n_dropped`, `n_invalid` khỏi CSV, và không sinh lại file kịch bản (đổi `drop_penalty`). Script thống kê báo `bad_volume` (và dừng) nếu khối lượng tính ra không hữu hạn hoặc vượt 100%.

**Cách hoạt động.** `evaluate` cho phép bỏ luồng (chịu phạt rất nặng) mà vẫn gọi lời giải là `feasible`. Nếu chỉ dùng FR thì một thuật toán bỏ hết mọi luồng vẫn đạt FR 100%. FFR chặn kẽ hở đó.

> Ví dụ: 30 lượt đo. 28 lượt không quá tải và không có đường sai, nhưng 3 trong số đó phải bỏ luồng. FR $= 28/30 = 93\%$, FFR $= 25/30 = 83\%$.

`overload` cho biết vi phạm **bao nhiêu** chứ không chỉ có hay không: tổng phần tải vượt dung lượng trên mọi link. Lời giải cuối cùng phải có overload bằng 0.

## 5. Scalability: khả năng mở rộng

**Câu hỏi:** số luồng $K$ lớn lên thì thời gian tăng nhanh thế nào, chất lượng có giữ được không?

Ở đây $K$ là số luồng cần định tuyến cùng lúc. Mỗi luồng là một quyết định "đi đường nào" (một gen của GA, một nhóm biến của MILP), nên $K$ chính là cỡ của bài toán.

**Thiết kế thí nghiệm (D22, D23).** Thí nghiệm này tách riêng khỏi thí nghiệm chính:

- **Chỉ dùng một mạng: `brain`** (SNDlib, 161 nút, 14.311 luồng gốc).
- **Số luồng thay đổi qua 5 mức:** $K \in \{1000,\ 2000,\ 4000,\ 8000,\ 14311\}$ (mức cuối là toàn bộ luồng của `brain`; đã chốt lại 2026-11-09 sau khi cân nhắc dừng ở 12.000). Mỗi mức là một tập con ngẫu nhiên (có seed) của mức lớn hơn, nên các mức **lồng nhau**: tập 1000 luồng nằm trong tập 2000 luồng, v.v.
- **Mức sự kiện "vừa"**, 5 seed (`configs/scalability.yaml`), cả 6 thuật toán của bảng chính (B2, B3, MILP, B4, B5, WIR-GA). Ngân sách vẫn 30 giây mỗi lần gọi như thí nghiệm chính. **Không chạy B1** (chốt 2026-11-26: B1 chỉ là mốc tham chiếu ở thí nghiệm chính; `configs/scalability.yaml` liệt kê đúng 6 thuật toán này).
- **Tải ρ giữ cố định ở mọi mức K (chốt 2026-11-26, cách A).** Sau khi bốc K luồng, lưu lượng của cả tập được hiệu chỉnh về ρ = 0,4. Nên khi K đổi thì độ "chật" của mạng không đổi (tổng lưu lượng cùng cỡ ở mọi mức), nhưng lưu lượng mỗi luồng nhỏ đi khi K lớn. Báo cáo phải ghi rõ điều này, vì ngoài số luồng thì kích thước mỗi luồng cũng đổi giữa các mức.

**Vì sao chỉ dùng `brain` và vì sao đi lên tới 14.311 luồng?**

1. **Chỉ `brain` mới đủ lớn.** Thí nghiệm chính chỉ dùng mạng có tối đa 2000 luồng (D22), vì 30 giây không đủ để làm gì có ích khi có hàng chục nghìn luồng. Trong SNDlib chỉ `brain` vượt ngưỡng đó, nên nó bị loại khỏi thí nghiệm chính và được dùng riêng ở đây để xem phần trên 2000 luồng.
2. **Giữ nguyên bản đồ để chỉ có $K$ thay đổi.** Nếu so các mạng khác nhau (ví dụ `polska` với `ta2`) thì ngoài $K$, hình dạng mạng, số nút, dung lượng cũng khác, nên không biết thời gian tăng là do đâu. Cố định `brain` và chỉ thêm luồng thì mọi thay đổi trong kết quả đều quy được về $K$.
3. **Các mức lồng nhau** để khi sang mức lớn hơn, chỉ có *thêm* luồng, không đổi luồng cũ. So sánh giữa các mức nhờ vậy công bằng.
4. **Vì sao các mức gần gấp đôi nhau.** Mỗi mức gần gấp đôi mức trước nên dễ đọc "K gấp đôi thì thời gian tăng bao nhiêu lần". Năm mức là đủ thấy xu hướng. Mức cuối 14.311 là toàn bộ luồng gốc của `brain`, nên không phải tự đặt con số (dừng ở 12.000 không có lý do kỹ thuật rõ hơn, nên không làm).

Hệ quả cần ghi trong báo cáo: vì chỉ có một mạng, kết luận về scalability chỉ chắc cho hình dạng mạng `brain`, không tổng quát cho mọi topology. Số seed (5) cũng ít hơn thí nghiệm chính (20) vì tốn máy. Các mức $K$ không phải nhiều mạng độc lập, nên không dùng chúng làm block Friedman.

**Độ đo chính:** bảng **median $T_{\text{feas}}$ theo số luồng $K$**, kèm FFR và tỉ lệ `NR` ở từng mức $K$. Thêm cột **tỉ lệ $T$ so với mức trước**, đặt cạnh tỉ lệ $K$ so với mức trước (thường $\approx 2$; bước cuối $8000 \to 14311$ là $\approx 1{,}8$).

> Ví dụ: $K$ tăng gấp đôi mà $T$ tăng gấp 2 là tăng tuyến tính (tốt); $T$ tăng gấp 4 là tăng theo bình phương; $T$ tăng gấp 10 là xấu. Đọc cạnh độ phức tạp lý thuyết viết trong báo cáo xem có khớp không.

Thời gian cập nhật tập đường Yen (`path_set_time`, D24) **không** nằm trong $T_{\text{feas}}$ và **không bị giới hạn** (cho phép dài thoải mái, kể cả vượt 30 giây ở $K$ lớn), nhưng **phải báo cáo** thành cột riêng và bảng theo $K$.

**Lời giải ban đầu S₀ ở $K$ lớn (đề xuất 2026-11-09, đã chốt 2026-11-26, `DECISION_LOG.md` mục 63).** S₀ chỉ tính một lần cho mỗi mức $K$ rồi lưu file, nên được phép tốn thời gian: chạy `milp` với giới hạn thời gian rộng (600 s, `initial_time_limit` trong `configs/scalability.yaml`). Nếu MILP chưa ra lời giải khả thi trong giới hạn đó thì dùng B1 (greedy) làm S₀ cho mức $K$ ấy (chốt 2026-11-26: "khả thi" theo `evaluate`, tức không đường hỏng và không quá tải; lời giải khả thi nhưng còn bỏ luồng vẫn được giữ, không chuyển sang B1). Mọi thuật toán của mức $K$ đó xuất phát từ cùng S₀. Báo cáo ghi rõ mức nào dùng S₀ từ MILP, mức nào từ B1.

Phải xem cùng FFR và `NR`: thuật toán chạy nhanh ở $K$ lớn nhưng thường không tìm được lời giải khả thi thì không được coi là mở rộng tốt. Chỉ tính tỉ lệ $T$ giữa hai mức mà thuật toán còn đạt phần lớn lượt đo ở cả hai, vì lượt `NR` bị chặn ở 30 giây làm thời gian trông tăng chậm giả.

## 6. Sensitivity: độ nhạy với tham số

**Câu hỏi:** đổi một tham số của bài toán thì kết quả thay đổi nhiều hay ít?

**Cách làm: One-Factor-at-a-Time (OFAT).** Giữ mọi tham số ở mức chính, mỗi lần chỉ đổi **một** tham số, chạy lại trên cùng bộ seed. Chạy trên **tập độ nhạy** (11 mạng, 10 seed), ở mức sự kiện "vừa" (chốt 2026-11-26: lý do ở mục "Vì sao chỉ mức vừa" bên dưới). Tập này tách khỏi tập chỉnh, nên các tham số được phân tích chưa từng được chọn trên chính các mạng này.

| Tham số | Mức chính | Các mức quét |
|---|---|---|
| Mức tải ρ | 0,4 | 0,4 / 0,6 / 0,8 |
| Trọng số churn λ (Pha 2) | 1 × c̄ | 0 / 0,5 / 1 / 2 (lần c̄) |
| Số đường ứng viên `k_paths` | 10 | 5 / 10 / 20 |

Về nhóm tham số trong `HYPERPARAMETERS.md`: ρ và λ thuộc nhóm A (đề bài), `k_paths` thuộc nhóm B (luật thi chung). Việc quét độ nhạy không quyết định nhóm; nhóm chỉ cho biết tham số thuộc đề bài, luật chung hay thuật toán.

Ở đây c̄ là chi phí trung bình một luồng, tính một lần cho mỗi kịch bản từ lời giải ban đầu (D12).

Hệ số phạt bỏ luồng $M$ được chốt cố định bằng $10$ ở mọi thí nghiệm, không quét.

**Thuật toán chạy ở độ nhạy (chốt 2026-11-26).** Năm thuật toán: WIR-GA, B3 (`ga_scratch`), B5 (`repair_ls`), B2 (`repair`), B4 (`milp_old`); cấu hình ở `configs/sensitivity.yaml`. **Không chạy B1 (`greedy`) và MILP giải từ đầu.** B1 chỉ là mốc tham chiếu rất đơn giản, không phải phương pháp cần xem độ nhạy. MILP từ đầu quá chậm cho 8 biến thể × 11 mạng × 10 seed (cận trên ngân sách của 5 thuật toán đã khoảng 293 giờ CPU, `DECISION_LOG.md` mục 62).

**Vì sao chỉ mức sự kiện vừa (chốt 2026-11-26).**

- Chạy cả ba mức nghĩa là tốn gấp ba số lần chạy, mà độ nhạy đã có nhiều biến thể (ρ, λ, `k_paths`).
- Giữ mức sự kiện cố định thì mỗi lần chỉ có đúng một thứ thay đổi, đúng tinh thần OFAT.
- "Vừa" là mức giữa, cũng là mức dùng khi chỉnh tham số (`HYPERPARAMETERS.md` mục 5.2) và thí nghiệm scalability.
- Cái giá: kết luận độ nhạy chắc cho mức vừa; mức nhẹ và nặng chưa kiểm. Ví dụ ρ lớn có thể gây hại nhiều hơn ở mức nặng. Phải ghi vào phần hạn chế của báo cáo. Nếu còn máy, có thể chạy thêm riêng ρ ở mức nhẹ và nặng.

### Cái gì không nằm trong bảng này, và vì sao

- **Tham số của thuật toán** (kích thước quần thể, số gen đột biến, ...) **không** thuộc bảng trên. Chúng được *chọn* ở bước **chỉnh tham số** trên tập chỉnh (`HYPERPARAMETERS.md` mục 5), không phải được quét ở đây. Hai việc khác nhau: chỉnh tham số là "tìm giá trị tốt nhất", độ nhạy là "bài toán đổi thì kết quả đổi bao nhiêu". Nếu muốn kiểm tra thêm xem giá trị GA đã chọn có mong manh không, có thể quét 1–2 tham số GA quanh giá trị đã chốt (tùy chọn, **chưa chốt**).
- **Mức sự kiện nhẹ / vừa / nặng** cũng không nằm trong bảng. Lý do: mỗi mức thay đổi *nhiều thứ cùng lúc* (tỉ lệ ba loại sự kiện, số cạnh bị tác động, mức co dung lượng), nên không phải "một tham số" theo đúng nghĩa OFAT. Thí nghiệm chính đã chạy cả ba mức và báo cáo kết quả tách theo mức (mục 3), nên không cần lặp lại ở đây.

### Độ đo chính

$$
\Delta\mathrm{Gap} = \mathrm{Gap}_{\mathrm{new}} - \mathrm{Gap}_{\mathrm{main}}
$$

Trong đó `Gap_new` là Mean Gap (mục 1) ở mức tham số mới, `Gap_main` là Mean Gap ở mức chính; kết quả tính bằng **điểm phần trăm**. Phụ: ΔFFR, Δ`T_feas`, Δchurn tùy tham số. Cả ba tính cùng kiểu: lấy giá trị ở mức mới trừ giá trị ở mức chính. Riêng **Δchurn** = churn rate ở mức mới − churn rate ở mức chính (mục 3), tính bằng điểm phần trăm.

> Ví dụ: churn rate là 12% ở ρ = 0,4 và 20% ở ρ = 0,8 thì Δchurn = +8 điểm phần trăm: mạng chật hơn nên thuật toán phải đổi đường nhiều hơn. Với λ không dùng Δchurn mà xem cặp (churn rate, Gap) ở từng λ, vì λ chính là nút điều chỉnh churn.

> Ví dụ: Gap 1% ở ρ = 0,4 lên 3% ở ρ = 0,8 thì ΔGap = +2 điểm phần trăm (không phải "+200%").

**Cách đọc.** Đường càng phẳng thì thuật toán càng ít nhạy với tham số đó, tức là không cần tinh chỉnh kỹ. Mỗi giá trị là trung bình qua 11 mạng (đơn vị thống kê là mạng), kèm khoảng tin cậy 95% bằng bootstrap theo mạng.

**Khoảng tin cậy bootstrap theo mạng, nói đơn giản.** Với một thuật toán và một mức tham số, mỗi mạng cho ra một con số (Gap trung bình qua các seed). Ta có 11 con số và lấy trung bình. Câu hỏi: nếu chọn 11 mạng khác, trung bình sẽ lệch bao nhiêu? Bootstrap trả lời bằng cách "giả vờ chọn lại":

1. Từ 11 con số, bốc ngẫu nhiên **có hoàn lại** 11 lần (một mạng có thể được bốc nhiều lần, có mạng không được bốc), rồi tính trung bình.
2. Lặp lại 10.000 lần, được 10.000 trung bình.
3. Sắp xếp, lấy giá trị thứ 2,5% và 97,5%. Đoạn giữa hai giá trị đó là khoảng tin cậy 95%, vẽ thành thanh sai số.

**Bootstrap chỉ dùng ở đâu, và vì sao 10.000.** Bootstrap không phải một độ đo; nó chỉ là cách tính thanh sai số cho một con số trung bình khi mẫu nhỏ. Sáu độ đo ở mục 7 đều tính thẳng từ dữ liệu, không cần bootstrap. Trong tài liệu này chỉ mục 6 dùng nó (trung bình qua 11 mạng). Phép so sánh cặp thuật toán ở thí nghiệm chính có bootstrap riêng, xem `STATISTICAL_TESTING_PLAN.md` mục 4.5. Số 10.000 không có ý nghĩa đặc biệt: ta lấy mốc 2,5% và 97,5%, nên với 1.000 lần mỗi đuôi chỉ dựa trên 25 giá trị và mốc nhảy khác nhau giữa các lần chạy; với 10.000 lần là 250 giá trị, đủ ổn định. Bốc lại 11 con số rất rẻ nên không cần tiết kiệm; hơn 10.000 thì cải thiện thêm rất ít. Cố định seed để tái lập.

> Ví dụ: Gap của 11 mạng là 1, 1, 2, 2, 2, 3, 3, 3, 4, 5, 9; trung bình 3,2. Mạng có Gap 9 làm kết quả "dao động" mạnh: những lần bốc có mạng đó thì trung bình cao, những lần không có thì thấp. Chạy thử 10.000 lần bốc lại cho khoảng tin cậy xấp xỉ [2,1; 4,6]. Thanh dài nghĩa là kết quả còn bất định, thanh ngắn nghĩa là khá chắc.

Chữ "**theo mạng**": ta bốc lại *mạng*, không bốc lại seed, vì các seed trên cùng một mạng không độc lập với nhau theo kiểu mạng (cùng một topology). Mạng mới là mẫu cần khái quát hóa. Chỉ có 11 mạng nên thanh sai số sẽ khá dài; đó là phản ánh thật, không phải lỗi.

**Lưu ý với λ.** Gap đo xem chi phí của các đường đi còn cách "sàn" LP bao xa. Sàn LP không có khái niệm đổi đường, nên không chứa phần phạt churn. Mục tiêu của thuật toán thì có thêm thành phần λ × churn. Nếu đưa phần phạt này vào Gap thì Gap tăng lên chỉ vì ta đổi cách tính điểm, dù các đường đi không đổi:

> Ví dụ: sàn LP = 100, chi phí các đường đi = 103, thuật toán đổi 12 luồng, mỗi luồng đổi bị phạt λ × c̄ = 1 (khi λ = 1).
> - Gap không kèm phạt: (103 − 100) / 100 = **3%**, ở mọi λ.
> - Gap kèm phạt: λ = 1 thì (103 + 12 − 100) / 100 = 15%; λ = 2 thì (103 + 24 − 100) / 100 = 27%.
>
> Cùng một lời giải mà Gap nhảy từ 3% lên 27%, chỉ vì λ lớn hơn. Như vậy không thể so Gap giữa các λ.

Vì vậy Gap luôn tính **không** kèm phần phạt λ (đúng như mục 1), còn churn được đo riêng bằng churn rate. Hai con số này được lưu thành hai cột riêng, nên đánh đổi giữa chúng đọc được từ cặp (churn rate, Gap) ở từng λ.

**Về các mức của λ.** Bốn mức là đủ để thấy đường cong: 0 là mốc "không phạt churn" (chính là Pha 1), 1 là mức chính, 0,5 và 2 nằm hai bên. Mức 0,1 được bỏ vì nằm sát mức 0, ít thêm thông tin mà tốn thêm một vòng chạy. (Danh sách cũ 0 / 0,1 / 0,5 / 1 / 2 trong D12 vẫn dùng được nếu muốn.)

## 7. Tóm tắt

| Tiêu chí | Độ đo chính | Hướng tốt | Ý nghĩa ngắn |
|---|---|---|---|
| Objective | Mean Gap (%) | ↓ | Cách cận dưới LP bao xa |
| Runtime | Tỉ lệ đạt + median $T_{\text{feas}}$ | ↑ / ↓ | Bao lâu có lại lời giải dùng được, và có thường thất bại không |
| Robustness | SD Gap, P90 Gap; churn rate | ↓ | Ổn định qua kịch bản; ít xáo trộn đường |
| Feasibility | FFR (%); phụ: % khối lượng bị bỏ | ↑ | Hợp lệ, không quá tải, không bỏ luồng |
| Scalability | $T_{\text{feas}}$ theo $K$ (tỉ lệ $T$ giữa các mức liên tiếp) + FFR | tỉ lệ nhỏ | Mạng lớn hơn thì chậm đi bao nhiêu |
| Sensitivity | $\Delta\mathrm{Gap}$ | gần 0 | Kết quả có phụ thuộc mạnh vào tham số không |

Không đánh giá một thuật toán chỉ bằng một con số: Gap thấp nhưng FFR thấp, hoặc nhanh nhưng hay `NR`, đều chưa phải là tốt.
