# Kết quả chấm Reviewer 2 - Đăng

## 1. Thông tin submission

- **Reviewer:** Đăng
- **Vai trò:** Reviewer 2 - Event, Observation & Agreement
- **Bộ dữ liệu:** 60 ca main, từ `main-0007` đến `main-0066`
- **Rubric:** `REVIEW-RUBRIC-V1.1.md`
- **Trạng thái:** `locked_human_submission`
- **Thời điểm khóa:** 2026-11-04 21:01:30 (UTC+07:00)
- **Answer key đã xem:** Không
- **Machine predictions đã xem:** Không
- **Submission của Reviewer 1 đã xem:** Không

Submission chính thức được lưu tại `data/main-reviewer_2/main/reviewer_2_submission.json` _(chỉ lưu local, không commit)_. Bảng judgment gốc là `data/main-reviewer_2/main/reviewer_2.csv` _(chỉ lưu local, không commit)_, còn thông tin lineage và hash nằm trong `data/main-reviewer_2/main/reviewer_2_provenance.json` _(chỉ lưu local, không commit)_.

## 2. Phân bố nhãn

| Nhãn | Số ca | Tỷ lệ |
|---|---:|---:|
| `stable` | 0 | 0.0% |
| `grow` | 1 | 1.7% |
| `shrink` | 0 | 0.0% |
| `merge` | 16 | 26.7% |
| `split` | 1 | 1.7% |
| `dissolve` | 0 | 0.0% |
| `unresolved` | 42 | 70.0% |
| **Tổng** | **60** | **100.0%** |

### Các ca được gán nhãn có cấu trúc rõ

- **`merge` (16 ca):** `main-0010`, `main-0013`, `main-0018`, `main-0025`, `main-0026`, `main-0041`, `main-0042`, `main-0044`, `main-0046`, `main-0047`, `main-0050`, `main-0051`, `main-0055`, `main-0058`, `main-0059`, `main-0062`.
- **`grow` (1 ca):** `main-0030`.
- **`split` (1 ca):** `main-0039`.
- **`stable`, `shrink`, `dissolve`:** không có ca nào đạt ngưỡng bằng chứng cần thiết.

## 3. Phân bố confidence

| Confidence | Số ca | Tỷ lệ |
|---|---:|---:|
| `high` | 1 | 1.7% |
| `medium` | 17 | 28.3% |
| `low` | 42 | 70.0% |
| **Tổng** | **60** | **100.0%** |

Confidence thấp tập trung ở các ca có ít observation, overlap yếu, nhiều successor/predecessor cạnh tranh hoặc không đủ điều kiện phân biệt continuation với structural discontinuity.

## 4. Kết luận chính

1. **Không gán `dissolve` chỉ từ việc không thấy successor.** Với các ca không có hoặc có rất ít observation ở tháng kế tiếp, evidence hiện tại không đủ phân biệt missing observation với structural discontinuity thật; các ca này được giữ ở `unresolved`.
2. **`merge` chỉ được dùng khi có hội tụ topology rõ.** Các ca `merge` đều có successor giữ lại focal members và có predecessor khác đóng góp overlap đáng kể.
3. **`split` chỉ được dùng khi có nhiều nhánh successor với continuation đủ rõ.** Chỉ `main-0039` đạt điều kiện này.
4. **Không ép quota sampling thành quota nhãn.** Phân bố `42 unresolved, 16 merge, 1 grow, 1 split` là kết quả độc lập từ evidence, không phải mục tiêu phải khớp phân tầng ban đầu.
5. **Không có cơ sở để suy ra coverage hoặc accuracy toàn dataset từ 60 ca này.** Đây là panel chẩn đoán phân tầng, không phải mẫu đại diện prevalence.

## 5. Kiểm soát tính hợp lệ

- Đủ `60/60` judgment.
- `case_id` duy nhất, không trùng.
- Tất cả label thuộc đúng 7 nhãn của rubric.
- Tất cả judgment có confidence và rationale không rỗng.
- `unresolved` được giữ là event label hợp lệ; không dùng `censored` làm nhãn.
- Không mở answer key, machine prediction hoặc submission của Phúc.
- CSV và submission JSON khớp nhau.
- Submission đã được hash và khóa; không sửa judgment gốc sau thời điểm khóa.

## 6. Hash và lineage

```text
rubric_sha256:
a6a388720047e652fe4af22d86771281e72b156276652c96c923735ac5eb7bb1

packet_sha256:
e5dc7c638775ed103e6d2913110e01ea8cee3778e030f35456f20e98c7e93e1e

csv_sha256:
386e24a7bfb451cab2d40746a4aa119daf2ec78043a9a4dbfd0b572f3949055e

submission_sha256:
58c7d4c38c7d78b6ddc07d9231582d3f02ae621b6da56d1a8dc773bbe77db50f
```

Submission này là **AI-assisted nhưng đã được Đăng đọc và xác nhận trước khi khóa**. Mô tả này được giữ nguyên trong provenance; không xem đây là human-only annotation.

## 7. Trạng thái bàn giao

Phần Reviewer 2 đã hoàn tất và khóa. Chưa thực hiện:

- raw agreement với Reviewer 1;
- confusion matrix 7x7;
- Cohen's kappa;
- danh sách disagreement;
- adjudication/consensus;
- so sánh với answer key hoặc machine labels.

Các bước trên chỉ được thực hiện sau khi Phúc nộp submission Reviewer 1 độc lập và hai submission được xác nhận cùng panel, cùng rubric và không bị lộ cho nhau.