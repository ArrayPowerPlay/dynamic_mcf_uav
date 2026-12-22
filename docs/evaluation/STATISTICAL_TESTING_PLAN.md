# Kế hoạch kiểm định thống kê

Tài liệu này chỉ nói về **kiểm định thống kê**: dùng phương pháp nào, vì sao, và chạy theo quy trình nào. Cách đo Gap, FFR, churn, runtime xem [EVAL_METHODS.md](EVAL_METHODS.md). Thiết kế thí nghiệm (mạng, seed, ngân sách) xem [DECISION_LOG.md](../project/DECISION_LOG.md) (D13, D22–D24, D30, D31).

Đây là kế hoạch, không phải bản ghi kết quả. Mọi lựa chọn dưới đây phải được khóa trong cấu hình **trước khi** xem kết quả trên tập test. Thí nghiệm chính đã chạy xong; tóm tắt kết quả và kiểm định ở [BASELINE.md](../methods/BASELINE.md), mục "Kết quả thí nghiệm chính". Hai lần ablation dùng cùng quy trình (Friedman, Wilcoxon theo mạng, Holm) nhưng so bản đầy đủ của WIR-GA với từng biến thể, trên hai chỉ số Gap và churn: 7 phép so ở lần 1, 4 ở lần 2 ([WIR_GA.md](../methods/WIR_GA.md) mục 8).

**Cài đặt (2026-11-26):** `src/experiments/stat_tests.py` (các phép kiểm định), `src/experiments/aggregate.py` (gộp CSV, bảng $Y[b,a]$), `scripts/analyze_results.py` (chạy cả quy trình); các con số ở `configs/stats.yaml`. Cách dùng: `DATA_LAYOUT.md` mục B.8. Wilcoxon luôn dùng p hoán vị (liệt kê hết khi có tối đa 20 hiệu khác 0, nếu không thì 99.999 lần); khi không có hòa, p này trùng p chính xác của SciPy (có test).

## 1. Câu hỏi cần kiểm định

> Sau mỗi sự kiện, WIR-GA có chất lượng tốt hơn, ít đổi đường hơn và có lại đường dùng được nhanh hơn từng baseline không?

Câu hỏi được tách thành **3 chỉ số**, mỗi chỉ số kiểm định riêng:

| Chỉ số | Trả lời câu hỏi | Định nghĩa (chi tiết ở [EVAL_METHODS.md](EVAL_METHODS.md)) |
|---|---|---|
| **Mean Gap** (%) | Chất lượng định tuyến | Khoảng cách tới cận dưới LP, không gồm phần phạt churn (mục 1) |
| **Churn rate** (%) | Ít đổi đường | Phần trăm luồng đổi đường so với lời giải trước, tính churn tổng (mục 3) |
| **`T_feas` chặn ở 30 giây** (giây) | Nhanh | Thời gian đến lời giải khả thi đầy đủ đầu tiên (mục 2); lượt không đạt trong 30 giây tính đúng 30 |

- So sánh: WIR-GA với **5 baseline**: B2, B3, MILP từ đầu, B4, B5. B1 chỉ ở phụ lục.
- Mức ý nghĩa $\alpha = 0.05$, hai phía.
- **Mỗi chỉ số là một nhóm giả thuyết Holm riêng, m = 5.** Tổng cộng 3 nhóm, khai báo từ đầu. Mức kiểm soát 0.05 áp trong từng nhóm, không phải cho cả ba cùng lúc.
- Bảng kiểm định chính chỉ có Pha 2 ($\lambda = 1 \times \bar c$), đúng với `configs/stats.yaml`. Pha 1 ($\lambda = 0$) không có bộ kiểm định riêng: kết quả $\lambda = 0$ của 5 thuật toán nằm ở thí nghiệm độ nhạy (`EVAL_METHODS.md` mục 6), báo cáo mô tả, không kiểm định (chốt 2026-11-26).
- Kết luận phải nêu **từng chỉ số**. Câu "WIR-GA tốt hơn baseline X ở cả ba mặt" chỉ được viết khi p hiệu chỉnh của cả ba nhóm đều < 0.05 (không cần hiệu chỉnh thêm, vì điều kiện "cả ba đều đạt" đã chặt hơn từng nhóm).

