# Sơ đồ pipeline của từng thuật toán

Mỗi mục gồm một sơ đồ, bảng tham số và các chi tiết dễ hiểu nhầm. Nội dung lấy từ code trong `src/algorithms/` và giá trị trong `configs/*.yaml` (đối chiếu ngày 2026-12-22). Lý do chọn từng thuật toán và kết quả nằm ở `BASELINE.md` và `WIR_GA.md`; file này chỉ trả lời **"thuật toán chạy từng bước như thế nào"**.

| Mục | Thuật toán | Tên trong code | Dùng lời giải cũ? | Dừng khi nào |
|---|---|---|---|---|
| 1 | Khung chung mỗi sự kiện | `src/experiments/run.py` | | |
| 2 | Hai khối dùng lại: xếp tham lam, đuổi luồng | `greedy_route`, `evict_overloaded` | | |
| 3 | B1: tham lam | `greedy` | Không | Xong một lượt |
| 4 | B2: chỉ sửa cục bộ | `repair` | Có | Xong một lượt |
| 5 | MILP từ đầu | `milp` | Không | Chứng minh tối ưu hoặc hết 30 s |
| 6 | B4: MILP biết lời giải cũ | `milp_old` | Có | Chứng minh tối ưu hoặc hết 30 s |
| 7 | B5: sửa rồi leo đồi | `repair_ls` | Có | Hết cách cải thiện hoặc hết 30 s |
| 8 | B3: GA từ đầu | `ga_scratch` | Không | Hết 30 s |
| 9 | WIR-GA (đề xuất) | `wir_ga` | Có | Hết 30 s |

Cận dưới LP không có sơ đồ: đó là một bài quy hoạch tuyến tính giải một lần để làm mốc tính Gap, không phải thuật toán định tuyến (`BASELINE.md` mục 1).

**Ký hiệu.** $K$: số luồng. $d_k$: lưu lượng của luồng $k$. $u_e$: dung lượng của link $e$. $c(P)$: tổng giá các link trên đường $P$. $S_{t-1}$: lời giải của sự kiện trước, do **chính thuật toán đó** tạo ra. $\Pi_k$: danh sách đường ứng viên của luồng $k$. "Bỏ luồng": không cấp đường, chịu phạt.

**Màu trong sơ đồ.** Xanh dương: đầu vào, đầu ra. Xanh lá: bước xử lý. Vàng: câu hỏi rẽ nhánh. Cam: cơ chế riêng của WIR-GA.

---

## 1. Khung chung: việc xảy ra ở mỗi sự kiện

Mọi thuật toán đi qua cùng khung này; chúng chỉ khác nhau ở ô "Thuật toán chạy".

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    E["Sự kiện t: đứt link, nghẽn hoặc tắt UAV<br/>→ mạng mới G_t"]
    Y["① Cập nhật đường Yen<br/>10 đường rẻ nhất mỗi luồng (giữ cả đường hòa giá)<br/>chỉ tính lại luồng có đường ứng viên bị mất link"]
    L["② Thêm đường LP<br/>giải LP cho tách luồng trên G_t,<br/>lấy các đường mà nghiệm LP dùng"]
    Q{"Thuật toán có dùng<br/>lời giải cũ không?"}
    O["③ Thêm đường cũ của từng luồng<br/>nếu đường đó còn đi được"]
    A["Thuật toán chạy, tối đa 30 s<br/>mỗi luồng chọn 1 đường trong Π_k hoặc bị bỏ"]
    V["Hàm evaluate chung chấm điểm"]
    S["Lời giải S_t<br/>→ là lời giải cũ của sự kiện t+1"]

    E --> Y --> L --> Q
    Q -- "Có: B2, B4, B5, WIR-GA" --> O --> A
    Q -- "Không: B1, MILP, B3" --> A
    A --> V --> S

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class E,S io
    class Y,L,O,A,V step
    class Q ask
