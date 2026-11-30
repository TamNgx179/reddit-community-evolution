# Đặc tả quy tắc lịch sử `history_conditional_lr_v1`

Người thực hiện: Thanh. Protocol khóa: [history-rule-recheck-20261130-v1.json](../configs/history-rule-recheck-20261130-v1.json), SHA-256 `d951a789bd3e510f1b87968b1d9a852d4e51b2276c9272c5a4f42a2f23d39611`, commit khóa `5796626`.

Tài liệu này cụ thể hóa quy tắc đã khóa thành cột dữ liệu, điều kiện và trạng thái. Nó **không** đổi quy tắc, không thêm ngưỡng và không dùng kết quả để chỉnh sửa.

## 1. Cột dữ liệu được phép đọc

Bộ định tuyến chỉ đọc các cột sau trong `features.csv` của tháng t. Mọi cột khác, như nhãn, `y_true`, trạng thái nhãn hay xác suất, đều bị loại trước khi định tuyến (`ROUTING_COLUMNS` trong [history_rule.py](../src/reddit_sna/evaluation/history_rule.py)).

| Cột | Vai trò | Ý nghĩa trong code |
|---|---|---|
| `cohort`, `reference_id`, `feature_month`, `community_id`, `label_month`, `label_reference_id` | Khóa mẫu | `community_id` một mình không bao giờ là khóa |
| `context_history_missing` | **Cổng duy nhất quyết định nhánh** | `features/activity.py`: bằng 0 khi tập thành viên cố định C_t có ít nhất một bản ghi ở **cả** t và t−1; bằng 1 khi tổng bản ghi ở t hoặc t−1 bằng 0 |
| `history_missing`, `predecessor_count` | Chỉ để mô tả (dòng dõi) | `features/history.py`: `history_missing = 1` khi GED không chấp nhận tiền nhiệm nào, lúc đó `predecessor_count = 0` |
| `available_through_month` | Kiểm tra thời điểm | Nếu có thì phải bằng `feature_month`, tức cổng có sẵn tại t |

## 2. Ba trạng thái và nhánh mô hình

| Trạng thái | Điều kiện | Nhánh |
|---|---|---|
| `history_available`: có lịch sử hoạt động | `context_history_missing == 0` | **LR đầy đủ** `hier_lr_dynamic` (37 đặc trưng) |
| `history_zero`: lịch sử hoạt động bằng 0 | `context_history_missing == 1` | **LR bỏ nhóm D** `A_no_dynamics_matched` (28 đặc trưng) |
| `history_data_missing`: thiếu dữ liệu lịch sử | Cổng rỗng, null, NaN, khác 0/1 hoặc khóa trùng | **Dừng chạy**, không gán mô hình nào |

Với mỗi mẫu và mỗi seed (42, 43, 44), quy tắc chép nguyên vector sáu xác suất và `y_pred` từ mô hình của nhánh. Quy tắc không fit lại, không trộn xác suất và không chọn mô hình theo nhãn thật.

### Ánh xạ sang ba tình huống trong bảng phân công

Bảng phân công nêu ba tình huống: cộng đồng mới, có tiền nhiệm nhưng lịch sử bằng 0, và thiếu dữ liệu lịch sử (`history_missing`). Theo code và protocol, ba tình huống này được xử lý như sau:

| Tình huống | Cột kiểm tra | Nhánh |
|---|---|---|
| Cộng đồng mới, không có tiền nhiệm | `history_missing == 1`, `predecessor_count == 0` | **Không tự quyết định nhánh.** Nếu `context_history_missing == 0` thì đi LR đầy đủ, nếu bằng 1 thì đi LR bỏ D |
| Có tiền nhiệm nhưng lịch sử bằng 0 | `history_missing == 0` và `context_history_missing == 1` | LR bỏ D |
| Thiếu dữ liệu lịch sử | Cổng `context_history_missing` không hợp lệ | Dừng chạy |