### Chỉ số thời gian: `T_feas` chặn ở 30 giây

- `T_feas` = thời gian từ lúc gọi thuật toán đến khi có lời giải **khả thi và không bỏ luồng** đầu tiên. Với GA và leo đồi, đọc từ thời điểm lời giải tốt nhất lần đầu đạt điều kiện này. Với MILP, B2 (chỉ trả kết quả lúc kết thúc), đó là thời điểm kết thúc. Không tính `path_set_time` (D24).
- Lượt không đạt trong 30 giây (`NR`) được gán **30 giây**. Đây là một metric được định nghĩa rõ ("thời gian bị chặn ở ngân sách"), không phải thời gian thật của lượt đó.
- Gán 30 giây làm lượt thất bại bị phạt đúng bằng mức tệ nhất, không bị bỏ khỏi mẫu. Cách này tránh thiên lệch khi so sánh chỉ trên các lượt thành công, vì mỗi thuật toán thành công trên một tập sự kiện khác nhau (ví dụ thuật toán chỉ thành công ở sự kiện dễ sẽ trông nhanh giả tạo).
- `T_feas` thưởng cho lời giải dùng được sớm, kể cả khi chưa tốt, nên phải đọc cùng Mean Gap.
- Kèm bảng mô tả (không kiểm định): **tỉ lệ đạt** và **median `T_feas` trên các lượt đạt**, để thấy rõ hai thành phần.
- Kiểm tra bằng lần chạy thử nhỏ trước khi khóa: nếu hầu hết lượt đạt gần như tức thời hoặc đều chạm trần 30 giây thì chỉ số mất khả năng phân biệt, cần xem lại.

## 2. Dữ liệu đầu vào: bảng block × thuật toán (cho từng chỉ số)

Các phép kiểm định bên dưới cần dữ liệu **độc lập** với nhau. Các sự kiện, các seed, các mức severity của cùng một mạng đều cùng "dính" vào mạng đó nên **không** độc lập. Vì vậy ta gộp lại cho đến khi mỗi **mạng** chỉ còn **một số** cho mỗi thuật toán. Cách gộp giống nhau cho cả ba chỉ số (Gap, churn rate, `T_feas` chặn); phần dưới viết cho Gap.

```text
Gap từng sự kiện
  -> trung bình trong từng chuỗi sự kiện
  -> trung bình qua 20 seed sự kiện
  -> trung bình đều 3 mức severity
  -> Y[b, a]
```

- $b$ = một **block** (một mạng trong tập test, 68 mạng theo D31).
- $a$ = một thuật toán.
- $Y[b,a]$ = giá trị của chỉ số (Mean Gap, churn rate hoặc `T_feas` chặn) của thuật toán $a$ trên block $b$. Mỗi block có trọng số bằng nhau. Với ba chỉ số ta có ba bảng $Y$ riêng.
- Với mọi chỉ số, **giá trị thấp hơn là tốt hơn**, nên cách xếp hạng và dấu của $d_b$ ở dưới dùng chung.

Ví dụ minh họa (số giả):

| Block | WIR-GA | B2 | B3 | MILP | B4 | B5 |
|---|---:|---:|---:|---:|---:|---:|
| mạng 1 | 3.1 | 5.0 | 4.2 | 3.8 | 3.5 | 3.9 |
| mạng 2 | 2.4 | 4.1 | 3.0 | 2.9 | 2.8 | 3.3 |
| ... | ... | ... | ... | ... | ... | ... |

Quy tắc:

- Không coi từng sự kiện, từng seed hay từng severity là một hàng độc lập (làm vậy sẽ "đếm" cùng một mạng nhiều lần, p-value nhỏ giả tạo).
- Chuỗi có 0 sự kiện bị loại cho **mọi** thuật toán; không gán Gap = 0.
- Bảng phải đầy đủ (không ô trống). Nếu có lỗi chưa khắc phục thì chưa kiểm định.
- Mỗi severity phân tích riêng chỉ là bổ sung, không chọn mức có p nhỏ nhất để thay kết quả chính.

## 3. Quy trình kiểm định

Quy trình dưới đây chạy **độc lập cho từng chỉ số** (Gap, churn rate, `T_feas` chặn), mỗi chỉ số một Friedman, 5 Wilcoxon và một lượt Holm.

```mermaid
flowchart TD
    Y["<b>Bảng Y[b, a]</b> của một chỉ số<br/>68 mạng × 6 thuật toán"]
    F{"<b>① Friedman</b><br/>Có thuật toán nào<br/>khác biệt không?"}
    S["<b>Dừng</b><br/>Chỉ báo cáo mô tả"]
    W["<b>② Wilcoxon signed-rank</b><br/>WIR-GA so với từng baseline<br/>(B2, B3, MILP, B4, B5)<br/>→ 5 raw p"]
    H["<b>③ Holm</b><br/>Hiệu chỉnh vì so sánh 5 lần<br/>→ 5 p đã hiệu chỉnh"]
    K["<b>④ Kết luận từng cặp</b><br/>p hiệu chỉnh &lt; 0.05<br/>+ median d, rank-biserial<br/>+ khoảng tin cậy 95%"]

    Y --> F
    F -- "p ≥ 0.05" --> S
    F -- "p &lt; 0.05" --> W
    W --> H --> K

    classDef stop fill:#fbeedd,stroke:#a4560b,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    class S stop
    class F,W,H,K step
```

| Bước | Câu hỏi | Vào → ra |
|---|---|---|
| ① Friedman | Có thuật toán nào khác biệt không? | bảng $Y$ → 1 p-value |
| ② Wilcoxon | WIR-GA có hơn từng baseline không? ($d_b<0$ là WIR-GA tốt hơn) | bảng $Y$ → 5 raw p |
| ③ Holm | So sánh 5 lần thì phải khắt khe hơn | 5 raw p → 5 p đã hiệu chỉnh |
| ④ Kết luận | Hơn thật không, và hơn bao nhiêu? | p hiệu chỉnh → kết luận + median $d$, rank-biserial, khoảng tin cậy |

Quy tắc "dừng nếu Friedman không ý nghĩa" là lựa chọn của kế hoạch này, được khóa từ đầu, không đổi sau khi thấy p-value.

## 4. Giải thích các phương pháp

### 4.1. Friedman — "có sự khác biệt nào ở đâu đó không?"

**Ý tưởng.** Hình dung $N$ giám khảo (các block) cùng chấm điểm $k$ thí sinh (các thuật toán). Friedman không quan tâm điểm tuyệt đối, chỉ quan tâm **thứ hạng** trong từng giám khảo, rồi xem có thí sinh nào thường xuyên đứng cao hơn hẳn không.

**Cách làm.**

1. Trong mỗi block (mỗi hàng), xếp hạng các thuật toán: Gap thấp nhất = hạng 1. Bằng nhau thì lấy hạng trung bình.
2. Tính hạng trung bình của mỗi thuật toán qua $N$ block (average rank).
3. Nếu các thuật toán thật sự giống nhau, hạng trung bình của chúng phải gần nhau. Thống kê Friedman đo mức chênh lệch giữa các hạng trung bình đó; càng lớn càng đáng ngờ.

**Giả thuyết không $H_0$:** không có khác biệt có hệ thống về thứ hạng giữa các thuật toán.

**Tính p-value.** Công thức xấp xỉ chi-square chỉ tin cậy khi mẫu đủ lớn, nên ta dùng **p-value hoán vị**:

- Trong từng block, xáo trộn ngẫu nhiên nhãn thuật toán (giữ nguyên các giá trị của block đó), tính lại thống kê Friedman.
- Lặp B = 99.999 lần với seed cố định.
- $p = \dfrac{1 + \#\{\text{thống kê hoán vị} \ge \text{thống kê quan sát}\}}{B + 1}$.
- Báo cáo thêm p chi-square để đối chiếu (không dùng làm kết quả chính).
- Nếu mọi thuật toán bằng nhau trong mọi block: quy ước p = 1.

**Lưu ý.** Friedman chỉ nói "có khác biệt", không nói **ai** hơn **ai**. Việc đó thuộc bước Wilcoxon.

### 4.2. Wilcoxon signed-rank — "WIR-GA có hơn baseline này không?"

**Ý tưởng.** Với một baseline $a$, ta lấy hiệu số trên từng block rồi xem hiệu số có nghiêng hẳn về một phía không. Có tính **độ lớn** chênh lệch (khác sign test chỉ đếm thắng/thua).

**Cách làm.**

1. Với mỗi block: $d_b = Y[b,\text{WIR-GA}] - Y[b,a]$. $d_b<0$ nghĩa là WIR-GA có giá trị chỉ số thấp hơn (tốt hơn); đơn vị theo chỉ số (điểm % Gap, điểm % churn hoặc giây).
2. Bỏ dấu, xếp hạng $|d_b|$ từ nhỏ đến lớn (chênh lệch nhỏ nhất = hạng 1).
3. $W^-$ = tổng hạng của các block có $d_b<0$ (WIR-GA thắng); $W^+$ = tổng hạng của các block có $d_b>0$ (WIR-GA thua).
4. Nếu hai thuật toán thật sự như nhau, $W^-$ và $W^+$ phải xấp xỉ nhau. Càng lệch về một phía, p càng nhỏ.

**Giả thuyết không:** phân phối của $d_b$ đối xứng quanh 0.

**Thiết lập cố định:**

- Hai phía, `zero_method="pratt"` (giữ các block $d_b=0$ trong bước xếp hạng, rồi bỏ khỏi tổng).
- Ghép cặp theo ID block, không theo thứ tự dòng.
- Dung sai để coi hai Gap là "bằng nhau" được định trước dựa trên độ chính xác số học, không dựa trên p-value. Lưu $d_b$ thô; dung sai chỉ dùng khi đếm thắng / thua / hòa (chốt 2026-11-26, khớp bản cài).
- Có ties/zeros thì không dùng p chính xác mặc định; dùng p hoán vị (liệt kê hết nếu khả thi, nếu không thì 99.999 lần với seed cố định). Bản cài (chốt 2026-11-26) dùng p hoán vị cho **mọi** cặp để chỉ có một cách tính; khi không có hòa, p này trùng p chính xác của SciPy (có test).
- Nếu mọi $d_b=0$: p = 1, effect size = 0.
- Vẽ đồ thị phân phối $d_b$ để kiểm tra tính đối xứng.

**Điều kiện.** Các $d_b$ giữa các block phải độc lập, và phân phối $d_b$ xấp xỉ đối xứng. Wilcoxon không phải "kiểm định chỉ cần dữ liệu không chuẩn"; nếu tính đối xứng không thuyết phục, báo cáo giới hạn này.

### 4.3. Sign test — kiểm tra độ nhạy

**Ý tưởng.** Chỉ đếm số block WIR-GA thắng và số block thua (bỏ hòa), rồi hỏi: "nếu hai bên ngang nhau thì thắng nhiều như vậy có phải chuyện may rủi không?" (giống tung đồng xu). Không dùng độ lớn chênh lệch nên **ít giả định hơn** Wilcoxon.

**Vai trò.** Chạy cho cả 5 cặp như phân tích phụ, hiệu chỉnh Holm riêng cho nhóm này. Nếu sign test và Wilcoxon cho cùng hướng kết luận thì kết quả đáng tin hơn. Không chọn phép nào có p nhỏ hơn để báo cáo.

### 4.4. Holm — "đã so sánh nhiều lần thì phải nghiêm hơn"

**Vấn đề.** Làm 5 phép kiểm định, mỗi phép với mức 0.05, thì khả năng ít nhất một phép "ý nghĩa" chỉ vì may rủi cao hơn 5% (giống tung 5 đồng xu, dễ có một lần ra mặt ngửa). Holm điều chỉnh để xác suất kết luận sai **ít nhất một cặp** trong cả 5 cặp vẫn không vượt 0.05.

**Cách làm.**

1. Sắp 5 raw p tăng dần: $p_{(1)} \le \dots \le p_{(5)}$.
2. $p^{adj}_{(i)} = \min\left(1,\ \max_{j\le i}\{(m-j+1)\,p_{(j)}\}\right)$, với $m=5$.
   (Nhân p nhỏ nhất với 5, nhỏ thứ hai với 4, ..., lớn nhất với 1; rồi đảm bảo dãy không giảm.)
3. Gán p hiệu chỉnh về đúng cặp ban đầu. Cặp nào có $p^{adj} < 0.05$ thì kết luận có khác biệt.

Ví dụ minh họa (số giả, $m=5$):

| Raw p (đã sắp) | Hệ số nhân | Sau nhân | Holm p |
|---:|---:|---:|---:|
| 0.0004 | 5 | 0.002 | 0.002 |
| 0.003 | 4 | 0.012 | 0.012 |
| 0.012 | 3 | 0.036 | 0.036 |
| 0.030 | 2 | 0.060 | 0.060 |
| 0.200 | 1 | 0.200 | 0.200 |

Ba cặp đầu có ý nghĩa; cặp thứ tư (raw p = 0.03 tưởng là có ý nghĩa) **không** còn ý nghĩa sau hiệu chỉnh.

**Lưu ý.** Holm áp cho **tất cả** m p-value của nhóm, không chỉ các p < 0.05. Ở đây có **3 nhóm Holm riêng** (Gap, churn, `T_feas` chặn), mỗi nhóm m = 5, nên mức 0.05 được kiểm soát trong từng chỉ số, không phải chung cho cả ba. Nếu thêm kiểm định theo severity, lambda hay chỉ số khác, phải khai báo nhóm giả thuyết mới và hiệu chỉnh riêng. Nếu muốn một bảo đảm chung cho cả hai pha, gộp p của hai pha vào một họ Holm ngay từ thiết kế.

### 4.5. Effect size và khoảng tin cậy — "khác biệt lớn đến đâu?"

p-value chỉ trả lời "có khác biệt không", không nói khác biệt **bao nhiêu**. Mỗi cặp báo cáo thêm:

**a) Median của $d_b$** (điểm % Gap) và số block thắng/hòa/thua (W/T/L).