```

**Điểm số** (càng nhỏ càng tốt), giống nhau cho mọi thuật toán:

$$
F = \underbrace{\sum_{k\ \text{có đường}} d_k\, c(P_k)}_{\text{chi phí}} \;+\; \underbrace{M \sum_{k\ \text{bị bỏ}} d_k}_{\text{phạt bỏ luồng}} \;+\; \underbrace{\lambda \cdot \text{churn}}_{\text{phạt đổi đường}} \;+\; \underbrace{M \cdot \text{lượng quá tải}}_{\text{luôn bằng 0 ở lời giải trả về}}
$$

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| `time_limit` | 30 s | Ngân sách mỗi sự kiện. Thời gian của ①②③ ghi riêng, không tính vào đây |
| `k_paths` | 10 | Số đường Yen mỗi luồng |
| `lp_paths` | `true` | Có thêm đường LP |
| $\lambda$ | $1{,}0 \times \bar c$ | $\bar c$: chi phí trung bình của một luồng có đường trong lời giải ban đầu $S_0$ |
| $M$ | 10 × giá của luồng đắt nhất | "Giá của luồng" là $c$ của đường rẻ nhất của nó trên mạng ban đầu. $M$ cố định suốt kịch bản |

Lời giải ban đầu $S_0$ do MILP tính một lần (tối đa 60 s) và dùng chung cho mọi thuật toán.

---

## 2. Hai khối dùng lại nhiều lần

B2, B4, B5, B3 và WIR-GA đều ghép từ hai khối này.

### 2.1 Khối XẾP THAM LAM (`greedy_route`)

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Vào: các đường đang giữ cố định (có thể rỗng)<br/>+ các luồng chưa có đường"]
    S["Xếp luồng chưa có đường theo d_k giảm dần<br/>(bằng nhau: chỉ số nhỏ trước)"]
    N{"Còn luồng<br/>chưa xét?"}
    P["Lấy luồng k tiếp theo<br/>Lọc các đường trong Π_k còn đủ chỗ:<br/>tải hiện tại + d_k ≤ u_e · (1 − 10⁻⁹) trên mọi link"]
    F{"Có đường<br/>đủ chỗ?"}
    T["Chọn đường rẻ nhất<br/>cộng d_k vào tải của các link"]
    D["Bỏ luồng k"]
    R["Ra: lời giải không quá tải"]

    I --> S --> N
    N -- "Có" --> P --> F
    F -- "Có" --> T --> N
    F -- "Không" --> D --> N
    N -- "Hết" --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R io
    class S,P,T,D step
    class N,F ask
```

### 2.2 Khối ĐUỔI LUỒNG (`evict_overloaded`)

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Vào: các đường đang có, có thể quá tải"]
    S["Liệt kê link quá tải,<br/>link vượt dung lượng nhiều nhất xét trước"]
    N{"Còn link e<br/>đang quá tải?"}
    P["Chọn một luồng đang đi qua e để đuổi:<br/>luồng có d_k lớn nhất<br/>(bằng nhau: chỉ số nhỏ trước)"]
    X["Gỡ luồng đó khỏi toàn bộ đường của nó<br/>tính lại tải các link"]
    R["Ra: các đường còn giữ, không quá tải<br/>+ danh sách luồng bị đuổi"]

    I --> S --> N
    N -- "Có" --> P --> X --> N
    N -- "Hết" --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R io
    class S,P,X step
    class N ask
```

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| `fit_tol` | $10^{-9}$ | Biên an toàn khi đặt đường mới, tránh quá tải do sai số làm tròn |
| `evict_rule` | `largest` | Đuổi luồng lớn nhất trước |

**Đuổi có ưu tiên.** Khối này nhận thêm một nhóm "đuổi trước": luồng trong nhóm bị đuổi trước, luật lớn nhất chỉ dùng để chọn bên trong từng nhóm. WIR-GA và bước nhường chỗ của B5 dùng tùy chọn này.

---

## 3. B1: Tham lam

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart LR
    I["Mạng G_t, K luồng<br/>Π = Yen + LP"] --> G["Khối XẾP THAM LAM<br/>cho cả K luồng, từ mạng trống"] --> R["Lời giải S_t"]

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    class I,R io
    class G step
```

Không có ngẫu nhiên, không quay lại sửa quyết định đã đưa ra. Tham số duy nhất là `fit_tol`.

---

