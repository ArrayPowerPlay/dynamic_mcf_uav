# Kế hoạch kiểm định thống kê cho thuật toán định tuyến động UAV

> **Cập nhật 2026-11-08 (`DECISION_LOG.md` mục 30):** bộ so sánh chính nay là WIR-GA với **5** baseline: B2, B3, MILP từ đầu, B4 `churn`, B5 (nên $m=5$ phép Holm). B1 chỉ ở phụ lục; B4 `fix` không chạy. Các chỗ trong file này còn ghi "sáu baseline", $m=6$, $m=7$ hoặc B4-fix là bản cũ, chưa sửa hết; đọc theo ghi chú này. Phạm vi chạy: 78 mạng × 20 seed × 3 mức.

Ngày soạn: 2026-11-05.

**Trạng thái:** kế hoạch phân tích đề xuất, đối chiếu với code và quyết định hiện có của repo. Đây chưa phải kết quả thực nghiệm và không có nghĩa các phần còn thiếu đã được cài. Các lựa chọn phân tích dưới đây cần được cố định trong cấu hình thí nghiệm trước khi xem kết quả trên tập test.

## 1. Mục tiêu và phạm vi kết luận

Câu hỏi nghiên cứu: **WIR-GA, bằng cách sửa lời giải cũ rồi tìm kiếm cải thiện, có đạt chất lượng tốt, ít đổi đường và phục hồi nhanh hơn các baseline khi mạng thay đổi liên tục không?**

Tách các câu hỏi để tránh kết luận quá rộng từ một p-value:

| Câu hỏi | Độ đo | Vai trò |
|---|---|---|
| Chất lượng định tuyến có khác nhau không? | Mean Gap so với cận dưới LP, không gồm churn | Kiểm định xác nhận chính |
| Có chở đủ luồng và thỏa ràng buộc không? | FFR, FR, tỉ lệ lưu lượng bị bỏ | Đánh giá bắt buộc đi kèm |
| Có ít đổi đường hơn không? | Churn rate | Đánh giá bổ sung cho tính động |
| Có phục hồi nhanh hơn không? | Tỉ lệ đạt và thời gian đến khả thi đầy đủ | Đánh giá bổ sung khi đo được trace tương thích |
| Đánh đổi chi phí và ổn định có tốt không? | Objective có churn; đồ thị cost–churn theo lambda | Đánh giá bổ sung ở Pha 2 |

Kết quả có ý nghĩa thống kê về Gap chỉ hỗ trợ kết luận về Gap. Muốn khẳng định nhanh hơn hoặc ít churn hơn phải có bằng chứng tương ứng. Không bác bỏ giả thuyết không không đồng nghĩa với chứng minh hai thuật toán tương đương.

## 2. Thuật toán so sánh

| ID | Thuật toán | Vai trò và trạng thái hiện tại |
|---|---|---|
| WIR-GA | Sửa lời giải cũ rồi dùng GA cải thiện | Thuật toán đề xuất, chưa cài |
| B1 | Greedy từ đầu | Đã cài; mốc đơn giản |
| B2 | Repair-only | Đã cài; kiểm tra phần tìm kiếm có đóng góp ngoài sửa cục bộ |
| B3 | GA từ đầu | Đã cài; kiểm tra lợi ích của khởi tạo từ lời giải cũ |
| MILP | MILP từ đầu | Đã cài; baseline tối ưu tổ hợp trong tập đường ứng viên |
| B4-fix | Giữ phần lời giải cũ còn phù hợp, giải MILP cho phần còn lại | Đã cài; baseline mạnh cho sửa cục bộ |
| B4-churn | MILP có phạt đổi đường | Đã cài; baseline cho đánh đổi cost–churn |
| B5 | Sửa rồi leo đồi | Đã đồng ý về hướng, chưa cài; đưa vào nếu hoàn tất trước khi khóa thiết kế |

**LP chỉ là cận dưới, không phải một thuật toán định tuyến khả dụng để xếp hạng cùng các thuật toán unsplittable.** MILP bị giới hạn thời gian và tập đường ứng viên; không gọi mọi kết quả của nó là nghiệm tối ưu toàn cục. Lưu trạng thái solver và fallback.

Bộ so sánh chính đề xuất gồm WIR-GA và sáu baseline đã cài: B1, B2, B3, MILP, B4-fix, B4-churn. Nếu thêm B5, phải thêm trước khi xem kết quả test, cập nhật số phép so sánh và chạy đủ dữ liệu cho nó.

## 3. Thiết kế thực nghiệm

