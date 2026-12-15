# Guide bàn giao tracker Đăng cho Phúc

Tài liệu này hướng dẫn Phúc chạy tracker/evaluator của Đăng trên handoff,
đọc các artifact kết quả và ghép chúng vào notebook demo chung.

Phần pull request do Đăng thực hiện riêng, không nằm trong guide này.

## 1. Phạm vi bàn giao

Các module chính:

- [`membership.py`](../src/reddit_sna/tracking/membership.py): đọc membership,
  hỗ trợ một file chứa nhiều tháng và gom nhóm theo tháng.
- [`jaccard.py`](../src/reddit_sna/tracking/jaccard.py): Jaccard linking và
  gán sáu loại event.
- [`tracking.py`](../src/reddit_sna/evaluation/tracking.py): đánh giá event,
  mapping truth-detector và projection event.
- [`tracking_outputs.py`](../src/reddit_sna/reporting/tracking_outputs.py):
  chạy toàn bộ split và ghi artifact CSV/JSON.

Báo cáo kết quả:

- `DANG-WEEK1.md` _(không có trên `main`)_

Test:

- [`test_jaccard_tracking.py`](../tests/unit/test_jaccard_tracking.py)

## 2. Cấu hình tracker/evaluator đã khóa

Các quy tắc này được khóa trước khi mở evaluation:

```text
Jaccard threshold: >= 0.30
Size tolerance: +/-10%
Detector seed: 0
Mapping: greedy one-to-one tại tháng nguồn
```

Event precedence:

1. Successor được quan sát nhưng không có target đạt ngưỡng: `dissolve`.
2. Một source có nhiều target: `split`.
3. Một target nhận nhiều source: `merge`.
4. Một source có đúng một target: phân loại `grow`, `shrink` hoặc `stable`
   theo thay đổi kích thước.

Quy tắc kích thước:

```text
target_size / source_size > 1.10: grow
target_size / source_size < 0.90: shrink
0.90 <= target_size / source_size <= 1.10: stable
```

Các nhãn event cố định:

```text
stable, grow, shrink, merge, split, dissolve
```

`__unmatched__` chỉ là nhãn evaluator cho detector source không mapping được,
không phải event thứ bảy của tracker.

## 3. Cài môi trường và chạy test

Chạy tại root repository:

```powershell
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e '.[graph,notebook]'
```

Chạy unit test:

```powershell
& .\.venv\Scripts\python.exe -m unittest tests.unit.test_jaccard_tracking -v
```

Kết quả mong đợi:

```text
Ran 11 tests
OK
```

Test bao phủ sáu event, membership nhiều tháng, ngưỡng và các trường hợp
successor không quan sát, missing prediction, extra prediction, greedy mapping
và many-to-many diagnostics.

## 4. Kiểm tra handoff input

Giải nén ZIP handoff vào một thư mục riêng. Ví dụ:

```text
D:\Năm 4 Kì 1\IS_MXH\phuc-dang-week1
```

Thư mục này phải chứa:

```text
runs\development\
runs\evaluation\
```

Không sửa các file trong `runs\` của Phúc. Consumer của Phúc đã được chạy thành
công với:

```text
development:
  manifest SHA-256 = 34364c98519e394af8541b9093a78899469239856f583d01608ec8848ade4e8e
  datasets = 18
  snapshots = 36
  snapshot_detector_runs = 108

evaluation:
  manifest SHA-256 = e305a6a0fe4d0068e50159f9078fe893de266d10d13ca9d5b18bd46df4aae16c
  datasets = 18
  snapshots = 36
  snapshot_detector_runs = 108
```

## 5. Chạy tracker trên development và evaluation

Đặt đường dẫn handoff và thư mục output:

```powershell
$env:HANDOFF_ROOT = 'D:\Năm 4 Kì 1\IS_MXH\phuc-dang-week1'
$env:OUTPUT_ROOT = (Resolve-Path .\artifacts\detection-tracking).Path
```

Dùng `HANDOFF_ROOT` giúp tránh lỗi khi đường dẫn Windows có ký tự Unicode.
Chạy đoạn sau từ root repository:

```powershell
@'
import os
from pathlib import Path