## 4. B2: Chỉ sửa cục bộ

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, lời giải cũ S_t−1<br/>Π = Yen + LP + đường cũ"]
    K["① GIỮ<br/>luồng nào có đường cũ còn đi được thì giữ nguyên<br/>đường qua link hoặc UAV đã mất: gỡ ra"]
    E["② ĐUỔI<br/>khối ĐUỔI LUỒNG trên các đường vừa giữ<br/>(link bị nghẽn có thể đang quá tải)"]
    G["③ VÁ<br/>khối XẾP THAM LAM cho luồng chưa có đường:<br/>bị gỡ, bị đuổi, hoặc đã bị bỏ từ trước<br/>các đường được giữ thì đứng yên"]
    R["Lời giải S_t"]

    I --> K --> E --> G --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    class I,R io
    class K,E,G step
```

Tham số: `evict_rule` = `largest`, `fit_tol` = $10^{-9}$. B2 không tìm kiếm: luồng đang ổn không bao giờ được dời để nhường chỗ. Kết quả của B2 là **điểm xuất phát** của B4, B5 và WIR-GA.

---

## 5. MILP từ đầu

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, K luồng<br/>Π = Yen + LP"]
    G["① Dựng lời giải B1 làm dự phòng"]
    M["② Lập mô hình<br/>x[k,i] ∈ {0,1}: luồng k dùng đường i<br/>y[k] ∈ [0,1]: luồng k bị bỏ"]
    H["③ Giải bằng HiGHS, 1 luồng CPU<br/>dừng khi sai số tương đối ≤ 10⁻⁴<br/>hoặc hết phần còn lại của 30 s"]
    Q{"HiGHS có<br/>lời giải?"}
    C["④ Kiểm tra lại dung lượng<br/>link nào còn quá tải do làm tròn:<br/>bỏ luồng nhỏ nhất trên link đó"]
    B{"Tốt hơn hoặc bằng B1?<br/>(điểm không tính churn)"}
    R1["Trả lời giải MILP"]
    R2["Trả lời giải B1"]

    I --> G --> M --> H --> Q
    Q -- "Có" --> C --> B
    Q -- "Không" --> R2
    B -- "Có" --> R1
    B -- "Không" --> R2

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R1,R2 io
    class G,M,H,C step
    class Q,B ask
```

Mô hình ở bước ② ($P_{k,i}$ là đường thứ $i$ trong $\Pi_k$):

$$
\min \sum_{k,i} d_k\, c(P_{k,i})\, x_{k,i} + M \sum_k d_k\, y_k
\quad \text{với} \quad
\sum_i x_{k,i} + y_k = 1\ \ \forall k, \qquad
\sum_{k,i:\ e \in P_{k,i}} d_k\, x_{k,i} \le u_e (1 - 10^{-9})\ \ \forall e
$$

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| `time_limit` | 30 s | Gồm cả dựng B1. Thời gian lập mô hình không bị trừ khỏi giờ của bộ giải (0,1–0,4 s ở $K$ = 14.311) |
| `mip_rel_gap` | $10^{-4}$ | Ngưỡng coi là tối ưu |
| `threads` | 1 | Số luồng CPU của HiGHS |

---

## 6. B4: MILP biết lời giải cũ

Cùng mô hình với mục 5. Ba chỗ khác: dự phòng là B2, mục tiêu có churn, và $\Pi$ có đường cũ.

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, lời giải cũ S_t−1<br/>Π = Yen + LP + đường cũ"]
    G["① Dựng lời giải B2 làm dự phòng"]
    M["② Lập mô hình như MILP từ đầu"]
    L["③ Đưa churn vào mục tiêu<br/>chọn đúng đường cũ của luồng k: trừ λ<br/>luồng đã bị bỏ mà vẫn bỏ: trừ λ"]
    H["④ Giải bằng HiGHS, 1 luồng CPU<br/>dừng khi sai số tương đối ≤ 10⁻⁴<br/>hoặc hết phần còn lại của 30 s"]
    Q{"HiGHS có<br/>lời giải?"}
    C["⑤ Kiểm tra lại dung lượng<br/>như MILP từ đầu"]
    B{"Tốt hơn hoặc bằng B2?<br/>(điểm có tính churn)"}
    R1["Trả lời giải MILP"]
    R2["Trả lời giải B2"]

    I --> G --> M --> L --> H --> Q
    Q -- "Có" --> C --> B
    Q -- "Không" --> R2
    B -- "Có" --> R1
    B -- "Không" --> R2

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R1,R2 io
    class G,M,L,H,C step
    class Q,B ask
