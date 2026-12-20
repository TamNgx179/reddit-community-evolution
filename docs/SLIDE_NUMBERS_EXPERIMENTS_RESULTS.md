# Số liệu cho slide thí nghiệm, kết quả và kết luận

Người soạn: Đăng, ngày 18/12/2026. Dùng chung với Phúc để làm slide và đối chiếu số trên slide.

Mỗi con số dưới đây đã được đối chiếu với bảng nguồn và với `reports/TECHNICAL_REPORT_DRAFT.md`. Khi đưa lên slide, giữ đúng 4 chữ số thập phân hoặc làm tròn thống nhất, và ghi nguồn ở chân slide.

Viết tắt nguồn:
- **REC** = `reports/tables/report-evidence-closure/`
- **CCE** = `reports/tables/cross-cohort-evidence/`
- **W6** = `reports/tables/week6-recheck-20261215/`
- **R31** = `reports/tables/label-review-31-20261218/`
- **H60** = `reports/tables/human-review-20261107/01_agreement_adjudication/`

## 1. Thiết lập thí nghiệm

| Nội dung | Giá trị | Nguồn |
|---|---|---|
| Mẫu train / development / final | 5.295 / 926 / 1.269 | báo cáo §3.3; `CCE/comparisons.csv` (train 6.221 = 5.295 + 926) |
| Tháng final | 01–09/2018 (9 tháng) | `REC/cohort_inventory.csv` |
| Development origins | 07–12/2017, expanding | báo cáo §3.3 |
| Seed mô hình | 42, 43, 44 (cùng các ca, support đếm 1 lần) | `REC/overall.csv` |
| Metric | Macro-F1 sáu lớp cố định, lớp vắng tính F1 = 0 | báo cáo §3.3 |
| Bootstrap | ghép cặp, khối 3 tháng, 2.000 lần, seed 2026 | `REC/contrasts.csv` |
| Reference chọn trên development | hierarchical static HGB, dev Macro-F1 0,4379 | `REC/cohort_inventory.csv` |

## 2. Kết quả chính trên cohort gốc (1.269 ca)

| Mô hình | Macro-F1 | Tên trong `REC/overall.csv` |
|---|---:|---|
| B1 Majority | 0,1597 | `B1_majority` |
| B2 Persistence | 0,1562 | `B1_persistence` |
| B3 Flat dynamic LR | 0,3616 | `flat_lr_dynamic` |
| B4 Hierarchical static HGB | 0,3728 | `hier_hgb_static` |
| B5 Hierarchical dynamic HGB | 0,3880 | `hier_hgb_dynamic` |
| **Proposed hierarchical dynamic LR** | **0,4117** | `hier_lr_dynamic` |

**Chú ý tên B5.** Trong bảng cũ, `B5_matched_boosting` (0,2330) và `B2_random_forest` (0,2565) là các mô hình khác. Báo cáo tuần 6 cũng gọi "B5" theo tên cũ này. Slide phải dùng tên theo báo cáo cuối như bảng trên.

## 3. So sánh ghép cặp: LR trừ reference

| Reference | Macro-F1 reference | Chênh lệch | CI 95% | Chứa 0? |
|---|---:|---:|---|---|
| Hierarchical dynamic HGB | 0,3880 | +0,0237 | [−0,0828; +0,0984] | có |
| Hierarchical static HGB | 0,3728 | +0,0390 | [+0,0056; +0,0744] | không |
| LR khớp, bỏ D | 0,3643 | +0,0474 | [−0,0124; +0,0955] | có |
| Flat LR khớp | 0,3321 | +0,0796 | [+0,0291; +0,1106] | không |

Nguồn: `REC/contrasts.csv`. Tuần 6 tính lại và ra cùng khoảng tin cậy; khoảng so với dynamic HGB chứa 0 ở cả 7 biến thể (`W6/ci_full_study_paired_block.csv`).

## 4. Năm cohort (`CCE/comparisons.csv`)

