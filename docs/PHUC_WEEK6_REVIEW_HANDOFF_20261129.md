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

## Cách kiểm tra đã chạy

```powershell
$env:PYTHONPATH = 'src'
python -m unittest `
  tests.unit.test_label_review_agreement `
  tests.unit.test_review_draft `
  tests.unit.test_confirmation
```

Kết quả hiện tại: **20/20 PASS**.

## Ranh giới chưa chạy

Không chạy merger trên phiếu thật trong bước này. Theo protocol, cần chờ:

1. Phúc và Đăng gửi hash của hai phiếu đã khóa.
2. Tâm xác nhận đã nhận và lưu nguyên bản hai phiếu.
3. Tâm mở answer key sau mốc khóa.

Ngoài ra, reviewer B hiện được khai báo là AI-assisted/automated; nếu reviewer
A cũng dùng AI thì kết quả phải được gọi là đối chiếu AI-assisted/technical,
không phải human agreement không hỗ trợ.
