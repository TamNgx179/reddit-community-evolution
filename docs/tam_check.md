# Phiếu yêu cầu kiểm tra graph/lineage gửi Tâm và Thanh

**Ngày:** 2026-11-05  
**Phạm vi:** Các disagreement cần xác minh sau agreement  
**Nguồn:** `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/disagreements.csv` _(chỉ lưu local, không commit)_  
**Trạng thái answer key/machine labels:** Chưa mở

## 1. Mục đích

Đề nghị Tâm và Thanh kiểm tra độc lập các ca có bất đồng mà evidence hiện tại chưa đủ phân biệt:

- continuation với `merge`;
- continuation với `grow`/`shrink`;
- `split` với incidental membership;
- missing observation với structural discontinuity;
- lineage thật với overlap do graph/repartition;
- lỗi ID, predecessor, filter hoặc pipeline label.

Kết quả kiểm tra chỉ được dùng để hỗ trợ adjudication. Không sửa hai CSV reviewer gốc và không mở answer key trước khi adjudication được lưu.

## 2. Agreement context

- Tổng panel: 60 ca.
- Đồng thuận: 47 ca.
- Bất đồng: 13 ca.
- Raw agreement: `0.783333`.
- Cohen's kappa: `0.443255`.
- Confusion matrix dùng đủ 7 nhãn, gồm `unresolved`.
- Hai CSV gốc đã được hash-lock.

## 3. Các ca đề nghị kiểm tra

| Case | Vấn đề cần kiểm tra | Owner đề xuất | Câu hỏi xác minh | Cờ |
|---|---|---|---|---|
| `main-0010` | `merge` vs `unresolved` | Tâm + Thanh | Predecessor khác đóng góp vào target-0 có phải lineage hội tụ thực sự hay chỉ overlap trong target rất lớn? | `graph_check`, `lineage_check` |
| `main-0013` | `merge` vs `unresolved` | Tâm | Overlap của predecessor khác có đủ liên tục và có ý nghĩa cấu trúc không? | `graph_check` |
| `main-0018` | `merge` vs `unresolved` | Tâm + Thanh | Hai focal member không quan sát được có phải missing observation; target-0 có continuation hợp lệ không? | `observation_check`, `graph_check` |
| `main-0039` | `split` vs `unresolved` | Tâm | Ba target, mỗi target giữ một focal member, có tạo ba nhánh continuation hay chỉ là incidental membership? | `graph_check` |
| `main-0047` | `merge` vs `unresolved` | Tâm + Thanh | Phân bổ 4/10 và 1/10 focal members ở hai target có tạo split/merge thực sự không; phần thiếu observation xử lý thế nào? | `observation_check`, `graph_check` |
| `main-0055` | `merge` vs `grow` | Tâm | Target-176 có phải continuation chính của source; predecessor cạnh tranh 124 member có đáng kể không? | `graph_check`, `lineage_check` |
| `main-0058` | `merge` vs `unresolved` | Tâm + Thanh | Source phân tán 31 target và target-110 có nhiều predecessor: đây là merge, grow theo nhánh chính hay many-to-many? Có dấu hiệu lineage reset không? | `graph_check`, `lineage_check` |
| `main-0061` | `unresolved` vs `shrink` | Tâm | Target-161 có phải continuation chính; retention 1,464/3,772 và lõi 1,385 có đủ kết luận shrink không? | `graph_check`, `lineage_check` |
| `main-0062` | `merge` vs `unresolved` | Tâm | Predecessor khác đóng góp 661 member có tạo merge cấu trúc hay chỉ là đồng xuất hiện trong target lớn? | `graph_check` |

## 4. Các ca có thể xác nhận bằng rubric/evidence hiện tại

Các ca dưới đây chưa nhất thiết cần mở rộng pipeline nếu Tâm/Thanh không thấy lỗi dữ liệu:

```text
main-0012
main-0041
main-0044
main-0046
```

Với các ca này, đề xuất mặc định là `unresolved` vì:

- retention hoặc observation chưa đủ;
- target quá lớn so với focal source;
- internal edge suy giảm hoặc mất;
- chưa có continuation một-một đủ rõ.

## 5. Phạm vi kiểm tra được phép

Được kiểm tra:

- member overlap và retention;
- predecessor/successor topology;
- incident edges và internal connectivity;
- authored observation so với reply-network observation;
- ID continuity và predecessor mapping;
- completeness, filter và cohort semantics;
- dấu hiệu reset lịch sử hoặc pipeline discontinuity.

Không được làm trước khi adjudication lưu:

- mở answer key;
- mở machine labels/predictions;
- điều chỉnh reviewer label để khớp máy;
- sửa hai CSV gốc;
- dùng coverage toàn dataset để quyết định nhãn panel;
- thay đổi rubric sau khi đã khóa agreement.

## 6. Kết quả cần bàn giao cho Đăng và Phúc

Mỗi case cần một dòng kết quả gồm:

- `case_id`
- `check_status`: `confirmed`, `not_confirmed` hoặc `blocked`
- `graph_finding`
- `observation_finding`
- `lineage_finding`
- `pipeline_or_filter_finding`
- `recommended_label`
- `recommended_action`
- `owner`
- `checked_utc`

Nếu không đủ bằng chứng, ghi rõ `blocked` hoặc `not_confirmed`; không suy luận thành `dissolve`, `merge`, `grow`, `shrink` hoặc `split`.

## 7. Gợi ý quyết định sau kiểm tra

- Nếu predecessor khác chỉ cùng nằm trong target lớn nhưng không có continuation/lineage rõ: giữ `unresolved`.
- Nếu target chính giữ lõi thành viên và cạnh cũ, source là predecessor đóng góp lớn nhất, các nhánh khác nhỏ: có thể xem xét `grow` hoặc `shrink`.
- Nếu có ít nhất hai nhánh successor giữ continuation member/interaction rõ: có thể xem xét `split`.
- Nếu nhiều predecessor cùng đóng góp rõ vào một successor và focal source thực sự hội tụ: có thể xem xét `merge`.
- Nếu không quan sát được successor nhưng scope/filter chưa được xác nhận: không gán `dissolve`; giữ `unresolved`.

## 8. Liên kết artifact

- [adjudication.csv](../reports/tables/human-review-20261107/01_agreement_adjudication/adjudication.csv) — bảng quyết định riêng, chưa chốt.
- [summary.json](../reports/tables/human-review-20261107/01_agreement_adjudication/summary.json) — kết quả agreement.
- `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/manifest.json` _(chỉ lưu local, không commit)_ — checksum và trạng thái mù.
- [phuc_confirm.md](./phuc_confirm.md) — bản đề xuất gửi Phúc.

Sau khi Tâm/Thanh phản hồi, Đăng và Phúc mới cập nhật `adjudication.csv`. Hai CSV gốc vẫn giữ nguyên.