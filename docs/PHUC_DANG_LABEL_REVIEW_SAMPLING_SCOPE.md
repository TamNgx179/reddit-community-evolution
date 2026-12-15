# Review nhãn Phúc–Đăng: cách chọn 31 ca và phạm vi kết luận

**Người soạn:** Đăng (reviewer B), có AI hỗ trợ (Claude Code) · **Ngày:** 30/11/2026
**Căn cứ:** [handoff 22/11](PHUC_DANG_LABEL_REVIEW_HANDOFF_20261122.md), [kế hoạch](PHUC-DANG-REVIEW-LABELS-PLAN.md), [rubric v1.1](REVIEW-RUBRIC-V1.1.md), mã `src/reddit_sna/reporting/label_review.py` (`prepare_review`).

Tài liệu này không chứa nhãn của reviewer nào và không chứa nội dung answer key. Các ô `<sau khóa>` chỉ điền sau khi Tâm xác nhận đã khóa đủ hai phiếu.

## 1. Cách chọn 31 ca

| Mục | Giá trị |
|---|---|
| Cohort | 15 corpus, tháng đặc trưng 2015-01 → 2015-12 (tháng nhãn là tháng kế tiếp) |
| Đầu vào | run `label-review-input-20261120` (forecast, graph, detection cùng manifest), code `e2c29d5` |
| Lệnh | `review-labels --per-stratum 5 --seed 20261120` |
| Kết quả | 31 ca, `cases.json` dưới 500 MiB nên không chạy lại với N nhỏ hơn |

**Thuật toán** (theo `prepare_review`):

1. Mỗi chuyển tiếp nguồn của tracker thuộc một **stratum**: nhãn tracker nếu có, còn không thì **lý do unresolved** (`reason`).
2. Trong mỗi stratum, sắp theo (`feature_month`, `community_id`) rồi rút ngẫu nhiên `min(5, số ca của stratum)` ca bằng seed cố định.
3. Trộn thứ tự toàn bộ ca đã chọn để `case_id` không lộ stratum. Gán `case-0001…case-0031`.
4. Mỗi ca chỉ giữ membership đã băm theo ca: nhóm nguồn `source-0`, các nhóm cùng tháng có chung thành viên với target, và mọi nhóm tháng sau có chung thành viên với nguồn. Nhãn, lý do, prediction và ID gốc nằm riêng trong `coordinator/answer_key.json` do Tâm giữ.

Vì tổng là 31 chứ không phải bội số của 5, có ít nhất một stratum có ít hơn 5 ca trong quần thể. Số ca của từng stratum chỉ biết được sau khi mở key. Script ghép ghi lại số này ở `summary.json → cases_per_stratum`.

| Stratum (nhãn tracker hoặc lý do unresolved) | Số ca trong mẫu | Số ca trong quần thể |
|---|---|---|
| `<sau khóa>` | `<sau khóa>` | `<sau khóa, từ manifest.population_support>` |

### Các nhóm ca được dự định đưa vào

Thiết kế phân tầng nhằm có đủ các loại ca sau trong một mẫu nhỏ:

| Nhóm | Lấy từ đâu | Để kiểm tra gì |
|---|---|---|
| Ca tracker gán nhãn rõ (stable/shrink…) | stratum theo nhãn tracker | Người có đồng ý với các nhãn tracker coi là bình thường không |
| `dissolve` và các ca `unresolved` theo từng lý do | stratum `dissolve` và stratum theo `reason` | Ca tracker không quyết được, hoặc ca không còn target, nơi rubric v1.1 yêu cầu kiểm điều kiện dữ liệu |
| Đối chứng `grow` / `merge` | stratum `grow`, `merge` | Ca dễ nhầm nhau khi nhóm nhỏ lọt vào nhóm lớn (rubric §2 tình huống 2) |
| Ca mơ hồ | Không phải một stratum riêng | Ca rõ hay mơ hồ là **đánh giá của reviewer** (confidence, `unresolved`), không phải tiêu chí chọn mẫu. Phải báo cáo từ phiếu, không gán trước. |