### 3.1. Mạng, tập chỉnh và tập test

- Tách tập chỉnh tham số và tập test theo **mạng hoặc họ mạng**, không tách theo seed.
- Các phiên bản của cùng mạng không được nằm ở cả hai tập. Kiểm tra cả trùng lặp giữa các nguồn dataset.
- Kết quả xác nhận chỉ dùng tập test. Danh sách mạng cuối cùng cần được lưu trong manifest; danh sách 7 mạng chỉnh / 18 mạng test trong `HYPERPARAMETERS.md` vẫn là đề xuất.
- Theo D22, thí nghiệm chính chỉ dùng mạng có tối đa 2000 luồng sau làm sạch. Scalability vượt ngưỡng này là thí nghiệm riêng.
- REPETITA dùng một ma trận lưu lượng được chọn có seed cho mỗi mạng theo D20. Lọc bản chụp gần trùng không tự chứng minh các bản còn lại độc lập.
- Các bản thuộc cùng họ mạng được gán chung `network_group_id` và gom thành một block khi kiểm định. Với các mạng độc lập, ID này trùng `network_id`.

Không đặt mục tiêu “20–30 scenario” thay cho số mạng độc lập. Báo cáo riêng số mạng/họ mạng, số chuỗi sự kiện và số lần chạy thuật toán.

### 3.2. Kịch bản và hai loại seed

Một kịch bản là một instance ban đầu và một chuỗi sự kiện đã lưu, được xác định bởi ít nhất:

```text
dataset, network_id, instance_id, rho, severity, event_seed, scenario_hash
```

- Mức tải chính: `rho = 0.4`; độ nhạy: `0.6`, `0.8`.
- Ba mức severity: `light`, `medium`, `heavy`.
- Các sự kiện hiện có: `link_failure`, `congestion`, `uav_shutdown`. Không đưa mobility vào như yếu tố đã được mô phỏng.
- Mỗi chuỗi có tối đa 10 sự kiện, có thể dừng sớm. Dùng độ dài thực tế của chuỗi.
- D13 đã chọn **20 seed sự kiện** cho thí nghiệm chính. Mọi thuật toán đọc cùng các file kịch bản.
- `event_seed` điều khiển môi trường; `algorithm_seed` điều khiển ngẫu nhiên của tìm kiếm. Lưu thành hai trường khác nhau, kể cả khi chọn cùng giá trị số. Repo đã có stream riêng cho hai nguồn này.

**Lựa chọn tiết kiệm tính toán đề xuất:** một lần chạy tìm kiếm cho mỗi thuật toán stochastic trên mỗi kịch bản, với ánh xạ `event_seed -> algorithm_seed` được cố định trước. Như vậy 20 seed là 20 lần lặp kết hợp biến động môi trường và tìm kiếm, không phải 20 lần tìm kiếm trên từng kịch bản cố định.

Nếu cần tách riêng biến động của GA, chạy thêm R seed thuật toán trên mỗi kịch bản ở một thí nghiệm bổ sung. Khi đó tổng hợp R lần này trước khi tổng hợp qua seed sự kiện. Không nhân đôi thiết kế thành 20 seed sự kiện × 20–30 seed thuật toán mà không nêu rõ mục tiêu và ngân sách.

Thuật toán deterministic vẫn phải chạy trên tất cả kịch bản; không cần nhân bản kết quả chất lượng giống hệt chỉ để có đủ số seed thuật toán. Đo lặp runtime là một mục đích riêng.

### 3.3. Chuỗi lời giải và công bằng đầu vào

- Trong cùng một kịch bản, các thuật toán bắt đầu từ cùng lời giải `S0`, được lưu hoặc tái lập bằng một quy trình cố định.
- Sau sự kiện t, lời giải trả về của mỗi thuật toán trở thành `old_solution` của chính nó ở t+1. Không cấp lại một lời giải cũ chung tại mọi bước.
- Phần Yen được xây dựng theo cùng quy tắc cho tất cả thuật toán. Phần đường cũ chèn thêm có thể khác vì lịch sử lời giải khác; ghi `n_injected` và nêu giới hạn này trong báo cáo.
- Hệ số phạt được tính trên mạng ban đầu và giữ cố định suốt kịch bản, cùng với hệ số dùng để tính LP bound.
- Pha 1 dùng `lambda = 0`. Pha 2 theo D12 dùng `lambda = c_bar`, trong đó `c_bar = cost(S0) / số luồng được chở ở S0`, chung cho các thuật toán trong cùng kịch bản. Nếu S0 không chở được luồng nào, phải giải quyết quy tắc khởi tạo/lambda trước khi chạy, không chia cho 0 hay chọn lambda riêng cho từng thuật toán.
- Không trộn kết quả Pha 1 và Pha 2 thành một bảng kiểm định duy nhất.

