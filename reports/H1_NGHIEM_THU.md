# Nghiệm thu H1 – Ablation (lần chạy 20261109)

Ngày: 11/11/2026

## Kết luận

H1 không được ủng hộ theo hướng đã dự đoán. Giữ HeTCo v4 làm mô hình chính, v5 (ngưỡng 0.3) chỉ báo cáo như ablation.

- Macro-F1 cửa sổ chính tăng +0.0133 (0.3976 → 0.4109), nhưng khoảng tin cậy [-0.004, 0.028] chứa 0.
- Cơ chế H1 không xảy ra: số sự kiện bị bỏ sót tăng từ 18 lên 22 mỗi seed, recall tier-1 ở tầng chồng lấn giảm từ 0.651 xuống 0.508.
- Mức tăng đến từ việc giảm báo nhầm sự kiện (46.7 → 26.0), không phải từ việc bắt thêm sự kiện.

Phạm vi: pilot HeTCo năm 2015, 571 mẫu cửa sổ chính mỗi seed. Đây không phải bản tham chiếu đầy đủ của nhóm (`hier_lr_dynamic`, 1,269 mẫu); hai bên không so sánh trực tiếp được.

## Lần chạy và kiểm chứng

Nghiệm thu dùng chính lần chạy Thanh đã lưu ngày 9/11/2026, không chạy lại. Bộ kiểm chứng trả về `status: verified`.

| Mục | Giá trị |
| --- | --- |
| Thư mục lần chạy | `artifacts/hetco/thanh-h1-reproduction-20261109` |
| Commit giao nộp | `30868bf` |
| Số fit | 90/90 (27 chọn ngưỡng + 63 đánh giá), khóa trước khi fit |
| Thời gian chạy | 275.59 giây |
| Dòng dự đoán đã kiểm | 27,954; khớp 100% lần chạy H1 trước (`hetco-v5-001`) |
| Dự đoán khớp bản lưu trữ cũ | 9,318/9,318 |
| Chênh lệch xác suất dissolve lớn nhất | 0 |
| Ngưỡng được chọn | attention = 0.3; mean pooling = argmax; LR cộng đồng = argmax |
| Snapshot mã nguồn | Đã kiểm hash |
| SHA-256 khai báo | `8f246dab9caee3557ba11ce9854af9294dc50bfa85261f3736618ad9935760f7` |
| Tests | 21/21 pass, gồm cả integration test |

Giới hạn: đây là dữ liệu phát triển đã xem trước, không phải xác nhận trên dữ liệu chưa thấy. Các seed là dự đoán lặp lại trên cùng cộng đồng, không độc lập.

## Kết quả ablation

Chỉ attention đổi ngưỡng (v5 = 0.3). Hai họ còn lại chọn lại argmax nên kết quả trùng hệt.

| Mô hình / quy tắc | Macro-F1 chính | Macro-F1 rolling | Bỏ sót sự kiện (TB/seed) | Báo nhầm sự kiện (TB/seed) | Sai loại sự kiện (TB/seed) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Attention, v4 argmax (chính) | 0.3976 | 0.3924 | 18.0 | 46.7 | 10.3 |
| Attention, v5 ngưỡng 0.3 | 0.4109 | 0.3967 | 22.0 | 26.0 | 7.0 |
| Mean pooling, argmax | 0.3490 | 0.3750 | 23.3 | 41.7 | 7.7 |
| Mean pooling, rule được chọn = argmax | 0.3490 | 0.3750 | 23.3 | 41.7 | 7.7 |
| LR cộng đồng phân cấp, argmax | 0.3974 | 0.3812 | 23.0 | 25.0 | 8.0 |
| Cùng LR, rule được chọn = argmax | 0.3974 | 0.3812 | 23.0 | 25.0 | 8.0 |

Cột lỗi là của cửa sổ chính (571 mẫu/seed, seed 42–44). Nguồn: [ablation.csv](tables/h1-ablation-20261109/ablation.csv).

## Chênh lệch v5 − v4 (attention)

Cả hai khoảng tin cậy đều chứa 0, nên mức tăng chưa đủ bằng chứng.

| Cửa sổ | Δ Macro-F1 | Khoảng tin cậy đã lưu | Kiểu bootstrap |
| --- | ---: | --- | --- |
| Chính | +0.0133 | [-0.004, 0.028] | Theo cộng đồng (thăm dò) |
| Rolling | +0.0043 | [-0.014, 0.013] | Theo khối tháng |

Mean pooling và LR cộng đồng có Δ = 0 ở cả hai cửa sổ. Rolling (7–9/2015) trùng thời gian chọn ngưỡng nên chỉ mang tính mô tả và thiên lạc quan. Nguồn: [contrasts.csv](tables/h1-ablation-20261109/contrasts.csv), [saved-intervals.json](tables/h1-ablation-20261109/saved-intervals.json).

![So sánh](figures/h1-ablation-20261109/comparison.png)

![Lỗi tier-1](figures/h1-ablation-20261109/tier1-errors.png)

## Checklist nghiệm thu

| Hạng mục | Bằng chứng | Trạng thái |
| --- | --- | --- |
| Một giả thuyết và một phiên bản đề xuất | Khai báo H1 trong `configs/hetco_threshold.toml`; v4 chính, v5 ablation | Xong |
| Khóa cấu hình và ngân sách trước khi fit | `frozen-protocol.json`, snapshot mã nguồn, 90 bản ghi fit | Xong |
| Chính và ablation dùng chung khóa, đặc trưng, scaler, seed | Xác suất ghép cặp từ cùng mô hình; kiểm replay theo khóa | Xong |
| Mã cài đặt và tests | 21 tests pass | Xong |
| Dự đoán và bảng ablation ghép cặp | 27,954 dòng; bảng tổng, theo lớp, theo tầng, contrast | Xong |
| Giữ bằng chứng bất lợi, dừng thêm mô hình | H1 bị bác bỏ; giữ các lần chạy cũ; không thêm biến thể | Xong |

Review nhãn bởi người độc lập thuộc quy trình riêng của nhóm, không nằm trong đợt này.

## Tái lập

Kiểm lại lần chạy đã lưu mà không fit lại (chạy từ gốc repo, xuất ra thư mục mới):

```powershell
.venv/Scripts/python.exe scripts/verify_h1_delivery.py --run artifacts/hetco/thanh-h1-reproduction-20261109 --compare-run artifacts/hetco/hetco-v5-001 --output artifacts/diagnostics/thanh-h1-new
```

File đi kèm:

- Báo cáo đầy đủ: [H1_ABLATION_REPORT.md](H1_ABLATION_REPORT.md)
- Bảng: [tables/h1-ablation-20261109/](tables/h1-ablation-20261109/)
- Hình: [figures/h1-ablation-20261109/](figures/h1-ablation-20261109/)
- Notebook: [08_h1_ablation.ipynb](../notebooks/core/08_h1_ablation.ipynb)
- Gói bàn giao: `artifacts/handoff/h1-midterm2-20261109.zip` (kèm `.sha256`)
