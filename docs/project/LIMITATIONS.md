# Hạn chế của các quyết định

File này liệt kê **cái giá** của từng quyết định đã chốt: quyết định đó làm mất gì, kết quả bị ảnh hưởng ra sao, và ta giảm nhẹ hoặc ghi lại thế nào. Dùng làm nguồn cho phần Discussion (hạn chế) của báo cáo. Cập nhật lần cuối: 2026-11-26 (E14, E15).

Tài liệu liên quan: lý do của từng quyết định nằm ở `docs/project/DECISION_LOG.md` (ghi "mục N" là mục của file đó); việc còn chờ nằm ở `docs/project/TASKS.md`; cách xử lý dữ liệu nằm ở `docs/datasets/DATA_PREPARATION.md`.

Quy ước: mỗi hạn chế có mã (M, L, S, P, B, E, X) để tài liệu khác và báo cáo tham chiếu. Khi một quyết định thay đổi, sửa dòng tương ứng ở đây. Mục 7 là hạn chế của các quyết định **đang bàn**, chưa chốt.

## 1. Mô hình bài toán

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| M1 | Chỉ **mạng** thay đổi theo thời gian; tập luồng $K$ và lưu lượng $d_k$ giữ nguyên suốt kịch bản | Thực tế cứu hộ có luồng mới xuất hiện, luồng kết thúc, lưu lượng tăng giảm | Kết luận chỉ áp cho thay đổi về hạ tầng (đứt link, nghẽn, UAV tắt), không cho thay đổi nhu cầu | Ghi vào phạm vi của báo cáo |
| M2 | Chi phí cạnh $\propto d^2$ | Suy luận từ suy hao đường truyền (FSPL), không có nguồn trực tiếp cho bài toán định tuyến UAV | Thứ tự rẻ/đắt giữa các đường phụ thuộc vào số mũ 2 | `UAV_MODEL.md` mục 2 |
| M3 | Link lấy từ bản đồ mạng viễn thông có sẵn; UAV đứng yên tại tọa độ nút | Không dựng link theo tầm sóng (nếu dựng theo tầm thì số cặp trong tầm gấp 3,4–6,6 lần số link thật); không mô phỏng UAV bay hay đổi vị trí | Mạng thưa hơn một mạng UAV thật; không có lựa chọn "dời UAV" để sửa mạng | Giả định 3 |
| M4 | Không mô phỏng pin; "hết pin" = một UAV ngẫu nhiên tắt hẳn | Pin thật cạn dần và dự đoán được; ở đây sự kiện đến bất ngờ, không có báo trước | Không đo được lợi ích của việc định tuyến lại chủ động trước khi pin hết | `CLAUDE.md` mục 1; giả định 2 |
| M5 | Link vô hướng, hai chiều **dùng chung** một dung lượng | Dữ liệu REPETITA gốc có dung lượng riêng cho mỗi chiều | Mạng chật hơn dữ liệu gốc | Mục 2 (R3-a); giả định 6 |
| M6 | $\lambda = 1\times\bar c$, hằng số, tính một lần mỗi kịch bản; churn đếm **số luồng** đổi đường, không nhân theo lưu lượng | Không paper nào cho con số chuẩn; đổi đường luồng nhỏ bị phạt như luồng lớn | Kết quả churn phụ thuộc mức $\lambda$ đã chọn | Quét độ nhạy $0 / 0{,}5 / 1 / 2$ lần $\bar c$ (mục 17, D12; bỏ mức 0,1 ở mục 33) |
| M7 | Phạt bỏ luồng $M = 10\times$ | Chọn tay và cố định, không quét mức khác (chốt 2026-11-08) | Ở mức phạt khác, thứ tự xếp hạng thuật toán có thể đổi khi có luồng bị bỏ | Không |
| M8 | "Bước" $t$ là số thứ tự sự kiện; sự kiện sau chỉ đến khi thuật toán đã trả lời xong sự kiện trước | Thực tế sự kiện có thể đến dồn dập, trong lúc thuật toán còn đang chạy | Không đo được trường hợp thuật toán không kịp trả lời trước sự kiện kế tiếp | Mục 5; ghi vào giả định của báo cáo |