### 3.4. Ngân sách và đo thời gian

D22–D24 dùng mốc 30 giây mỗi sự kiện và tách thời gian cập nhật tập đường. `TASKS.md` D9 và một số tài liệu/code cũ chưa đồng bộ; cần khóa cấu hình thực thi trước khi thu dữ liệu chính.

Quy ước của kế hoạch:

- `path_set_time`: thời gian chuẩn bị/cập nhật tập đường dùng chung, ghi riêng theo D24.
- `algorithm_time`: thời gian thuật toán, gồm chuẩn bị riêng, khởi tạo heuristic, dựng mô hình và tìm kiếm; ngân sách 30 giây áp cho phần này.
- `response_time = path_set_time + algorithm_time`: thời gian phản hồi từ đầu đến cuối, báo cáo thêm để phản ánh độ trễ thực tế.
- Thời gian giải LP tham chiếu và sinh kịch bản offline không tính vào phản hồi online.
- Với bảng so sánh chính theo thời gian, đề xuất không dùng thêm trần `max_evals = 5000` chỉ cho GA. Nếu giữ trần, phải ghi rõ đây là hai điều kiện dừng và áp nhất quán giữa B3/WIR-GA. Thí nghiệm cùng số lần fitness là phân tích riêng giữa các phương pháp tìm kiếm tương thích.
- Dùng cùng máy và cấu hình luồng solver; tránh chạy các thuật toán cạnh tranh CPU trong phép đo runtime. Xáo trộn thứ tự chạy thuật toán bằng seed đã ghi để giảm ảnh hưởng thứ tự.

Code hiện vẫn cộng thời gian dựng tập đường vào ngân sách của GA/MILP. Chỉ diễn giải kết quả theo D24 sau khi phần thực thi được cập nhật và kiểm tra.

## 4. Metric và phép tổng hợp

### 4.1. Objective phải khớp `evaluate`

Tại sự kiện t:

\[
F_t = cost_t + M D_t + M' O_t + \lambda churn_t,
\]

trong đó D là tổng lưu lượng bị bỏ hoặc có đường invalid, O là overload. `churn` là số luồng có đường khác lời giải trước, bao gồm thay đổi giữa có đường và bị bỏ. Dùng kết quả từ `evaluate`, không viết lại cách chấm điểm riêng cho thống kê.

Không dùng riêng `cost + lambda * churn` để xếp hạng nếu vẫn cho phép bỏ luồng hoặc quá tải.

### 4.2. Metric chính: Mean Gap so với LP

\[
F_t^{(0)} = F_t - \lambda churn_t,
\qquad
g_t = 100\frac{F_t^{(0)}-LB_t}{LB_t}.
\]

`LB_t` lấy từ `scenario.lp_bounds[t]`; t=0 là mạng ban đầu, sự kiện đầu tiên dùng t=1. Phạt bỏ luồng/invalid và quá tải vẫn nằm trong F_t^(0); chỉ bỏ số hạng churn để bám `EVAL_METHODS.md`.

- Kiểm tra LB hữu hạn và dương trước phép chia. Nếu không, phải xác minh dữ liệu/LP và định nghĩa metric trước khi phân tích; không tự thay mẫu số bằng epsilon.
- Gap âm vượt sai số số học là tín hiệu cần điều tra về chỉ số t, trọng số phạt, cận LP hoặc lời giải. Không tự cắt mọi Gap âm thành 0.
- Gap là khoảng cách tới cận dưới của bài toán thư giãn, không phải sai số so với tối ưu unsplittable đã biết.
- Gap thấp không thay thế kiểm tra khả thi. Nếu có lời giải cuối invalid/quá tải, phải báo cáo và điều tra; không tuyên bố chất lượng tốt chỉ nhờ Gap.

### 4.3. Từ sự kiện đến block độc lập

Ký hiệu a là thuật toán, n là mạng, h là mức severity, s là seed sự kiện, r là lần lặp thuật toán. Trước hết tính:

\[
G_{a,n,h,s,r}=\frac{1}{T_{n,h,s}}\sum_{t=1}^{T_{n,h,s}}g_{a,n,h,s,r,t}.
\]