Điểm cần ghi đúng: **mẫu được phân tầng theo nhãn và lý do của tracker, không phân tầng theo độ rõ.** Các nhóm "ca rõ / ca mơ hồ" chỉ mô tả kết quả sau khi chấm.

## 2. Bằng chứng reviewer nhận được

- Chỉ có membership reply-network (`evidence_scope` giống nhau ở cả 31 ca). Không có cạnh tương tác, không có bài/bình luận tháng t+1, không có metadata xác nhận dữ liệu hai tháng đầy đủ, đúng phạm vi và bộ lọc.
- 5/31 ca không có target nào chung thành viên. Đây là bằng chứng hợp lệ, nhưng theo rubric §3 chỉ được gán `dissolve` khi điều kiện dữ liệu được xác nhận. Gói không chứa xác nhận này.
- Hệ quả: tiêu chí `split` của rubric (tiếp nối về thành viên **và tương tác**) không kiểm được đầy đủ từ gói, và `dissolve` phụ thuộc vào xác nhận của điều phối.

## 3. Phạm vi kết luận

Được nói:
- Mức đồng thuận giữa hai reviewer (raw agreement, Cohen's kappa, bảng nhầm lẫn 7×7 có `unresolved`) **trên 31 ca này**.
- Mức khớp giữa nhãn người (từng reviewer và sau phân xử) với nhãn tracker, theo từng stratum, như một **kiểm tra tính hợp lý cấu trúc** của quy tắc tracker.
- Những loại ca mà người và tracker lệch nhau có hệ thống (ví dụ nhóm rất nhỏ bị hấp thụ, ca không còn target).

Không được nói:
- **Không** ước lượng độ chính xác tổng thể hay tỷ lệ sự kiện của tracker. Mẫu phân tầng với số ca ngang nhau mỗi tầng không đại diện cho phân bố quần thể. Muốn suy ra quần thể thì phải gán trọng số theo `population_support`, và với 5 ca mỗi tầng thì sai số vẫn rất lớn.
- **Không** coi là ground truth xã hội. Nhãn chỉ mô tả cấu trúc quan sát một bước trong mạng reply.
- **Không** gọi là panel mới hoàn toàn độc lập. Không kiểm được trùng với 12 ca Tâm chấm trước đây (handoff 22/11). Nếu sau này tìm thấy trùng, phải liệt kê ca bị ảnh hưởng hoặc lấy mẫu lại.
- **Không** gọi là human validation thuần. Phiếu B có AI đề xuất nhãn cho cả 31 ca và reviewer giữ nguyên (xem provenance B). Phiếu A cần ghi mức hỗ trợ AI theo provenance của Phúc. Chạy script với `--ai-assisted` tương ứng để `summary.json` ghi đúng loại agreement.

Giới hạn thống kê: với n = 31, một ca thay đổi làm raw agreement đổi khoảng 3 điểm phần trăm. Kappa phải báo kèm khoảng tin cậy (bootstrap theo ca) hoặc ít nhất ghi rõ n. Nếu cả hai phiếu chỉ dùng một nhãn giống nhau, kappa không xác định và script ghi lý do thay vì trả số.

## 4. Quy trình sau khi khóa

1. Tâm xác nhận đã nhận đủ hai phiếu, đối chiếu SHA-256.
   - Phiếu B: `FA161DDBA298D1B914989895B593B4D12A39D24EDB3F0A035CCEBF9612882035` (khóa 2026-11-30 22:42:30 +07:00).
   - Phiếu A: `<sau khóa>`.
2. Chạy agreement chưa cần key:
   `python scripts/merge_label_review.py --cases reviewer/cases.json --first reviewer_a.csv --second reviewer_b.csv --ai-assisted reviewer_b [reviewer_a] --output artifacts/review/label-review-merge-001`
3. Gửi `disagreements.csv` (không có nhãn tracker) cho Tâm phân xử, lưu kết quả ở `adjudication.csv`.
4. Chạy lại với `--adjudication` và `--answer-key` vào thư mục mới, rồi điền bảng stratum ở mục 1.
