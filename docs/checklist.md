# Checklist kế hoạch Reviewer 1–Reviewer 2

**Ngày cập nhật:** 2026-11-06  
**Phạm vi:** 60 ca main, rubric `v1.1`  
**Reviewer 1:** Phúc  
**Reviewer 2:** Đăng  
**Nguyên tắc:** Giữ nguyên hai phiếu gốc, không mở answer key hoặc machine labels trước khi adjudication được lưu.

## 1. Trạng thái tổng quan

- [x] Hai phiếu đã được nhận và khóa checksum.
- [x] Hai phiếu có cùng 60 `case_id`.
- [x] Đã bổ sung metadata provenance của Đăng.
- [x] Đã kiểm tra SHA-256 theo manifest.
- [x] Đã tính raw agreement.
- [x] Đã tính confusion matrix đủ 7 nhãn.
- [x] Đã tính Cohen's kappa không trọng số.
- [x] Đã lập danh sách mọi ca bất đồng.
- [x] Đã lưu agreement trước khi thảo luận bất đồng.
- [x] Đã tạo bảng adjudication riêng, chưa điền kết luận.
- [x] Phúc và Đăng hoàn tất xử lý 13 ca bất đồng.
- [x] Tâm/Thanh hoàn tất technical graph/lineage consistency audit.
- [x] Khóa bảng adjudication.
- [x] Tạo gói bàn giao cuối cho Tâm và Anh.
- [ ] Tâm mở answer key/machine labels sau mốc adjudication.

## 2. Artifact và file nguồn

### Input bất biến

- [x] `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_1.csv` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_2.csv` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/SHA256SUMS.txt` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/pair-lock.json` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/provenance/reviewer_1_original_metadata.json` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/receipts/reviewer_2_receipt.json` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/receipts/reviewer_1_receipt.json` _(chỉ lưu local, không commit)_

### Metadata và agreement

- [x] `document/Review_Pair_Locked_For_Agreement_20261105/REVIEWER_2_METADATA_TO_COMPLETE.json` _(chỉ lưu local, không commit)_
- [x] [summary.json](../reports/tables/human-review-20261107/01_agreement_adjudication/summary.json)
- [x] [confusion_7labels.csv](../reports/tables/human-review-20261107/01_agreement_adjudication/confusion_7labels.csv)
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/disagreements.csv` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/metadata.json` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/manifest.json` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/agreement_run.log` _(chỉ lưu local, không commit)_
- [x] [adjudication.csv](../reports/tables/human-review-20261107/01_agreement_adjudication/adjudication.csv)

## 3. Kết quả agreement đã hoàn thành

### Kiểm tra đầu vào

- [x] SHA-256 Reviewer 1 khớp:

  ```text
  91fb5eb69f954e196e9cb9496a5dbaad9db940340b3dbe9e9e4e84abbbdba4e4
  ```

- [x] SHA-256 Reviewer 2 khớp:

  ```text
  386e24a7bfb451cab2d40746a4aa119daf2ec78043a9a4dbfd0b572f3949055e
  ```

- [x] Mỗi phiếu có đúng 60 dòng.
- [x] Mỗi phiếu có 60 `case_id` duy nhất.
- [x] Hai tập `case_id` khớp nhau.
- [x] Tất cả label thuộc 7 nhãn hợp lệ.
- [x] Không có rationale rỗng.
- [x] Hai CSV gốc không bị sửa.

### Metrics

- [x] Đồng thuận: `47/60`.
- [x] Bất đồng: `13/60`.
- [x] Raw agreement: `0.783333`.
- [x] Expected agreement: `0.610833`.
- [x] Cohen's kappa: `0.443255`.
- [x] Kappa là unweighted nominal.
- [x] Confusion matrix gồm đủ:
  `stable`, `grow`, `shrink`, `merge`, `split`, `dissolve`, `unresolved`.
- [x] `unresolved` được giữ trong mẫu số và confusion matrix.
- [x] `censored` không được đưa vào event label hoặc confusion matrix.

### Giới hạn diễn giải

- [x] Kết quả được ghi là descriptive agreement giữa hai submission có AI assistance.
- [x] Không mô tả đây là hai annotation thủ công hoàn toàn không hỗ trợ AI.
- [x] Không dùng 60 ca để suy ra coverage hoặc prevalence toàn dataset.
- [x] Chưa mở answer key.
- [x] Chưa mở machine labels.

## 4. 13 ca cần adjudication

- [ ] `main-0010`: `merge` vs `unresolved`
- [ ] `main-0012`: `unresolved` vs `grow`
- [ ] `main-0013`: `merge` vs `unresolved`
- [ ] `main-0018`: `merge` vs `unresolved`
- [ ] `main-0039`: `split` vs `unresolved`
- [ ] `main-0041`: `merge` vs `unresolved`
- [ ] `main-0044`: `merge` vs `unresolved`
- [ ] `main-0046`: `merge` vs `unresolved`
- [ ] `main-0047`: `merge` vs `unresolved`
- [ ] `main-0055`: `merge` vs `grow`
- [ ] `main-0058`: `merge` vs `unresolved`
- [ ] `main-0061`: `unresolved` vs `shrink`
- [ ] `main-0062`: `merge` vs `unresolved`