```

**Vì sao trừ $\lambda$ là đủ.** churn = $K$ − (số luồng giữ nguyên). Phần $\lambda K$ là hằng số nên không ảnh hưởng việc chọn nghiệm; chỉ cần thưởng $\lambda$ cho mỗi luồng giữ nguyên. Tham số lấy hết từ `configs/milp.yaml` (bảng mục 5) và `configs/repair.yaml`.

---

## 7. B5: Sửa rồi leo đồi

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, lời giải cũ S_t−1<br/>Π = Yen + LP + đường cũ"]
    G["① Lời giải hiện tại = B2, chấm điểm"]
    P["② Bắt đầu một vòng<br/>xếp K luồng theo d_k giảm dần"]
    N{"Còn luồng trong<br/>vòng này?"}
    B["③ Lấy luồng k, gỡ tạm đường của nó<br/>trong các đường còn đủ chỗ, tìm đường có<br/>d_k · c(P) + λ · [P khác đường cũ] nhỏ nhất"]
    F{"Tìm được<br/>đường?"}
    D{"Khác đường<br/>hiện tại?"}
    T["④ Dời riêng luồng k<br/>chấm điểm lời giải thử"]
    M["⑤ NHƯỜNG CHỖ (luồng k đang bị bỏ)<br/>thử từng đường của k, từ rẻ đến đắt:<br/>đặt k vào → đuổi luồng khác đang chắn<br/>→ xếp tham lam lại các luồng chưa có đường → chấm điểm"]
    A["⑥ Chỉ giữ lời giải thử nếu khả thi và điểm giảm hẳn<br/>không thì hoàn lại<br/>(nhường chỗ: giữ được đường nào thì dừng ở đường đó)"]
    Z{"Vòng vừa rồi có giữ<br/>thay đổi nào không?"}
    R["Lời giải S_t"]

    I --> G --> P --> N
    N -- "Có" --> B --> F
    F -- "Có" --> D
    F -- "Không" --> M --> A
    D -- "Có" --> T --> A
    D -- "Không" --> N
    A --> N
    N -- "Hết" --> Z
    Z -- "Có" --> P
    Z -- "Không: hết cách cải thiện" --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R io
    class G,P,B,T,M,A step
    class N,F,D,Z ask
```

Đồng hồ 30 s được kiểm trước mỗi vòng, mỗi luồng và mỗi đường thử ở ⑤; hết giờ thì trả lời giải hiện tại. Bước ① luôn chạy xong.

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| `order` | `largest` | Thứ tự thử luồng (đã chỉnh; lựa chọn còn lại là `random`) |
| `make_room` | `true` | Bật bước ⑤ |
| `improve_tol` | $10^{-9}$ | "Giảm hẳn": điểm mới < điểm cũ − $10^{-9}\cdot\max(1, \lvert\text{điểm cũ}\rvert)$ |
| `evict_rule`, `fit_tol` | `largest`, $10^{-9}$ | Như B2; ở ⑤ luồng khác luôn bị đuổi trước luồng $k$ |

---

## 8. B3: GA từ đầu

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, K luồng<br/>Π = Yen + LP"]
    P0["① QUẦN THỂ ĐẦU: 100 cá thể<br/>1 cá thể B1 + 99 cá thể ngẫu nhiên thiên về đường rẻ"]
    F0["② Sửa và chấm điểm từng cá thể<br/>(sơ đồ 8.3)"]
    T{"Hết 30 s?"}
    EL["③ TINH HOA<br/>chép nguyên 2 cá thể điểm tốt nhất"]
    SE["④ CHỌN CHA MẸ, cho mỗi con trong 98 con<br/>bốc 3 cá thể (có thể trùng), lấy cá thể điểm tốt nhất làm cha<br/>bốc 3 cá thể nữa, làm tương tự để có mẹ"]
    CR["⑤ LAI ĐỀU<br/>xác suất 0,9: mỗi gen lấy của cha hoặc mẹ, 50/50<br/>xác suất 0,1: con chép nguyên cha"]
    MU["⑥ ĐỘT BIẾN<br/>mỗi gen đổi với xác suất 2/K<br/>→ trung bình 2 gen mỗi con<br/>giá trị mới: 98% đường ngẫu nhiên thiên rẻ, 2% bỏ luồng"]
    FI["⑦ Sửa và chấm điểm 98 con<br/>(sơ đồ 8.3)"]
    NP["⑧ Thế hệ mới = 2 tinh hoa + 98 con"]
    R["Trả cá thể tốt nhất từng gặp"]

    I --> P0 --> F0 --> T
    T -- "Chưa" --> EL --> SE --> CR --> MU --> FI --> NP --> T
    T -- "Rồi" --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R io
    class P0,F0,EL,SE,CR,MU,FI,NP step
    class T ask
