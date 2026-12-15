# Lưu ý cho thành viên khi chạy thí nghiệm

Đọc trước khi chạy. Bảng phân việc và deadline nằm ở `docs/project/WORKS.md` (file cục bộ, không có trên git). Các đợt chạy chính, độ nhạy, ablation, scalability và bảng tĩnh đã xong (2026-12); các lưu ý dưới đây dùng khi chạy lại.

**1. Máy nào của ai** 

| Máy | Người | Seed thí nghiệm chính | Seed ablation, độ nhạy | Seed scalability | Việc thêm |
|---|---|---|---|---|---|
| 1 | thành viên 1 | 0–3 | 0–1 | 0 | Tuning WIR-GA (mục 2) |
| 2 | thành viên 2 | 4–7 | 2–3 | 1 | Tuning GA (mục 6); giữ kết quả để gộp |
| 3 | thành viên 3 | 8–11 | 4–5 | 2 | Tuning B5 (mục 11) |
| 4 | thành viên 4 | 12–15 | 6–7 | 3 | — |
| 5 | thành viên 5 | 16–19 | 8–9 | 4 | Chạy thêm B1 cho mọi seed 0–19 (mục 22); LP không cần chạy riêng |

**2. Luôn chạy bằng `--machine m`.** Dùng đúng số máy của mình (thành viên 2 luôn là `--machine 2`), không tự gõ `--first-seed` / `--n-seeds` để chọn dải seed. Chạy nhầm số máy là chạy trùng seed của người khác và bỏ trống seed của mình. Ví dụ: `uv run python scripts/run_experiment.py --dataset sndlib --split test --machine 2 --name main`. Làm đủ cho cả `sndlib` và `topology_zoo`.

**2b. Độ nhạy:** chạy bằng `scripts/run_sensitivity.py --machine m --workers 7 --name sens` (seed 0–1, ..., 8–9, chọn theo `--machine` như trên). S₀ cho `k_paths` 5 và 20 đã tạo bằng `--prepare-initial` và đã commit (`data/initial/rho0.4_k5_lp/`, `rho0.4_k20_lp/`, `DECISION_LOG.md` mục 62); thiếu S₀ thì lệnh dừng. Bị ngắt thì chạy lại đúng lệnh đó kèm `--resume <RUN_DIR>`.

**2c. Scalability:** `scripts/run_experiment.py --dataset sndlib --experiment scalability --machine m --name scal` (mặc định chạy 5 mức `brain@K*` ở mức vừa, 6 thuật toán của `configs/scalability.yaml` (không B1), 1 seed mỗi máy: seed m−1). Cần có kịch bản `data/scenarios/rho0.4/excluded/sndlib/brain@K*/` và S₀ `data/initial/rho0.4_lp/sndlib/brain@K*.json` (đã tạo một lần và đã commit, `DECISION_LOG.md` mục 63); thiếu S₀ thì lệnh dừng trước khi tạo thư mục run.

**2d. Ablation WIR-GA:** `scripts/run_ablation.py --machine m --workers 7 --name abl` (8 biến thể của `configs/wir_ga.yaml`, chỉ WIR-GA, tập độ nhạy, mức vừa, λ = 1 × c̄, seed 0–1, ..., 8–9 theo `--machine`; S₀ chính đã có). Bị ngắt thì chạy lại đúng lệnh đó kèm `--resume <RUN_DIR>`.

**3. Sau khi chốt tham số khi không được đổi.** Không đổi file trong `configs/*.yaml`, không đổi code thuật toán. Trước khi chạy, `git pull` nhánh `main` đã đóng băng và kiểm tra `pytest` qua. **Khối lượng luồng bị bỏ** được tính ngược từ CSV (`EVAL_METHODS.md` mục 4), nên không cần chạy thêm gì, nhưng đừng đổi `src/core/evaluate.py`, đừng bỏ hay đổi tên các cột `objective`, `cost`, `lam`, `churn`, `overload`, `n_dropped`, `n_invalid` của CSV, và đừng sinh lại file kịch bản trong `data/scenarios/`.

**4. Một lần chạy một thư mục.** Mỗi lần bấm lệnh tạo một thư mục `<run>` mới. Nếu bị ngắt (mất điện, tắt máy), chạy lại bằng `--resume <RUN_DIR>` với **đúng thư mục cũ** để bỏ qua kịch bản đã xong. Đừng bấm lại lệnh gốc, vì nó tạo thư mục mới và chạy lại từ đầu. Không chạy hai lệnh cùng ghi một thư mục.

**5. Dùng máy cho đúng.**
- Mỗi máy dùng 7 tiến trình. Khi máy đang chạy, không mở việc nặng khác (build, tuning, trình duyệt nhiều tab), vì máy đầy tải làm MILP chậm đi (trên mạng lớn `ta2` tới 2,6–3,1 lần, `DECISION_LOG.md` mục 56) và làm sai thời gian đo.
- Tắt chế độ ngủ / tự khóa máy; cắm sạc; với WSL thì giữ cửa sổ terminal mở hoặc dùng `tmux`.
- Không đổi số lõi / RAM giữa chừng.

**6. Kết quả: không ghi đè, không đổi tên.** Mỗi máy ghi vào `results/` trên máy mình. Không sửa tay CSV, không đổi tên file, không xóa kịch bản. Mọi máy gửi kết quả chính cho thành viên 2 để gộp.

**7. Không tự đổi mô hình bài toán.** Không đổi unsplittable, số luồng K, mục tiêu có λ, quy tắc sự kiện (sự kiện không bao giờ xóa nút đầu cuối), cách chia mạng tuning / độ nhạy / test (D31). Muốn đổi phải hỏi nhóm và ghi vào `DECISION_LOG.md`.

**8. Bài viết.** Mọi bản nháp viết trong LaTeX. Nói đúng cái gì đã chạy, cái gì chưa kiểm tra; không viết kết quả khi chưa có số.
