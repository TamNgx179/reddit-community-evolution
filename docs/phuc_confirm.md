# Phiếu xác nhận hướng xử lý disagreement gửi Phúc

**Ngày:** 2026-11-05  
**Phạm vi:** 13 ca bất đồng trong panel main 60 ca  
**Reviewer 1:** Phúc  
**Reviewer 2:** Đăng  
**Rubric:** `REVIEW-RUBRIC-V1.1.md`

## 1. Mục đích

Đây là bản đề xuất để Phúc và Đăng thống nhất cách xử lý 13 ca bất đồng sau khi:

- hai CSV gốc đã được khóa;
- checksum đã được xác minh;
- raw agreement, confusion matrix 7 nhãn và Cohen's kappa đã được lưu;
- danh sách bất đồng đã được lập;
- answer key và machine labels vẫn chưa được mở.

Đây **không phải** là thay đổi judgment gốc. Mọi kết luận cuối sẽ được ghi riêng trong [adjudication.csv](../reports/tables/human-review-20261107/01_agreement_adjudication/adjudication.csv).

## 2. Nguyên tắc thống nhất

- Không sửa hoặc ghi đè `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_1.csv` _(chỉ lưu local, không commit)_ và `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_2.csv` _(chỉ lưu local, không commit)_.
- Không dùng answer key, machine labels hoặc coverage snapshot để giải quyết bất đồng.
- Không chọn nhãn chỉ vì một reviewer có confidence cao hơn.
- `merge` cần predecessor khác đóng góp có ý nghĩa vào cùng successor.
- `grow`/`shrink` cần continuation chính đủ rõ, không chỉ dựa vào kích thước target.
- `split` cần ít nhất hai nhánh có continuation cấu trúc; một focal member rơi vào mỗi target chưa đủ.
- Nếu topology nhiều-nhiều, retention thấp hoặc observation chưa đủ, dùng `unresolved`.
- Nếu cần graph, lineage hoặc pipeline check, đánh dấu pending thay vì đoán.

## 3. Danh sách đề xuất

| Case | Judgment Đăng | Judgment Phúc | Đề xuất ban đầu | Trạng thái đề xuất |
|---|---|---|---|---|
| `main-0010` | `merge` | `unresolved` | Giữ `unresolved` nếu predecessor khác chưa chứng minh được hội tụ lineage; target rất lớn và focal internal edge giảm mạnh. | `pending_phuc_confirmation` |
| `main-0012` | `unresolved` | `grow` | Giữ `unresolved`; target chính chỉ giữ 25/82, có 9 successor và retention khoảng 30.5%. | `pending_phuc_confirmation` |
| `main-0013` | `merge` | `unresolved` | Giữ `unresolved`; 2/3 thành viên vào cùng target nhưng internal edge mất và target rất lớn. | `pending_phuc_confirmation` |
| `main-0018` | `merge` | `unresolved` | Giữ `unresolved`; chỉ 2/4 thành viên được quan sát, chưa tách missing observation khỏi merge. | `pending_graph_check` |
| `main-0039` | `split` | `unresolved` | Giữ `unresolved`; ba target chỉ giữ 1/3 focal member mỗi target, chưa đủ continuation của ba nhánh. | `pending_graph_check` |
| `main-0041` | `merge` | `unresolved` | Giữ `unresolved`; focal internal edge giảm về 0 và target lớn, chưa đủ bằng chứng merge. | `pending_phuc_confirmation` |
| `main-0044` | `merge` | `unresolved` | Giữ `unresolved`; source chỉ có 2 member, mất edge cũ, chưa phân biệt merge với incidental membership. | `pending_phuc_confirmation` |
| `main-0046` | `merge` | `unresolved` | Giữ `unresolved`; target lớn và mất internal edge, predecessor overlap chưa đủ. | `pending_phuc_confirmation` |
| `main-0047` | `merge` | `unresolved` | Giữ `unresolved`; focal member chia 4/10 và 1/10 ở hai target, đồng thời observation thiếu. | `pending_graph_check` |
| `main-0055` | `merge` | `grow` | Nghiêng `grow`; target-176 giữ lõi lớn, có nhiều cạnh cũ tiếp tục, size tăng và predecessor kế tiếp nhỏ hơn nhiều. | `pending_graph_check` |
| `main-0058` | `merge` | `unresolved` | Giữ `unresolved`; source phân tán tới 31 target, có nhiều predecessor và topology many-to-many. | `pending_graph_lineage_check` |
| `main-0061` | `unresolved` | `shrink` | Nghiêng `shrink`; target-161 giữ lõi lớn, có cạnh cũ tiếp tục, size giảm và source là predecessor lớn nhất. | `pending_graph_check` |
| `main-0062` | `merge` | `unresolved` | Giữ `unresolved`; source chỉ 2 member, target lớn và mất edge cũ, chưa đủ merge cấu trúc. | `pending_phuc_confirmation` |

## 4. Nhóm đề xuất

### Có thể chốt `unresolved` nếu Phúc đồng ý

```text
main-0010
main-0012
main-0013
main-0018
main-0039
main-0041
main-0044
main-0046
main-0047
main-0058
main-0062
```

### Cần kiểm tra sâu trước khi chốt nhãn positive

```text
main-0055 -> grow
main-0061 -> shrink
```

## 5. Câu hỏi xác nhận dành cho Phúc

Vui lòng xác nhận cho từng case:

1. Có đồng ý với hướng đề xuất không?
2. Nếu không đồng ý, nhãn đề xuất cuối là gì?
3. Evidence nào đủ mạnh để phân biệt:
   - `merge` với continuation/grow;
   - `split` với incidental membership;
   - `grow`/`shrink` với many-to-many;
   - `unresolved` với một event label dương tính?
4. Case nào cần Tâm/Thanh kiểm tra graph, lineage hoặc pipeline?
5. Có case nào cần giữ `unresolved` vì evidence không đủ không?

## 6. Format phản hồi đề nghị

Phúc có thể phản hồi theo bảng sau:

| Case | Đồng ý đề xuất? | Nhãn cuối đề xuất | Cần Tâm/Thanh? | Rationale bổ sung |
|---|---|---|---|---|
| `main-0010` |  |  |  |  |
| `main-0012` |  |  |  |  |
| `main-0013` |  |  |  |  |
| `main-0018` |  |  |  |  |
| `main-0039` |  |  |  |  |
| `main-0041` |  |  |  |  |
| `main-0044` |  |  |  |  |
| `main-0046` |  |  |  |  |
| `main-0047` |  |  |  |  |
| `main-0055` |  |  |  |  |
| `main-0058` |  |  |  |  |
| `main-0061` |  |  |  |  |
| `main-0062` |  |  |  |  |

Sau khi Phúc phản hồi và các kiểm tra cần thiết hoàn tất, chỉ cập nhật bảng adjudication riêng; không thay đổi hai submission gốc.