**b) Rank-biserial correlation $r$** — một số từ −1 đến +1, cho biết WIR-GA thắng đều đặn đến đâu:

$$r = \frac{W^+ - W^-}{W^+ + W^-}$$

dùng cùng $W^+$, $W^-$ của Wilcoxon. $r=-1$: thắng mọi block; $r=0$: cân bằng; $r=+1$: thua mọi block.

Ví dụ 4 block có $d=-5,-3,-1,+2$: hạng của $|d|$ là 4, 3, 1, 2. Thắng được $4+3+1=8$, thua được $2$, nên $r=(2-8)/10=-0.6$. (Chỉ đếm số block thì ra $-0.5$; rank-biserial ra $-0.6$ vì các lần thắng có chênh lệch lớn hơn các lần thua.)

**c) Khoảng tin cậy 95% của median $d$ bằng bootstrap theo block.**

1. Có $N$ giá trị $d_b$. Bốc ngẫu nhiên $N$ giá trị **có hoàn lại**, tính median.
2. Lặp 10.000 lần (seed cố định).
3. Khoảng chứa 95% giữa của các median thu được là khoảng tin cậy.

Nó cho biết median $d$ có thể dao động bao nhiêu nếu dùng một bộ mạng khác. Bốc theo **block** (không theo seed hay sự kiện) vì block mới là đơn vị độc lập. Khoảng này chỉ để mô tả, **không** thay Holm khi quyết định ý nghĩa thống kê. Nếu số block ít, nêu giới hạn và hiển thị từng block.