Sau đó lấy trung bình qua r nếu có, qua 20 seed sự kiện, rồi qua ba mức severity với trọng số bằng nhau. Nếu một block chứa nhiều bản chụp/mạng cùng họ, lấy trung bình các mạng đó với trọng số bằng nhau. Kết quả là Y[b,a]: **một số cho mỗi block độc lập và mỗi thuật toán**.

```text
Gap từng sự kiện
  -> mean trong từng chuỗi
  -> mean qua seed thuật toán, nếu có
  -> mean qua seed sự kiện
  -> mean đều ba severity
  -> mean các bản cùng họ mạng, nếu có
  -> bảng block × thuật toán
```

Đây là đầu vào kiểm định xác nhận chính của từng pha. Mỗi block có trọng số bằng nhau; mạng nhiều luồng hoặc chuỗi dài hơn không tự được tăng trọng số.

- Không gộp tất cả sự kiện thành các hàng độc lập.
- Không coi các mức severity của cùng mạng là các block độc lập.
- Phân tích riêng mỗi severity dùng bảng riêng, vẫn một hàng mỗi block; coi là bổ sung, không chọn mức có p nhỏ nhất để thay kết quả chính.
- Chuỗi có T=0 không đo được phản ứng sau sự kiện: xác định và loại cho **mọi thuật toán** từ bước kiểm tra kịch bản, ghi số lượng/lý do. Không gán Gap=0. Khóa tập kịch bản dùng được trước khi chạy thuật toán; nếu một ô mạng × severity không còn chuỗi hợp lệ thì phải xử lý phạm vi thiết kế trước khi kiểm định.
- T=1..9 vẫn dùng bình thường và báo cáo phân bố độ dài. Không lặp sự kiện cuối để đủ 10.

Median và IQR qua các seed được báo cáo để mô tả độ phân tán; không tự đổi mean thành median sau khi thấy outlier. Phân tích bằng median, nếu thực hiện, được ghi là kiểm tra độ nhạy của kết luận.

### 4.4. Khả thi và ổn định

\[
FFR = 100\,\mathrm{mean}_t\{\mathbf{1}[feasible_t\land n\_dropped_t=0]\},
\qquad
churn\_rate_t=100\frac{churn_t}{K}.
\]

`feasible` của repo đã bao gồm `n_invalid == 0` và `overload == 0`, nhưng cho phép bỏ luồng. Báo cáo FFR bên cạnh FR, lưu lượng bị bỏ và số đường invalid. Tỉ lệ lưu lượng bị bỏ cần lấy từ demands tương ứng với `Solution.paths == None`, không thay bằng tỉ lệ số luồng.

Tổng hợp FFR/churn theo cùng các tầng như Gap. Báo cáo thêm độ phân tán qua seed; không gọi SD qua mạng là SD do tính ngẫu nhiên của thuật toán.

### 4.5. Thời gian và các lượt không đạt

Định nghĩa `T_full` là thời gian đến lời giải khả thi đầy đủ đầu tiên (`feasible` và không bỏ luồng). Đây là định nghĩa cụ thể của T_feas trong báo cáo này. Nếu đo thời gian đến Gap <= 1%, cũng yêu cầu khả thi đầy đủ.

- Đo bằng trace có dấu thời gian tương thích giữa thuật toán; ghi rõ trace tính từ lúc nào.
- Với phần thuật toán, một lượt không đạt trong ngân sách ghi `NR`; vẫn nằm trong mẫu số tỉ lệ đạt.
- Báo cáo tỉ lệ đạt và median T_full trên các lượt đạt, cùng cỡ mẫu. Median có điều kiện này chỉ mang tính mô tả; không đưa các tập lượt thành công khác nhau vào Wilcoxon rồi kết luận thuật toán nhanh hơn.
- Không đổi NR thành 30 giây rồi gọi đó là thời gian thật đến khả thi. Nếu dùng metric thời gian bị chặn ở ngân sách, phải đặt tên/định nghĩa riêng và thừa nhận chưa đạt bị kiểm duyệt.
- Runtime kết thúc không đồng nghĩa với thời điểm khả thi đầu tiên. MILP từ đầu hiện không có trace anytime, B4 hiện chủ yếu ghi điểm cuối; chưa đủ để so sánh T_full chính xác với GA.

Trước khi có đo lường đầy đủ, dùng runtime kết thúc và FFR làm thống kê mô tả. Nếu cần kiểm định thời gian có NR, lập phân tích sống sót có xử lý phụ thuộc theo mạng hoặc một endpoint bị chặn được xác định trước; không dùng máy móc pipeline Gap.

### 4.6. Objective động bổ sung

