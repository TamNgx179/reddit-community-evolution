# Tuần 7: đồng thuận hai phiếu và đối chiếu tracker cho bộ review 31 ca

Người thực hiện: Đăng (reviewer B, reviewer 2). Ngày: 18/12/2026.
Gói review: `label-review-20261122-001` (cohort all15 2015, seed 20261120, 5 ca mỗi tầng, rubric `frozen_v1.1`).

> **Bộ ca chọn có chủ đích.** 31 ca được lấy phân tầng theo nhãn tracker (5 ca mỗi nhãn sự kiện, 5 ca unresolved, 1 ca stable; số ca mỗi tầng trong quần thể nằm ở `manifest.population_support`, chưa đối chiếu). Kết quả dưới đây **không đại diện** cho độ chính xác nhãn của toàn dataset và không được suy rộng ra toàn bộ 11.745 nhãn.

## 1. Bàn giao và hash

| File | SHA-256 | Nguồn | Kiểm tra |
|---|---|---|---|
| `cases.json` (gói mù) | `2e08ce323d10cec3ecfa0f01c4fb9b3ac101044b01acb2d0f989e3be8599c628` | gói 22/11 | khớp `summary.json` của Phúc |
| Phiếu A `reviewer_a.csv` | `934aa0c9614639da38c365a271deda34d344dfa96f524a899816bf0f7fa7c016` | Phúc | Đăng và Phúc đã trao hash; khớp bản trong ZIP |
| Phiếu B `reviewer_b.csv` | `5783e08e094e43e08940d166d630d5691e4e61bb23a7813b056f8e31c4cfd6a3` | Đăng, Tâm khóa 01/12 | khớp byte bản local của Đăng |
| `answer_key.json` | `d738df00bac917041295588405b98c5abf8999142285215285b9b9cc5e45847c` | Tâm → Phúc → Đăng | hash được xác nhận; bản Đăng giữ local khớp byte |
| Phân xử 19 ca | `92c8090de25f6ffae230c0a73a0bad93d222e76f4b292e627636d871aae8f1e1` | trích từ `combined_31_reported_agreement.csv` (`1f9c7787…`) | đúng 19 ca A≠B |
| ZIP đối chiếu của Phúc | `3f5882ceebc2db8a3a2862d3bcf1b5796a67e4e8e39b951640644cb820fdf9ad` | Phúc, 16/12 | 12 file khớp `SHA256SUMS.txt` |

Trình tự:
1. B được khóa ngày 01/12. File A trong ZIP mang thời điểm 12/12.
2. Phúc chốt 19 quyết định phân xử tối 14/12.
3. Tâm tiếp nhận hồ sơ ngày 15/12. Hồ sơ tiếp nhận ghi trợ lý của điều phối đã mở key để đối chiếu nhưng không ghi giờ, nên không biết lần mở này trước hay sau lúc chốt 19 ca.
4. Đăng mở answer key riêng ngày 18/12, sau khi đã trao hash với Phúc.
5. Đăng xác nhận đồng ý phương án phân xử 19 ca (18 unresolved, `case-0014` stable) ngày 18/12. Trước đó hồ sơ chỉ ghi sự đồng ý này qua lời Phúc chuyển lại.

Phiếu gốc, phân xử từng ca và answer key chỉ lưu local tại `artifacts/review/label-review-31-week7/` và không commit.

## 2. Đồng thuận trước thảo luận (hai phiếu gốc)

| Chỉ số | Giá trị |
|---|---|
| Số ca | 31 |
| Trùng nhãn | 12 (raw agreement 38,71%) |
| Đồng thuận kỳ vọng ngẫu nhiên | 47,45% |
| Cohen kappa không trọng số | **−0,166** (tính được; không có trường hợp kappa không xác định) |

Ma trận bảy nhãn, hàng là A, cột là B (các hàng và cột toàn 0 bị lược):

| A \ B | stable | unresolved | Tổng |
|---|---:|---:|---:|
| merge | 0 | 12 | 12 |
| unresolved | 7 | 12 | 19 |
| **Tổng** | 7 | 24 | 31 |

- Cả 12 ca trùng đều là `unresolved`. Không có ca nào hai phiếu cùng gán một nhãn sự kiện.
- Hai phiếu lệch nhau có hệ thống: A dùng `merge` mà không bao giờ dùng `stable`; B dùng `stable` mà không bao giờ dùng `merge`. Kappa âm phản ánh điều này.
- Không có bất đồng nào nằm trong cặp dissolve↔unresolved hoặc grow↔merge (0 và 0). 19 bất đồng gồm 12 ca merge↔unresolved và 7 ca unresolved↔stable.

## 3. Phân xử

19 ca bất đồng được chốt thành 18 `unresolved` và `case-0014` là `stable` (độ tin cậy low). 12 ca trùng giữ nguyên. Bảng sau phân xử có 30 `unresolved` và 1 `stable`; phiếu B gốc có 24 `unresolved` và 7 `stable`. Hai bảng khác nhau ở 6 ca: nhãn `stable` trong B chuyển thành `unresolved` sau phân xử. Sáu ca này đều không trùng tracker ở cả hai bảng, nên số ca trùng tracker như nhau nhưng Cohen kappa khác nhau do phân bố nhãn khác.

## 4. So từng phiếu với tracker

Nhãn tracker trống (eligible = 0, reason `weak_overlap_unresolved`) được tính là `unresolved`.

| Phiếu | Trùng tracker (31 ca) | Trùng trên 26 ca tracker eligible | Kappa với tracker (31 ca) |
|---|---:|---:|---:|
| A | 7/31 | 5/26 | 0,077 |
| B | 6/31 | 1/26 | 0,071 |
| Sau phân xử | 6/31 | 1/26 | 0,043 |

