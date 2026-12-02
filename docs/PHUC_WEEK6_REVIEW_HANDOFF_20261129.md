# Phúc — Tuần 6 review handoff

## Đã hoàn thiện trong nhánh này

- `src/reddit_sna/reporting/label_review_agreement.py`: validator và merger cho
  hai CSV reviewer.
- `scripts/merge_label_review.py`: lệnh chạy từ command line.
- `tests/unit/test_label_review_agreement.py`: fixture và test cho case trùng,
  case thiếu, nhãn/confidence trống hoặc sai, hash sai, kappa không xác định,
  `unresolved` và đối chiếu tracker.
- `docs/LABEL_REVIEW.md`: ghi `frozen_v1.1` là rubric áp dụng và thêm lệnh
  ghép CSV.
- `scripts/generate_phuc_ai_assisted_reviewer_a.py`: tạo bản nháp A bảo thủ từ
  evidence mù, có provenance và checksum; bản nháp không phải phiếu đã khóa.

## Cách kiểm tra đã chạy

```powershell
$env:PYTHONPATH = 'src'
python -m unittest `
  tests.unit.test_label_review_agreement `
  tests.unit.test_review_draft `
  tests.unit.test_confirmation
```

Kết quả hiện tại: **20/20 PASS**.

## Bản nháp A đã tạo

Bản nháp local nằm ở
`artifacts/review/phuc-week6-ai-assisted-reviewer-a-20261129-001/` và bản CSV
tiện mở nằm trong Downloads. Có 31 dòng, gồm 12 `merge` và 19 `unresolved`.
SHA-256 của CSV là:

`934aa0c9614639da38c365a271deda34d344dfa96f524a899816bf0f7fa7c016`

Đây là **AI-assisted draft**, chưa có human judgment nào được tuyên bố. Phúc
phải đọc từng dòng, sửa nếu cần và ghi thời điểm gửi thật trước khi khóa.

Đính chính 02/12: Trước khi tạo nháp A, trợ lý đã đọc phân bố nhãn B và một số
quyết định cụ thể trong provenance của ZIP B cũ. Vì vậy không tuyên bố A được
chấm mù độc lập với B. File provenance gốc của bản nháp ghi chưa chính xác; giữ
nguyên bản đó và cung cấp thêm bản đính chính riêng. Generator đã dùng các
ngưỡng heuristic do AI chọn, không phải ngưỡng được rubric v1.1 phê duyệt; cần
người chấm rà từng ca, đặc biệt các nhãn merge. Tóm tắt không chứng minh 31 ca
đều được con người chấp nhận.

## Ranh giới chưa chạy

Không chạy merger trên phiếu thật trong bước này. Theo protocol, cần chờ:

1. Phúc và Đăng gửi hash của hai phiếu đã khóa.
2. Tâm xác nhận đã nhận và lưu nguyên bản hai phiếu.
3. Tâm mở answer key sau mốc khóa.

Ngoài ra, reviewer B hiện được khai báo là AI-assisted/automated; nếu reviewer
A cũng dùng AI thì kết quả phải được gọi là đối chiếu AI-assisted/technical,
không phải human agreement không hỗ trợ.