Có thể báo cáo `sum_t F_t` cho từng chuỗi và `mean_t F_t`. Tổng chỉ so trực tiếp giữa thuật toán trên cùng chuỗi; khi tổng hợp các chuỗi dài ngắn khác nhau, dùng trung bình theo sự kiện hoặc quy tắc chuẩn hóa đã công bố.

Không gọi objective có lambda là cùng metric với Gap không chứa churn. Dùng thêm đồ thị cost–churn và các mức lambda để trình bày đánh đổi. Không diễn giải chi phí khoảng cách bình phương hiện tại thành năng lượng vật lý đo bằng joule; chưa đưa delay hay dynamic regret vào nếu chưa định nghĩa và cài đo tương ứng.

## 5. Quy trình kiểm định chính

### 5.1. Khóa trước nhóm giả thuyết

Mức ý nghĩa alpha = 0.05, kiểm định hai phía. Trong mỗi pha, nhóm xác nhận chính gồm các so sánh **WIR-GA với từng baseline đã đăng ký**, trên Y[b,a] của Mean Gap gộp đều ba severity.

Với sáu baseline, có m=6 so sánh. Không kiểm định mọi cặp baseline nếu không có câu hỏi nghiên cứu tương ứng. Bảng rank vẫn chứa tất cả thuật toán đã đăng ký.

Nếu báo cáo hai pha như hai mục tiêu xác nhận riêng, công bố rõ hai nhóm giả thuyết; mức kiểm soát 0.05 áp trong từng nhóm, không phải toàn bộ bài. Nếu muốn một bảo đảm chung cho cả hai pha, gộp các p-value của hai pha vào một họ Holm ngay từ thiết kế.

### 5.2. Friedman: khác biệt tổng thể

- Đầu vào là bảng đầy đủ N block × k thuật toán, k >= 3.
- Trong từng block, Gap thấp nhận rank tốt hơn, ties nhận rank trung bình.
- Giả thuyết không: không có khác biệt có hệ thống về phân phối thứ hạng giữa các thuật toán trong thiết kế ghép cặp.
- Báo cáo N, k, thống kê Friedman, average rank và phương pháp tính p-value.

SciPy lưu ý xấp xỉ chi-square chỉ đáng tin trong điều kiện cỡ mẫu phù hợp (tài liệu nêu N > 10 và hơn 6 phép đo lặp/thuật toán). Với bảng nhỏ, không coi p xấp xỉ là chính xác.

**Đề xuất dùng p-value hoán vị cho thống kê Friedman:** hoán vị nhãn thuật toán trong từng block một cách độc lập, giữ cấu trúc block, dùng 99.999 lần và seed cố định. Tính p = (1 + số thống kê hoán vị >= thống kê quan sát)/(B + 1). Báo cáo B và seed; đây là kiểm định dưới giả thuyết nhãn có thể hoán đổi trong block, không loại bỏ yêu cầu các block độc lập. Có thể báo cáo thêm p chi-square để đối chiếu. Nếu mọi thuật toán bằng nhau trong mọi block, ghi không có chênh lệch quan sát và quy ước p=1, không truyền tiếp NaN.

Quy tắc phân tích đã chọn:

- p_Friedman >= 0.05: chưa đủ bằng chứng tổng thể; chỉ báo cáo mô tả, không đưa ra kết luận xác nhận từng cặp trong pipeline này.
- p_Friedman < 0.05: thực hiện các so sánh cặp đã đăng ký và hiệu chỉnh Holm.

Cổng Friedman là lựa chọn của kế hoạch, không phải điều kiện toán học bắt buộc cho mọi so sánh đã định trước. Không thay đổi quy tắc này sau khi thấy p-value.

### 5.3. Wilcoxon signed-rank: WIR-GA với từng baseline

Với baseline a và block b:

\[
d_b=Y[b,\text{WIR-GA}]-Y[b,a].
\]

d âm nghĩa là WIR-GA có Mean Gap thấp hơn; đơn vị là **điểm phần trăm Gap**.

Wilcoxon kiểm định phân phối chênh lệch đối xứng quanh 0; cách diễn giải như kiểm định vị trí/trung vị cần giả định đối xứng phù hợp. Không viết rằng phép kiểm định chỉ cần dữ liệu không chuẩn. Các chênh lệch giữa block phải độc lập; mức độ phù hợp khi gộp các họ benchmark khác nhau cần được thảo luận.

Quy tắc thực hiện:

- Tính d trực tiếp từ bảng đã ghép bằng ID; không ghép bằng thứ tự dòng ngẫu nhiên.
- Định trước dung sai số học cho ties, dựa trên độ chính xác tính toán, không dựa trên p-value. Giữ cả d thô và d dùng cho kiểm định.
- Dùng `zero_method="pratt"` và hai phía; ghi số block có d=0 và số block còn thông tin về chiều khác biệt.
- Với ties/zeros, không mặc định rằng tùy chọn `method="exact"` luôn cho p chính xác. Dùng phương pháp hoán vị tương thích với phiên bản SciPy đã khóa; liệt kê hết khi khả thi, nếu không thì dùng 99.999 lần với seed cố định.
- Nếu tất cả d=0, ghi p=1, effect size=0 và không có khác biệt quan sát.
- Kiểm tra phân phối d bằng đồ thị. Có thể chạy **sign test hai phía cho tất cả các cặp** như phân tích độ nhạy đã định trước, hiệu chỉnh Holm riêng cho nhóm này. Sign test đánh giá cân bằng hướng thắng/thua trong các block không hòa, không dùng độ lớn chênh lệch. Nếu tính đối xứng không thuyết phục, không dùng Wilcoxon làm bằng chứng xác nhận duy nhất; báo cáo giới hạn và kết quả độ nhạy, không chọn phép kiểm định có p nhỏ hơn.

### 5.4. Holm: kiểm soát nhiều so sánh

Áp dụng cho toàn bộ m p-value của nhóm đã đăng ký, không chỉ các p-value < 0.05. Sắp xếp p_(1) <= ... <= p_(m):

\[
p^{adj}_{(i)}=\min\left(1,\max_{j\le i}\{(m-j+1)p_{(j)}\}\right).
\]

Sau đó đưa adjusted p-value về đúng cặp ban đầu. Kết luận khác biệt khi p_adj < 0.05. Ví dụ tính toán minh họa, không phải kết quả repo:

| Raw p | Holm-adjusted p, với đúng ba phép so sánh |
|---:|---:|
| 0.012 | 0.012 |
| 0.003 | 0.006 |
| 0.0004 | 0.0012 |

Nếu kiểm định bổ sung theo severity, lambda hoặc nhiều metric, phải khai báo nhóm giả thuyết tương ứng và hiệu chỉnh phù hợp. Báo cáo này không bảo đảm sai số chung cho mọi phân tích bổ sung chỉ nhờ đã hiệu chỉnh sáu cặp của metric chính.

## 6. Mức độ khác biệt và bất định

Với mỗi cặp, báo cáo cùng p-value:

- Median của d qua các block, đơn vị điểm phần trăm Gap; có thể thêm mean d.
- Số block thắng/hòa/thua theo dung sai đã định trước.
- Matched-pairs rank-biserial correlation; quy ước dấu âm là WIR-GA có Gap thấp hơn. Ghi rõ cách xử lý zero ranks để thống nhất với cách tính.
- Khoảng tin cậy 95% của median d bằng bootstrap **toàn block** (đề xuất 10.000 lần, seed cố định), giữ hai thuật toán đi cùng nhau. Đây là khoảng mô tả từng cặp, chưa hiệu chỉnh đồng thời; không dùng nó thay Holm để quyết định significance.

Không bootstrap từng sự kiện như các mẫu độc lập. Với rất ít block, báo cáo giới hạn của bootstrap và ưu tiên hiển thị từng block. Không mặc định dùng Cliff's delta độc lập cho thiết kế ghép cặp này.

Không tính phần trăm cải thiện bằng cách chia cho Gap baseline khi Gap đó bằng hoặc gần 0. Chênh lệch điểm phần trăm Gap là chỉ số mặc định dễ diễn giải hơn.

## 7. Dữ liệu thiếu, lỗi và dừng sớm

- Solver hết ngân sách nhưng trả về lời giải/fallback hợp lệ là một kết quả bình thường: giữ lời giải, status, objective, FFR và runtime. Không xóa vì kết quả xấu.
- Bỏ luồng là kết quả cần đo, không phải dữ liệu thiếu.
- Lỗi hạ tầng, crash hoặc file hỏng: lưu log và chạy lại cùng cấu hình/seed. Không đổi seed đến khi có kết quả tốt.
- Nếu thuật toán không trả được lời giải để chấm điểm, ghi failure riêng và điều tra. Không âm thầm gán objective=0, bỏ dòng, hoặc gán nghiệm bỏ hết luồng nếu thuật toán không thực sự trả nghiệm đó.
- Kiểm định chính yêu cầu đủ các ô theo thiết kế. Nếu còn failure không khắc phục được, chưa công bố kiểm định xác nhận trên một tập con chỉ gồm lượt thành công; báo cáo tỉ lệ failure và cần một quy tắc endpoint cho failure được xác định trước.
- Chuỗi kết thúc sớm do bộ sinh kịch bản được xử lý như mục 4.3, khác với thuật toán lỗi giữa chuỗi. Không lấy trung bình vài bước đã chạy rồi coi tương đương một chuỗi hoàn tất.
- Kiểm tra thời gian vượt ngân sách và lý do. Không loại riêng các lần chạy quá giờ chỉ vì gây bất lợi cho thuật toán.