## 2. Dữ liệu

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| L1 | Chỉ dùng $\rho$ (mức tải) để điều khiển độ khó; bỏ $\gamma$ (cỡ luồng) | Tăng $\rho$ thì luồng lớn nhất cũng to lên, nên không tách riêng được hai tác động "mạng chật" và "luồng to" | Phân tích độ nhạy theo $\rho$ trộn lẫn hai yếu tố | Mục 2; ghi vào báo cáo |
| L2 | Dữ liệu được chỉnh: co lưu lượng theo $\rho$, gộp cạnh có hướng, bỏ luồng giữa hai mảnh không nối nhau | Instance không còn là dữ liệu gốc; so trực tiếp với kết quả công bố trên SNDlib/REPETITA không được | Không đặt được kết quả cạnh các con số trong paper khác | Giả định 4; nêu rõ chỉnh sửa (giấy phép CC BY 4.0 yêu cầu) |
| L3 | Dung lượng SNDlib = **module đầu tiên** | Bỏ qua dung lượng lắp sẵn và các module lớn hơn | Dung lượng mỗi link nhỏ hơn mạng thật; được bù một phần nhờ hiệu chuẩn $\rho$ | Mục 17 (D6a) |
| L4 | Xóa nút REPETITA ở tọa độ (0, 0) | Mất các luồng có đầu mút ở những nút này: trung vị 36% số luồng ở 169 mạng | Instance REPETITA nhỏ hơn và có thể dễ hơn dữ liệu gốc | Mục 16 (D14); giả định 9 |
| L5 | Giữ nguyên nút trùng vị trí; nhưng thay mạng bị bốc mà có từ 25% link ngắn hơn 30 m (D25) | 91/251 mạng có link gần như miễn phí (tọa độ chỉ chính xác đến mức thành phố). Mạng bị thay đều thuộc loại tọa độ thô, nên tập chọn lệch về mạng có tọa độ chi tiết; ngưỡng 25% chọn tay | Mạng có 10–25% link gần miễn phí vẫn còn (cao nhất 19%); kết luận chỉ chắc cho mạng có tọa độ đủ chi tiết | Mục 2 (R4-a); `DECISION_LOG.md` mục 26; `SELECTION.json` ghi các mạng bị thay |
| L6 | Độ dài link = haversine (đường chim bay trên mặt cầu), thu bằng một hệ số chung; không còn tọa độ phẳng | Không tính địa hình; không có tọa độ 2D cho hình học phẳng (tầm phủ sóng, UAV di chuyển) | Nếu sau này cần hình học phẳng thì phải dựng lại tọa độ | `PROJECTION.md` mục 0; D27 |
| L7 | Bỏ giới hạn số chặng của SNDlib | Ở `dfn-gwin`, giới hạn này loại 68% đường ứng viên; bỏ đi thì mạng này không còn là bài toán gốc | Instance `dfn-gwin` dễ hơn bản gốc | Mục 18 (D6b); giả định 11 |
| L8 | REPETITA: **1 ma trận lưu lượng** mỗi mạng, bốc ngẫu nhiên (thay vì cả 5) | Mất phần biến thiên giữa các ma trận của cùng một mạng (tương quan trung vị chỉ 0,42) | Kết quả mỗi mạng phụ thuộc ma trận được bốc | Mục 20; seed cố định (`make_rng(seed, 5)`) để tái lập |
| L9 | Bỏ bản chụp trùng lặp: bỏ bản giống bản đã giữ từ **90%** trở lên | Ngưỡng 90% chọn tay; so link theo tọa độ chưa được kiểm thử; các bản còn lại của cùng một mạng gốc (ví dụ `Garr`) vẫn chung một phần bản đồ, nên không hoàn toàn độc lập, nhưng vẫn được tính là các block riêng | p-value có thể hơi lạc quan với các mạng gốc còn nhiều bản | Mục 22 |
| L10 | Thí nghiệm chính chỉ dùng mạng có **tối đa 2000 luồng**; mạng nhiều hơn (SNDlib: `brain` 14.311 luồng; Topology Zoo: ước tính khoảng 12% mạng) bị loại, chỉ `brain` có mặt trong thí nghiệm scalability | Mất các mạng lớn nhất ở thí nghiệm chính; ngưỡng 2000 chọn theo ngân sách 30 s, không có cơ sở khác | Kết luận chính không nói về mạng trên 2000 luồng; phần đó chỉ có ở thí nghiệm scalability trên một bản đồ (E7) | Mục 23 (D22, D23); thay quyết định D8 (mục 19) |
| L11 | Dữ liệu tải từ bản sao GitHub | Chưa đối chiếu sha256 với bản chính thức (V6); đơn vị `bw`, `delay` của REPETITA chỉ là suy luận (V8) | Nếu bản sao khác bản chính thức thì instance sai | V6, V8; ghi sha256 vào `MANIFEST.json` |