from reddit_sna.reporting.tracking_outputs import run_split

handoff_root = Path(os.environ["HANDOFF_ROOT"])
output_root = Path(os.environ["OUTPUT_ROOT"])

run_split(
    handoff_root,
    output_root,
    run_id="phuc-dang-notebook-development-001",
    split="development",
    source_run="phuc-005-t05-development-001",
    input_manifest_sha256="34364c98519e394af8541b9093a78899469239856f583d01608ec8848ade4e8e",
)

run_split(
    handoff_root,
    output_root,
    run_id="phuc-dang-notebook-evaluation-001",
    split="evaluation",
    source_run="phuc-005-t06-evaluation-001",
    input_manifest_sha256="e305a6a0fe4d0068e50159f9078fe893de266d10d13ca9d5b18bd46df4aae16c",
)
'@ | & .\.venv\Scripts\python.exe -
```

Mỗi `run_id` phải chưa tồn tại. Nếu output đã tồn tại, đổi sang run ID mới;
không ghi đè artifact cũ.

Nếu chỉ cần ghép notebook từ kết quả đã có, dùng trực tiếp:

```text
artifacts\detection-tracking\dang-week1-development-001\
artifacts\detection-tracking\dang-week1-evaluation-001\
```

## 6. Cấu trúc output cho notebook

Mỗi artifact có layout:

```text
<run-id>\
  metadata.json
  manifest.json
  datasets\
    <dataset-id>\
      truth_tracking\
      detector_tracking\
```

Trong mỗi dataset:

```text
truth_tracking\
  events.csv
  links.csv
  event_predictions.csv
  metrics.csv
  confusion_matrix.csv
  diagnostics.json

detector_tracking\
  events.csv
  links.csv
  source_mapping.csv
  event_predictions.csv
  metrics.csv
  confusion_matrix.csv
  diagnostics.json
  mapping_diagnostics.json
```

Ý nghĩa các file:

| File | Nội dung |
|---|---|
| `events.csv` | Event tracker theo source community |
| `links.csv` | Các cặp source-target đạt Jaccard threshold |
| `event_predictions.csv` | Truth event, predicted event và status từng source |
| `metrics.csv` | Precision, recall, F1, support từng nhãn và macro-F1 |
| `confusion_matrix.csv` | Truth `6x6`; detector `6x7`, cột cuối `__unmatched__` |
| `diagnostics.json` | Support, matched coverage, unmatched truth và extra prediction |
| `source_mapping.csv` | Greedy mapping truth-detector ở tháng nguồn |
| `mapping_diagnostics.json` | Truth unmatched, detector extra và missing detector events |
| `metadata.json` | Run ID, split, source run, input manifest hash và summary |
| `manifest.json` | SHA-256 các file trong artifact |

## 7. File kết quả cần gửi hoặc cung cấp cho Phúc

Source code và test sẽ có sẵn trên GitHub sau khi nhánh/PR được cập nhật.
Không cần gửi riêng các file `.py`. Hai thư mục artifact là dữ liệu kết quả
được gửi riêng cho Phúc vì có thể bị Git ignore hoặc có kích thước lớn.

### Source code trên GitHub

- [`src/reddit_sna/tracking/membership.py`](../src/reddit_sna/tracking/membership.py)
- [`src/reddit_sna/tracking/jaccard.py`](../src/reddit_sna/tracking/jaccard.py)
- [`src/reddit_sna/evaluation/tracking.py`](../src/reddit_sna/evaluation/tracking.py)
- [`src/reddit_sna/reporting/tracking_outputs.py`](../src/reddit_sna/reporting/tracking_outputs.py)

### Test và tài liệu trên GitHub

- [`tests/unit/test_jaccard_tracking.py`](../tests/unit/test_jaccard_tracking.py)
- `DANG-WEEK1.md` _(không có trên `main`)_
- [`docs/DANG_TRACKER_GUIDE.md`](./DANG_TRACKER_GUIDE.md)

### Artifact development gửi riêng

- `artifacts/detection-tracking/dang-week1-development-001` _(chỉ lưu local, không commit)_
- `metadata.json`
- `manifest.json`
- `tracker-config.json`
- `datasets/<dataset-id>/truth_tracking/`
- `datasets/<dataset-id>/detector_tracking/`

### Artifact evaluation gửi riêng

- `artifacts/detection-tracking/dang-week1-evaluation-001` _(chỉ lưu local, không commit)_
- `metadata.json`
- `manifest.json`
- `datasets/<dataset-id>/truth_tracking/`
- `datasets/<dataset-id>/detector_tracking/`

Gửi nguyên hai thư mục artifact, không chỉ gửi một vài file con. Giữ lại
`metadata.json`, `manifest.json` và `tracker-config.json` của development để
Phúc đối chiếu run ID, source run, input manifest hash và SHA-256 output.

## 8. Cách ghép vào notebook

Đường A dùng output `truth_tracking` để trình bày tracker trên truth:

```python
from pathlib import Path
import csv