| Cohort | Số ca | Tháng | LR − flat LR [CI 95%] | Tháng LR thắng flat | LR − dynamic HGB [CI 95%] | Tháng LR thắng HGB |
|---|---:|---:|---|---:|---|---:|
| Gốc | 1.269 | 9 | +0,0796 [0,0291; 0,1106] | 7/9 | +0,0237 [−0,0828; 0,0984] | 5/9 |
| Political | 286 | 9 | +0,0548 [−0,0332; 0,0983] | 6/9 | +0,0190 [−0,2631; 0,2101] | 4/9 |
| Ideological | 493 | 9 | +0,0290 [−0,0023; 0,0566] | 5/9 | −0,0398 [−0,0739; 0,0179] | 4/9 |
| Admissions | 843 | 21 | +0,0441 [0,0105; 0,0680] | 17/21 | +0,0095 [−0,0273; 0,0511] | 7/21 |
| Hockey | 914 | 21 | +0,0481 [0,0134; 0,0788] | 18/21 | +0,0106 [−0,0268; 0,0559] | 7/21 |

## 5. Theo lớp trên cohort gốc (`REC/per_class_mean.csv`)

| Sự kiện | Support | F1 của LR | F1 của dynamic HGB | LR đoán nhầm thành dissolve | HGB đoán nhầm thành dissolve |
|---|---:|---:|---:|---:|---:|
| stable | 4 | 0,0000 | 0,0000 | 3 | 3 |
| grow | 19 | 0,0968 | 0,1277 | 14 | 12 |
| shrink | 25 | 0,4444 | 0,4667 | 6 | 4 |
| merge | 15 | 0,2308 | 0,1132 | 8 | 9 |
| split | 39 | 0,7397 | 0,6567 | 0 | 0 |
| dissolve | 1.167 (91,96%) | 0,9587 | 0,9640 | — | — |

## 6. Nhãn và coverage

| Nội dung | Giá trị | Nguồn |
|---|---|---|
| Nhãn toàn study | 7.490 eligible / 4.072 unresolved / 183 censored | `W6/coverage_full_study_overall.csv` |
| Coverage toàn study, theo community | 64,78% (7.490/11.562; censored tính riêng) | như trên |
| Coverage toàn study, theo member-month | 79,31% | như trên |
| Coverage cửa sổ final, theo community / member | 69,27% / 75,72% | `W6/coverage_full_study_by_split.csv` |
| Coverage thấp nhất | nhóm trên 20 thành viên, 60,2% (mọi tháng) | `W6/coverage_full_study_by_size.csv` |
| Ngưỡng dissolve hạ từ 0,10 xuống 0,05 | 623 ca chuyển sang unresolved | báo cáo §4.4 |

**Chú ý phạm vi.** 64,78% là coverage trên toàn study, còn 69,27% là coverage chỉ trong cửa sổ final. Hai số này không mâu thuẫn, nhưng slide phải ghi rõ phạm vi của từng số.

## 7. Review nhãn

| Nội dung | Bộ 60 ca (H60) | Bộ 31 ca (R31) |
|---|---|---|
| Hai phiếu trùng trước thảo luận | 47/60 (78,33%) | 12/31 (38,71%) |
| Cohen kappa không trọng số | 0,4433 | −0,166 |
| Số bất đồng được phân xử | 13 | 19 |
| Kết quả sau phân xử trùng tracker | 26/60 | 6/31 (1/26 ca eligible) |
| Trùng tracker theo từng phiếu | — | A 7/31, B 6/31 |
| Ca tracker dissolve được giữ là unresolved | 24 | 5/5 |
| Có AI hỗ trợ | cả hai phiếu | cả hai phiếu; A đã thấy phân bố nhãn B |

## 8. Kiểm tra lại leakage (tuần 6)

- 49/49 kiểm tra đạt (`W6/checks.csv`), 12/12 lần đối chiếu với kết quả đã công bố đều khớp.
- Gói frozen: SHA-256 `3a36ca98…e132`.

## 9. Câu được và không được nói trên slide kết luận

Được nói:
- Hierarchical LR đạt 0,4117 trên cohort gốc. Khoảng tin cậy dương khi so với static HGB (reference chọn trên development) và với flat LR khớp.
- So với flat LR khớp, ước lượng điểm nghiêng về hierarchical ở cả 5 cohort. Khoảng tin cậy dương ở cohort gốc, admissions và hockey.
- So với dynamic HGB thì kết quả tùy miền dữ liệu, và cả 5 khoảng tin cậy đều chứa 0.

Không được nói:
- "LR vượt HGB": khoảng tin cậy chứa 0.
- "Nhãn đúng X%": hai bộ review là mẫu chọn có chủ đích, và tracker là nhãn giả.
- "Cohort mới là test chưa thấy": các cohort này đều đã được xem trước đó.
- "Nhóm tan rã ngoài đời": membership trong mạng reply không chứng minh được điều đó.