## 3. Sự kiện

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| S1 | Sự kiện không tắt nguồn/đích của luồng và không cắt đứt mạng | Nhẹ hơn thảm họa thật, nơi cả vùng có thể mất liên lạc | Kết luận chỉ áp cho mức hư hại "còn cứu được" | Mục 2 (U3, U4); giả định 5 |
| S2 | **Quy tắc chặn**: sự kiện làm LP phải bỏ thêm luồng hoặc quá tải thêm thì bị từ chối | Kịch bản có thể ngắn hơn 10 sự kiện; ở mức nặng, `abilene`, `polska`, `nobel-us` chỉ có 3–5 sự kiện | Số sự kiện khác nhau giữa các mạng; mạng nhỏ đóng góp ít trạng thái hơn | Mục 14; báo cáo số sự kiện thực tế |
| S3 | `uav_shutdown` chỉ bật ở mạng có UAV chỉ làm trung chuyển | Chỉ 5/26 mạng SNDlib (`brain`, `ta2`, `zib54`, `sun`, `ta1`) và **không mạng REPETITA nào** có loại sự kiện này, vì ở các mạng khác mọi UAV đều là nguồn hoặc đích của luồng. Trong thí nghiệm chính chỉ còn **2 mạng test** (`ta1`, `zib54`): `brain` bị loại (D22), `ta2` nằm trong tập chỉnh, `sun` nằm trong tập độ nhạy (D31) | Bằng chứng về sự kiện "hết pin" yếu, cỡ mẫu rất nhỏ (2 mạng); kiểm định thống kê riêng cho loại này gần như không có sức mạnh | Mục 2 (phương án B); báo cáo tách theo loại sự kiện; V10 |
| S4 | Chọn đối tượng sự kiện theo tải của **LP tham chiếu** | Sự kiện không nhắm vào chỗ yếu của lời giải từng thuật toán | Công bằng giữa các thuật toán, nhưng chưa phải trường hợp xấu nhất cho từng thuật toán | Mục 5 |
| S5 | Mức tải chính của thí nghiệm động $\rho = 0{,}4$ | Mạng còn rộng chỗ; ở $\rho$ cao kịch bản bị quy tắc chặn cắt ngắn | Kết luận chính nói về mạng chưa chật; mạng chật chỉ thấy ở phần quét $\rho \in \{0{,}6;\ 0{,}8\}$ | Mục 2 |
| S6 | `*_top_frac` cố định 0,5 / 0,5 / 0,25; khoảng $\beta$ cố định | Không quét | Không biết kết quả nhạy thế nào với cách chọn đối tượng sự kiện | Mục 14, 15 |