Không dùng phần trăm cải thiện chia cho Gap baseline (có thể gần 0); dùng chênh lệch điểm % Gap.

## 5. Cách diễn giải và báo cáo

Bảng kiểm định (Pha 2) gồm **ba bảng so sánh cặp** (Gap, churn rate, `T_feas` chặn), cùng dạng như bảng dưới (đơn vị của median $d$ lần lượt là điểm % Gap, điểm % churn, giây). Bảng mô tả đi kèm: Mean Gap, churn rate, tỉ lệ đạt và median `T_feas` trên các lượt đạt cho từng thuật toán.

Bảng mẫu (cho một chỉ số):

| So sánh | N block | Median $d$ | W/T/L | Raw p | Holm p | Rank-biserial | CI 95% |
|---|---:|---:|---|---:|---:|---:|---|
| WIR-GA vs B2 | ... | ... | ... | ... | ... | ... | ... |
| WIR-GA vs B3 | ... | ... | ... | ... | ... | ... | ... |
| WIR-GA vs MILP | ... | ... | ... | ... | ... | ... | ... |
| WIR-GA vs B4 | ... | ... | ... | ... | ... | ... | ... |
| WIR-GA vs B5 | ... | ... | ... | ... | ... | ... | ... |

Kèm bảng average rank của tất cả thuật toán, và thống kê Friedman (N, k, thống kê, p, B, seed).

Quy tắc viết kết luận:

- Nêu kết luận riêng cho từng chỉ số; không gộp ba chỉ số thành một câu "tốt hơn" trừ khi cả ba nhóm đều có ý nghĩa (mục 1).
- Holm p < 0.05 **và** median $d<0$: "WIR-GA có Mean Gap (hoặc churn, hoặc `T_feas` chặn) thấp hơn ... trên N block thuộc tập test".
- Holm p ≥ 0.05: viết "chưa đủ bằng chứng về khác biệt", **không** viết "hai thuật toán bằng nhau".
- Median $d>0$ (WIR-GA tệ hơn): không dùng p nhỏ để nói WIR-GA tốt hơn; báo cáo đúng chiều.
- Phạm vi kết luận chỉ gồm các benchmark và cấu hình đã khảo sát. Báo cả các so sánh không có ý nghĩa.

## 6. Điều kiện trước khi chạy kiểm định

- [ ] Khóa danh sách mạng test, baseline đăng ký, và **3 nhóm giả thuyết Holm** (Gap, churn, `T_feas` chặn 30 giây).
- [ ] Chạy thử nhỏ để kiểm tra `T_feas` chặn còn phân biệt được các thuật toán (không quá nhiều lượt tức thời hoặc chạm trần); kiểm tra trace `T_feas` của GA và leo đồi.
- [ ] Khóa $\alpha$, quy tắc cổng Friedman, dung sai ties, số lần hoán vị/bootstrap, seed, phiên bản SciPy. (Giá trị đã ghi ở `configs/stats.yaml` ngày 2026-11-26 theo đúng kế hoạch này; dung sai ties 1e-9 và seed 0 do người cài chọn, **đã được xác nhận 2026-11-26**; phiên bản SciPy khóa trong `uv.lock`.)
- [ ] Bảng $Y[b,a]$ đầy đủ, không ô trống, ghép đúng theo ID.
- [ ] Kiểm tra LB hữu hạn và dương; Gap âm bất thường phải được điều tra, không tự cắt về 0.
- [ ] Lưu cấu hình và thiết kế trước khi xem kết quả test; không dừng thu dữ liệu vì p vừa xuống dưới 0.05.

## 7. Tài liệu tham khảo

- [SciPy — Friedman](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.friedmanchisquare.html)
- [SciPy — Wilcoxon](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html)
- [EVAL_METHODS.md](EVAL_METHODS.md): định nghĩa Mean Gap và các metric.