run = Path("artifacts/detection-tracking/dang-week1-development-001")
dataset = run / "datasets" / "dev-grow-easy-g11"

with (dataset / "truth_tracking" / "events.csv").open(
    encoding="utf-8", newline=""
) as handle:
    truth_events = list(csv.DictReader(handle))

with (dataset / "truth_tracking" / "metrics.csv").open(
    encoding="utf-8", newline=""
) as handle:
    truth_metrics = list(csv.DictReader(handle))
```

Đường B dùng theo thứ tự:

```text
detector_tracking/source_mapping.csv
    -> detector_tracking/event_predictions.csv
    -> detector_tracking/metrics.csv
    -> detector_tracking/confusion_matrix.csv
    -> detector_tracking/mapping_diagnostics.json
```

Notebook nên hiển thị ít nhất:

1. Một case dễ, ví dụ `dev-grow-easy-g11`.
2. Một case khó, ví dụ `dev-merge-easy-g11` hoặc `dev-split-easy-g11`.
3. Event/link output của tracker.
4. Mapping detector-truth.
5. Macro-F1, matched coverage, unmatched truth và extra detector.
6. Một giới hạn hoặc diagnostic, không chỉ hiển thị case thành công.

Không dùng truth membership để sửa detector membership hoặc thay đổi event
assignment. Truth chỉ được dùng ở evaluator để mapping và chấm điểm.

## 9. Kết quả đã xác nhận

```text
Development: 18/18 datasets hoàn tất
Evaluation: 18/18 datasets hoàn tất
Truth tracker khớp events/links: 18/18 ở mỗi split
Matched coverage: 1.0 ở cả hai split
Unmatched truth: 0 ở cả hai split
Extra detector communities: 3 development, 6 evaluation
Detector macro-F1 development: 0.2561728395061728
Detector macro-F1 evaluation: 0.2175925925925926
```

Evaluation được mở sau khi tracker/evaluator đã khóa cấu hình. Không điều chỉnh
threshold, precedence hoặc detector seed dựa trên kết quả evaluation.

## 10. Checklist trước khi ghép demo

- [ ] Phúc đã chạy unit test và nhận `11 tests OK`.
- [ ] Phúc đã xác nhận đúng source run và input manifest SHA.
- [ ] Notebook đọc artifact mới, không sửa source run handoff.
- [ ] Notebook giữ riêng đường A và đường B.
- [ ] Notebook sử dụng detector seed `0`.
- [ ] Notebook hiển thị ít nhất một case khó hoặc diagnostic.
- [ ] Notebook ghi rõ `__unmatched__` là trạng thái evaluator.
- [ ] Notebook trích dẫn run ID, dataset ID và file output tương ứng.
- [ ] Kết quả notebook khớp metadata/manifest của artifact.