## 4. Biểu diễn đường đi

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| P1 | Mỗi luồng chỉ chọn trong **10 đường Yen rẻ nhất** (D2) | Đường tốt nhất có thể nằm ngoài 10 đường (từ D37 đã giảm bằng đường LP, P6); Yen bỏ qua dung lượng nên ở mạng chật, cả 10 đường có thể cùng đi qua một link đầy | "Tối ưu" của MILP chỉ là tối ưu **trong tập**; một luồng có thể bị bỏ dù vẫn có đường vừa dung lượng ở ngoài tập; gap so với LP gồm cả phần mất do tập đường | Mục 2; quét $K$ trong `configs/candidates.yaml` cho độ nhạy |
| P2 | Chèn thêm đường cũ của luồng nếu còn hợp lệ, **chỉ cho thuật toán dùng lời giải cũ** (D32) | Thuật toán giải từ đầu nhận tập Yen ∪ LP không có đường cũ; đường cũ khác nhau giữa các thuật toán dùng lời giải cũ, nên từ sự kiện thứ hai trở đi tập đường của chúng không hoàn toàn giống nhau. Thuật toán giải từ đầu không chọn được đường cũ nằm ngoài top-10 nên churn của chúng có thể cao hơn một chút | Lệch có chủ ý khỏi luật "cùng một tập"; chỉ cùng nền Yen | `PATH_REPRESENTATION.md` mục 4, 7 |
| P3 | Cập nhật tập đường tăng dần, dùng chung (D21) | Chỉ đúng khi sự kiện **chỉ xóa** cạnh/nút hoặc giảm dung lượng. Nếu sau này thêm sự kiện khôi phục link hoặc đổi chi phí thì phải dựng lại từ đầu. Mỗi lần đứt link/tắt UAV vẫn phải tính lại 30–90% luồng | Tốc độ tăng chỉ khoảng 2,4–3 lần, chưa đủ cho mạng cỡ `brain` | Mục 21, 22; test so với dựng lại từ đầu (I21) |
| P4 | Yen dùng NetworkX (Python thuần) | Chậm ở mạng nhiều luồng: khoảng 6–9 ms mỗi luồng | Đặt giới hạn trên cho cỡ mạng chạy được trong ngân sách | Mục 20 |
| P5 | Thời gian cập nhật tập đường **tính riêng**, ghi ở cột riêng, không trừ vào 30 s của thuật toán (D24) | Thời gian báo cáo của thuật toán không gồm toàn bộ thời gian từ lúc sự kiện xảy ra đến lúc có lời giải; ở 14.311 luồng, việc cập nhật tập đường mất khoảng 40–80 s mỗi sự kiện (số do bạn nêu); chạy thử scalability 2026-11-26 (một seed) đo được `path_set_time` tối đa 117,2 s ở K = 14.311 (`DECISION_LOG.md` mục 63), hơn cả 30 s | Kết luận "nhanh hơn" chỉ đúng cho phần tìm lời giải; thời gian thật từ sự kiện đến lời giải dài hơn, nhất là ở mạng lớn | Mục 23 (D24); báo cáo phải đưa cột thời gian tập đường bên cạnh thời gian thuật toán; quy tắc áp cho mọi thí nghiệm (chốt 2026-11-05) |
| P6 | Tập đường chính là $\Pi^{+}$ = Yen ∪ đường LP (D37, đã cài) | LP vừa là cận dưới vừa là nguồn đường, nên gap nhìn nhỏ hơn một phần do cách dựng tập (đo ở V16: MILP trên tập mới chạm cận dưới LP ở `germany50` ρ = 0,8, xem `DECISION_LOG.md` mục 54); tập thêm rất ít đường (trung bình 0,05–0,3 đường mỗi luồng ở mạng chật), GA không chậm đi rõ rệt trên 3 mạng đã thử | Có biến thể Yen thuần (`lp_paths: false`) để so sánh; báo cáo nêu rõ | `PATH_REPRESENTATION.md` mục 9, `PATH_PROPOSAL.md` mục 9 |

## 5. Thuật toán baseline

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| B1 | MILP dùng `scipy.milp`, không có warm start thật; thay bằng "trả lời giải tốt hơn giữa MILP và greedy" | Solver không được dùng lời giải greedy để cắt nhánh sớm | MILP có thể yếu hơn so với khi dùng solver có MIP start | Mục 18 (D16); I20 (chuyển sang `highspy`, để sau) |
| B2 | MILP cùng ngân sách 30 s như mọi thuật toán | Ở mạng lớn MILP thường hết giờ, chỉ còn là một heuristic | Không có lời giải tối ưu thật để so ở mạng lớn; chất lượng chỉ đo qua gap với LP | Mục 18; gap luôn tính với cận LP |
| B3 | B4 trả lời giải tốt hơn giữa MILP và B2 (D33) | B4 không phải MILP "thuần" | B4 không bao giờ tệ hơn B2, kể cả khi MILP hết giờ | Mục 10, 42; `meta["picked"]` ghi bên thắng |
| B5 | B2 không đổi đường của luồng còn hợp lệ; đuổi luồng lớn nhất trước | Không tối ưu chi phí; luật đuổi chưa đo lại ở cấu hình sự kiện hiện tại | Chi phí của B2 có thể tăng dần qua các sự kiện (chưa đo) | Mục 9, 11; V12 |
| B6 | Các lựa chọn tự đặt khi cài baseline (`fit_tol`, luật Deb của B4, ...) | Chưa được xác nhận | Có thể phải chạy lại nếu đổi | `TASKS.md` D15 |
| B7 | Lưới chỉnh GA nhỏ (tham số và lưới do người cài đặt GA chọn), chỉnh trên 11 mạng riêng (tập chỉnh: 4 SNDlib + 7 Zoo) | Không chỉnh các tham số được giữ cố định; GA có thể chưa ở cấu hình tốt nhất | Thuật toán dựa trên GA (B3, WIR-GA) có thể bị đánh giá thấp | `HYPERPARAMETERS.md` mục 5; D11 |