Có một bẫy về tên cột. Trong code, cột tên `history_missing` có nghĩa là "không có tiền nhiệm GED", không có nghĩa là "thiếu dữ liệu". Protocol cấm định tuyến theo `history_missing`, theo `previous_reply_missing` và theo số tiền nhiệm. Một cộng đồng mới vẫn có thể có lịch sử hoạt động của thành viên. Vì vậy "thiếu dữ liệu" ở đây được định nghĩa là cổng bị thiếu hoặc không hợp lệ, và khi đó chương trình dừng thay vì đổi giá trị thành 0.

Các trường hợp sau cũng làm dừng chạy: `history_missing` không khớp với `predecessor_count`; `label_month` khác `feature_month + 1`; khóa mẫu bị trùng hoặc thiếu; thiếu một trong hai mô hình nguồn cho bất kỳ khóa/seed nào; dự đoán có khóa không định tuyến được; vector xác suất không gồm sáu số hữu hạn.

## 3. Script và test

- Module: [history_rule.py](../src/reddit_sna/evaluation/history_rule.py).
- CLI: [run_history_rule.py](../scripts/run_history_rule.py).
  - `count` chỉ đọc `features.csv` và `protocol.json`, rồi kiểm tra hash protocol.
  - `apply` bắt buộc có `--acknowledge-protocol-sha256` khớp với hash đã khóa.
- Test: [test_history_rule.py](../tests/unit/test_history_rule.py) gồm 14 test, chỉ chạy trên fixture giả lập:
  - ánh xạ giá trị cổng sang ba trạng thái;
  - định tuyến theo cổng, không theo dòng dõi;
  - dừng khi đầu vào hỏng;
  - **đổi dữ liệu tháng t+1 không đổi nhánh**, gồm hai test:
    - đổi nhãn, `y_true`, trạng thái và thêm hàng tháng t+1 có cổng đảo ngược;
    - chèn bản ghi tháng t+1 vào SQLite rồi tính lại `activity_features`;
  - chép đúng vector từ mô hình nguồn, nhãn thật không ảnh hưởng việc chọn nhánh;
  - gói giả có protocol bị sửa thì dừng; xác nhận hash sai thì dừng.

```powershell
& .\.venv\Scripts\python.exe -m unittest tests.unit.test_history_rule -v
python scripts/run_history_rule.py count --package <extracted-package> --output <new-dir>
```

## 4. Số ca theo trạng thái trên cohort thật

Bước này chỉ đọc `features.csv` của hai cohort trong gói bàn giao. Không mở nhãn, trạng thái nhãn hay dự đoán (`labels_read: false`, `predictions_read: false`). Kết quả nằm tại [state_counts.csv](../reports/tables/history-rule-state-counts-20261130/state_counts.csv) và [state_counts.json](../reports/tables/history-rule-state-counts-20261130/state_counts.json).

| Cohort | Có lịch sử → LR đầy đủ | Lịch sử bằng 0 → LR bỏ D | Thiếu dữ liệu → dừng | Tổng |
|---|---:|---:|---:|---:|
| `college-admissions-001` | 578 (544 mới + 34 có tiền nhiệm) | 265 (265 mới + 0 có tiền nhiệm) | 0 | 843 |
| `hockey-community-001` | 608 (564 mới + 44 có tiền nhiệm) | 306 (306 mới + 0 có tiền nhiệm) | 0 | 914 |

Tổng theo cổng khớp đúng `history_gate_counts` trong protocol (578/265 và 608/306). Không có ca nào thiếu cổng. Tình huống "có tiền nhiệm nhưng lịch sử bằng 0" có 0 ca ở cả hai cohort: mọi ca lịch sử bằng 0 đều là cộng đồng mới.

## 5. Trạng thái

- Đặc tả, script, test và bảng đếm: xong.
- Chưa chạy `apply` trên dự đoán thật và chưa xem kết quả của quy tắc. Bước đó cần Thanh xác nhận hash protocol bằng `--acknowledge-protocol-sha256`, sau đó Anh chạy evaluator khóa trên `predictions_with_rule.csv` vào một thư mục mới.