```

### 8.1 Một cá thể là gì

Một dãy $K$ số nguyên. Gen $g_k = i$ nghĩa là luồng $k$ đi đường thứ $i$ trong $\Pi_k$; $g_k = n_k$ (số đường của luồng $k$) nghĩa là bỏ luồng $k$. Ví dụ với $K = 4$: `[0, 2, 0, 11]` là luồng 1 đi đường 0, luồng 2 đi đường 2, luồng 3 đi đường 0; nếu luồng 4 có 11 đường (đánh số 0–10) thì số 11 là bị bỏ.

### 8.2 "Ngẫu nhiên thiên về đường rẻ" là gì

Xếp các đường của luồng từ rẻ đến đắt rồi rút **thứ hạng** theo phân phối hình học với tham số 0,5:

| Thứ hạng | Rẻ nhất | Thứ 2 | Thứ 3 | Thứ 4 | … |
|---|---|---|---|---|---|
| Xác suất | 1/2 | 1/4 | 1/8 | 1/16 | giảm một nửa mỗi bậc; phần dư dồn vào đường đắt nhất |

Lúc tạo quần thể đầu không rút "bỏ luồng"; lựa chọn đó chỉ có ở đột biến. Gen được chọn đột biến vẫn có thể rút trúng giá trị cũ, nên số gen **thật sự** đổi thường ít hơn 2.

### 8.3 Sửa và chấm điểm một cá thể

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Dãy gen của cá thể"]
    Q{"Dãy gen này<br/>đã gặp chưa?"}
    C["Lấy lại kết quả đã lưu<br/>(gen đã sửa + điểm)"]
    D["Đổi gen thành đường đi"]
    E["Khối ĐUỔI LUỒNG<br/>đến khi không còn link quá tải"]
    G["Khối XẾP THAM LAM<br/>cho luồng bị đuổi và luồng có gen bỏ"]
    W["Ghi kết quả đã sửa ngược vào gen<br/>(kiểu Lamarck: con thừa hưởng phần đã sửa)"]
    V["evaluate → điểm F, lưu lại"]
    R["Gen đã sửa + điểm"]

    I --> Q
    Q -- "Rồi" --> C --> R
    Q -- "Chưa" --> D --> E --> G --> W --> V --> R

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    class I,R io
    class C,D,E,G,W,V step
    class Q ask
```

Nhờ bước sửa, mọi cá thể được chấm đều không quá tải, nên so sánh hai cá thể chỉ cần so $F$.

### 8.4 Tham số (`configs/ga.yaml`, dùng chung với WIR-GA)

| Tham số | Giá trị | Nghĩa |
|---|---|---|
| `pop_size` | 100 (đã chỉnh) | Số cá thể mỗi thế hệ |
| `n_elite` | 2 | Số cá thể tốt nhất chép nguyên |
| `tournament` | 3 | Số cá thể bốc ra khi chọn cha hoặc mẹ |
| `crossover_prob` | 0,9 | Xác suất con được lai |
| `mutation_genes` | 2,0 (đã chỉnh) | Số gen được chọn đột biến trung bình mỗi con |
| `cheap_bias` | 0,5 | Mức thiên về đường rẻ |
| `mutation_drop_prob` | 0,02 | Xác suất gen đột biến thành "bỏ luồng" |

**Dừng:** chỉ khi hết 30 s, không dừng sớm vì trì trệ. Con chưa kịp chấm khi hết giờ bị coi là tệ nhất. Cá thể đầu tiên luôn được chấm để lúc nào cũng có lời giải.

---

## 9. WIR-GA: thuật toán đề xuất

