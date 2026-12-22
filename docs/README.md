# Mục lục tài liệu

| Thư mục | File | Nội dung |
|---|---|---|
| `project/` | `PROJECT_ARCHITECTURE.md` | Cách code được tổ chức, dòng chảy dữ liệu, bảng đối chiếu code với thiết kế |
| | `DECISION_LOG.md` | Quyết định đã đưa ra và việc đã làm, kèm lý do |
| | `TASKS.md` | Việc còn chờ: cần chốt, cần đo, cần cài |
| | `LIMITATIONS.md` | Giả định và hạn chế |
| `methods/` | `PATH_REPRESENTATION.md` | Biểu diễn đường đi (nền Yen K=10 + đường LP, D37; + đường cũ cho thuật toán dùng lời giải cũ, D32) |
| | `BASELINE.md` | Các baseline (LP, MILP, B1–B5) |
| | `PIPELINES.md` | Sơ đồ từng bước của mọi thuật toán (B1–B5, MILP, WIR-GA), kèm toán tử và giá trị tham số |
| | `HYPERPARAMETERS.md` | Siêu tham số nhóm A/B/C, quy trình chỉnh, tập chỉnh/test |
| | `WIR_GA.md` | Thuật toán đề xuất WIR-GA: ba thành phần W, I, R, tính chất, tham số, ablation |
| | `PATH_PROPOSAL.md` | Đường LP trong tập đường chính (D37, đã cài, I27): lập luận, độ phức tạp, code, kế hoạch đo; bản ngắn ở `PATH_REPRESENTATION.md` mục 9 |
| | `ALGORITHM_COMPARISON.md` | Cách so sánh thuật toán công bằng, số seed, chi phí chạy, khác biệt so với đề xuất của nhóm |
| `evaluation/` | `EVAL_METHODS.md` | Các độ đo (gap, FFR, churn, runtime) |
| | `STATISTICAL_TESTING_PLAN.md` | Kế hoạch kiểm định thống kê |
| | `SOTA_COMPARISON.md` | Đối chiếu SOTA, đánh giá MILP/B4 và kiểm chứng Edge-MILP toàn đồ thị (I29) |
| `datasets/` | `sndlib.md`, `topology_zoo.md` | Mô tả dữ liệu gốc |
| | `DATA_PREPARATION.md` | Làm sạch, lọc, chọn mạng |
| | `UAV_MODEL.md`, `PROJECTION.md` | Đổi mạng thành mạng UAV, độ dài link haversine |
| `events/` | `EVENTS.md`, `EVENTS_GENERATION.md` | Các loại sự kiện và cách sinh kịch bản |
| `guide/` | `ALGORITHM_GUIDE.md` | Hướng dẫn viết và chạy một thuật toán (cho người cài baseline) |
| | `DATA_LAYOUT.md` | Cấu trúc file kịch bản (`data/scenarios/`) và file kết quả (`results/`), ý nghĩa từng cột |
| | `RUN_NOTES.md` | Lưu ý cho thành viên khi chạy thí nghiệm trên 5 máy (seed của từng máy, lệnh chạy, `--resume`, không ghi đè) |
| `references/` | PDF | Paper tham khảo |