Nguồn chi tiết của 13 ca: `document/Review_Pair_Locked_For_Agreement_20261105/agreement_20261105/disagreements.csv` _(chỉ lưu local, không commit)_.

## 5. Quy trình adjudication

### Trước khi thảo luận

- [x] Agreement đã được lưu trước khi trao đổi với Phúc.
- [x] Gửi cho Phúc danh sách 13 disagreement và quy ước cột.
- [x] Không sửa hai CSV gốc.
- [x] Không mở answer key hoặc machine labels.

### Với từng case

- [x] Đọc lại evidence one-step của case.
- [x] So sánh rationale của Phúc và Đăng.
- [x] Xác định disagreement thuộc observation, continuation, grow/shrink, merge, split hoặc unresolved.
- [x] Kiểm tra có missing observation hay structural discontinuity.
- [x] Kiểm tra successor và predecessor topology nếu cần.
- [x] Không dùng quota sampling để ép nhãn.
- [x] Nếu evidence chưa đủ, giữ `unresolved`.
- [x] Ghi rõ rationale quyết định cuối.
- [x] Ghi người quyết định và thời điểm.

### Cờ chuyển cho Tâm/Thanh

- [x] `graph_check_required` được ghi theo technical audit.
- [x] `lineage_check_required` được ghi theo technical audit.
- [x] `pipeline_label_check_required` được ghi theo technical audit.
- [x] Ghi issue cụ thể, không chỉ ghi “cần kiểm tra”.
- [x] Technical audit không còn blocker adjudication.

### Cập nhật bảng adjudication

Chỉ cập nhật file riêng [adjudication.csv](../reports/tables/human-review-20261107/01_agreement_adjudication/adjudication.csv):

- [x] `final_label`
- [x] `decision_status`
- [x] `adjudicator`
- [x] `decision_rationale`
- [x] `evidence_rechecked`
- [x] `graph_check_required`
- [x] `lineage_check_required`
- [x] `pipeline_label_check_required`
- [x] `resolved_utc`

Không ghi đè:

- [x] `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_1.csv` _(chỉ lưu local, không commit)_
- [x] `document/Review_Pair_Locked_For_Agreement_20261105/reviewer_2.csv` _(chỉ lưu local, không commit)_

## 6. Điều kiện khóa adjudication

- [x] Đủ 13/13 case có trạng thái xử lý.
- [x] Mỗi case có đúng một `final_label`.
- [x] Mỗi quyết định có rationale evidence-based.
- [x] Technical audit của Tâm/Thanh đã được lưu; không còn blocker adjudication.
- [x] Không có thay đổi trong hai CSV gốc.
- [x] Ghi hash của agreement package đầu vào.
- [x] Ghi thời điểm khóa adjudication theo UTC.
- [x] Ghi rõ answer key/machine labels vẫn chưa mở tại thời điểm khóa.
- [x] Tạo bản snapshot riêng, không sửa lịch sử agreement.

## 7. Gói bàn giao cho Tâm và Anh

Sau khi adjudication hoàn tất, gói cuối cần gồm:

- [x] `summary.json`
- [x] `confusion_7labels.csv`
- [x] `disagreements.csv`
- [x] `adjudication.csv`
- [x] `metadata_final.json`
- [x] `manifest_final.json`
- [x] `agreement_run.log`
- [x] `checksum_report_final.txt`
- [x] `adjudication_run_final.log`
- [x] `HANDOFF_README_FINAL.md`
- [x] log xử lý graph/lineage/pipeline đã được lưu tại `document/Core_Graph_Lineage_Check_13_Cases_20261105/REPORT.md` _(chỉ lưu local, không commit)_
- [x] README bàn giao ngắn

Manifest cuối phải ghi:

- [x] SHA-256 hai CSV gốc.
- [x] SHA-256 hai ZIP gốc.
- [x] Hash của agreement package.
- [x] Rubric và phiên bản rubric.
- [x] Số case và danh sách label.
- [x] Raw agreement, confusion matrix và kappa.
- [x] Số disagreement và số adjudicated.
- [x] Trạng thái answer key/machine labels.
- [x] Người tạo và thời điểm tạo artifact.

## 8. Quyền mở answer key sau cùng

- [x] Chỉ sau khi adjudication được lưu và khóa.
- [ ] Tâm là người giữ/mở answer key theo protocol.
- [x] So sánh machine labels chỉ là bước sau adjudication.
- [x] Không thay đổi judgment gốc để khớp answer key.
- [x] Tách riêng:
  - agreement giữa reviewer;
  - adjudication/consensus;
  - coverage toàn dataset;
  - so sánh với machine labels.

## 9. Mốc hiện tại và hành động kế tiếp

**Đã hoàn thành:** agreement, technical audit và adjudication 13/13 ca.  
**Đang bàn giao:** gói final cho Tâm và Anh.  
**Hành động tiếp theo:** Tâm mở answer key/machine labels theo release gate để Anh so sánh sau cùng; không sửa hai CSV gốc.  
**Đã bảo toàn:** answer key chưa mở tại thời điểm adjudication khóa; mọi thay đổi sau đây phải tạo artifact version mới.