## 8. Cấu trúc dữ liệu và đầu ra

### 8.1. Kết quả thô: một hàng cho mỗi sự kiện của mỗi lần chạy

Các trường tối thiểu:

```text
run_id, code_commit, config_hash, machine_id,
phase, dataset, network_group_id, network_id, instance_id,
scenario_hash, rho, severity, event_seed, algorithm_seed, replicate_id,
algorithm, event_index, event_kind, n_events_actual,
lambda, drop_penalty, overload_penalty, lp_bound,
cost, objective, gap, overload, n_invalid, n_dropped,
dropped_volume, total_demand_volume, feasible, full_feasible, churn,
path_set_time, algorithm_time, response_time,
t_full, t_full_observed, trace_available,
status, fallback, n_evals, n_injected
```

Schema trên là mục tiêu cho runner, không phải khẳng định `EvalResult` hiện có đủ mọi trường. Các trường dẫn xuất phải có định nghĩa thống nhất. Lưu thêm manifest mạng/tập chỉnh-test, file kịch bản, cấu hình, phiên bản Python/thư viện, solver, số luồng CPU và trace gốc. Với R>1, `replicate_id` phân biệt lần chạy thuật toán trên cùng kịch bản.

### 8.2. Các bảng phân tích

| File đề xuất | Nội dung |
|---|---|
| `event_results.csv` | Kết quả từng sự kiện |
| `sequence_summary.csv` | Tổng hợp mỗi chuỗi/lần chạy |
| `block_summary.csv` | Bảng block × thuật toán và số quan sát đóng góp |
| `friedman.csv` | Metric, pha, N, k, statistic, p, phương pháp và seed |
| `pairwise.csv` | Cặp, N, raw p, Holm p, median d, effect size, CI, thắng/hòa/thua |
| `failures.csv` | Lỗi, NR, tình trạng chạy lại và phạm vi ảnh hưởng |

Lưu trong thư mục kết quả theo `run_id`, không ghi đè lần chạy cũ. Runner phải kiểm tra khóa duy nhất, đủ thuật toán, cùng kịch bản và cùng cấu hình chung trước khi dựng bảng block.

## 9. Báo cáo kết quả

### 9.1. Bảng mô tả

| Algorithm | Mean Gap (%) | Median/IQR của điểm block | Average rank | FFR (%) | Churn (%) | Tỉ lệ đạt T_full (%) |
|---|---:|---:|---:|---:|---:|---:|
| WIR-GA | ... | ... | ... | ... | ... | ... |
| B2 | ... | ... | ... | ... | ... | ... |
| B3 | ... | ... | ... | ... | ... | ... |

Mean Gap ở bảng chính là trung bình các điểm block với trọng số bằng nhau. Ghi rõ cấp tổng hợp của mọi SD/IQR, số block và số chuỗi thực tế. Runtime báo cáo riêng kèm coverage/NR và phần chuẩn bị tập đường.

### 9.2. Bảng so sánh cặp

| Comparison | N blocks | Median delta Gap (điểm %) | W/T/L | Raw p | Holm p | Rank-biserial | CI mô tả 95% |
|---|---:|---:|---|---:|---:|---:|---|
| WIR-GA vs B2 | ... | ... | ... | ... | ... | ... | ... |
| WIR-GA vs B3 | ... | ... | ... | ... | ... | ... | ... |

Cách viết kết luận khi đủ bằng chứng:

> Trên N block mạng thuộc tập test, WIR-GA có Mean Gap thấp hơn B3, với median chênh lệch ... điểm phần trăm và p hiệu chỉnh Holm bằng .... Kết quả được tổng hợp từ các chuỗi sự kiện dùng chung, mỗi thuật toán duy trì lịch sử lời giải riêng. FFR và churn tương ứng là .... Phạm vi kết luận là các benchmark và cấu hình đã khảo sát.