Cùng vòng lặp, toán tử và tham số với B3. Phần khác được tô **cam**: khởi tạo ấm (W), đột biến tập trung (I), sửa từ lời giải cũ và đuổi luồng vừa đổi gen trước (R).

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    I["Mạng G_t, lời giải cũ S_t−1, bộ nhớ từ sự kiện trước<br/>Π = Yen + LP + đường cũ"]
    A["① [R] LỜI GIẢI NEO = kết quả B2<br/>giữ đường cũ → đuổi → vá"]
    TI["② [I] CHIA LUỒNG THÀNH 3 TẦNG<br/>theo mức bị sự kiện ảnh hưởng (sơ đồ 9.1)"]
    P0["③ [W] QUẦN THỂ ĐẦU: 100 cá thể<br/>1 neo + tối đa 60 từ bộ nhớ + bản nhiễu của neo<br/>+ 1 cá thể B1 + 10 ngẫu nhiên thiên rẻ"]
    F0["④ Sửa và chấm điểm từng cá thể (sơ đồ 8.3)<br/>neo được chấm đầu tiên"]
    T{"Hết 30 s?"}
    EL["⑤ Tinh hoa: chép nguyên 2 cá thể tốt nhất"]
    SE["⑥ Chọn cha mẹ: bốc 3 lấy 1, hai lần, cho 98 con"]
    CR["⑦ Lai đều: xác suất 0,9, mỗi gen 50/50"]
    MU["⑧ [I] ĐỘT BIẾN TẬP TRUNG<br/>vẫn trung bình 2 gen mỗi con, nhưng gen được chọn<br/>theo trọng số tầng 16 : 4 : 1<br/>giá trị mới: 20% về đường cũ, còn lại như B3"]
    FI["⑨ [R] Sửa và chấm điểm 98 con<br/>khi quá tải: đuổi luồng vừa đổi gen so với cha trước,<br/>rồi mới đến các luồng khác"]
    NP["⑩ Thế hệ mới = 2 tinh hoa + 98 con"]
    ME["[W] LƯU BỘ NHỚ khi hết giờ<br/>tối đa 60 cá thể tốt nhất, không trùng nhau"]
    R["Trả cá thể tốt nhất từng gặp"]

    I --> A --> TI --> P0 --> F0 --> T
    T -- "Chưa" --> EL --> SE --> CR --> MU --> FI --> NP --> T
    T -- "Rồi" --> ME --> R
    ME -. "dùng cho sự kiện t+1" .-> I

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef step fill:#dff1ee,stroke:#0f766e,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    classDef own fill:#ffe4cc,stroke:#c2410c,color:#16212b
    class I,R io
    class F0,EL,SE,CR,NP step
    class T ask
    class A,TI,P0,MU,FI,ME own
```

### 9.1 [I] Chia tầng và xác suất đột biến

```mermaid
%%{init: {'flowchart': {'wrappingWidth': 460}}}%%
flowchart TD
    K["Xét luồng k"]
    Q1{"Đường cũ bị hỏng, hoặc bị đuổi,<br/>hoặc trước đó đã bị bỏ,<br/>hoặc neo không xếp được?"}
    Q2{"Đường của k trong neo<br/>có đi qua link nóng?"}
    T1["Tầng 1: trọng số 16<br/>bị sự kiện làm hỏng trực tiếp"]
    T2["Tầng 2: trọng số 4<br/>đang chiếm chỗ mà tầng 1 cần"]
    T3["Tầng 3: trọng số 1<br/>ít liên quan"]

    K --> Q1
    Q1 -- "Có" --> T1
    Q1 -- "Không" --> Q2
    Q2 -- "Có" --> T2
    Q2 -- "Không" --> T3

    classDef io fill:#dbeafe,stroke:#1d4ed8,color:#16212b
    classDef ask fill:#fef3c7,stroke:#b45309,color:#16212b
    classDef own fill:#ffe4cc,stroke:#c2410c,color:#16212b
    class K io
    class Q1,Q2 ask
    class T1,T2,T3 own