## 6. Thiết kế thí nghiệm và thống kê

| # | Quyết định | Hạn chế | Ảnh hưởng tới kết quả | Giảm nhẹ / ghi ở đâu |
|---|---|---|---|---|
| E1 | 20 seed sự kiện (mức thấp nhất của khoảng 20–30 trong đề) | Trung bình mỗi mạng kém chính xác hơn 30 seed | Độ tin cậy mỗi mạng thấp hơn chút; sức mạnh kiểm định gần như không đổi vì đơn vị là mạng | Mục 17 (D13) |
| E2 | Đơn vị thống kê là **mạng** | Số mẫu = số mạng test (17 SNDlib + 51 Topology Zoo = 68 mạng), không phải số lần chạy | Khó thấy khác biệt nhỏ giữa các thuật toán | Mục 1 |
| E3 | Tách tập chỉnh / tập test theo mạng (11 mạng chỉnh và 11 mạng độ nhạy, mỗi tập 4 SNDlib + 7 Topology Zoo; D10, D31) | 22 mạng này không vào bảng kết quả chính; tập test lệch về Zoo (51 so với 17 SNDlib) | Tập test SNDlib nhỏ hơn; kết quả gộp thiên về kiểu mạng Zoo | Mục 15, 25; báo cáo chia bảng theo nguồn bên cạnh bảng gộp |
| E4 | Ngân sách là **thời gian thật** 30 s mỗi sự kiện | Số đo trên máy này (WSL) dao động khoảng 2 lần giữa các ngày; kết quả phụ thuộc máy | Khó tái lập chính xác; so sánh có nhiễu do máy | Chạy mọi thuật toán trên cùng máy; ghi số lần gọi fitness bên cạnh thời gian |
| E5 | Phần lớn số đo làm căn cứ chỉ chạy **một seed** | Các ngưỡng, ước tính thời gian có thể lệch | Một số quyết định (ngưỡng, ngân sách) có thể phải xem lại | V13 đã đo 2026-11-18 (`DECISION_LOG.md` mục 55, 56); `DATA_PREPARATION.md` mục 7 |
| E6 | Một phần script đo tạm nằm ngoài repo (số sự kiện đã có `scripts/scenario_stats.py`) | Chưa tái lập được các số đo còn lại bằng một lệnh | Người khác không kiểm lại được số đo | I17 |
| E7 | Thí nghiệm scalability: một bản đồ (`brain`, 161 nút), số luồng 1000–14.311, mức "vừa", **5 seed**, 6 thuật toán B2, MILP, B4, B5, B3, WIR-GA (D23; chốt 2026-11-26, `DECISION_LOG.md` mục 63) | Ít seed hơn thí nghiệm chính (20); một bản đồ nên không tổng quát về hình dạng mạng; chưa đo thời gian chạy thật (ước tính 15–30 giờ) | Kết luận về cỡ lớn chỉ áp cho mạng giống `brain`; sức mạnh kiểm định thấp hơn | Mục 23 (D23); báo cáo ghi rõ lý do dùng ít seed |
| E8 | Chỉnh tham số dùng tập chỉnh (11 mạng), độ nhạy và ablation dùng tập độ nhạy (11 mạng) riêng (chốt 2026-11-08, D31; trước đó dùng chung 12 mạng) | Mỗi tập chỉ 11 mạng, ít hơn trước; mạng độ nhạy chưa dùng để chọn tham số | Độ nhạy và ablation không bị lạc quan vì chọn tham số trên chính chúng, nhưng nhiễu hơn vì ít mạng. So sánh B3 với WIR-GA vẫn công bằng vì cùng tham số | `HYPERPARAMETERS.md` mục 5.1; báo cáo ghi rõ; kết luận chính chỉ dựa trên tập test |
| E9 | Mỗi kịch bản chạy mỗi thuật toán **một lần**, seed thuật toán = chỉ số seed kịch bản (chốt 2026-11-05) | Không đo riêng độ dao động giữa hai lần chạy GA của cùng một kịch bản | Độ biến thiên của GA và của chuỗi sự kiện lẫn vào nhau; kiểm định gom theo mạng nên ít ảnh hưởng | Mục 25 |
| E10 | Độ nhạy và ablation dùng **10 seed** (chốt 2026-11-05; X3 cũ) | Thấp hơn con số 20–30 trong đề; mỗi mạng có ít chuỗi sự kiện hơn thí nghiệm chính | Độ tin cậy mỗi mạng thấp hơn; vì đơn vị thống kê là mạng (11 mạng) nên sức mạnh kiểm định giảm ít | Báo cáo giải thích lý do (tốn máy); kết luận chính dùng 20 seed trên tập test |
| E11 | Số mạng Topology Zoo mỗi cỡ: 25 / 30 / 10 (chốt 2026-11-05; X4 cũ) | Chỉ dùng 65 trong 181 mạng còn sau lọc (251 mạng dùng được) | Kết quả phụ thuộc tập mạng được bốc | Mục 24; bốc ngẫu nhiên có seed, chạy lại cho đúng kết quả cũ |
| E12 | Chỉnh tham số (tuning) dùng **5 seed** mỗi mạng (chốt 2026-11-09) | Ít hơn độ nhạy (10) và thí nghiệm chính (20); xếp hạng 9 cấu hình GA có thể nhiễu, hai cấu hình gần nhau có thể bị xếp sai do may rủi | Cấu hình GA chọn ra có thể không phải tốt nhất; ảnh hưởng nhỏ vì chọn theo hạng trung bình trên 11 mạng × 5 seed = 55 kịch bản mỗi cấu hình | Chọn vì tiết kiệm máy (495 kịch bản thay cho 1980); tuning không phải kiểm định thống kê nên không cần 20 seed; kết luận chính vẫn dùng 20 seed trên tập test. Không chạy vòng hai (chỉ top 3 với thêm seed) |
| E13 | Chỉ số thời gian dùng để kiểm định là $T_{\text{feas}}$ chặn ở 30 s: lượt `NR` được gán 30 s (D34, chốt 2026-11-15) | 30 s là mức chặn, không phải thời gian thật của lượt `NR`; chỉ số trộn "thành công nhanh" với "không thành công"; thưởng lời giải dùng được sớm dù chưa tốt | Thuật toán hay thất bại bị phạt đúng bằng mức tệ nhất; nếu hầu hết lượt đạt tức thời hoặc chạm trần thì chỉ số mất khả năng phân biệt | Báo cáo kèm tỉ lệ đạt và median trên lượt đạt; đọc cùng Mean Gap; chạy thử nhỏ trước khi khóa (`STATISTICAL_TESTING_PLAN.md` mục 1, 6) |
| E14 | Chỉnh tham số chấm theo **mục tiêu đầy đủ** (có λ·chi phí đổi đường, cột `ratio`), còn kết quả cuối báo **Gap không phạt churn** (chốt 2026-11-26) | Hai thước đo khác nhau: cấu hình thắng ở bước chỉnh có thể không phải cấu hình có Gap thấp nhất | Một vài tham số đã chọn (`pop_size`, `mutation_genes`, `memory_frac`, `order`) có thể khác nếu chấm theo Gap; chưa chấm lại | Giữ nguyên vì thuật toán tối ưu mục tiêu đầy đủ; ghi rõ trong báo cáo (Experimental Setup); chấm lại bằng `scripts/tune_ga.py --score` được nếu có CSV thô (đang ở máy chạy, không có trong git); `DECISION_LOG.md` mục 61 |
| E15 | Khối lượng luồng bị bỏ **tính ngược** từ `objective` thay vì ghi thành cột riêng (chốt 2026-11-26) | Chỉ đúng khi `evaluate` và file kịch bản (`drop_penalty`) không đổi | Nếu ai đổi cách tính mục tiêu hoặc sinh lại kịch bản thì con số sai mà không báo lỗi trừ khi vượt 100% | Đã kiểm tra khớp thật trên cả 7 thuật toán; script báo `bad_volume`; `RUN_NOTES.md` mục 3; `EVAL_METHODS.md` mục 4 |

## 7. Quyết định đang bàn: hạn chế sẽ phát sinh

Hiện không có quyết định nào đang bàn. (X1–X4 đã chốt ngày 2026-11-05 và chuyển thành L10, P5, E7, E10, E11.) Khi có quyết định mới đang bàn, thêm dòng vào đây với mã X.