Ma trận đầy đủ nằm trong `reports/tables/label-review-31-20261218/confusion_*_vs_tracker.csv`.

## 5. Tách dissolve/unresolved và grow/merge

Mỗi nhãn tracker có 5 ca. Cột "cùng nhãn" là reviewer gán đúng nhãn tracker, "nhãn cặp" là gán nhãn còn lại trong cặp, "khác" là nhãn ngoài cặp.

| Nhãn tracker | Phiếu | Cùng nhãn | Nhãn cặp | Khác |
|---|---|---:|---:|---:|
| dissolve | A | 0 | 5 (unresolved) | 0 |
| dissolve | B | 0 | 5 (unresolved) | 0 |
| unresolved | A | 2 | 0 | 3 (merge) |
| unresolved | B | 5 | 0 | 0 |
| grow | A | 0 | 4 (merge) | 1 (unresolved) |
| grow | B | 0 | 0 | 5 (unresolved) |
| merge | A | 5 | 0 | 0 |
| merge | B | 0 | 0 | 5 (unresolved) |

Trong bốn nhóm tracker dissolve/unresolved/grow/merge ở bảng này, số đếm sau phân xử giống hàng B; điều đó không có nghĩa là hai bảng nhãn giống nhau trên toàn bộ 31 ca.

Đọc bảng:
- **dissolve/unresolved:** cả hai phiếu đều không gán `dissolve` cho ca nào. Với cả 5 ca tracker gán dissolve, hai reviewer đều chọn unresolved. Lý do được ghi trong phiếu: gói ca chỉ có membership trong mạng reply quan sát được, nên việc không thấy successor không chứng minh nhóm đã tan rã (rubric v1.1, mục 3). Đây là khác biệt về quy tắc giữa tracker và rubric review, không phải dấu hiệu tracker sai hay đúng.
- **grow/merge:** A gán `merge` cho cả 5 ca tracker merge, nhưng cũng gán merge cho 4/5 ca tracker grow và 3/5 ca tracker unresolved. Như vậy merge của A ít phân biệt được với grow và unresolved. B không gán grow hay merge cho ca nào. Phân xử đã bỏ cả 5 ca merge khớp tracker của A, vì thiếu cạnh để phân biệt merge với việc thành viên gia nhập rời rạc.

## 6. Đối chiếu với kết quả của Phúc

Mình chạy lại toàn bộ bằng `scripts/merge_label_review.py` trên đúng các file đã hash. Các con số sau khớp với ZIP của Phúc (`review31-tracker-comparison-20261216.zip`):
- 12/31 ca trùng và kappa −0,1663.
- 30 unresolved và 1 stable sau phân xử.
- Trùng tracker 6/31 và 1/26.
- Ma trận bảy nhãn sau phân xử so với tracker.
- Nhãn, eligible và reason của tracker cho cả 31 ca.

Báo cáo này bổ sung phần ZIP chưa có: so từng phiếu với tracker và bảng tách hai cặp nhãn.

## 7. Giới hạn

- Bộ ca được chọn có chủ đích, phân tầng theo nhãn tracker. Kết quả không đại diện cho toàn dataset.
- Cả hai phiếu đều có AI hỗ trợ. Phiếu A do AI soạn sau khi trợ lý đã đọc phân bố nhãn của B (đính chính của Phúc ngày 02/12). Vì vậy đây **không phải** đồng thuận độc lập giữa hai người.
- Nhãn tracker là nhãn giả theo quy tắc vận hành. Trùng với tracker chỉ có nghĩa là khớp quy tắc, không phải độ chính xác so với sự thật xã hội.
- Phân xử là phương án AI đề xuất, được Phúc chấp nhận và được Đăng xác nhận đồng ý ngày 18/12. Không có rà soát độc lập từng ca. Trợ lý của điều phối đã mở key để đối chiếu (hồ sơ 15/12) nhưng không có giờ, nên không xác định được phân xử 19 ca (chốt tối 14/12) diễn ra trước hay sau lần mở đó. Lần Đăng mở key ngày 18/12 là sau khi phân xử.
- 31 ca này không trùng 12 ca Tâm chấm trước đây theo đơn vị cộng đồng–tháng: bộ 31 lấy tháng nguồn trong năm 2015, bộ 12 lấy từ 05/2016 đến 04/2017 (Tâm xác nhận ngày 18/12).
- Kết quả không thay đổi rubric, phiếu gốc, nhãn tracker hay kết quả mô hình.

## 8. Tái lập

```powershell
$L = "artifacts/review/label-review-31-week7"
$C = "artifacts/review/dang-reviewer-b-20261122-001/reviewer/cases.json"
$B = "artifacts/review/dang-reviewer-b-20261122-001/reviewer/reviewer_b-working.csv"
python scripts/merge_label_review.py --cases $C --first $L/reviewer_a.csv --second $B `
  --ai-assisted reviewer_a reviewer_b --output $L/out-1-pre-discussion
python scripts/merge_label_review.py --cases $C --first $L/reviewer_a.csv --second $B `
  --ai-assisted reviewer_a reviewer_b --adjudication $L/adjudication_19.csv `
  --answer-key $L/answer_key.json --output $L/out-2-with-tracker
```

Kết quả tổng hợp nằm trong `reports/tables/label-review-31-20261218/`:
- `summary.json`
- Ma trận A×B và ma trận của từng phiếu so với tracker.
- `focus_pairs_vs_tracker.csv`
