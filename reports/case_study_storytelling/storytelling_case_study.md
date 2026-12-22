# KHUNG DATA STORYTELLING – REDDIT COMMUNITY EVOLUTION

## 1. Câu hỏi trung tâm

> “khi chỉ dùng thông tin đến cuối tháng hiện tại, kiến trúc hai tầng và chín đặc trưng lịch sử động đóng góp được bao nhiêu?”

**Nguồn câu hỏi:** `reports/storytelling/storytelling_vi.md`, commit `d36a27a9c593d5c2baa7812d85dc33c6f93d041b` ([mở file tại commit](https://github.com/TamNgx179/reddit-community-evolution/blob/d36a27a9c593d5c2baa7812d85dc33c6f93d041b/reports/storytelling/storytelling_vi.md)).

**Lưu ý về phạm vi:** Các câu hỏi RQ1–RQ3 trong `reports/WEEK1_REPORT.md` chỉ là tham chiếu, không thay thế câu hỏi trung tâm do Trâm chốt. Phần ca thực tế ở tài liệu này **không trực tiếp trả lời** câu hỏi về mức đóng góp của kiến trúc hai tầng/chín đặc trưng lịch sử; nó bổ sung vế **“kết quả đo theo nhãn tracker dùng được đến đâu”**.

## 2. Phạm vi phần ca thực tế

Phần ca thực tế lấy **một transition cộng đồng từ tháng t sang t+1** làm đơn vị kể chuyện: một nhóm nguồn được quan sát ở tháng t, các successor (nếu có) ở tháng t+1, và bằng chứng thành viên/cạnh/quan sát dùng để diễn giải nhãn.

Câu hỏi phụ của phần ca thực tế là: **Ta thực sự quan sát được điều gì khi một cộng đồng thay đổi từ t sang t+1, và dữ liệu nào còn thiếu để khẳng định cách diễn giải đó?**

Coverage, CI và review nhãn chỉ là bằng chứng nền để đặt ca vào đúng giới hạn; không thay thế câu chuyện về transition. Trong ba ca được kiểm tra ở đây, số authored/reply observation counts không có nguồn trong repo/archive; vì vậy không điền giả các trường đó. A(5) được vận hành bằng chỉ số có nguồn: **số thành viên cũ còn xuất hiện trong `nodes` t+1 / `size` tại t**. Chỉ số này là mức quan sát membership trong snapshot, không phải coverage rate.

Phần này làm rõ:
- Membership và edge set ở cả t lẫn t+1 trong phạm vi snapshot có thể truy xuất.
- Successor, shared members và quan hệ một-nhiều/nhiều-một khi có dữ liệu.
- Thành viên cũ còn xuất hiện trong `nodes` t+1; không đồng nhất với authored/reply counts hoặc coverage.
- Tracker label, reviewer label/rationale và các điểm chưa thống nhất.

**Giới hạn kết luận:** Ca thực tế minh họa cách đọc transition trong mạng quan sát; không chứng minh một nhóm xã hội ngoài đời đã hình thành, tan rã, tách hay nhập. Không dùng riêng ca này để khẳng định đã chứng minh RQ1 hoặc RQ2.

## 3. Cấu trúc câu chuyện

Câu chuyện dự kiến đi theo trình tự:

1. **Bối cảnh:** Chọn một cộng đồng nguồn tại tháng t trong một cohort và xác định transition cần quan sát ở t+1.
2. **Vấn đề:** ID cộng đồng không tự biểu thị lineage; cần kiểm tra membership, topology, successor và mức quan sát ở cả hai tháng.
3. **Cách tiếp cận:** Đối chiếu snapshot của đúng release với tracker và export Atlas theo đúng case; export c1/c11 chỉ xác nhận tháng t, còn c20 có JSON export cho cặp 2018-01→2018-02. Coverage/CI chỉ là bối cảnh, không thay bằng chứng của transition. [VIẾT BỞI PHẦN CA THỰC TẾ]
4. **Bằng chứng:** Trình bày snapshot t và t+1, số thành viên/cạnh, accepted inclusion pairs hoặc successor, và tracker label. Không đưa kết quả đánh giá reviewer hay các trường authored/reply counts vào phần bằng chứng của ba ca vì chưa có mapping/field tương ứng. [VIẾT BỞI PHẦN CA THỰC TẾ]
5. **Insight:** Giải thích điều cấu trúc quan sát cho thấy và điều chưa thể phân biệt do giới hạn quan sát/quy tắc.
6. **Kết luận:** Nêu điều transition cho phép kết luận trong mạng quan sát, không suy rộng thành sự kiện xã hội ngoài đời.

**Vị trí phần ca thực tế:** phần ca nằm **sau Insight và trước Conclusion**, đóng vai trò kiểm tra giới hạn diễn giải trước khi chốt kết luận.

### Chuyển đoạn Evidence (Trâm) → ca thực tế

[VIẾT BỞI PHẦN CA THỰC TẾ] Trong cửa sổ đánh giá cuối 9 tháng, các ca `grow`/`merge` bị dự báo thành `dissolve` gồm: Full-study 22/34 (LR) và 21/34 (HGB), Hockey 30/40 và 34/40, Admissions 5/12 và 9/12. Đây là số đếm lỗi theo nhãn tracker, không phải số nhóm xã hội tan rã. Tách riêng phạm vi coverage 45 tháng: 7.490/11.562 chuyển tiếp eligible được giải quyết (64,78%), còn 4.072/11.562 unresolved (35,22%); 183 censored được tách khỏi mẫu số coverage. Trong cửa sổ test cuối 9 tháng, 1.167/1.269 ca là `dissolve` (91,96%). Hai tỷ lệ 35,22% và 91,96% có cửa sổ và mẫu số khác nhau. Vì vậy, phần ca thực tế kiểm tra ý nghĩa của nhãn tracker bằng membership và edge set quan sát được. (Nguồn: `coverage_full_study_overall.csv`, `by_class.csv`, M1/M6.)

## 4. Bảng bằng chứng định lượng nền

Các số dưới đây lấy từ những bảng kết quả đã kiểm tra trong repository. Đây là dữ liệu nền để đối chiếu với thông điệp storytelling, chưa mặc định là các số Trâm đã chọn.

### 4.1. So sánh mô hình giữa các cohort

**Hierarchical LR so với flat LR**

| Cohort | Số ca | Số tháng | Hierarchical LR Macro-F1 | Flat LR Macro-F1 | Chênh lệch | CI 95% |
|---|---:|---:|---:|---:|---:|---|
| Full-study | 1.269 | 9 | 0,411738 | 0,332147 | +0,079591 | [0,029110; 0,110605] |
| Political | 286 | 9 | 0,369012 | 0,314178 | +0,054834 | [-0,033173; 0,098323] |
| Ideological | 493 | 9 | 0,364588 | 0,335581 | +0,029007 | [-0,002327; 0,056619] |
| Admissions | 843 | 21 | 0,250842 | 0,206753 | +0,044088 | [0,010492; 0,067957] |
| Hockey | 914 | 21 | 0,358375 | 0,310285 | +0,048089 | [0,013408; 0,078810] |

**Điểm cần chú ý khi diễn giải:**
- Full-study, Admissions và Hockey có CI của chênh lệch nằm trên 0.
- Political và Ideological có CI chứa 0, nên chưa đủ cơ sở khẳng định mức cải thiện.
- Không nên biến kết quả của một cohort thành kết luận chung cho tất cả cohort.

### 4.2. So sánh Hierarchical LR với Dynamic HGB

| Cohort | Hierarchical LR Macro-F1 | Dynamic HGB Macro-F1 | Chênh lệch LR - HGB | CI 95% |
|---|---:|---:|---:|---|
| Full-study | 0,411738 | 0,388045 | +0,023692 | [-0,082800; 0,098384] |
| Political | 0,369012 | 0,350020 | +0,018992 | [-0,263110; 0,210080] |
| Ideological | 0,364588 | 0,404405 | -0,039816 | [-0,073896; 0,017918] |
| Admissions | 0,250842 | 0,241303 | +0,009539 | [-0,027301; 0,051075] |
| Hockey | 0,358375 | 0,347772 | +0,010603 | [-0,026787; 0,055886] |

**Điểm cần chú ý khi diễn giải:**
- CI của cả năm cohort đều chứa 0.
- Chưa có đủ bằng chứng để kết luận Hierarchical LR tốt hơn Dynamic HGB.
- Riêng Ideological có điểm Macro-F1 của HGB cao hơn LR, nhưng CI của chênh lệch vẫn chứa 0.

### 4.3. Độ bao phủ dữ liệu – Full-study

| Chỉ số | Giá trị |
|---|---:|
| Eligible | 7.490 |
| Eligible members | 1.417.626 |
| Unresolved | 4.072 |
| Unresolved members | 369.877 |
| Censored | 183 |
| Censored members | 30.543 |
| Community-month coverage | 64,78% |
| Member-month coverage | 79,31% |

**Theo split:**

| Split | Eligible | Unresolved | Censored | Community coverage | Member coverage |
|---|---:|---:|---:|---:|---:|
| Fit | 5.295 | 3.076 | 0 | 63,25% | 80,26% |
| Test | 1.269 | 563 | 183 | 69,27% | 75,72% |
| Validation | 926 | 433 | 0 | 68,14% | 78,33% |

**Theo quy mô cộng đồng:**

| Quy mô | Eligible | Unresolved | Censored | Community coverage | Member coverage |
|---|---:|---:|---:|---:|---:|
| 2 thành viên | 4.810 | 2.770 | 130 | 63,46% | 63,46% |
| 3–4 thành viên | 1.569 | 828 | 34 | 65,46% | 65,77% |
| 5–20 thành viên | 737 | 227 | 6 | 76,45% | 77,96% |
| Trên 20 thành viên | 374 | 247 | 13 | 60,23% | 79,51% |

**Giới hạn:** Các bảng coverage hiện có xác nhận số liệu Full-study. Coverage riêng cho Political, Ideological, Admissions và Hockey chưa có trong các bảng đã kiểm tra, do đó để `[ ]`, không suy rộng từ Full-study.

### 4.4. Tập review nhãn 31 ca

**Kiểm tra support Full-study:** `by_class.csv` ghi support theo cohort/lớp là stable=4, grow=19, shrink=25, merge=15, split=39, dissolve=1.167. Tổng = 1.269; dissolve chiếm **91,96%** (1.167/1.269), năm lớp còn lại chỉ có tổng cộng 102 ca. Đây là mất cân bằng rất mạnh.

**Hệ quả khi đọc Macro-F1:** Macro-F1 cố định sáu lớp và tính trung bình F1 theo lớp (lớp vắng nhận F1=0), nên dissolve không được nhân trọng số 91,96% trong phép trung bình như accuracy/weighted-F1. Tuy nhiên, support rất thấp của stable/grow/merge khiến F1 các lớp này biến động mạnh; vì vậy phải đọc Macro-F1 cùng `by_class.csv`, đặc biệt recall/F1 theo từng lớp. Điểm tổng thể không thể được hiểu là mô hình dự đoán tốt đồng đều sáu loại transition.

| Chỉ số | Kết quả |
|---|---:|
| Số ca được review | 31 |
| Số ca hai reviewer đồng ý | 12 |
| Số ca bất đồng | 19 |
| Raw agreement | 0,3871 |
| Cohen's kappa | -0,1663 |

**Điều kiện diễn giải:**
- Đây là tập review được chọn có chủ đích theo nhãn tracker hoặc lý do unresolved, không phải mẫu đại diện cho toàn bộ dữ liệu.
- Hai reviewer đều có hỗ trợ từ AI.
- Vì vậy, cần gọi kết quả là mức đồng thuận giữa hai reviewer có hỗ trợ AI, không gọi là mức đồng thuận giữa hai chuyên gia độc lập.
- Tracker label là nhãn vận hành/pseudo-label. Mức độ phù hợp với tracker phản ánh sự nhất quán với quy tắc gán nhãn hoặc tính hợp lý về cấu trúc, không đồng nghĩa với ground truth xã hội.

## 5. Storyboard

### 5.1. Context – Trâm phụ trách

Một subreddit là ngữ cảnh hoạt động do nền tảng tạo ra, không mặc nhiên là một community tương tác. Nhóm dựng đồ thị từ các lượt trả lời trực tiếp giữa tài khoản theo từng tháng và phân hoạch bằng Leiden để nhận diện các community trong mạng reply. Đơn vị dự báo là community nguồn ở cuối tháng `t`, với sáu sự kiện có thể xảy ra ở `t+1`: `stable`, `grow`, `shrink`, `merge`, `split`, `dissolve`. `dissolve` chỉ biểu thị tracker không tìm thấy cộng đồng kế thừa đủ mạnh theo quy tắc quan sát; không chứng minh nhóm xã hội ngoài đời biến mất.

*Nguồn: `storytelling_vi.md`, Phần A – đoạn mở đầu và mục “Hơn một phần ba chuyển tiếp chưa gắn nhãn và 91,96% ca cuối là dissolve”, người viết: Trâm.*

### 5.2. Question – Trâm phụ trách

> “khi chỉ dùng thông tin đến cuối tháng hiện tại, kiến trúc hai tầng và chín đặc trưng lịch sử động đóng góp được bao nhiêu?”

Câu hỏi đặt trọng tâm vào giá trị dự báo của thông tin sẵn có đến cuối tháng hiện tại, tách đóng góp của kiến trúc hai tầng khỏi đóng góp riêng của chín đặc trưng lịch sử động.

*Nguồn: `storytelling_vi.md`, mục “Lịch sử tương tác và kiến trúc hai tầng đóng góp được bao nhiêu?”, người viết: Trâm.*

**Ranh giới phần ca thực tế:** Các ca c1, c11 và c20 không trực tiếp trả lời câu hỏi về mức đóng góp của kiến trúc/đặc trưng lịch sử. Chúng bổ sung câu hỏi phụ: kết quả đo theo nhãn tracker dùng được đến đâu khi đối chiếu với membership, successor và edge set quan sát được?

### 5.3. Approach – Trâm phụ trách

Trâm đối chiếu mô hình `hier_lr_dynamic` với các baseline và biến thể khớp cấu hình trên cùng khóa mẫu. Mô hình dùng 37 đặc trưng an toàn theo thời gian; nhóm đặc trưng động bổ sung chín đặc trưng lịch sử trong cửa sổ tối đa ba tháng. Các đối chứng cặp dùng paired moving-block bootstrap với 2.000 lượt rút khối ba tháng trên ba seed 42, 43 và 44; không xem ba seed là ba tập test độc lập.

*Nguồn: `storytelling_vi.md`, mục “Lịch sử tương tác và kiến trúc hai tầng đóng góp được bao nhiêu?”, người viết: Trâm.*

### 5.4. Evidence – Trâm phụ trách

**Evidence 1 – Kiến trúc hai tầng và đặc trưng lịch sử.** Trên Full-study (1.269 ca, 9 tháng), `hier_lr_dynamic` đạt Macro-F1 0,4117. Chênh lệch so với LR phẳng khớp cấu hình là +0,0796 (95% CI [+0,0291; +0,1106]); so với HGB hai tầng tĩnh là +0,0390 (CI [+0,0056; +0,0744]). Ngược lại, so với mô hình bỏ chín đặc trưng lịch sử động, CI của chênh lệch +0,0474 chứa 0; so với HGB hai tầng động, CI của +0,0237 cũng chứa 0. Có đánh đổi: recall `grow` giảm từ 52,6% xuống 15,8%.

*Nguồn: `storytelling_vi.md`, mục “Kiến trúc hai tầng cho kết quả thuận lợi, lợi ích của lịch sử chưa rõ”; S2, S3, S4, S9, S14; người viết: Trâm.*

**Evidence 2 – Độ ổn định qua cohort.** Điểm ước lượng LR cao hơn HGB động ở bốn trong năm cohort, nhưng đảo chiều ở Ideological (−0,0398); cả năm CI 95% đều chứa 0. Số tháng LR có Macro-F1 cao hơn là Full-study 5/9, Political 4/9, Ideological 4/9, Admissions 7/21 và Hockey 7/21; riêng Hockey có hai tháng hòa.

*Nguồn: `storytelling_vi.md`, mục “Chưa xác lập được ưu thế ổn định của LR trước HGB qua năm cohort”; S4, S5, S12; người viết: Trâm.*

**Evidence 3 – Quy tắc chọn mô hình theo lịch sử.** `history_conditional_lr_v1` không đạt cả bốn phép kiểm tra nghiệm thu trên Admissions và Hockey. Bốn CI đều chứa 0; số ca `dissolve` bị dự báo nhầm tăng ở ba trong bốn phép so sánh.

*Nguồn: `storytelling_vi.md`, mục “Quy tắc chọn mô hình theo lịch sử không đạt bốn phép kiểm tra nghiệm thu”; S6, S7; người viết: Trâm.*

**Lưu ý phạm vi:** S2–S5, S9, S14 và tài liệu WEEK6 được bổ sung sau tag `community-explorer-data-v1`; không ghép số liệu này với hình/Atlas Release v1 nếu chưa kiểm tra version/manifest.

### 5.5. Chuyển đoạn – Evidence (Trâm) → ca thực tế

[VIẾT BỞI PHẦN CA THỰC TẾ] Đoạn chuyển Evidence → ca thực tế đã được viết tại Phần 3. Ở đây, phạm vi được giữ hẹp: không đánh giá lại mô hình mà đối chiếu ba transition để tách nhãn tracker, membership còn quan sát và edge continuity.

### 5.6. Insight – Phần ca thực tế phụ trách

**Insight 1 – Độ bao phủ không đồng nghĩa với quan sát đầy đủ**

Trong Full-study, community-month coverage là 64,78% (7.490/11.562), còn member-month coverage là 79,31%; 4.072 chuyển tiếp unresolved và 183 censored được tách riêng. Hai tỷ lệ đo hai đơn vị khác nhau và không thể thay thế cho nhau. Coverage tổng hợp này không được suy rộng thành coverage của từng cohort hoặc từng case.

*Nguồn: `docs/WEEK6_LEAKAGE_COVERAGE_CI_RECHECK.md` §3; `coverage_full_study_overall.csv`; S1; cross-check M1.*

**Insight 2 – Bằng chứng về kiến trúc rõ hơn bằng chứng về chín đặc trưng lịch sử**

Trên Full-study, `hier_lr_dynamic` đạt Macro-F1 0,4117; `A_flat_matched` đạt 0,3321; `hier_hgb_static` đạt 0,3728; `A_no_dynamics_matched` đạt 0,3643; `hier_hgb_dynamic` đạt 0,3880. Chênh lệch LR hai tầng động so với LR phẳng khớp cấu hình là +0,0796 (95% CI [+0,0291; +0,1106]) và so với HGB tĩnh là +0,0390 (CI [+0,0056; +0,0744]); hai CI này nằm trên 0. Ngược lại, so với mô hình bỏ chín đặc trưng lịch sử, chênh lệch +0,0474 có CI [−0,0124; +0,0955] chứa 0; so với HGB động, chênh lệch +0,0237 có CI [−0,0828; +0,0984] cũng chứa 0. Vì vậy, không kết luận LR vượt HGB động hoặc chín đặc trưng lịch sử chắc chắn tạo cải thiện.

Đối chứng Political cho thấy điểm seed 42 của mô hình bỏ dynamics là 0,3777, cao hơn `hier_lr_dynamic` 0,3690; nguồn đã mở chưa có CI paired riêng cho phép ablation Political. Không dùng CI LR−HGB Political để thay thế CI ablation.

S10 nhắc đến hai ví dụ mang ID `c26`; không được nối chúng với nhau chỉ bằng community ID. Bảng ứng viên ở Phần 13 hiện có hai bản ghi `c26` khác cohort và thời gian (College `2017-02→2017-03`; Hockey `2017-07→2017-08`). Mapping chính xác từ từng dòng S10 sang hai bản ghi này: [ ] CẦN: `reference_id`/khóa đầy đủ của S10. “Đúng/sai” trong bảng là đúng/sai so với nhãn tracker (`y_true`), không phải ground truth xã hội; hai ví dụ không phải mẫu ngẫu nhiên để ước lượng tỷ lệ lỗi.

*Nguồn: `storytelling_vi.md`, mục Evidence 1 và Insight; S2–S4, S10, S11; cross-check M2–M3.*

**Insight 3 – Nhãn tracker không phải ground truth xã hội**

Trong tập review 31 ca, hai reviewer đồng ý 12 ca và bất đồng 19 ca; raw agreement 0,3871, Cohen’s kappa −0,1663. Tập này được chọn có chủ đích và cả hai reviewer đều có hỗ trợ AI, nên chỉ mô tả mức đồng thuận trong tập review, không ước lượng độ chính xác nhãn trên toàn bộ dữ liệu. Đây không phải reviewer mapping cho ba ca c1/c11/c20; ba ca này không có dữ liệu reviewer và không được gán nhãn reviewer. Nhãn tracker là nhãn vận hành theo quy tắc, không phải sự thật xã hội độc lập.

*Nguồn: `reports/tables/label-review-31-20261218/summary.json`; `method_details.json`; cross-check.*

**Liên kết ca thực tế:** Ba ca c1, c11 và c20 ở Phần 14 kiểm tra trực tiếp ranh giới giữa thành viên cũ còn xuất hiện trong snapshot, successor được tracker chấp nhận và cạnh nội bộ còn xuất hiện trong edge set tháng kế tiếp. Các trường `authored_observed_count` và `reply_network_observed_count` không có nguồn trong repo/archive đã kiểm tra; không tự điền thay bằng số đếm nodes.

### 5.7. Discussion – Phần ca thực tế phụ trách

[VIẾT BỞI PHẦN CA THỰC TẾ] **Ý nghĩa đối với cách đọc tracker label.** Nhãn `dissolve` trả lời việc quy tắc tiếp nối observed-network có tìm được successor đạt điều kiện hay không; nó không trực tiếp trả lời liệu thành viên cũ còn xuất hiện trong snapshot kế tiếp hay nhóm xã hội ngoài đời có còn tồn tại. (Nguồn: `docs/METHODS.md`, định nghĩa dissolve.)

[VIẾT BỞI PHẦN CA THỰC TẾ] **Đối chiếu giả thuyết nhãn và membership.** Ở hai ca `dissolve`, nhãn tracker và membership còn quan sát không trùng nhau; chỉ là quan sát trên hai ca. Cụ thể, 144/242 (59,5%) thành viên cũ ở c1 và 614/903 (68,0%) ở c11 vẫn xuất hiện trong `nodes` t+1. Đây không phải ước lượng cho toàn bộ dữ liệu.

[VIẾT BỞI PHẦN CA THỰC TẾ] **Bài học.** Cần báo cáo riêng ít nhất ba lớp bằng chứng: tracker label/accepted successor, thành viên cũ còn xuất hiện trong `nodes` t+1, và cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set t+1. Một lớp không thay thế được lớp còn lại.

[VIẾT BỞI PHẦN CA THỰC TẾ] **Điểm tốt và hạn chế.** Điểm tốt là ba ca có khóa cohort/tháng/community, ZIP Release đã kiểm tra toàn vẹn và có số đếm membership/topology để đối chiếu; c20 còn có JSON export Atlas khớp các trường lineage được nêu. Hạn chế: cả ba đều là ca khó, chưa có ca `grow`/`merge` rõ trong 52 ứng viên size 2–4; không có cohort Ideological và hai trong ba ca thuộc Hockey; c20 chỉ có 4 thành viên nên không đại diện ca lớn; c20 được chọn vì có size lớn nhất trong nhóm đủ điều kiện sau khi xem danh sách, không phải mẫu ngẫu nhiên. A(3) của c1/c11 chỉ đạt ở tháng t vì Atlas không hiển thị t+1; do đó các số t+1 của hai ca này từ script riêng chưa được đối chiếu trực tiếp với Atlas. Với c20, JSON export Atlas khớp các trường `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward`, nhưng điều đó không đồng nghĩa đã xác minh toàn bộ pipeline `prepare_cohort`. Reviewer không có dữ liệu cho ba ca; `authored_observed_count` và `reply_network_observed_count` cũng không có nguồn để điền.

### 5.8. Conclusion – Phần ca thực tế phụ trách

[VIẾT BỞI PHẦN CA THỰC TẾ]

- **Điều dữ liệu cho phép kết luận:** Kết quả của Trâm đúng trong phạm vi “so với nhãn tracker”; ba ca cho thấy phạm vi đó khác với việc thành viên còn trong mạng hay topology được giữ. Hai ca `dissolve` vẫn có thành viên cũ trong `nodes` t+1, còn ca c20 có successor được chấp nhận nhưng 0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set t+1. 
- **Điều chưa đủ bằng chứng để khẳng định:** Không thể kết luận nhóm xã hội ngoài đời đã tan rã, quan hệ ngoài đời đã chấm dứt, topology cũ được bảo toàn, hay nguyên nhân dự báo `grow`/`merge` thành `dissolve` nằm ở nhãn hoặc mô hình.
- **Giới hạn:** Đây là ba ca khó được chọn có chủ đích, không đại diện tần suất; không có ca rõ hoặc cohort Ideological; A(3) c1/c11 chỉ xác nhận tháng t; reviewer và hai trường authored/reply observation không có dữ liệu cho ba ca.

### 5.9. Contribution – Phần ca thực tế

[VIẾT BỞI PHẦN CA THỰC TẾ]
- **Result:** c1 và c11 mang nhãn `dissolve` nhưng vẫn có thành viên cũ trong `nodes` t+1. **Finding:** `dissolve` không đồng nghĩa mọi thành viên cũ biến mất khỏi mạng quan sát. **Contribution:** chỉ ra cần đọc nhãn tracker tách khỏi membership observation. 
- **Result:** c20 có successor được chấp nhận, nhưng không có cạnh nội bộ cũ nào còn xuất hiện trong toàn bộ edge set t+1. **Finding:** successor continuity không đồng nghĩa topology continuity. **Contribution:** tách bằng chứng lineage/membership khỏi bằng chứng duy trì tương tác quan sát.
- **Result:** 144 thành viên cũ của c1 được gán vào 18 community ID ở snapshot tháng 2017-01; 614 thành viên cũ của c11 được gán vào 13 community ID ở cùng snapshot tháng 2017-01. **Finding:** các ID này định danh community trong snapshot tương ứng; phân bố assignment thô không phải accepted lineage. **Contribution:** chỉ ra không thể dùng riêng community ID để làm bằng chứng lineage giữa hai tháng. 

### 5.10. Đối chiếu Conclusion của Trâm

[VIẾT BỞI PHẦN CA THỰC TẾ] **Kết quả đối chiếu: KHÔNG MÂU THUẪN.** Conclusion của Trâm chọn `hier_lr_dynamic` làm mô hình chính nhưng không tuyên bố mô hình vượt trội `hier_hgb_dynamic` hoặc chín đặc trưng lịch sử chắc chắn cải thiện dự báo. Conclusion của phần ca thực tế không đánh giá mô hình nào tốt hơn; nó giới hạn ý nghĩa của target ở mức khớp với nhãn tracker và chỉ ra target đó không đồng nhất với membership hay topology quan sát. Hai kết luận trả lời hai vế khác nhau của câu hỏi trung tâm, nên có thể đặt cạnh nhau nếu giữ rõ phạm vi. 

### 5.11. Chuyển đoạn từ Insight sang Conclusion

[VIẾT BỞI PHẦN CA THỰC TẾ] Các insight không phủ định kết quả dự báo của Trâm; chúng giới hạn cách đọc target mà mô hình được đánh giá trên đó. Phần kết luận vì vậy tách hai câu hỏi: mô hình khớp nhãn tracker đến đâu, và nhãn tracker có thể nói gì về membership/topology trong mạng quan sát. 

## 6. Bài tập 3-2-1

**Bài nộp chính thức – Trâm: dán nguyên văn từ `storytelling_vi.md`, mục “Kết quả chủ đạo theo cấu trúc 3 quan sát, 2 diễn giải và 1 kết luận”.**

Trên 1.269 trường hợp của cửa sổ đánh giá cuối thuộc cohort gốc, mô hình `hier_lr_dynamic` đạt Macro-F1 0,4117, cao hơn mô hình phẳng cùng bộ đặc trưng 0,0796 điểm (95% CI `[+0,0291; +0,1106]`). Khi loại chín đặc trưng lịch sử động, điểm số giảm 0,0474, song khoảng tin cậy `[-0,0124; +0,0955]` vẫn chứa 0. So với `hier_hgb_dynamic`, mức chênh 0,0237 cũng đi kèm khoảng tin cậy chứa 0 (`[-0,0828; +0,0984]`).

Các kết quả này cho thấy bằng chứng ủng hộ kiến trúc hai tầng rõ hơn bằng chứng về đóng góp riêng của chín đặc trưng lịch sử động, dù kiến trúc này đi kèm đánh đổi ở recall lớp `grow` (số ca `dissolve` đoán đúng tăng từ 664 lên 1.103 trên 1.167 ca nhưng recall `grow` giảm từ 52,6% xuống 15,8%). Đồng thời, việc đạt điểm ước lượng cao hơn chưa đủ để xác lập ưu thế của mô hình tuyến tính trước mô hình phi tuyến được cung cấp cùng thông tin.

Do đó, `hier_lr_dynamic` là lựa chọn phù hợp để giữ làm mô hình chính, nhưng chưa thể được xem là vượt trội so với `hier_hgb_dynamic` hay là bằng chứng rằng chín đặc trưng lịch sử động chắc chắn cải thiện dự báo.

**Nguồn:** `reports/storytelling/storytelling_vi.md`, Phần B, mục “Kết quả chủ đạo theo cấu trúc 3 quan sát, 2 diễn giải và 1 kết luận”, commit `d36a27a9c593d5c2baa7812d85dc33c6f93d041b`.

### Bản nháp 3-2-1 từ ca thực tế – tham khảo, không phải bài nộp

[VIẾT BỞI PHẦN CA THỰC TẾ] **3 observations**
1. **c1 College:** 144/242 thành viên cũ còn xuất hiện trong `nodes` t+1; tracker không chấp nhận inclusion pair nào trong 18 cặp được xét. 
2. **c11 Hockey:** 614/903 thành viên cũ còn xuất hiện trong `nodes` t+1; tracker không chấp nhận inclusion pair nào trong 13 cặp được xét.
3. **c20 Hockey:** 3/4 thành viên cũ còn xuất hiện trong successor `c0`, nhưng 0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set t+1.

[VIẾT BỞI PHẦN CA THỰC TẾ] **2 insights**
1. Nhãn `dissolve` và membership observation không đo cùng một điều: hai ca `dissolve` vẫn có 59,5% và 68,0% thành viên cũ xuất hiện trong `nodes` t+1. Đây chỉ là quan sát của hai ca trong shortlist, không phải tỷ lệ toàn dữ liệu. 
2. Successor được chấp nhận không chứng minh topology cũ được giữ: ở c20, 0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set t+1.

[VIẾT BỞI PHẦN CA THỰC TẾ] **1 conclusion**
Ba ca cho thấy kết quả tracker cần được đọc cùng membership observation và edge persistence: nhãn vận hành, thành viên còn xuất hiện và topology được duy trì là ba lớp bằng chứng khác nhau; các ca này không xác định sự tồn tại hay tan rã của nhóm xã hội ngoài đời.

## 7. Danh sách nguồn và phiên bản

### Phiên bản tham chiếu cho phần Trâm

- Commit tham chiếu: `d36a27a9c593d5c2baa7812d85dc33c6f93d041b`.
- Dùng Markdown tại commit này: [`reports/storytelling/storytelling_vi.md`](https://github.com/TamNgx179/reddit-community-evolution/blob/d36a27a9c593d5c2baa7812d85dc33c6f93d041b/reports/storytelling/storytelling_vi.md) và [`message_evidence_table.csv`](https://github.com/TamNgx179/reddit-community-evolution/blob/d36a27a9c593d5c2baa7812d85dc33c6f93d041b/reports/storytelling/message_evidence_table.csv).
- Không dùng PDF/DOCX trên `main` làm bản chuẩn thay thế vì SHA khác commit bàn giao.
- Tag `community-explorer-data-v1` trỏ tới `fff7c004675910e8993aba021a7cc2a7e959b808`; compare GitHub xác nhận `d36a27a` đi trước tag này 25 commit (ahead_by=25).

### Danh sách nguồn S1–S14

| ID | Đường dẫn nguồn tại commit d36a27a |
|---|---|
| S1 | `docs/RESULTS.md`; `reports/combined-midterm2-20261111/B_coverage_by_size.csv` |
| S2 | `reports/tables/report-evidence-closure/per_class_mean.csv` |
| S3 | `reports/tables/report-evidence-closure/overall.csv` |
| S4 | `reports/tables/report-evidence-closure/cohort_contrasts.csv` |
| S5 | `reports/tables/report-evidence-closure/cohort_inventory.csv` |
| S6 | `reports/tables/history-rule-closure-v1/decisions.csv` |
| S7 | `reports/tables/history-rule-closure-v1/event_diagnostics.csv` |
| S8 | `reports/tables/tram_cohort_paired_analysis_20261206/grow_merge_to_dissolve_summary.csv` |
| S9 | `reports/tables/report-evidence-closure/method_details.json` |
| S10 | `reports/tables/tram_cohort_paired_analysis_20261206/representative_12_cases.csv` |
| S11 | `reports/tables/sna-feedback-20261111/external_history_replication_results.json`; `notebooks/core/05_temporal_activity_study.ipynb` |
| S12 | `reports/tables/week4-comparison-20261111/per_month_macro_f1.csv`; `reports/tables/history_rule_baselines_20261130/evaluation_results/monthly.csv` |
| S13 | `reports/tables/sna-feedback-20261111/ged_frozen_prediction_sensitivity.csv` |
| S14 | `reports/tables/cross-cohort-evidence/comparisons.csv` |

### Phân biệt mốc Release và mốc storytelling

Theo đối chiếu tag `community-explorer-data-v1` (`fff7c004675910e8993aba021a7cc2a7e959b808`) với commit `d36a27a`:
- Các nguồn S1, S6–S8, S10–S13 được ghi nhận tại tag Release.
- **S2–S5, S9, S14 và `docs/WEEK6_LEAKAGE_COVERAGE_CI_RECHECK.md` chỉ có sau tag**, tại commit d36a27a.
- Vì vậy, số định lượng mới trong storytelling của Trâm và số ca/hình Atlas Release v1 thuộc hai mốc dữ liệu khác nhau. Không ghép một con số từ commit d36a27a với hình hoặc snapshot Release v1 như thể cùng một phiên bản nếu chưa xác minh manifest/keys.

### Provenance ba ca thực tế

Các số liệu c1 và c11 được tính bằng **script riêng trên ZIP Release**, theo định nghĩa `src/reddit_sna/visualization/frames.py`; do Atlas không hiển thị t+1 nên chưa đối chiếu được các số t+1 này với Atlas. Riêng c20, các trường `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward` khớp JSON export Atlas theo `frames.py`; đây không phải xác nhận toàn bộ pipeline `prepare_cohort`. A(1) **ĐẠT**: 5/5 zip khớp SHA-256 catalog.json và CATALOG_SHA256SUMS.txt của tag `community-explorer-data-v1` (kiểm 2026-12-22); phạm vi: toàn vẹn archive, không xác nhận script đúng hay đã đối chiếu `prepare_cohort`. Ba hình số đếm không phải ảnh chụp layout Atlas.

| ZIP | SHA-256 |
|---|---|
| `college-2016.zip` | `ab8fae238b64d7468016683cc454f6ebd9c0209960fe4ced2707966a7a1dc923` |
| `college-2017.zip` | `f3f0268a1f5aa767ffc31b1213407cb75515c908d53b0602e243e89122f17400` |
| `hockey-2016.zip` | `83a651059a22225b977286576f371367bcc260d778793082d1a0c5b6ef940ddf` |
| `hockey-2017.zip` | `de95890e83060896fe02809da502b7af55216085f7b242129eb7782d839c6360` |
| `hockey-2018.zip` | `77de050baebdb606731091745adb6f0113f929cae9b8e1e507c58a4a94fe5261` |

`college-2018.zip` đã được tải và kiểm kê, nhưng không được sử dụng cho ba ca storytelling.

**Các giới hạn chưa xác minh:** SHA bytes của năm hình VI của Trâm; CI paired ablation Political; quan hệ chồng lấn giữa Full-study và bốn cohort con (thiếu row-level keys).

## 8. Những điểm chưa được phép kết luận

- Không kết luận câu hỏi trung tâm khi Trâm chưa chốt.
- Không dùng RQ1–RQ3 làm câu hỏi chính thức của storytelling.
- Không dùng ca review 31 trường hợp để đại diện cho toàn bộ dữ liệu.
- Không gọi tracker label là ground truth.
- Không kết luận mô hình A tốt hơn mô hình B khi CI của chênh lệch chứa 0.
- Không suy rộng coverage Full-study sang các cohort khác.
- Không dùng kết quả của một cohort để đại diện cho toàn bộ cohort.
- Không tự điền số liệu chưa có nguồn xác nhận.
- A(1) **ĐẠT** cho 5/5 ZIP (toàn vẹn archive); A(2) **ĐẠT có giới hạn** cho ba ca; A(3) c1/c11 **ĐẠT có giới hạn (tháng t)**, c20 **ĐẠT** cho cặp `2018-01→2018-02`; A(4) **ĐẠT có giới hạn** (tracker có nguồn, reviewer không có dữ liệu); A(5) **ĐẠT** cho membership observation. Các giới hạn chi tiết ở Phần 9, 13–14 và `PROVENANCE.md`.

## 9. Trạng thái hoàn thiện và kiểm tra chéo

| Hạng mục | Người phụ trách | Trạng thái hiện tại |
|---|---|---|
| Câu hỏi trung tâm, Context, Question, Approach, Evidence và 3-2-1 chính thức | Trâm | Đã có tại `reports/storytelling/`, commit `d36a27a9c593d5c2baa7812d85dc33c6f93d041b`. |
| Chuyển đoạn Evidence → ca thực tế | Phần ca thực tế | Đã cập nhật; tách rõ lỗi theo nhãn tracker, coverage 45 tháng và phân phối nhãn test cuối 9 tháng. |
| Ba case c1, c11, c20 | Phần ca thực tế | Đã có số đếm và giới hạn diễn giải; không đại diện tần suất toàn dữ liệu. |
| A(1) – phiên bản archive | Phần ca thực tế | **ĐẠT**: 5/5 ZIP khớp `catalog.json` và `CATALOG_SHA256SUMS.txt` của tag `community-explorer-data-v1`; chỉ xác nhận toàn vẹn archive, không xác nhận script hoặc `prepare_cohort`. |
| A(2) – dữ liệu t và t+1 | Phần ca thực tế | **ĐẠT có giới hạn** cho ba ca: có snapshot hai tháng và số đếm membership/edge theo script; không đồng nghĩa đã đối chiếu toàn bộ payload với `prepare_cohort`. |
| A(3) – mở đúng case trong Atlas | Phần ca thực tế | c1 và c11 **ĐẠT có giới hạn (tháng t)**; Atlas chưa hiển thị t+1. c20 **ĐẠT** cho cặp `2018-01→2018-02` theo JSON export và ảnh UI. |
| A(4) – tracker/reviewer | Phần ca thực tế | **ĐẠT có giới hạn**: tracker label có nguồn cho cả ba ca; reviewer không có dữ liệu, không gán. |
| A(5) – membership observation | Phần ca thực tế | **ĐẠT** theo `old_members_still_observed / size_at_t`; không dùng `authored_observed_count` hoặc `reply_network_observed_count` vì không có nguồn. Đây không phải coverage rate. |
| 3-2-1 từ ba ca | Phần ca thực tế | Đã có bản tham khảo ở Phần 6; không thay thế bài 3-2-1 chính thức của Trâm. |
| Kiểm tra chéo số liệu Trâm M1–M6 | Phần ca thực tế | M1, M2, M5 **KHỚP**; M3 và M6 **THIẾU COVERAGE/SUPPORT**; M4 **KHỚP SỐ, SAI DIỄN GIẢI**. |
| Các ứng viên c31, c48, c26, c37 | Phần ca thực tế | **CHƯA XÁC MINH** A(1)–A(5); không gộp hai c26 hoặc hai c37 chỉ theo community ID. |
| Reviewer mapping cho ba case; authored/reply observation counts | Phần ca thực tế | **THIẾU**; không điền suy đoán. |
| main-0010 và quan hệ giao Full-study/cohort con | Phần ca thực tế | **CHƯA XÁC MINH** trong Release v1 / thiếu row-level keys; giữ giới hạn tại Phần 13 và 18. |

## 10. Tiêu chí hoàn thiện

- Mỗi thông điệp phải có bằng chứng cụ thể.
- Mỗi con số phải truy được về bảng hoặc notebook nguồn.
- Phải phân biệt observation, insight và implication.
- Không chỉ kể lại quy trình thực hiện.
- Không chọn riêng một cohort thuận lợi để tạo câu chuyện.
- Kết luận phải tương xứng với phạm vi dữ liệu và độ bất định.
- Phải thống nhất phiên bản dữ liệu giữa hình minh họa và số liệu.

## 11. Kiểm tra chéo số liệu của Trâm

**Mục tiêu:** Kiểm tra từng thông điệp trong bảng Phần 4 của Trâm, không tự giả định rằng bảng `message_evidence_table.csv` trong repository chính là bảng của Trâm.

### 11.1. Bảng kiểm tra từng thông điệp

| ID | Thông điệp | Cohort | Số liệu đã đối chiếu | CI / support / coverage | Trạng thái | Ghi chú kiểm tra |
|---|---|---|---|---|---|---|
| M1 | Coverage 45 tháng và phân phối nhãn test cuối | Full-study | 7.490/11.562 eligible = 64,78%; 4.072 unresolved = 35,22%; 183 censored tách riêng; nhóm >20: 374/621 = 60,2%; test cuối 1.167/1.269 dissolve = 91,96% | Coverage 45 tháng; test cuối 9 tháng, 1.269 ca; majority Macro-F1 0,1597 | **KHỚP** | Không trộn coverage 45 tháng với phân phối nhãn 9 tháng. |
| M2 | Kiến trúc hai tầng so baseline và đánh đổi grow | Full-study | Macro-F1: majority 0,1597; persistence 0,1562; flat LR hiệu chỉnh 0,3616; HGB tĩnh 0,3728; HGB động 0,3880; LR động 0,4117 | LR−matched flat +0,0796 [0,0291;0,1106]; LR−HGB tĩnh +0,0390 [0,0056;0,0744]; LR−no dynamics +0,0474 [−0,0124;0,0955]; LR−HGB động +0,0237 [−0,0828;0,0984]. Grow recall 52,6%→15,8% | **KHỚP** | Hai CI đầu nằm trên 0; hai CI sau chứa 0. Không nhập `flat_lr_dynamic` với `A_flat_matched`. |
| M3 | Bỏ chín đặc trưng lịch sử động | Full-study; Political | Full-study LR 0,4117 vs no dynamics 0,3643; Political seed42 LR 0,3690 vs no dynamics 0,3777 | Full-study Δ +0,0474, CI [−0,0124;0,0955] chứa 0; Political n=286, chưa có paired CI riêng cho ablation | **THIẾU COVERAGE-SUPPORT** | Không dùng CI LR−HGB Political thay CI ablation. |
| M4 | LR so HGB qua năm cohort và số tháng LR dẫn | Full-study; Political; Ideological; Admissions; Hockey | Δ LR−HGB: +0,0237; +0,0190; −0,0398; +0,0095; +0,0106 | Cả năm CI chứa 0. Tháng LR higher: 5/9; 4/9; 4/9; 7/21; 7/21; Hockey có 2 hòa | **KHỚP SỐ, SAI DIỄN GIẢI** | Phải nêu đủ 5 cohort; `7/21 higher` không có nghĩa 14 tháng còn lại đều HGB thắng. |
| M5 | History-conditional LR không đạt 4 kiểm tra | Admissions; Hockey | 4/4 phép so sánh fail; dissolve false alarms tăng ở 3/4 | Admissions n=843, Hockey n=914, 21 tháng; cả bốn CI chứa 0 | **KHỚP** | Giải thích cả điều kiện CI và dissolve guard; không chỉ nêu CI. |
| M6 | Grow+merge bị dự báo dissolve; sensitivity ngưỡng | Full-study; Admissions; Hockey | LR: 22/34, 5/12, 30/40; HGB: 21/34, 9/12, 34/40. Threshold 0,10→0,05: 1.269→1.201, removed 68; F1 0,4117→0,4136 | Không có CI cho tỷ lệ lỗi seed42; 623 unresolved là toàn bộ 11.562 chuyển tiếp, không phải 68 test cases removed | **THIẾU COVERAGE-SUPPORT** | S8 chỉ có Admissions/Hockey; Full-study lấy từ S2; không có dòng Political/Ideological trong S8. `68` không phải support grow+merge. |

### 11.2. Danh sách cohort theo `cohort_inventory.csv`

| Cohort | Số ca | Khoảng tháng | Thông điệp Trâm | Phạm vi trình bày |
|---|---:|---|---|---|
| Full-study | 1.269 | 2018-01 đến 2018-09 | M1, M2, M3, M4, M6 | Có trong S2–S5/S14 |
| Political | 286 | 2018-01 đến 2018-09 | M3, M4 | Có trong M3/M4; không có dòng tương ứng trong bảng S8 |
| Ideological | 493 | 2018-01 đến 2018-09 | M4 | Có trong M4; không có dòng tương ứng trong bảng S8 |
| Admissions | 843 | 2017-01 đến 2018-09 | M4, M5, M6 | Có trong M4–M6 |
| Hockey | 914 | 2017-01 đến 2018-09 | M4, M5, M6 | Có trong M4–M6 |

**Các điểm chưa xác minh cần giữ:** (1) SHA-256 thực tế của bytes năm hình VI chưa đối chiếu với `SHA256SUMS.txt`; (2) chưa có CI paired riêng cho ablation Political; (3) chưa có row-level keys để kết luận Full-study có chồng lấn với cohort con hay không.

### 11.3. Checklist đối chiếu

- [ ] Số liệu có khớp bảng nguồn không?
- [ ] CI có khớp và được diễn giải đúng không?
- [ ] Support có đủ để hiểu quy mô từng lớp không?
- [ ] Coverage có đúng cohort, split và đơn vị không?
- [ ] Có cohort nào bị bỏ khỏi thông điệp không?
- [ ] Có dùng kết quả một cohort để khái quát cho cohort khác không?
- [ ] Có kết luận vượt quá CI hoặc support không?
- [ ] Hình minh họa và số liệu có cùng phiên bản dữ liệu không?
- [ ] Có ghi nguồn, đường dẫn và phiên bản cho từng thông điệp không?

### 11.4. Quy tắc kết luận kiểm tra

Mỗi thông điệp được đánh dấu một trong các trạng thái:

- **KHỚP:** Số liệu và cách diễn giải phù hợp nguồn.
- **KHỚP SỐ, SAI DIỄN GIẢI:** Số đúng nhưng kết luận vượt quá bằng chứng.
- **LỆCH SỐ:** Số liệu không khớp bảng nguồn.
- **THIẾU NGUỒN:** Chưa tìm được nguồn xác nhận.
- **THIẾU COVERAGE/SUPPORT:** Chưa đủ thông tin để đánh giá thông điệp.
- **LỆCH PHIÊN BẢN:** Hình, bảng hoặc notebook không cùng phiên bản dữ liệu.

**Trạng thái hiện tại:** M1, M2, M5 **KHỚP**; M3 và M6 **THIẾU COVERAGE-SUPPORT**; M4 **KHỚP SỐ, SAI DIỄN GIẢI**. Việc đối chiếu dùng Markdown và bảng nguồn tại commit d36a27a; không thay thế nguồn bằng PDF/DOCX trên `main`.

---

# PHẦN BỔ SUNG – KHÔNG THAY THẾ CÁC PHẦN TRÊN

## 12. Quy tắc chọn ca thực tế A(1)–A(5)

Mục tiêu là chọn các ca có thể kiểm chứng đồng thời bằng dữ liệu nguồn và hình Atlas, không chọn theo mức độ “đẹp” của câu chuyện hoặc theo việc mô hình dự đoán đúng/sai.

### 12.1. Tiêu chí kiểm tra

| Mã | Tiêu chí | ĐẠT | KHÔNG ĐẠT | CHƯA XÁC MINH |
|---|---|---|---|---|
| A(1) | Khớp phiên bản | Có release tag/commit xác định; dữ liệu hình và bảng cùng phiên bản | Đã xác định khác phiên bản | Thiếu tag/commit hoặc chưa truy được artifact |
| A(2) | Có dữ liệu hai thời điểm t và t+1 | Có membership và edge data cho cả hai tháng | Thiếu một phía hoặc sai cặp tháng | Chưa truy được JSON/CSV gốc |
| A(3) | Mở được trong Atlas | Đúng case, đúng cohort và đúng cặp tháng mở được trong Atlas | Atlas không có case hoặc mở ra case khác | Chưa thử hoặc chưa có quyền/truy cập |
| A(4) | Nhãn và reviewer truy xuất được | Có tracker label và reviewer label/rationale nếu có, kèm nguồn | Xác định được nhãn nhưng mapping không đúng case | Thiếu tracker/reviewer hoặc chưa có bảng nối |
| A(5) | Kiểm tra được mức quan sát membership tại t+1 | Có số thành viên cũ còn trong `nodes` t+1 và `size` ở t; tính tỷ lệ bằng count/size | Count không khớp snapshot hoặc không cùng khóa case | Chưa có snapshot t+1 hoặc chưa nối được member IDs |

**Cách ghi trạng thái bổ sung sau khi xem kết quả:** “ĐẠT có giới hạn (tháng t)” nghĩa là đã mở/xuất đúng community ở tháng t trong Atlas, nhưng Atlas chưa hiển thị được snapshot t+1 nên chưa xác minh lineage hoặc các phép đối chiếu t→t+1 trong giao diện. Đây là cách áp dụng trạng thái được bổ sung sau khi xem kết quả thực tế, không thay đổi quy tắc A(3) ban đầu.

**Quy tắc chấp nhận:** Chỉ xem ca là đủ điều kiện đưa vào shortlist khi A(1), A(2), A(3), A(4), A(5) đều ĐẠT. Nếu có một tiêu chí CHƯA XÁC MINH thì chưa chốt ca. Nếu có tiêu chí KHÔNG ĐẠT thì loại khỏi shortlist hiện tại và ghi rõ lý do. Reviewer không có dữ liệu không được tự suy thành nhãn reviewer; giữ `[ ]` + `CẦN: ...`.

### 12.2. Phân tầng ca

- **Tầng ca rõ:** ca có cấu trúc successor dễ diễn giải từ membership/topology, đủ dữ liệu hai tháng và mức quan sát t+1 được xác nhận. Đây là tầng dùng để giải thích cách đọc một transition.
- **Tầng ca khó:** ưu tiên `dissolve`/`unresolved` hoặc `grow`/`merge`, nhất là trường hợp ranh giới giữa không còn quan sát được và không còn tồn tại trong mạng chưa rõ, hoặc khó phân biệt successor một-nhiều/nhiều-một.
- Không mặc định nhãn tracker là nhãn cuối cùng đúng. Reviewer rationale và dữ liệu graph phải được đọc độc lập.

### 12.3. Quy tắc phá hòa và chống cherry-pick

1. Xếp theo dataset/cohort theo thứ tự cố định: `college` → `hockey` → `ideological`.
2. Trong cùng cohort, `label_month` tăng dần.
3. Nếu vẫn hòa, `community_id` tăng dần theo thứ tự chữ-số.
4. Không chọn ca vì mô hình dự đoán đúng, sai, có hình đẹp hoặc có câu chuyện thuận lợi.
5. Không để 2–3 ca cùng một cohort nếu số ca đạt từ các cohort khác cho phép phân bổ đa cohort. Nếu không thể cân bằng vì số ca đạt không đủ, ghi rõ cohort nào thiếu, số ca đạt thực tế và lý do.
6. Chốt shortlist sau khi chạy tiêu chí A(1)–A(5) trên toàn bộ ứng viên đủ điều kiện, không dừng tìm kiếm khi đã có ca hợp ý.
7. Lưu danh sách ca đã xét, cả ca bị loại và lý do; không chỉ lưu các ca được chọn.

## 13. Bảng ứng viên A(1)–A(5)

**Lưu ý quan trọng:** `size` và `internal_edges` trong `representative_12_cases.csv` là đặc trưng tại tháng t. Không được dùng chúng như số thành viên/cạnh tại t+1. `active_member_fraction` là feature về thành viên hoạt động, không phải coverage.

A(5) trong bảng ca này dùng đúng metric có nguồn: **số thành viên cũ còn trong `nodes` t+1 / `size` tại t**. Hai trường `authored_observed_count` và `reply_network_observed_count` **không có nguồn trong repo/archive đã kiểm tra**; không điền hoặc suy ra. `active_member_fraction` cũng không phải coverage. Community-month/member-month coverage là tỷ lệ tổng hợp khác đơn vị và không được gán cho một case nếu thiếu tử số/mẫu số đúng khóa.

Nguồn GitHub tại commit d36a27a: `representative_12_cases.csv`, `grow_merge_to_dissolve_cases.csv`, `REPRESENTATIVE_CASES_NOTES.md` và `diagnostic_case.json`.

**Kiểm tra cấu trúc CSV:** `representative_12_cases.csv` thực tế có **11 dòng case**, không phải 12; thiếu category `2_hgb_only_win_grow_merge` ở College. Khi hợp hai CSV ứng viên và khử trùng theo khóa đầy đủ, có **54 ca duy nhất**. Hai `reference_id` dạng `prospective-ideological-v1:...` là mã cấp cohort/reference, không phải ID case; tiền tố `ideological` không chứng minh cohort là Ideological.

**Các community ID lặp phải được phân biệt bằng khóa đầy đủ. Hai c26 trong bảng ứng viên là hai case khác cohort/thời gian:** `college-admissions-001`, `2017-02→2017-03`, `c26`, `grow`, size=2, internal_edges=1 `hockey-community-001`, `2017-07→2017-08`, `c26`, `grow`, size=3, internal_edges=2.**Hai c37 Hockey là hai case khác nhau theo khóa đầy đủ:**
- `hockey-community-001`, `2017-02→2017-03`, `c37`, `grow`, size=3, internal_edges=2.
- `hockey-community-001`, `2018-04→2018-05`, `c37`, `merge`, size=3, internal_edges=2.

**Kết quả lọc size/edges:** c1 và c11 khớp duy nhất; c26 không duy nhất giữa hai cohort (College có 11 ứng viên, Hockey có 3 ứng viên). Vì vậy `community_id` không đủ làm khóa case. Thêm c20 từ snapshot Release: Hockey c20, `2018-01→2018-02`, tracker `merge`, size=4, internal_edges=3.

| Case ID | Cohort | t→t+1 | Tracker | Reviewer | Thành viên / cạnh tại t | Bằng chứng t+1 đã có | Successor / observation | Phiên bản và nguồn | A(1)–A(5) |
|---|---|---|---|---|---|---|---|---|---|
| c31 | College | 2018-05→2018-06 | grow | [ ] CẦN: reviewer mapping | size=3; edges=2 | [ ] CẦN: membership/edge payload t+1 | [ ] CẦN: successor/shared members; A(5) count | representative CSV tại d36a27a | A1 CHƯA XÁC MINH; A2 CHƯA XÁC MINH; A3 CHƯA XÁC MINH; A4 CHƯA XÁC MINH; A5 CHƯA XÁC MINH |
| c1 | College | 2016-12→2017-01 | dissolve | Không có dữ liệu, không gán | size=242; edges=536 | Snapshot t+1: 2.812 nodes, 12.157 edges; 144/242 old members còn trong nodes; 30/536 old edges còn trong toàn edge set | 0/18 accepted pairs; phân bố 144 thành viên vào 18 community ID; A(5)=144/242 | ZIP Release; Atlas export tháng 2016-12; script riêng theo `frames.py` | A1 ĐẠT; A2 ĐẠT có giới hạn; A3 ĐẠT có giới hạn (tháng t); A4 ĐẠT có giới hạn (tracker có, reviewer không có dữ liệu); A5 ĐẠT cho membership count |
| c48 | College | 2017-06→2017-07 | merge | [ ] CẦN: reviewer mapping | size=2; edges=1 | [ ] CẦN: membership/edge payload t+1 | [ ] CẦN: successor/shared members; A(5) count | representative CSV tại d36a27a | A1 CHƯA XÁC MINH; A2 CHƯA XÁC MINH; A3 CHƯA XÁC MINH; A4 CHƯA XÁC MINH; A5 CHƯA XÁC MINH |
| c26 – College | College | 2017-02→2017-03 | grow | [ ] CẦN: reviewer mapping | size=2; edges=1 | [ ] CẦN: payload t+1 | Không duy nhất: 11 ứng viên c26 College theo bộ lọc; không chọn chỉ bằng ID | representative/grow-merge CSV | A1–A5 CHƯA XÁC MINH |
| c26 – Hockey | Hockey | 2017-07→2017-08 | grow | [ ] CẦN: reviewer mapping | size=3; edges=2 | [ ] CẦN: payload t+1 | Không duy nhất: 3 ứng viên c26 Hockey theo bộ lọc | representative/grow-merge CSV | A1–A5 CHƯA XÁC MINH |
| c37 – grow | Hockey | 2017-02→2017-03 | grow | [ ] CẦN: reviewer mapping | size=3; edges=2 | [ ] CẦN: payload t+1 | Tách riêng với c37 merge | representative/grow-merge CSV | A1–A5 CHƯA XÁC MINH |
| c37 – merge | Hockey | 2018-04→2018-05 | merge | [ ] CẦN: reviewer mapping | size=3; edges=2 | [ ] CẦN: payload t+1 | Tách riêng với c37 grow | representative/grow-merge CSV | A1–A5 CHƯA XÁC MINH |
| c11 | Hockey | 2016-12→2017-01 | dissolve | Không có dữ liệu, không gán | size=903; edges=3.310 | Snapshot t+1: 27.940 nodes, 234.218 edges; 614/903 old members còn trong nodes; 696/3.310 old edges còn trong toàn edge set | 0/13 accepted pairs; phân bố vào 13 community ID; A(5)=614/903 | ZIP Release; Atlas export tháng 2016-12 (mẫu hiển thị); script riêng theo `frames.py` | A1 ĐẠT; A2 ĐẠT có giới hạn; A3 ĐẠT có giới hạn (tháng t); A4 ĐẠT có giới hạn (tracker có, reviewer không có dữ liệu); A5 ĐẠT cho membership count |
| c20 | Hockey | 2018-01→2018-02 | merge | Không có dữ liệu, không gán | size=4; edges=3 | 3/4 old members còn trong nodes; 0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set tháng t+1 | 1 accepted pair c20→c0; shared_members=3; c0=13.776 nodes; inclusion_forward=0,625; inclusion_backward≈0; A(5)=3/4 | `hockey-2018.zip`; Atlas JSON export và ảnh chụp UI; SHA trong `PROVENANCE.md`; script riêng theo `frames.py` | A1 ĐẠT; A2 ĐẠT có giới hạn; A3 ĐẠT cho cặp tháng 2018-01→2018-02; A4 ĐẠT có giới hạn (tracker có, reviewer không có dữ liệu); A5 ĐẠT cho membership count |
| main-0010 | [ ] CẦN: cohort mapping | 2017-01→2017-02 | merge | unresolved | Diagnostic đối chiếu: **KHỚP** — focal members=4/4; focal edges=3→1; cạnh B–C còn lại có weight=1 (trước đó weight=8) | target-0 size=16.293; target overlap=4; scope chỉ focal users và mutual edges | JSON ghi tracker `merge`, reviewed `unresolved`; 3→1 và B–C w=1 chỉ mô tả focal mutual edges, không phải toàn bộ topology successor | `reports/tables/report-evidence-closure/diagnostic_case.json`, entry `main/cases/main-0010.json.gz`; artifact ở d36a27a, không có trong tag Release nêu dưới | **LỆCH PHIÊN BẢN** tại `community-explorer-data-v1`; diagnostic numbers **KHỚP** với yêu cầu đối chiếu; A1 KHÔNG ĐẠT cho cặp tag này; A2 CHƯA XÁC MINH theo full snapshot; A3 CHƯA XÁC MINH; A4 có tracker/reviewer nhưng cần cohort mapping; A5 4/4 focal members có trong JSON |

**Trạng thái A(1)–A(5) cho ba ca được dùng ở Phần 14:**
- **A(1): ĐẠT** — 5/5 zip khớp SHA-256 catalog.json và CATALOG_SHA256SUMS.txt của tag `community-explorer-data-v1` (kiểm 2026-12-22); phạm vi: toàn vẹn archive, không xác nhận script đúng hay đã đối chiếu `prepare_cohort`.
- **A(2): ĐẠT có giới hạn** — có số đếm snapshot hai tháng và phép đối chiếu member/edge; không có nghĩa mọi edge payload successor đã được xác minh độc lập bằng `prepare_cohort`.
- **A(3):** c1 và c11 **ĐẠT có giới hạn (tháng t)** theo JSON export Atlas; chưa hiển thị t+1. c20 **ĐẠT** cho đúng cặp tháng `2018-01→2018-02`, xác nhận bằng JSON export Atlas và ảnh chụp UI `c20_hockey_2018-01_ui` (c20: 4 people, 3 connections; successor c0).
- **A(4): ĐẠT có giới hạn** — tracker label có nguồn; reviewer không có dữ liệu, không gán cho c1/c11/c20.
- **A(5): ĐẠT cho membership observation** — dùng `old_members_still_observed / size_at_t`; không dùng `authored_observed_count` hoặc `reply_network_observed_count` vì không có nguồn trong repo/archive. Đây không phải coverage rate.

**Giới hạn chọn ca:** Chưa có ca grow/merge rõ. 52 ứng viên grow/merge đều có size 2–4; c20 được chọn vì có size lớn nhất trong nhóm ứng viên đủ điều kiện sau khi xem danh sách, không phải chọn ngẫu nhiên. Phân bố ba ca: 1 College + 2 Hockey; không có ca Ideological. Ba ca chỉ là minh họa, không đại diện tần suất sự kiện trong toàn bộ dữ liệu.

## 14. Ba ca thực tế – Evidence bổ sung sau phần Insight

**Phạm vi:** c1 College, c11 Hockey và c20 Hockey. Đây là ba ca minh họa giới hạn diễn giải tracker và dữ liệu quan sát; không dùng để ước lượng tần suất sự kiện. Chưa có ca grow/merge rõ: 52 ứng viên grow/merge đều có size 2–4. c20 được chọn vì size lớn nhất trong nhóm đủ điều kiện sau khi xem danh sách. Phân bố cohort là 1 College + 2 Hockey, không có Ideological. Reviewer: **không có dữ liệu, không gán** cho cả ba ca. Lưu ý thuật ngữ Atlas: `people/connections` là nhãn hiển thị; chỉ đối chiếu với `members/internal_edges` khi cùng scope và đã kiểm đúng case. Riêng c11, 500 people / 1.196 connections là mẫu hiển thị, không phải toàn community 903 members / 3.310 internal edges. A(1): **ĐẠT** — 5/5 zip khớp SHA-256 catalog.json và CATALOG_SHA256SUMS.txt của tag `community-explorer-data-v1` (kiểm 2026-12-22); phạm vi: toàn vẹn archive, không xác nhận script đúng hay đã đối chiếu `prepare_cohort`. A(3): c1 và c11 **ĐẠT có giới hạn (tháng t)** theo hai JSON export tháng 2016-12; chưa hiển thị t+1. c20 **ĐẠT** cho cặp tháng `2018-01→2018-02`, căn cứ JSON export Atlas và ảnh chụp UI xác nhận c20 cùng successor c0.

### CASE-1 – College c1: tracker dissolve nhưng thành viên cũ vẫn còn trong snapshot

- Cohort: `college-admissions-001`.
- Transition: `2016-12→2017-01`.
- Tracker: `dissolve`; reason `below_dissolve_threshold`; tracking target trống; score 0,0.
- Reviewer: không có dữ liệu, không gán.
- Nguồn: `college-2016.zip` và `college-2017.zip`; SHA-256 ghi trong `PROVENANCE.md`.
- Cách tính: script riêng theo định nghĩa `frames.py`, chưa đối chiếu `prepare_cohort`.
- Atlas export tháng 2016-12 xác nhận đúng cohort/community ở tháng t: key bắt đầu `prospective-ideological-v1:a3706b41…`, `size=242`, `display_counts` là 242 people / 536 connections; ở riêng c1, số 536 khớp `internal_edges=536` trong snapshot. `full_counts` là toàn snapshot: 2.878 nodes / 12.756 edges, không phải quy mô community. Export có `loaded_range_boundary`, `successors=[]`; tháng 2017-01 nằm ngoài phạm vi đã nạp nên Atlas chưa hiển thị t+1. Ảnh UI tháng t: `c1_college_2016-12_ui`.

| Chỉ số | Tháng t | Tháng t+1 |
|---|---:|---:|
| Toàn snapshot: nodes | 2.878 | 2.812 |
| Toàn snapshot: edges | 12.756 | 12.157 |
| Community c1: members | 242 | Không có successor được tracker chấp nhận |
| Community c1: internal edges | 536 | Không có successor được tracker chấp nhận |
| Thành viên cũ còn xuất hiện trong nodes | — | 144/242 (59,5%) |
| Thành viên cũ không xuất hiện trong nodes | — | 98/242 (40,5%) |
| Cạnh nội bộ cũ còn trong toàn edge set | — | 30/536 (5,6%) |
| Cạnh nội bộ cũ không còn trong toàn edge set | — | 506/536 (94,4%) |

Tracker xét 18 inclusion pairs, chấp nhận **0/18**. 144 thành viên cũ còn quan sát được phân bố vào 18 community ID ở snapshot tháng 2017-01: c0=1, c1=16, c2=15, c3=10, c4=9, c5=9, c6=7, c7=15, c8=11, c9=7, c10=4, c11=8, c12=7, c13=9, c14=4, c15=9, c16=1, c17=2. Đây là assignment thô trong snapshot, không phải accepted successor. Các ID c0–c17 chỉ định danh community trong snapshot 2017-01; không dùng cùng chuỗi ID để suy lineage từ tháng 2016-12.

**Observation:** 144/242 thành viên cũ còn xuất hiện trong nodes tháng sau; 30/536 cạnh cũ còn xuất hiện trong toàn edge set; không có accepted inclusion pair trong 18 cặp xét.

**Insight:** Nhãn `dissolve` là kết quả của quy tắc tiếp nối observed-network, không đồng nghĩa toàn bộ thành viên cũ biến mất khỏi mạng quan sát. Việc các thành viên còn lại phân bố vào 18 community ID không chứng minh một successor được tracker công nhận.

**Implication:** Khi đọc nhãn `dissolve`, phải tách việc không có successor đạt ngưỡng tracker khỏi việc thành viên cũ còn xuất hiện ở mạng tháng sau. Không còn được quan sát trong mạng không đồng nghĩa tan rã ngoài đời.

[VIẾT BỞI PHẦN CA THỰC TẾ] **Chuyển c1 → c11.** Hai ca cùng mang nhãn tracker `dissolve` nhưng thuộc hai cohort khác nhau; quy mô community nguồn của c11 lớn hơn c1. Sau quan sát ở c1 rằng thành viên cũ vẫn có thể xuất hiện trong `nodes` tháng kế tiếp dù không có accepted successor, c11 là phép kiểm tra xem sự tách biệt giữa nhãn `dissolve` và membership observation có lặp lại ở cohort khác hay không.

### CASE-2 – Hockey c11: mạng toàn cục tăng nhưng tracker không chấp nhận successor cho c11

- Cohort: `hockey-community-001`.
- Transition: `2016-12→2017-01`.
- Tracker: `dissolve`; reason `below_dissolve_threshold`; tracking target trống; score 0,0.
- Reviewer: không có dữ liệu, không gán.
- Nguồn: `hockey-2016.zip` và `hockey-2017.zip`; SHA-256 ghi trong `PROVENANCE.md`.
- Cách tính: script riêng theo định nghĩa `frames.py`, chưa đối chiếu `prepare_cohort`.
- Atlas export tháng 2016-12 xác nhận đúng cohort/community ở tháng t: key bắt đầu `prospective-ideological-v1:489310f8…`, `size=903`; `full_counts` là 25.276 nodes / 195.136 edges (khớp script riêng). Atlas chỉ hiển thị mẫu 500 people / 1.196 connections (`max_nodes=500`), trong khi community c11 có `size=903` và `internal_edges=3.310` theo snapshot; vì vậy 500/1.196 là số của mẫu hiển thị, không phải members/internal edges đầy đủ và export **không xác nhận** 3.310 internal edges. Trạng thái `loaded_range_boundary`; Atlas chưa hiển thị t+1. Ảnh UI tháng t: `c11_hockey_2016-12_ui`.

| Chỉ số | Tháng t | Tháng t+1 |
|---|---:|---:|
| Toàn snapshot: nodes | 25.276 | 27.940 |
| Toàn snapshot: edges | 195.136 | 234.218 |
| Community c11: members | 903 | Không có successor được tracker chấp nhận |
| Community c11: internal edges | 3.310 | Không có successor được tracker chấp nhận |
| Thành viên cũ còn xuất hiện trong nodes | — | 614/903 (68,0%) |
| Thành viên cũ không xuất hiện trong nodes | — | 289/903 (32,0%) |
| Cạnh nội bộ cũ còn trong toàn edge set | — | 696/3.310 (21,0%) |
| Cạnh nội bộ cũ không còn trong toàn edge set | — | 2.614/3.310 (79,0%) |

Tracker xét 13 inclusion pairs, chấp nhận **0/13**. 614 thành viên cũ còn quan sát được phân bố vào 13 community ID ở snapshot tháng 2017-01: c0=173, c1=77, c2=32, c3=114, c4=19, c5=31, c6=99, c7=38, c8=25, c9=1, c10=3, c28=1, c42=1. Đây là assignment thô, không phải successor được tracker chấp nhận. Các ID c0–c10, c28 và c42 chỉ có nghĩa trong snapshot 2017-01; không dùng cùng chuỗi ID để suy lineage từ tháng 2016-12.

**Observation:** 614/903 thành viên cũ còn xuất hiện trong nodes tháng sau; 696/3.310 cạnh cũ còn xuất hiện trong toàn edge set; không có accepted inclusion pair trong 13 cặp xét.

**Insight:** Dù snapshot toàn mạng tháng sau tăng nodes và edges, điều đó không chứng minh c11 được bảo toàn. Các thành viên cũ vẫn được quan sát nhưng phân bố qua 13 community ID; tracker không chấp nhận successor nào cho c11.

**Implication:** Không suy trạng thái một community cụ thể từ quy mô toàn mạng. “Không còn được quan sát trong mạng” không đồng nghĩa “tan rã ngoài đời”; cạnh không còn xuất hiện cũng không chứng minh quan hệ ngoài đời chấm dứt.

[VIẾT BỞI PHẦN CA THỰC TẾ] **Chuyển c11 → c20.** c11 là trường hợp tracker không chấp nhận successor; c20 chuyển sang trường hợp có successor được chấp nhận. Khi câu hỏi về việc thành viên cũ còn xuất hiện đã được tách riêng, c20 cho phép kiểm tra lớp bằng chứng tiếp theo: accepted successor có đồng nghĩa các cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set t+1 hay không. 

### CASE-3 – Hockey c20: successor được chấp nhận nhưng topology cạnh cũ không được duy trì

- Cohort: `hockey-community-001`.
- Transition: `2018-01→2018-02`.
- Tracker: `merge`; reason `multiple_predecessors`; status `resolved`.
- Reviewer: không có dữ liệu, không gán.
- Nguồn: `hockey-2018.zip`; SHA-256: `77de050baebdb606731091745adb6f0113f929cae9b8e1e507c58a4a94fe5261` (đã đối chiếu Release v1; xem `PROVENANCE.md`).
- Số đếm c20 khớp JSON export từ Community Atlas (code `frames.py`) theo các trường `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward`; không ghi “chưa đối chiếu `prepare_cohort`” cho phép đối chiếu này. Với riêng c20, `retained_members` theo successor được chấp nhận và `old_members_still_observed` theo toàn bộ `nodes` t+1 cùng bằng 3; sự trùng nhau này chỉ được xác nhận ở ca c20, không khái quát sang c1/c11.
- Export ghi `c20` size=4, `internal_edges=3`, successor `c0` size=13.776, `shared_members=3`, `inclusion_forward=0,625`, `inclusion_backward≈0`, `retained_internal_edges=0` (0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set tháng t+1). JSON export khớp số script riêng; ảnh chụp `c20_hockey_2018-01_ui` xác nhận giao diện hiển thị đúng c20 (4 people, 3 connections) cùng successor c0; `c0` là ID trong snapshot 2018-02, không phải ID liên tháng. Vì vậy A(3) **ĐẠT** cho cặp tháng `2018-01→2018-02`.

| Chỉ số | Tháng t | Tháng t+1 |
|---|---:|---:|
| Toàn snapshot: nodes | 28.151 | 34.692 |
| Toàn snapshot: edges | 217.353 | 289.398 |
| Community c20: members | 4 | ID community tháng sau không được dùng để suy lineage |
| Community c20: internal edges | 3 | Không có số internal edges successor trong script |
| Thành viên cũ còn xuất hiện trong nodes | — | 3/4 (75,0%) |
| Thành viên cũ không xuất hiện trong nodes | — | 1/4 (25,0%) |
| Cạnh nội bộ cũ còn trong toàn edge set | — | 0/3 (0%) |
| Cạnh nội bộ cũ không còn trong toàn edge set | — | 3/3 (100%) |

Successor được tracker chấp nhận là `c0`. Inclusion pair `c20→c0` có 3 shared members, `inclusion_forward=0,625`, `inclusion_backward≈0`; `c0` có 13.776 nodes trong snapshot tháng 2018-02. Có bốn accepted predecessor pairs đi vào `c0` (`c20`, `c46`, `c52`, `c57`); con số bốn là số predecessor của c0, không phải số successor của c20.

**Observation:** 3/4 thành viên cũ còn xuất hiện và đều được gán vào c0; pair c20→c0 được chấp nhận; 0/3 cạnh nội bộ cũ còn xuất hiện trong edge set tháng sau.

**Insight:** Việc ba thành viên cũ cùng xuất hiện trong successor lớn không chứng minh topology cũ được bảo toàn. `inclusion_backward≈0` cho thấy ba thành viên chung chỉ chiếm phần cực nhỏ so với 13.776 nodes của c0; đồng thời cả ba cạnh cũ đều không còn trong edge set tháng sau.

**Implication:** Phải phân biệt ba khái niệm: thành viên cũ còn được quan sát, successor được tracker chấp nhận và topology nội bộ được duy trì. Chúng không thể thay thế cho nhau.

### Tổng hợp 3 observation – 2 insight – 1 conclusion của phần ca

[VIẾT BỞI PHẦN CA THỰC TẾ] Bản 3-2-1 có nguồn cho từng observation, insight và conclusion được đặt tại **Phần 6 – Bản nháp 3-2-1 từ ca thực tế** để tránh lặp lại cùng một bộ số ở hai vị trí. Ba CASE phía trên là bằng chứng chi tiết; phần 3-2-1 là bản rút gọn để trình bày. 

### Ba hình theo PDF-5

Áp dụng [PDF-5]: mỗi hình nêu điều chứng minh, điều người xem rút ra và lý do hình đủ đơn giản.

**Hình 1 – Hai ca dissolve: 59,5% (c1) và 68,0% (c11) thành viên cũ còn có mặt trong nodes tháng sau** [fig1_member_observation.png]

- Chứng minh: thành viên cũ còn xuất hiện trong nodes t+1 dù tracker gán `dissolve`.
- Người xem rút ra: không đồng nhất tracker `dissolve` với việc mọi thành viên biến mất.
- Đủ và đơn giản: hai phần trên mỗi thanh (còn quan sát/không còn quan sát), ghi số đếm và tỷ lệ; c20 được chú thích riêng vì size chỉ có 4.

**Hình 2 – Thành viên cũ còn quan sát phân tán vào 18 (c1) và 13 (c11) community ở tháng sau**[fig2_destination_communities.png]

- Chứng minh: các thành viên cũ còn quan sát được phân bố vào nhiều community ID snapshot-local; riêng c20, ba thành viên còn quan sát cùng thuộc c0.
- Người xem rút ra: community ID ở t+1 là định danh trong snapshot đó, không phải bằng chứng lineage; assignment thô không đồng nghĩa accepted successor.
- Đủ và đơn giản: thanh ngang theo community ID, không dùng layout 3D; c20 ghi riêng `3/3 → c0`.

**Hình 3 – 5,6% (c1) và 21,0% (c11) cạnh nội bộ cũ còn xuất hiện ở tháng sau; c20: 0/3**[fig3_edge_persistence.png]

- Chứng minh: tỷ lệ cạnh nội bộ cũ còn xuất hiện trong **toàn bộ** edge set t+1.
- Người xem rút ra: membership continuity và edge continuity là hai phép đo khác nhau; accepted successor không đảm bảo topology cũ được giữ.
- Đủ và đơn giản: hai phần trên mỗi thanh; ghi rõ phép so cạnh cũ với toàn bộ edge set t+1, không giới hạn trong successor.

A(3): c1 và c11 **ĐẠT có giới hạn (tháng t)** theo Atlas export; c20 **ĐẠT** cho cặp tháng `2018-01→2018-02` theo JSON export và ảnh chụp UI `c20_hockey_2018-01_ui`. Atlas dùng nhãn `people/connections`; chuẩn hóa tương ứng thành `members/internal edges`. Việc có đường dẫn hình số đếm không thay thế bằng chứng mở case trong Atlas.

**Chú thích ba biểu đồ số đếm:** “Biểu đồ dựng từ số đếm trong snapshot Release v1, không phải ảnh chụp layout Atlas. Cách tính theo script riêng, định nghĩa tại `src/reddit_sna/visualization/frames.py`: c1, c11: chưa đối chiếu `prepare_cohort`; c20: số đếm khớp JSON export Atlas theo các trường `frames.py` (`old_members_still_observed`, `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward`, `retained_internal_edges`). Nhãn tracker là nhãn theo quy tắc, không phải sự thật ngoài đời. Nguồn: ZIP Release v1; cohort `college-admissions-001` (c1), `hockey-community-001` (c11, c20); c1/c11: 2016-12→2017-01; c20: 2018-01→2018-02. Support tại t: c1 members=242, internal edges=536; c11 members=903, internal edges=3.310; c20 members=4, internal edges=3. SHA-256 xem `PROVENANCE.md`.”

**Giới hạn bắt buộc cho Hình 3:** “Không còn xuất hiện trong edge set t+1” không có nghĩa quan hệ ngoài đời đã chấm dứt. Phép so sánh dùng toàn bộ edge set t+1, không chỉ edge set của successor được tracker chấp nhận.

## 15. Định nghĩa phương pháp cần trích dẫn

### 15.1. Định nghĩa `dissolve`

Trích nguyên văn từ `docs/METHODS.md`:

> “dissolve denotes failure of the declared observed-network continuation rule, not proof that a social group stopped existing”

Diễn giải tiếng Việt: dissolve là việc không đạt quy tắc tiếp nối đã khai báo trong mạng quan sát; không phải bằng chứng rằng nhóm xã hội đã ngừng tồn tại.

### 15.2. Định nghĩa `unresolved`

Nguồn `docs/METHODS.md` ghi nguyên văn:

> “unresolved denotes a transition whose rule-based event is not resolved.”

Diễn giải: transition mà sự kiện theo quy tắc chưa được xác định. Không ép unresolved thành một trong sáu nhãn sự kiện.

### 15.3. Quan sát thành viên qua reply graph

Nguồn `docs/METHODS.md`, mục “Operational meaning of a community” và “Input, graph and identity semantics”:

> “users incident to retained reply edges form the vertices.”

> “users absent from the reply graph have no detected membership that month.”

Cần giữ đúng giới hạn: membership trong snapshot là membership được phát hiện từ reply graph của tháng đó; không đồng nghĩa với toàn bộ thành viên xã hội ngoài đời. Community ID cũng chỉ có nghĩa trong snapshot tương ứng; trùng ID giữa hai tháng không tự chứng minh lineage. `authored_observed_count` và `reply_network_observed_count` là hai kênh quan sát khác nhau; không thay thế cho nhau.

### 15.4. Điều kiện chấp nhận successor và tham số

Nguồn: `src/reddit_sna/tracking/ged.py` tại commit `d36a27a9c593d5c2baa7812d85dc33c6f93d041b`, các hàm `inclusion()` và `transitions()`.

**Trích nguyên văn công thức trong code:**

```python
common = source & target
return len(common) / len(source) * (sum(weights[u] for u in sorted(common)) / sum(weights[u] for u in sorted(source)))
```

Công thức chiều nguồn:

\[
I(S,T)=\frac{|S\cap T|}{|S|}\times
\frac{\sum_{u\in S\cap T}w_S(u)}{\sum_{u\in S}w_S(u)}
\]

Trong đó `weights` là importance của thành viên nguồn, được tính bằng internal weighted degree trong đồ thị R; thành viên có degree bằng 0 được gán trọng số 1.

**Trích nguyên văn điều kiện chấp nhận trong code:**

```python
accepted = passes(forward, alpha) or passes(backward, beta)
```

Mặc định `alpha=0.5`, `beta=0.5`, `dissolve=0.1`. Vì dùng phép `or`, một cặp được chấp nhận nếu inclusion chiều nguồn đạt alpha **hoặc** inclusion chiều đích đạt beta; không yêu cầu cả hai chiều cùng đạt.

**Trích nguyên văn logic khi không có accepted link:**

```python
weak = any(p["source_community_id"] == sid and
           passes(max(p["inclusion_forward"], p["inclusion_backward"]), dissolve) for p in pairs)
labels[sid] = None if weak else Event.DISSOLVE
reasons[sid] = "weak_overlap_unresolved" if weak else "below_dissolve_threshold"
```

- Một successor: so sánh kích thước để gán `grow`/`shrink`/`stable`.
- Nhiều successor: `split`.
- Nhiều predecessor vào cùng successor: `merge`.
- Nhiều-nhiều: `unresolved`.
- Không có accepted link: chỉ gán `dissolve` nếu mọi overlap đều dưới ngưỡng `dissolve`; còn weak overlap thì `unresolved`.

Đây là GED adaptation của dự án, không phải khẳng định triển khai nguyên bản GED. Nguồn `docs/METHODS.md`, mục “GED adaptation and ambiguity”, mô tả inclusion có trọng số, importance và các ngưỡng cố định; code ở trên là căn cứ trực tiếp cho phép `or` giữa hai chiều.

**Đối chiếu nguyên văn với `docs/METHODS.md` tại tag `community-explorer-data-v1`, mục `GED adaptation and ambiguity`: KHÔNG KHỚP hoàn toàn với câu trích được nêu trong yêu cầu.** File có liên kết nguồn Brodka, bổ sung dung sai số `1e-12`, và giải thích đầy đủ quy tắc giảm sự kiện. Dùng nội dung nguồn làm chuẩn; phần dưới đây ghi lại các điểm cần giữ:

> Based on [Brodka et al., GED](https://arxiv.org/pdf/1207.4297), use directional inclusion = member-overlap fraction times the fraction of member importance in the overlap. Importance here is internal weighted degree in the current R graph; zero-degree members receive unit weight. This is not the paper's social-position iteration. Parameters are fixed alpha=beta=0.5, dissolve=0.1.

File còn nêu rằng các so sánh inclusion dùng dung sai số `1e-12` để tránh sai số làm tròn làm đảo kết quả ở ranh giới ngưỡng.

> Project event reduction: accept a pair when either inclusion passes its respective threshold.

Theo phần giải thích ngay sau câu này trong nguồn: one-to-one links so sánh kích thước; nhiều successor là split; nhiều predecessor là merge; many-to-many là unresolved. Khi không có accepted link, chỉ gán dissolve nếu cả hai inclusion tới mọi target đều dưới 0,1; trường hợp weak-overlap còn lại là unresolved. Cả hai loại giữ reason tường minh và bị loại khỏi supervised samples. Đây là topology reduction được khai báo của dự án, không phải tuyên bố tái tạo nguyên văn toàn bộ quy tắc sự kiện GED gốc.

Nguồn: [`docs/METHODS.md` – GED adaptation and ambiguity tại tag community-explorer-data-v1](https://github.com/TamNgx179/reddit-community-evolution/blob/community-explorer-data-v1/docs/METHODS.md#ged-adaptation-and-ambiguity).

### Đối chiếu logic quan sát trong `frames.py` (dòng 145–160)

Trích nguyên văn:

```python
current_members = members_by_month[month][cid]
next_members = set().union(*(members_by_month[months[index+1]][r["id"]] for r in detail["successors"]))
current_edges = internal_by_month[month][cid]
retained_edges = current_edges & all_edge_sets[months[index+1]]
detail["comparison"] = dict(retained_members=len(current_members & next_members),
    members_not_in_successors=len(current_members-next_members),
    incoming_members=len(next_members-current_members),
    old_members_still_observed=len(current_members & observed_next),
    internal_edges=len(current_edges), retained_internal_edges=len(retained_edges),
    lost_internal_edges=len(current_edges-retained_edges))
```

Diễn giải đúng theo code:
- `old_members_still_observed` = thành viên cũ có mặt ở **toàn bộ nodes t+1** (`observed_next`), không yêu cầu thuộc accepted successor.
- `retained_members` = thành viên cũ nằm trong hợp các thành viên của **successor được chấp nhận**.
- `retained_internal_edges` = cạnh nội bộ cũ còn xuất hiện trong **toàn bộ edge set t+1**, không giới hạn trong subgraph của accepted successor.

Do đó, số `144/242`, `614/903` là membership observation trong toàn snapshot; không phải số `retained_members` theo successor. Số cạnh còn lại 30/536, 696/3.310 và 0/3 cũng là phép so với toàn edge set t+1.

### 15.5. Rubric reviewer v1.1

Đã mở `docs/REVIEW-RUBRIC-V1.1.md`. Tài liệu nêu rõ:
- Reviewer đánh giá nhóm nguồn `source-0` từ t sang t+1 dựa trên cấu trúc và bằng chứng quan sát.
- `unresolved` là kết quả hợp lệ, không phải ca phải ép vào sáu sự kiện.
- `dissolve` chỉ là dissolve trong mạng quan sát khi điều kiện dữ liệu/phạm vi/bộ lọc đã xác nhận.
- Không diễn giải thành nhóm ngoài đời biến mất.
- Không dùng nhãn máy/prediction làm đáp án reviewer.
- Không bê ngưỡng overlap của tracker thành đáp án reviewer.

**CẦN:** Kiểm tra thêm tài liệu rubric nếu cần trích nguyên văn từng quy tắc successor; không gán cho rubric các ngưỡng alpha/beta/dissolve nếu nguồn tham số thực tế là `docs/METHODS.md`.

## 16. Checklist claim–evidence cho toàn bộ storyboard

Bảng này bao gồm claim hiện có ở Phần 4–6, các thông điệp M1–M6 và ba ca. Với claim Trâm đã kiểm chéo, cột “Đã đối chiếu Trâm?” ghi “Không áp dụng, đối chiếu từ GitHub” kèm trạng thái M1–M6; đây không phải xác nhận thay cho Trâm.

| # | Claim | Tầng | Bằng chứng (file, cell, hình) | Số liệu | Đã đối chiếu Trâm? | Giới hạn | Trạng thái | Đề xuất sửa/bỏ |
|---:|---|---|---|---|---|---|---|---|
| 1 | LR có Macro-F1 cao hơn flat LR về điểm ước lượng ở cả 5 cohort | Evidence | `reports/tables/cross-cohort-evidence/comparisons.csv`; hình [ ] | Δ: full +0,079591; political +0,054834; ideological +0,029007; admissions +0,044088; hockey +0,048089 | Chưa – CẦN bảng Phần 4 Trâm | Political và Ideological CI chứa 0 | Đủ căn cứ cho điểm ước lượng; chưa đủ cho khẳng định cải thiện ở cả 5 | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 2 | LR cải thiện có ý nghĩa theo CI ở Full-study, Admissions, Hockey | Evidence | `comparisons.csv` | CI lần lượt [0,029110;0,110605], [0,010492;0,067957], [0,013408;0,078810] | Chưa – CẦN bảng Trâm | CI mô tả theo paired block, không khái quát ngoài cohort/thời kỳ | Đủ căn cứ trong phạm vi đánh giá | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 3 | Political và Ideological chưa đủ bằng chứng cải thiện LR so với flat LR | Insight | `comparisons.csv` | Political [-0,033173;0,098323]; Ideological [-0,002327;0,056619] | Chưa – CẦN bảng Trâm | CI chứa 0 | Đủ căn cứ | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 4 | LR tốt hơn Dynamic HGB | Evidence/claim cần tránh | `comparisons.csv` | Cả 5 CI LR-HGB đều chứa 0 | Chưa – CẦN bảng Trâm | Không kết luận LR tốt hơn HGB | Chưa đủ căn cứ cho claim ưu thế | Bỏ kết luận ưu thế; ghi “chưa xác lập LR tốt hơn Dynamic HGB”. |
| 5 | Full-study Macro-F1 của LR là 0,411738; flat LR 0,332147 | Evidence | `comparisons.csv` | 0,411738 và 0,332147 | Chưa – CẦN bảng Trâm | 1.269 test cases, 9 tháng | Đủ căn cứ | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 6 | Full-study support phân bố lệch mạnh về dissolve | Evidence | `reports/tables/cross-cohort-evidence/by_class.csv` | stable 4; grow 19; shrink 25; merge 15; split 39; dissolve 1.167 | Chưa – CẦN bảng Trâm | Support là test support theo cohort/lớp | Đủ căn cứ | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 7 | Community-month coverage Full-study là 64,78% | Evidence | `coverage_full_study_overall.csv`; `docs/WEEK6_LEAKAGE_COVERAGE_CI_RECHECK.md` §3 | 7.490 eligible; 4.072 unresolved; 183 censored; 64,78% | Chưa – CẦN bảng Trâm | Censored loại khỏi mẫu số coverage | Đủ căn cứ | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 8 | Member-month coverage Full-study là 79,31% | Evidence | Cùng nguồn trên | 1.417.626 eligible members; 369.877 unresolved members; 79,31% | Chưa – CẦN bảng Trâm | Trọng số theo số thành viên của từng community-month; người có thể lặp qua tháng | Đủ căn cứ | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 9 | 1.269 ca Full-study có chồng lấn với bốn cohort còn lại | Context/Scope | [ ] CẦN: cohort inventory, keys/mapping hoặc manifest của 5 cohort | [ ] | Chưa – CẦN Trâm xác nhận cohort construction | Chưa có bằng chứng xác nhận disjoint/overlap | Chưa đủ căn cứ | Giữ CHƯA XÁC MINH; không nói disjoint/overlap trước khi có row-level keys. |
| 10 | Coverage Full-study đại diện coverage cho Political, Ideological, Admissions, Hockey | Claim cần tránh | Chưa có coverage theo bốn cohort trong các file đã mở | [ ] | Chưa | Không được suy rộng | Chưa đủ căn cứ | Bỏ suy rộng; chỉ nêu coverage Full-study. |
| 11 | Review 31 ca có 12 đồng thuận, 19 bất đồng | Evidence | `reports/tables/label-review-31-20261218/summary.json` | 12/31; 19/31; raw agreement 0,3871; kappa -0,1663 | Chưa – CẦN Trâm xác nhận cách dùng | Mẫu purposive stratified, reviewer forms có AI hỗ trợ | Đủ căn cứ cho tập 31 ca | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 12 | Review 31 ca đại diện độ chính xác nhãn trên toàn bộ dữ liệu | Claim cần tránh | `summary.json` | Không có ước lượng đại diện | Không áp dụng | File ghi rõ không đại diện và không scale up | Chưa đủ căn cứ | Bỏ claim đại diện; ghi rõ review set là purposive và không scale up. |
| 13 | Tracker label là ground truth | Claim cần tránh | `summary.json`; `docs/REVIEW-RUBRIC-V1.1.md` | Tracker là operational pseudo-label | Không áp dụng | Không phải social ground truth | Chưa đủ căn cứ | Bỏ; dùng “tracker là operational pseudo-label, không phải ground truth xã hội”. |
| 14 | `dissolve` chứng minh nhóm xã hội biến mất | Claim cần tránh | `docs/METHODS.md` | Định nghĩa phủ định trực tiếp cách diễn giải này | Không áp dụng | Chỉ là thất bại của observed-network continuation rule | Chưa đủ căn cứ | Bỏ; dùng định nghĩa dissolve ở §15.1. |
| 15 | `active_member_fraction` là coverage | Claim cần tránh | `grow_merge_to_dissolve_cases.csv`; `docs/METHODS.md` | Feature fraction tại t | Không áp dụng | Không phải community/member coverage | Chưa đủ căn cứ | Bỏ; nêu `active_member_fraction` là feature, không phải coverage. |
| 16 | `reply_network_observed_count` bằng coverage | Claim cần tránh | [ ] CẦN: observability source/schema | [ ] | Chưa | Count và tỷ lệ coverage khác đơn vị/mẫu số | Chưa đủ căn cứ | Bỏ; không đồng nhất count với coverage khi thiếu schema/mẫu số. |
| 17 | Kích thước/cạnh trong `representative_12_cases.csv` là số tại t+1 | Claim cần tránh | `representative_12_cases.csv`; `REPRESENTATIVE_CASES_NOTES.md` | `size`, `internal_edges` thuộc feature month t | Không áp dụng | Không đại diện snapshot t+1 | Chưa đủ căn cứ | Sửa: `size` và `internal_edges` là đặc trưng tại feature month t, không phải t+1. |
| 18 | A(1)–A(5) đã được chạy cho ba case c1/c11/c20; các ứng viên c31/c48/c26/c37 chưa được kiểm | Case study | §12–14; `PROVENANCE.md`; ZIP Release và Atlas exports | c1/c11/c20: A1 ĐẠT; A2 ĐẠT có giới hạn; A3 c1/c11 ĐẠT có giới hạn tháng t, c20 ĐẠT cho 2018-01→2018-02; A4 ĐẠT có giới hạn (tracker có, reviewer không có); A5 ĐẠT | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | c31, c48, hai c26 và hai c37 vẫn CHƯA XÁC MINH; không gộp theo community ID | Đủ căn cứ cho trạng thái ba ca đã chọn; không suy rộng sang ứng viên khác | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 19 | main-0010 là case hợp lệ ở tag `community-explorer-data-v1` | Case study | Tag `community-explorer-data-v1` | JSON không có tại tag theo thông tin hiện có | Chưa | Lệch phiên bản; cần đúng release/commit | Chưa đủ căn cứ | Giữ LỆCH PHIÊN BẢN với tag Release v1; chỉ cập nhật nếu xác định release khác. |
| 20 | Ba ca được chọn không cherry-pick và đại diện cohort | Case study | §12–14; bảng ứng viên A(1)–A(5); `PROVENANCE.md` | 52 ứng viên grow/merge đều size 2–4; c20 là ca lớn nhất trong nhóm đủ điều kiện sau khi xem danh sách; 1 College + 2 Hockey, không có Ideological | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | A(1)–A(5) chỉ chạy cho ba ca đã chọn; c31/c48/c26/c37 chưa kiểm; lựa chọn có chủ đích, không ngẫu nhiên | Chưa đủ căn cứ để nói “không cherry-pick” hoặc “đại diện”. Sửa nhẹ: “ba ca minh họa có chủ đích, kèm công khai giới hạn chọn mẫu” | Sửa: ba ca minh họa có chủ đích; không tuyên bố đại diện hoặc đã loại trừ cherry-pick. |
| 21 | `authored_observed_count` mô tả authored activity, `reply_network_observed_count` mô tả quan sát trong reply graph | Case study | [ ] CẦN: schema/source observability và Atlas JSON | [ ] | Chưa | Không thay thế nhau; cần xác minh cách đếm | Chưa đủ căn cứ | Bỏ cho đến khi có schema/source observability và mapping đúng case. |
| 22 | 3-2-1 draft là bài nộp chính thức | Storytelling | Phần 6 | [ ] | Không – bài chính thức do Trâm | Draft 31 ca chỉ tham khảo | Chưa đủ căn cứ | Bỏ; bài 3-2-1 chính thức thuộc Trâm, phần ca chỉ là bản tham khảo. |


| 23 | M1 – coverage và mất cân bằng nhãn | Trâm / Context | S1, S2; `B_coverage_by_size.csv`; `overall.csv` | 7.490/11.562=64,78%; 35,22% unresolved; 183 censored; test cuối 1.167/1.269 dissolve | Không áp dụng, đối chiếu từ GitHub – **KHỚP** | Coverage 45 tháng, test cuối 9 tháng; không trộn hai mẫu số | Đủ căn cứ trong phạm vi nguồn | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 24 | M2 – kiến trúc hai tầng, baseline và trade-off | Trâm / Evidence 1 | S2–S4, S9, S14 | LR 0,4117; matched flat 0,3321; HGB tĩnh 0,3728; no dynamics 0,3643; HGB động 0,3880 | Không áp dụng, đối chiếu từ GitHub – **KHỚP** | Hai CI đầu nằm trên 0; LR−no-dynamics và LR−HGB động CI chứa 0; grow recall giảm | Đủ căn cứ; không nói LR thắng HGB động | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 25 | M3 – ablation Political có CI paired riêng | Trâm / Evidence 1 | S4, S11 | Political LR 0,3690; no dynamics 0,3777 (seed42) | Không áp dụng, đối chiếu từ GitHub – **THIẾU COVERAGE-SUPPORT** | Không có CI paired riêng; CI LR−HGB không thay được CI ablation | Chưa đủ căn cứ cho kết luận thống kê | Sửa: Political ablation chưa có paired CI riêng; không đưa ra kết luận thống kê. |
| 26 | M4 – LR thắng HGB qua năm cohort | Trâm / Evidence 2 | S4, S5, S12 | Cả năm CI LR−HGB chứa 0; tháng higher 5/9, 4/9, 4/9, 7/21, 7/21 | Không áp dụng, đối chiếu từ GitHub – **KHỚP SỐ, SAI DIỄN GIẢI** | Không diễn giải `higher` là thắng tuyệt đối; Hockey có 2 tháng hòa | Chưa đủ căn cứ cho claim ưu thế; sửa thành “điểm ước lượng LR cao hơn ở 4/5 cohort, nhưng cả năm CI đều chứa 0” | Sửa: điểm ước lượng LR cao hơn ở 4/5 cohort nhưng cả năm CI chứa 0; không nói LR thắng HGB. |
| 27 | M5 – history-conditional LR không đạt 4 kiểm tra | Trâm / Evidence 3 | S6, S7 | 4/4 fail; false alarms tăng ở 3/4 so sánh | Không áp dụng, đối chiếu từ GitHub – **KHỚP** | Admissions/Hockey; CI và dissolve guard đều phải được nêu | Đủ căn cứ trong phạm vi 2 cohort | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 28 | M6 – grow+merge→dissolve và sensitivity | Trâm / Insight | S2, S8, S10, S13 | Full 22/34 LR, 21/34 HGB; Admissions 5/12,9/12; Hockey 30/40,34/40; removed 68 | Không áp dụng, đối chiếu từ GitHub – **THIẾU COVERAGE-SUPPORT** | 68 là removed from scoring, không phải support; S8 chỉ có Admissions/Hockey | Chưa đủ căn cứ để khái quát năm cohort | Sửa: chỉ trình bày kết quả có nguồn cho Full-study, Admissions và Hockey; không khái quát năm cohort. |
| 29 | c1: 144/242 old members còn trong nodes t+1; 0/18 pair accepted | Case study | ZIP College 2016/2017; Atlas export tháng 2016-12; script theo `frames.py`; `PROVENANCE.md` | 59,5%; 30/536 cạnh cũ còn trong toàn edge set | Atlas export: size=242; 536 connections (= internal edges); full snapshot 2.878 nodes / 12.756 edges; loaded_range_boundary, không hiển thị t+1 | A(1) ĐẠT; A(3) ĐẠT có giới hạn (tháng t); chưa đối chiếu `old_members_still_observed` và `retained_internal_edges` với Atlas t+1; reviewer không có dữ liệu | Đủ căn cứ cho số đếm script và mở đúng case tháng t; không phải social truth | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 30 | c11: 614/903 old members còn trong nodes t+1; 0/13 pair accepted | Case study | ZIP Hockey 2016/2017; Atlas export tháng 2016-12; script theo `frames.py`; `PROVENANCE.md` | 68,0%; 696/3.310 cạnh cũ còn trong toàn edge set | Atlas export: size=903; full snapshot 25.276 nodes / 195.136 edges; chỉ hiển thị mẫu 500 people / 1.196 connections, không xác nhận 3.310 internal edges; loaded_range_boundary, không hiển thị t+1 | A(1) ĐẠT; A(3) ĐẠT có giới hạn (tháng t); chưa đối chiếu `old_members_still_observed` và `retained_internal_edges` với Atlas t+1; reviewer không có dữ liệu | Đủ căn cứ cho số đếm script và mở đúng case tháng t; không suy từ mạng tổng thể | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 31 | c20: 3/4 members trong successor c0; 0/3 cạnh nội bộ cũ còn xuất hiện trong toàn bộ edge set tháng t+1 | Case study | ZIP Hockey 2018; Atlas JSON export và ảnh chụp UI; script theo `frames.py`; `PROVENANCE.md` | 1 accepted pair; shared=3; c0=13.776 nodes; inclusion forward=0,625, backward≈0; retained_internal_edges=0/3 | JSON export Atlas khớp các trường `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward`; ảnh chụp UI xác nhận c20 (4 people, 3 connections) cùng successor c0 | A(1) ĐẠT; A(3) ĐẠT cho cặp tháng 2018-01→2018-02; số đếm khớp JSON export theo `frames.py`; riêng c20 `retained_members` theo successor và `old_members_still_observed` theo toàn nodes t+1 đều bằng 3; reviewer không có dữ liệu | Đủ căn cứ cho số đếm và JSON export; không gọi là merge lớn hoặc khái quát sự trùng metric sang ca khác | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 32 | `authored_observed_count` / `reply_network_observed_count` có số liệu cho ba ca | Claim cần tránh | Repo/archive đã kiểm tra | Không tìm thấy nguồn/field | Không áp dụng | Không tự suy ra; A(5) dùng old members in nodes t+1 / size at t | Chưa đủ căn cứ | Bỏ; không có nguồn cho authored/reply observed counts. |
| 33 | A(5) dùng tỷ lệ thành viên cũ còn trong nodes t+1 / size ở t | Case study | ZIP Release + script riêng theo `frames.py`; Atlas exports tháng t cho c1/c11 và JSON export + ảnh chụp UI c20 | c1 144/242; c11 614/903; c20 3/4 | c1/c11: Atlas mới xác nhận tháng t, chưa hiển thị t+1; c20: JSON export và UI xác nhận đúng c20 cùng successor c0 cho cặp 2018-01→2018-02 | A(1) ĐẠT theo SHA-256 archive; A(3) c1/c11 ĐẠT có giới hạn (tháng t), c20 ĐẠT cho cặp tháng 2018-01→2018-02. c1/c11 chưa đối chiếu `old_members_still_observed`, `retained_internal_edges` qua Atlas t+1. Đây là membership observation ratio, không phải coverage | Đủ căn cứ cho ba ca trong phạm vi nêu rõ; không đồng nhất Atlas month-t display với cross-month verification | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 34 | Community ID chỉ có nghĩa trong snapshot tương ứng; không tự chứng minh lineage | Case study / Insight | §14 CASE-1/CASE-2; `PROVENANCE.md`, mục Giới hạn diễn giải | c1: 144 thành viên cũ qua 18 ID; c11: 614 thành viên cũ qua 13 ID ở snapshot 2017-01 | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | Đây là assignment thô của snapshot t+1, không phải accepted successor | Đủ căn cứ trong hai ca minh họa; không suy rộng tần suất | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 35 | Atlas `people/connections` có thể thay trực tiếp cho `members/internal_edges` ở mọi case | Claim cần tránh | `PROVENANCE.md`, Atlas exports; §14 CASE-1/CASE-2/CASE-3 | c1: 242/536; c11: 500/1.196 là mẫu hiển thị so với size=903/internal_edges=3.310; c20: 4/3 | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | Tên trường UI không tự bảo đảm cùng scope; c11 bị giới hạn mẫu 500 nodes | Chưa đủ căn cứ; sửa: chỉ quy đổi khi cùng scope và đã đối chiếu đúng case | Sửa: chỉ quy đổi `people/connections` khi cùng scope và đã đối chiếu đúng case. |
| 36 | Hai dòng c26 (và hai dòng c37) là cùng một community qua thời gian | Claim cần tránh | §13 bảng ứng viên; `representative_12_cases.csv`; `grow_merge_to_dissolve_cases.csv` | c26 College 2017-02→2017-03; c26 Hockey 2017-07→2017-08; c37 Hockey 2017-02→2017-03 và 2018-04→2018-05 | Không áp dụng, đối chiếu từ GitHub | Khóa đầy đủ gồm cohort, feature/label month, reference_id và community_id; mapping S10 cho hai c26 còn thiếu | Chưa đủ căn cứ để nối bằng ID đơn lẻ; yêu cầu khóa đầy đủ | Sửa: dùng khóa đầy đủ; không nối hai c26 hoặc hai c37 bằng ID đơn lẻ. |
| 37 | `dissolve` là failure of the declared observed-network continuation rule, không phải bằng chứng nhóm xã hội ngừng tồn tại | Method / Interpretation | `docs/METHODS.md`, §15.1 | Định nghĩa nguyên văn được trích ở §15.1 | Không áp dụng, đối chiếu từ GitHub | Chỉ nói về quy tắc trên mạng quan sát | Đủ căn cứ theo định nghĩa phương pháp | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 38 | Accepted successor được xác định bằng inclusion có trọng số; cặp được chấp nhận nếu chiều nguồn HOẶC chiều đích đạt ngưỡng | Method | `src/reddit_sna/tracking/ged.py`; `docs/METHODS.md`, GED adaptation and ambiguity; §15.4 | α=β=0,5; dissolve=0,1; OR logic; tolerance 1e-12 | Không áp dụng, đối chiếu từ GitHub | Đây là adaptation của dự án, không phải GED gốc | Đủ căn cứ theo code/docs đã trích | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 39 | `old_members_still_observed`, `retained_members`, `retained_internal_edges` đo ba phạm vi khác nhau | Method / Case study | `src/reddit_sna/visualization/frames.py`, §15.4; `PROVENANCE.md` | Toàn nodes t+1; accepted successors; toàn edge set t+1 | Không áp dụng, đối chiếu từ GitHub | Không thay thế các metric cho nhau; c20 là ca duy nhất hai metric membership cùng bằng 3 | Đủ căn cứ theo code đã trích và giới hạn provenance | — Giữ claim trong đúng phạm vi và giới hạn đã nêu. |
| 40 | Reviewer label/adjudication có sẵn cho ba case c1/c11/c20 | Claim cần tránh | §13–14; `PROVENANCE.md`, mục Trạng thái nghiệm thu khác | Không có reviewer data cho cả ba case | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | Không suy từ tập review 31 ca sang ba case; không gán nhãn | Chưa đủ căn cứ; giữ “không có dữ liệu, không gán” | Bỏ; giữ “reviewer không có dữ liệu, không gán”. |

| 41 | Kiểm kê cho thấy `representative_12_cases.csv` có 11 dòng; hợp hai CSV ứng viên và khử trùng theo khóa đầy đủ có 54 ca | Data inventory | §13; `representative_12_cases.csv`; `REPRESENTATIVE_CASES_NOTES.md`; `grow_merge_to_dissolve_cases.csv` | 11 dòng; 54 ca duy nhất | Không áp dụng, đối chiếu từ GitHub | Không gọi file 11 dòng là đủ 12; số 54 là ứng viên duy nhất sau khử trùng | Đủ căn cứ cho số đếm kiểm kê | — Giữ số đếm và nêu rõ phạm vi kiểm kê |
| 42 | `bundle_id=f268a6…` là SHA-256 của `hockey-2018.zip` | Provenance / Claim cần tránh | `PROVENANCE.md`, mục ZIP source và Atlas exports | ZIP SHA-256=`77de050baebdb606731091745adb6f0113f929cae9b8e1e507c58a4a94fe5261`; bundle_id là định danh JSON export | Không áp dụng, đối chiếu từ `PROVENANCE.md` | Không dùng bundle_id làm checksum ZIP | Chưa đủ căn cứ; bỏ claim và dùng SHA-256 đã xác minh | Bỏ; ghi bundle_id và ZIP SHA-256 thành hai định danh riêng |
| 43 | c20 có bốn successor được chấp nhận | Case study / Claim cần tránh | §14 CASE-3; JSON export Atlas; tracker output | Có bốn accepted predecessor pairs đi vào c0: c20, c46, c52, c57 | Không áp dụng, đối chiếu từ GitHub và `PROVENANCE.md` | Bốn cặp là predecessor của c0, không phải bốn successor của c20 | Chưa đủ căn cứ; sửa thành “c20→c0 là một accepted pair; c0 có bốn predecessor pairs” | Sửa câu theo chiều predecessor/successor |
| 44 | `unresolved` là một trong sáu nhãn sự kiện đã resolved | Method / Claim cần tránh | `docs/METHODS.md`, §15.2 | `unresolved` là transition whose rule-based event is not resolved | Không áp dụng, đối chiếu từ GitHub | Không ép unresolved thành một trong sáu nhãn sự kiện | Chưa đủ căn cứ; sửa theo định nghĩa ở §15.2 | Bỏ; giữ định nghĩa ở §15.2 |

**Tổng hợp checklist:** **21/44 claim đủ căn cứ; 23/44 claim chưa đủ căn cứ** (bao gồm claim cần tránh, thiếu mapping, thiếu CI/support hoặc vượt phạm vi). Cách đếm: claim có bằng chứng trực tiếp và giới hạn được ghi rõ tính là “đủ căn cứ”; claim bị phản bác, thiếu mapping, thiếu support/CI hoặc vượt phạm vi tính là “chưa đủ căn cứ”.

## 17. Bộ chú thích hình dùng chung

### (a) Biểu đồ dựng từ số đếm snapshot Release v1

**Chú thích chuẩn cho ba biểu đồ số đếm:** “Biểu đồ dựng từ số đếm trong snapshot Release v1, không phải ảnh chụp layout Atlas. Cách tính theo script riêng, định nghĩa tại `src/reddit_sna/visualization/frames.py`: c1, c11: chưa đối chiếu `prepare_cohort`; c20: số đếm khớp JSON export Atlas theo các trường `frames.py` (`old_members_still_observed`, `retained_members`, `shared_members`, `inclusion_forward`, `inclusion_backward`, `retained_internal_edges`). Nhãn tracker là nhãn theo quy tắc, không phải sự thật ngoài đời. Nguồn: ZIP Release v1; support và cặp tháng ghi dưới từng hình.”

- **Hình 1 – Membership còn quan sát:** c1: 144/242 (59,5%); c11: 614/903 (68,0%); c20: 3/4 (75,0%). Support tại t lần lượt 242, 903 và 4 members. Không diễn giải tỷ lệ này thành membership ngoài đời.
- **Hình 2 – Phân bố community ID ở snapshot t+1:** c1: 144 thành viên cũ phân bố qua 18 ID; c11: 614 thành viên cũ qua 13 ID; c20: 3/3 thành viên cũ cùng thuộc successor c0. Các ID chỉ có nghĩa trong snapshot tương ứng; assignment thô không phải accepted lineage.
- **Hình 3 – Cạnh nội bộ cũ còn xuất hiện trong toàn edge set t+1:** c1: 30/536 (5,6%); c11: 696/3.310 (21,0%); c20: 0/3 (0%). Không diễn giải cạnh không còn xuất hiện là quan hệ ngoài đời đã chấm dứt.

### (b) Ảnh chụp Community Atlas UI

**Chú thích chung bắt buộc cho cả ba ảnh:** “Ảnh chụp Community Atlas; layout 3D chỉ phục vụ quan sát, khoảng cách không có nghĩa xã hội. Nhãn tracker là nhãn theo quy tắc, không phải sự thật ngoài đời.”

**Ảnh `c1_college_2016-12_ui` – College c1, tháng 2016-12**
- Cohort: `college-admissions-001`.
- Transition được nghiên cứu: `2016-12→2017-01`; ảnh/export Atlas chỉ xác nhận tháng t.
- Release tag/commit: `community-explorer-data-v1` / `fff7c004675910e8993aba021a7cc2a7e959b808`.
- Nguồn JSON/manifest: `[ ] CẦN: tên file export`; ngày xuất `[ ] CẦN`; `bundle_id=1b12b197…5140`; `community.key=prospective-ideological-v1:a3706b412806cd2fc59bcbb10880b648cfe9151d7977b87cd8265ac1c53c1340`.
- Atlas: `size=242`; `full_counts=2.878 nodes / 12.756 edges` (toàn snapshot); `display_counts=242 people / 536 connections`; `status=loaded_range_boundary`, `successors=[]`.
- Tracker: `dissolve`, reason `below_dissolve_threshold`; 0/18 inclusion pairs được chấp nhận theo số đếm script.
- Reviewer/adjudication: không có dữ liệu, không gán.
- Coverage riêng case: `[ ] THIẾU`; `authored_observed_count` / `reply_network_observed_count`: `[ ] THIẾU NGUỒN`.
- Giới hạn: Atlas chưa nạp tháng 2017-01; không xác nhận số t+1 hoặc `prepare_cohort`.

**Ảnh `c11_hockey_2016-12_ui` – Hockey c11, tháng 2016-12**
- Cohort: `hockey-community-001`.
- Transition được nghiên cứu: `2016-12→2017-01`; ảnh/export Atlas chỉ xác nhận tháng t.
- Release tag/commit: `community-explorer-data-v1` / `fff7c004675910e8993aba021a7cc2a7e959b808`.
- Nguồn JSON/manifest: `[ ] CẦN: tên file export`; ngày xuất `[ ] CẦN`; `bundle_id=91af2379…fbd8`; `community.key=prospective-ideological-v1:489310f897b7807f8ae97e01adf9482bb2fa15e1b0738ea45af5b4db04dfcb5a`.
- Atlas: `size=903`; `full_counts=25.276 nodes / 195.136 edges` (toàn snapshot); `display_counts=500 people / 1.196 connections` (mẫu giới hạn, không phải 903 members / 3.310 internal edges); `status=loaded_range_boundary`.
- Tracker: `dissolve`, reason `below_dissolve_threshold`; 0/13 inclusion pairs được chấp nhận theo số đếm script.
- Reviewer/adjudication: không có dữ liệu, không gán.
- Coverage riêng case: `[ ] THIẾU`; `authored_observed_count` / `reply_network_observed_count`: `[ ] THIẾU NGUỒN`.
- Giới hạn: Atlas chưa nạp tháng 2017-01; không xác nhận số t+1 hoặc `prepare_cohort`.

**Ảnh `c20_hockey_2018-01_ui` – Hockey c20, tháng 2018-01**
- Cohort: `hockey-community-001`.
- Transition: `2018-01→2018-02`; A(3) ĐẠT cho đúng cặp tháng này theo JSON export và ảnh UI.
- Release tag/commit: `community-explorer-data-v1` / `fff7c004675910e8993aba021a7cc2a7e959b808`.
- Nguồn JSON/manifest: `[ ] CẦN: tên file export`; ngày xuất `[ ] CẦN`; `bundle_id=f268a6abc182fc5543c3d2f9689322310b0c7fc5444d4aa62775786b850c148a`; `community.key=prospective-ideological-v1:489310f897b7807f8ae97e01adf9482bb2fa15e1b0738ea45af5b4db04dfcb5a`.
- Atlas: `size=4`; `full_counts=28.151 nodes / 217.353 edges` (toàn snapshot tháng t); `display_counts=4 people / 3 connections`; trạng thái `resolved`; successor `c0` ở 2018-02, size=13.776.
- Tracker: `merge`, reason `multiple_predecessors`; 1 accepted pair `c20→c0`, `shared_members=3`, `inclusion_forward=0,625`, `inclusion_backward≈0`.
- Reviewer/adjudication: không có dữ liệu, không gán.
- Coverage riêng case: `[ ] THIẾU`; `authored_observed_count` / `reply_network_observed_count`: `[ ] THIẾU NGUỒN`.
- Giới hạn: `bundle_id` là định danh bundle, không phải SHA-256 ZIP; số đếm lineage khớp JSON export Atlas theo các trường `frames.py` nêu trên.

### (c) Hình 2D/tĩnh

**Hình [ ] – Membership và cạnh của case [ ] tại [t]→[t+1]**
- Cohort: [ ].
- Release tag/commit: [ ].
- Nguồn file/cell: [ ].
- Thành viên và cạnh tại t: [ ].
- Thành viên và cạnh tại t+1: [ ].
- Successor, kích thước và shared members: [ ].
- Support/coverage: [ ].
- Ghi chú bắt buộc: phân biệt số đếm trong toàn snapshot với số đếm của community; không suy từ cạnh vắng mặt sang quan hệ ngoài đời.

### (d) Hình CI/ablation theo cấu trúc tiêu đề – support – CI

| Hình / tiêu đề nêu kết quả | Cohort và support | Point estimate / comparison | CI 95% | Cách diễn giải |
|---|---|---|---|---|
| **Hierarchical LR cao hơn matched flat LR trên Full-study: +0,0796 Macro-F1** | Full-study; 1.269 ca, 9 tháng | LR=0,411738; matched flat LR=0,332147; Δ=+0,079591 | [0,029110; 0,110605] | CI nằm trên 0; kết luận chỉ trong cohort/cửa sổ này. Nguồn: `comparisons.csv`, M2. |
| **Hierarchical LR cao hơn matched flat LR theo điểm ước lượng ở 5 cohort; CI không đồng nhất** | Full-study 1.269/9 tháng; Political 286/9; Ideological 493/9; Admissions 843/21; Hockey 914/21 | Δ lần lượt +0,079591; +0,054834; +0,029007; +0,044088; +0,048089 | Full-study [0,029110; 0,110605]; Political [−0,033173; 0,098323]; Ideological [−0,002327; 0,056619]; Admissions [0,010492; 0,067957]; Hockey [0,013408; 0,078810] | Chỉ Full-study, Admissions, Hockey có CI nằm trên 0; Political và Ideological chứa 0. Nguồn: `comparisons.csv`, M1/M2. |
| **Chưa xác lập ưu thế của Hierarchical LR so với Dynamic HGB ở bất kỳ cohort nào** | Cùng support từng cohort như hàng trên | Δ LR−HGB lần lượt +0,023692; +0,018992; −0,039816; +0,009539; +0,010603 | Full-study [−0,082800; 0,098384]; Political [−0,263110; 0,210080]; Ideological [−0,073896; 0,017918]; Admissions [−0,027301; 0,051075]; Hockey [−0,026787; 0,055886] | Cả năm CI chứa 0; không kết luận LR tốt hơn HGB. Nguồn: `comparisons.csv`, M4. |
| **Ablation Full-study: bỏ 9 đặc trưng lịch sử làm điểm ước lượng giảm 0,0474, nhưng CI chứa 0** | Full-study; 1.269 ca, 9 tháng | LR động=0,4117; no-dynamics=0,3643; Δ=+0,0474 | [−0,0124; 0,0955] | Chưa đủ bằng chứng về đóng góp riêng của 9 đặc trưng. Nguồn: S2–S4/S9/S14, M3. |
| **Ablation Political: điểm no-dynamics cao hơn LR động; CI paired chưa có** | Political; 286 ca, 9 tháng; seed 42 | LR động=0,3690; no-dynamics=0,3777 | [ ] THIẾU: paired CI riêng cho ablation Political | Không thay bằng CI LR−HGB; nếu vẽ, ghi rõ point estimate và “CI chưa có”. Nguồn: S4/S11, M3. |

**Nguồn chung cho hình CI/ablation:** `reports/tables/cross-cohort-evidence/comparisons.csv`, các bảng S2–S14 được liệt kê ở Phần 7 và cross-check M1–M6 ở Phần 11. Tên file hình/notebook/cell cụ thể: `[ ] CẦN: đường dẫn artifact hình và cell nguồn`. Không tạo đường dẫn hình giả.

### (e) Bảng nhãn tracker/reviewer

| Case | Cohort; t→t+1 | Tracker label / reason | Support tại t | Bằng chứng ở t+1 | Reviewer / adjudication | Trạng thái và giới hạn |
|---|---|---|---|---|---|---|
| c1 | `college-admissions-001`; 2016-12→2017-01 | `dissolve` / `below_dissolve_threshold` | 242 members; 536 internal edges | 2.812 nodes / 12.157 edges; 144/242 old members còn trong nodes; 30/536 old edges còn trong toàn edge set; 0/18 accepted pairs | [ ] Không có dữ liệu, không gán | A(1) ĐẠT; A(2) ĐẠT có giới hạn; A(3) ĐẠT có giới hạn (tháng t); A(4) ĐẠT có giới hạn (tracker có, reviewer không có); A(5) ĐẠT. |
| c11 | `hockey-community-001`; 2016-12→2017-01 | `dissolve` / `below_dissolve_threshold` | 903 members; 3.310 internal edges | 27.940 nodes / 234.218 edges; 614/903 old members còn trong nodes; 696/3.310 old edges còn trong toàn edge set; 0/13 accepted pairs | [ ] Không có dữ liệu, không gán | A(1) ĐẠT; A(2) ĐẠT có giới hạn; A(3) ĐẠT có giới hạn (tháng t); A(4) ĐẠT có giới hạn (tracker có, reviewer không có); A(5) ĐẠT. |
| c20 | `hockey-community-001`; 2018-01→2018-02 | `merge` / `multiple_predecessors`; status `resolved` | 4 members; 3 internal edges | Successor c0 size=13.776; shared=3; 3/4 old members còn trong nodes; 0/3 old edges còn trong toàn edge set; 1 accepted pair | [ ] Không có dữ liệu, không gán | A(1) ĐẠT; A(2) ĐẠT có giới hạn; A(3) ĐẠT cho đúng cặp tháng; A(4) ĐẠT có giới hạn; A(5) ĐẠT. |

**Ghi chú nhãn:** Tracker label là kết quả quy tắc vận hành; reviewer label/adjudication chỉ điền khi có mapping và dữ liệu thực. Không coi tracker hoặc reviewer là ground truth xã hội. Nguồn: ZIP Release v1, `PROVENANCE.md`, Atlas exports và các bảng CASE ở Phần 14.

## 18. Đối chiếu và hiệu chỉnh các số liệu Phần 4

### 18.1. So sánh LR với flat LR – khớp

Đã mở `reports/tables/cross-cohort-evidence/comparisons.csv`. Các số ở Phần 4.1 khớp với file sau làm tròn 6 chữ số thập phân:

| Cohort | Số ca trong file | Số tháng | LR | Flat LR | Δ | CI 95% | Trạng thái |
|---|---:|---:|---:|---:|---:|---|---|
| Full-study | 1.269 | 9 | 0,411738 | 0,332147 | +0,079591 | [0,029110; 0,110605] | KHỚP |
| Political | 286 | 9 | 0,369012 | 0,314178 | +0,054834 | [-0,033173; 0,098323] | KHỚP |
| Ideological | 493 | 9 | 0,364588 | 0,335581 | +0,029007 | [-0,002327; 0,056619] | KHỚP |
| Admissions | 843 | 21 | 0,250842 | 0,206753 | +0,044088 | [0,010492; 0,067957] | KHỚP |
| Hockey | 914 | 21 | 0,358375 | 0,310285 | +0,048089 | [0,013408; 0,078810] | KHỚP |

Nguồn: `reports/tables/cross-cohort-evidence/comparisons.csv`. README của thư mục cho biết đây là replay cross-cohort riêng: refit verification, matched flat LR cùng feature/config, 2.000 paired moving-block draws, block 3, seed 2026.

**Đối chiếu bổ sung cho M2 – hai mô hình LR phẳng khác nhau, không ghép point estimate với CI giữa hai file:**

| Nguồn | Model pair | Cấu hình LR phẳng | Δ | CI 95% |
|---|---|---|---:|---|
| `reports/tables/week6-recheck-20261215/ci_full_study_paired_block.csv` | `hier_lr_dynamic` − `flat_lr_dynamic` | `flat_lr_dynamic`: LR phẳng hiệu chỉnh, C=0,1, không balanced | +0,050153 | [−0,037541; +0,116279] |
| `reports/tables/cross-cohort-evidence/comparisons.csv` | `hier_lr_dynamic` − `A_flat_matched` | `A_flat_matched`: LR phẳng khớp cấu hình, C=1,0, `balanced` | +0,079591 | [+0,029110; +0,110605] |

Hai cấu hình phẳng khác nhau. Vì vậy, không ghép point estimate +0,050153 từ Week 6 với CI của `comparisons.csv`, hoặc ngược lại. Khi trình bày M2, phải nêu đúng tên model pair, cấu hình, nguồn file và CI đi cùng hàng đó. Hai file đã được mở trực tiếp tại commit d36a27a; các số trong bảng trên khớp giá trị gốc sau làm tròn 6 chữ số thập phân.

### 18.2. So sánh LR với Dynamic HGB – khớp

| Cohort | LR | Dynamic HGB | Δ LR-HGB | CI 95% | Trạng thái |
|---|---:|---:|---:|---|---|
| Full-study | 0,411738 | 0,388045 | +0,023692 | [-0,082800; 0,098384] | KHỚP |
| Political | 0,369012 | 0,350020 | +0,018992 | [-0,263110; 0,210080] | KHỚP |
| Ideological | 0,364588 | 0,404405 | -0,039816 | [-0,073896; 0,017918] | KHỚP |
| Admissions | 0,250842 | 0,241303 | +0,009539 | [-0,027301; 0,051075] | KHỚP |
| Hockey | 0,358375 | 0,347772 | +0,010603 | [-0,026787; 0,055886] | KHỚP |

Nguồn: `reports/tables/cross-cohort-evidence/comparisons.csv`. CI của cả năm cohort đều chứa 0; không khẳng định LR tốt hơn HGB.

### 18.3. Coverage Full-study – khớp và định nghĩa

Đã mở:
- `reports/tables/week6-recheck-20261215/coverage_full_study_overall.csv`
- `reports/tables/week6-recheck-20261215/coverage_full_study_by_split.csv`
- `reports/tables/week6-recheck-20261215/coverage_full_study_by_size.csv`
- `docs/WEEK6_LEAKAGE_COVERAGE_CI_RECHECK.md`, mục 3.

Định nghĩa nguyên văn trong Week 6 re-check: community-month coverage = eligible / (eligible + unresolved); censored rows được đếm riêng và loại khỏi mẫu số. Member-month coverage dùng trọng số theo kích thước community ở từng tháng (người dùng có thể lặp qua nhiều tháng).

| Phạm vi | Chỉ số | Trong bản | Trong file | Trạng thái |
|---|---|---:|---:|---|
| Overall | Eligible | 7.490 | 7.490 | KHỚP |
| Overall | Eligible members | 1.417.626 | 1.417.626 | KHỚP |
| Overall | Unresolved | 4.072 | 4.072 | KHỚP |
| Overall | Unresolved members | 369.877 | 369.877 | KHỚP |
| Overall | Censored | 183 | 183 | KHỚP |
| Overall | Censored members | 30.543 | 30.543 | KHỚP |
| Overall | Community-month coverage | 64,78% | 64,7811797% | KHỚP |
| Overall | Member-month coverage | 79,31% | 79,3076151% | KHỚP |
| Fit | Community / member coverage | 63,25% / 80,26% | 63,2540915% / 80,2635842% | KHỚP |
| Test | Community / member coverage | 69,27% / 75,72% | 69,2685589% / 75,7211018% | KHỚP |
| Validation | Community / member coverage | 68,14% / 78,33% | 68,1383370% / 78,3309869% | KHỚP |
| Size 2 | Community / member coverage | 63,46% / 63,46% | 63,4564644% / 63,4564644% | KHỚP |
| Size 3–4 | Community / member coverage | 65,46% / 65,77% | 65,4568210% / 65,7720681% | KHỚP |
| Size 5–20 | Community / member coverage | 76,45% / 77,96% | 76,4522821% / 77,9609198% | KHỚP |
| Size >20 | Community / member coverage | 60,23% / 79,51% | 60,2254428% / 79,5107225% | KHỚP |

**Phân biệt với `reply_network_observed_count`:** community-month/member-month coverage là tỷ lệ tổng hợp có mẫu số eligible + unresolved (với member-month được trọng số theo community size). `reply_network_observed_count` là số đếm quan sát reply-network ở cấp case/transition. Một bên là tỷ lệ coverage tổng hợp, một bên là count quan sát trong một ca; không được thay thế, đồng nhất hoặc dùng count làm coverage. CẦN: mở schema/source của Atlas observability để xác nhận chính xác quy tắc đếm của `reply_network_observed_count` và `authored_observed_count`.

### 18.4. Review 31 ca – khớp

Đã mở `reports/tables/label-review-31-20261218/summary.json`:
- cases = 31.
- agreements = 12.
- disagreements = 19.
- raw_agreement = 0,3870968.
- cohen_kappa = -0,1663366.
- `agreement_kind` = `ai-assisted reviewer agreement`.
- Mẫu là purposive stratified, không đại diện cho toàn bộ dữ liệu và không được scale up.
- Cả hai form reviewer đều AI-assisted.

Các con số ở Phần 4.4 khớp sau làm tròn. Không gọi đây là human agreement hoặc tỷ lệ chính xác nhãn trên toàn bộ dataset.

### 18.5. Full-study 1.269 ca có chồng lấn với bốn cohort khác không?

`comparisons.csv` ghi Full-study có 1.269 ca/9 tháng; các cohort Political, Ideological, Admissions, Hockey cũng có các tập ca riêng. Tuy nhiên, các bảng tổng hợp đã mở không chứa danh sách case keys đủ để xác định quan hệ giao nhau giữa Full-study và bốn cohort. Không được suy ra độc lập hoặc chồng lấn chỉ từ tên cohort, số ca hoặc số tháng.

- Kết luận hiện tại: **CHƯA XÁC MINH**.
- CẦN: cohort inventory/manifest có `case_id` hoặc khóa chuẩn `(cohort, reference_id, feature_month, community_id, label_month)` cho Full-study và bốn cohort.
- CẦN: Trâm xác nhận Full-study là cohort độc lập, tập tổng hợp hay tập test trùng/bao hàm với cohort con.
- Khi có keys, tính giao từng cặp và ghi rõ Full-study ∩ Political, ∩ Ideological, ∩ Admissions, ∩ Hockey. Không ghi “không chồng lấn” trước khi tính.


---