```

**Link nóng** là link thuộc một trong hai loại:

- nằm trên một đường ứng viên của luồng tầng 1 **và** đã dùng từ 80% dung lượng trong neo;
- nằm trên đường cũ của luồng bị đuổi **và** quá tải trước khi đuổi.

Xác suất đột biến của gen $k$, với $w_k \in \{16, 4, 1\}$:

$$
p_k = \min\Big(1,\ 2 \cdot \frac{w_k}{\sum_j w_j}\Big)
$$

**Ví dụ** (số tự đặt): $K = 100$, có 5 luồng tầng 1, 10 luồng tầng 2, 85 luồng tầng 3. Tổng trọng số là $5\cdot16 + 10\cdot4 + 85\cdot1 = 205$. Xác suất đột biến là 0,156 (tầng 1), 0,039 (tầng 2) và 0,010 (tầng 3); B3 cho mọi gen cùng 0,020. Cộng lại vẫn là 2 gen mỗi con.

**Giá trị mới của gen đột biến** ở bước ⑧, khi $\lambda > 0$ và đường cũ còn trong $\Pi_k$: 20% về đường cũ; 78,4% đường ngẫu nhiên thiên rẻ; 1,6% bỏ luồng (tức 80% còn lại chia theo tỉ lệ 98 : 2 của B3). Nếu $\lambda = 0$ hoặc đường cũ không còn thì đúng như B3.

### 9.2 [W] Quần thể đầu gồm những gì

Các nhóm được chấm theo đúng thứ tự trong bảng, phòng khi hết giờ giữa chừng.

| Thứ tự | Nhóm | Số cá thể | Cách tạo |
|---|---|---|---|
| 1 | Neo | 1 | Kết quả B2 |
| 2 | Bộ nhớ | tối đa 60 | Cá thể tốt nhất cuối sự kiện trước, lưu dưới dạng đường đi. Đường không còn trong $\Pi_k$ thì tạm để "bỏ luồng", bước sửa sẽ xếp lại |
| 3 | Bản nhiễu của neo | phần còn lại: 28 khi bộ nhớ đủ 60, 88 khi bộ nhớ rỗng | Chép neo rồi đổi $j$ gen, $j$ = 1, 2, …, 8 rồi quay lại 1. Gen được bốc theo trọng số tầng, không trùng nhau; giá trị mới như bước ⑧ |
| 4 | B1 | 1 | Tham lam từ mạng trống |
| 5 | Ngẫu nhiên | 10 | Thiên rẻ như B3, để giữ đa dạng |

Ở sự kiện đầu tiên của kịch bản, bộ nhớ rỗng nên nhóm 3 lấp đầy phần thiếu.

### 9.3 Tham số riêng (`configs/wir_ga.yaml`)

Ngoài 7 tham số chung ở mục 8.4:

| Tham số | Giá trị | Thuộc | Nghĩa |
|---|---|---|---|
| `anchor` | `repair` | R | Đưa kết quả B2 vào quần thể |
| `prefer_changed` | `true` | R | Khi sửa con, đuổi luồng vừa đổi gen trước |
| `impact_weight` | (16, 4) | I | Trọng số tầng 1, tầng 2 (tầng 3 luôn là 1) |
| `hot_util` | 0,8 | I | Ngưỡng coi là link nóng |
| `revert_prob` | 0,2 | I | Xác suất gen đột biến quay về đường cũ |
| `warm_start` | `true` | W | Dùng quần thể đầu ở mục 9.2 |
| `memory_frac` | 0,6 (đã chỉnh) | W | Tỉ lệ quần thể lấy từ bộ nhớ |
| `immigrant_frac` | 0,1 | W | Tỉ lệ cá thể ngẫu nhiên |
| `perturb_max` | 8 | W | Số gen đổi tối đa ở bản nhiễu |

### 9.4 B3 và WIR-GA khác nhau ở đâu

| Bước | B3 | WIR-GA |
|---|---|---|
| Đường ứng viên | Yen + LP | Yen + LP + đường cũ |
| Quần thể đầu | 1 B1 + 99 ngẫu nhiên | Neo, bộ nhớ, bản nhiễu, B1, 10 ngẫu nhiên |
| Chọn cha mẹ, lai, tinh hoa | Bốc 3 lấy 1; lai đều 0,9; giữ 2 | Giống hệt |
| Gen nào đột biến | Mọi gen như nhau, $2/K$ | Theo tầng 16 : 4 : 1, vẫn trung bình 2 gen |
| Giá trị đột biến | Thiên rẻ, hoặc bỏ luồng | Thêm 20% quay về đường cũ |
| Luồng bị đuổi khi sửa | Lớn nhất trước | Luồng vừa đổi gen trước, rồi lớn nhất |
| Nhớ gì qua sự kiện sau | Không | Tối đa 60 cá thể |
