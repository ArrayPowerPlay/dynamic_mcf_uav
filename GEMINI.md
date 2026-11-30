# CLAUDE.md — Dynamic min-cost flow cho mạng relay UAV

> **Lưu ý đồng bộ:** `CLAUDE.md` và `GEMINI.md` luôn được đồng bộ giống hệt nhau; khi sửa một file thì phải cập nhật file kia tương ứng ngay để hai file luôn trùng khớp.

Project môn Tính toán tiến hóa. 

**Pha 1:** Baseline trên benchmark công bố.

**Pha 2:** Nghiên cứu mở rộng (Tối ưu động/online).

## 1. Bài toán
- **Bối cảnh:** Sau thiên tai, đội UAV làm relay, chuyền dữ liệu đa chặng từ đội cứu hộ/camera/cảm biến về trung tâm chỉ huy.
- **Tĩnh:** 
    - Multi-commodity min-cost flow **không tách luồng** (unsplittable). 
    - $K$ luồng, luồng $k$ có $(s_k, t_k, d_k)$, đi trọn trên một đường $P_k$. 
    - Tải mỗi cạnh $e$ không vượt $u_e$. 
    - Cực tiểu: $\sum_{k} d_k \sum_{e \in P_k} c_e$. 
    - NP-hard. Sử dụng bản LP (cho tách luồng) làm cận dưới.
- **Động:** Mạng $G_t$ thay đổi theo chuỗi sự kiện: đứt link, nghẽn (giảm capacity), UAV tự ngắt (xóa nút + cạnh liên quan). Sau mỗi sự kiện phải có lại các đường hợp lệ thật nhanh.
- **Mục tiêu động:** 
    - Tổng chi phí $+ \lambda \cdot$ churn (số luồng bị đổi đường so với lần trước). 
    - $\lambda = 0$ ở Pha 1. 
    - Luồng không còn đường tới đích được bỏ nhưng bị phạt rất lớn.
- **Pin:** Dataset không có dữ liệu pin nên không mô phỏng; "UAV hết pin" = sự kiện ngẫu nhiên chọn 1 UAV tự ngắt.

## 2. Yêu cầu của đề
- Đóng góp: "Cập nhật nhanh data routes đa chặng sau link failure, congestion hoặc UAV hết pin; dynamic flow thay vì solve-from-scratch."
- Dataset: SNDlib, Topology Zoo, Internet2/GEANT. Tham khảo: Ni et al. (2026), UAV communication relay planning.
- Cần: Baseline mạnh, ít nhất một cơ chế cải tiến kiểm chứng được, phân tích độ phức tạp.
- Thực nghiệm: 20–30 seed, kiểm định thống kê; đánh giá objective, runtime, robustness, feasibility, scalability, sensitivity; ablation.
- Báo cáo như bài báo bao gồm: Abstract, Introduction, Related Work, Proposed Method, Experiment Results, Discussion, Conclusion.

## 3. Hướng đã chọn
- **Pha 2:** Tối ưu động/online (chính) + constraint repair (công cụ bên trong). Đa mục tiêu (cost vs churn, NSGA-II) đã bỏ (`docs/project/DECISION_LOG.md` mục 29, 2026-11-07).
- **Câu hỏi:** Xuất phát từ lời giải cũ, sửa chỗ hỏng rồi để GA cải thiện (WIR-GA) có nhanh hơn, gap nhỏ, ít churn hơn giải lại từ đầu không?
- **Mạng UAV:** Mỗi nút là một UAV, độ dài link = khoảng cách haversine, thu để hai nút xa nhất cách 10 km (không dùng tọa độ phẳng); cost cạnh $\propto$ bình phương khoảng cách; capacity = 1 module SNDlib.
- **Sự kiện (có seed):** 10 sự kiện/kịch bản, trộn 3 loại (đứt cạnh chở nhiều luồng; giảm 1–3 cạnh còn 40–80%; xóa 1 UAV ngẫu nhiên), 3 mức nhẹ/vừa/nặng.
- **Biểu diễn đường đi (đã chốt D2, 2026-10-27):** Mỗi luồng chọn trong tập Yen $K=10$ đường rẻ nhất trên mạng hiện tại (cập nhật sau mỗi sự kiện, dùng chung cho mọi thuật toán (D21); thời gian cập nhật ghi ở cột riêng, không trừ vào time limit của thuật toán (D24)), cộng đường cũ nếu còn hợp lệ **chỉ cho thuật toán dùng lời giải cũ** (B2, B4, B5, WIR-GA); thuật toán giải từ đầu (B1, MILP, B3) không nhận đường cũ (D32, 2026-11-14). Mọi thuật toán chọn trong cùng nền Yen. **Từ D37 (2026-11-17, đã cài, I27):** tập đường chính là Yen ∪ đường của lời giải LP (`docs/methods/PATH_REPRESENTATION.md` mục 9); `lp_paths: false` = Yen thuần, làm biến thể so sánh.
- **Giao diện chung:** `solve(network, demands, old_solution, time_limit)`.
- **Baseline (chi tiết `docs/methods/BASELINE.md`):** Cận dưới LP; MILP từ đầu; B1 greedy; B2 chỉ sửa cục bộ (repair-only); B3 GA từ đầu; B4 MILP biết lời giải cũ (phạt churn); B5 sửa rồi leo đồi (đã đồng ý). Đã cài trên lớp `Algorithm`: B1, B2, MILP từ đầu, B3 (`ga_scratch`, trên khung GA chung `ga_base.py`), B4 (`milp_old`), B5 (`repair_ls`), WIR-GA (`wir_ga`). Chi tiết GA (toán tử, con số) do người cài đặt chốt, xem `docs/guide/ALGORITHM_GUIDE.md` mục 8.

## 4. Quy ước
- Python 3, type hint, PEP 8; comment đầu file, docstring cho class/hàm; code và comment bằng tiếng Anh, ngắn gọn.
- Thư viện: NetworkX, NumPy, SciPy, OR-Tools/HiGHS, PuLP, DEAP (tùy chọn), scikit-posthocs. Không thêm thư viện khác khi chưa hỏi; thêm bằng `uv add` (cập nhật `pyproject.toml` + `uv.lock`).
- Không hard-code tham số (`configs/*.yaml`). Dùng `numpy.random.Generator` có seed; không random toàn cục.
- Chỉ một hàm evaluate chung tính cost/overload/feasible; không tự tính ở nơi khác.
- So sánh cùng ngân sách time limit (số lần gọi fitness chỉ ghi lại để thống kê). Kết quả thô ra CSV trong `results/`, hình trong `figures/`; không ghi đè.
- Tái lập được bằng một lệnh; có script tải SNDlib. `pytest` cho loader/evaluate.

## 5. Cách làm việc
- Tiếng Việt, giải thích ngắn, nêu giả định; nói đúng cái gì đã chạy/chưa kiểm tra.
- Thay đổi lớn: nêu kế hoạch, chờ duyệt rồi mới code. Yêu cầu chưa rõ: hỏi lại.
- Không tự ý đổi mô hình bài toán (unsplittable, K luồng, mục tiêu có $\lambda$) khi chưa thống nhất.
- Sửa lỗi: tái hiện end-to-end trước. Chạy thử tham số nhỏ trước khi chạy full.
- Không xóa/ghi đè dữ liệu hoặc file khi chưa đọc và chưa được yêu cầu.