Nếu p_adj >= 0.05, viết “chưa đủ bằng chứng về khác biệt”, không viết “hai thuật toán bằng nhau”. Nếu chiều chênh lệch bất lợi, không dùng p nhỏ để tuyên bố WIR-GA tốt hơn. Báo cáo cả so sánh không có ý nghĩa thống kê.

## 10. Ablation, sensitivity và scalability

- **Ablation:** WIR-GA vs B2 kiểm tra phần tìm kiếm; WIR-GA vs B3 kiểm tra toàn bộ thiết kế khởi tạo/sửa so với giải từ đầu. Muốn quy tác động cho riêng một thành phần phải tạo biến thể chỉ khác đúng thành phần đó, cùng cấu hình còn lại.
- **Sensitivity:** thay lần lượt rho, lambda, số đường ứng viên hoặc tham số đã chọn; không dùng kết quả test để chỉnh lại cấu hình rồi báo như đánh giá chưa từng thấy.
- **Scalability D23:** một mạng `brain`, các tập luồng lồng nhau, 5–10 seed, mức vừa. Các mức số luồng không phải nhiều mạng độc lập; không dùng chúng làm các block Friedman để suy rộng qua mạng. Báo cáo đường tăng runtime, Gap, FFR và NR theo số luồng, nêu rõ phạm vi một topology.
- Cỡ thí nghiệm ablation/sensitivity và số mạng REPETITA mỗi cỡ còn chờ chốt. Ghi kết quả của các phần này là bổ sung/thăm dò trừ khi đã khóa một thiết kế xác nhận riêng.

## 11. Điều kiện trước khi chạy chính thức

- [ ] Hoàn tất WIR-GA và các baseline đã đăng ký; B5 chỉ đưa vào khi đã sẵn sàng.
- [ ] Hoàn tất runner, lưu CSV/trace và tổng hợp theo block.
- [ ] Khóa danh sách tập chỉnh/test và `network_group_id`; kiểm tra họ mạng/trùng dữ liệu.
- [ ] Khóa pha, bộ baseline, seed, số lần lặp, ngân sách và nhóm giả thuyết Holm.
- [ ] Đồng bộ code với D24; ghi riêng thời gian tập đường và tổng phản hồi.
- [ ] Cài lambda theo S0 chung cho Pha 2; cố định hệ số phạt đúng với LP bound.
- [ ] Kiểm tra 20 seed sự kiện và quy tắc ánh xạ seed thuật toán; không nhầm với 20 lần GA trên mỗi chuỗi.
- [ ] Kiểm tra LP index, Gap, FFR và lịch sử lời giải bằng một thí nghiệm nhỏ trên tập chỉnh.
- [ ] Xác minh trace trước khi dùng T_full; nếu chưa đủ, giới hạn báo cáo ở metric đo được.
- [ ] Khóa dung sai ties, phương pháp p-value, bootstrap/permutation seed và phiên bản thư viện.
- [ ] Kiểm tra không mất dòng/failure; kiểm tra ma trận đầy đủ trước kiểm định.
- [ ] Lưu thiết kế và cấu hình trước khi xem kết quả test; không dừng thu dữ liệu vì p vừa xuống dưới 0.05.

## 12. Tài liệu đối chiếu

Trong repo:

- [EVAL_METHODS.md](EVAL_METHODS.md): Mean Gap, FFR, churn và cách đo runtime.
- [DECISION_LOG.md](../project/DECISION_LOG.md): lưu ý thống kê, D12–D13, D20–D24.
- [PATH_REPRESENTATION.md](../methods/PATH_REPRESENTATION.md): lịch sử lời giải riêng, đường Yen và đường cũ chèn thêm.
- [HYPERPARAMETERS.md](../methods/HYPERPARAMETERS.md): tập chỉnh/test và nhóm tham số.
- [BASELINE.md](../methods/BASELINE.md), [TASKS.md](../project/TASKS.md): vai trò baseline và phần chưa triển khai.
- [evaluate.py](../src/core/evaluate.py), [generator.py](../src/events/generator.py): objective thực tế, seed sự kiện và LP bound.

Nguồn phương pháp:

- [SciPy — Friedman](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.friedmanchisquare.html): dữ liệu lặp, ties và giới hạn xấp xỉ chi-square.
- [SciPy — Wilcoxon](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html): giả thuyết về chênh lệch, tính độc lập, zero differences và lựa chọn cách tính p-value.

Khi triển khai, đối chiếu API với phiên bản SciPy trong môi trường đã khóa. Những quy tắc phân tích mới trong tài liệu này là đề xuất cho kế hoạch; chúng không thay thế việc ghi nhận quyết định và cập nhật code khi bắt đầu triển khai.
