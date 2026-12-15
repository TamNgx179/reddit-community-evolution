# Kế hoạch và checklist review nhãn: Phúc–Đăng

**Ngày lập:** 20/11/2026 · **Căn cứ:** [LABEL_REVIEW.md](LABEL_REVIEW.md), [rubric v1.1](REVIEW-RUBRIC-V1.1.md), [cách chấm Phúc–Đăng](PHUC-DANG-CACH-CHAM.md), code `src/reddit_sna/reporting/label_review.py` trên `main`.

Phúc dựng gói ca mù bằng `review-labels`. Sau đó Phúc và Đăng chấm độc lập trên cùng bộ `case_id` và khóa phiếu riêng. Đăng chỉ ghép, tính đồng thuận và lập bảng nhầm lẫn với tracker **sau khi cả hai phiếu đã khóa**.

## Người liên quan

| Người | Việc |
|---|---|
| Phúc | Dựng đầu vào, chạy `review-labels`, kiểm tra gói, tách hai phiếu, chấm phiếu reviewer A |
| Đăng | Chấm phiếu reviewer B, viết hoặc chạy script ghép, tính agreement, lập confusion |
| Tâm | Điều phối. Giữ `coordinator/answer_key.json`, nhận và lưu hash hai phiếu đã khóa, ghi thời điểm nộp và mức độ tiếp xúc |
| Người phân xử | Cần chốt tên: Tâm, một người thứ ba, hoặc Phúc–Đăng cùng phân xử có biên bản |
| Anh | Nhận số liệu cuối để ghép báo cáo |

## Cổng chặn (không được vượt)

1. Chưa chốt nguồn, `--per-stratum`, `--seed` thì chưa chạy `review-labels`.
2. Gói chưa qua kiểm tra mù thì chưa gửi cho ai.
3. Chưa khóa **cả hai** phiếu thì chưa xem phiếu của người kia, chưa mở `answer_key.json`, chưa chạy script ghép trên dữ liệu thật.
4. Chưa phân xử xong thì chưa báo cáo tương quan người–tracker như kết quả chính.

## Bước 0 — Phúc và Đăng cùng chốt (trước khi chạy)

- [ ] **Nguồn đầu vào:** đường dẫn cụ thể của `--forecast-run`, `--graph-run`, `--detection-run`. Ba run phải cùng manifest, cohort và hash, nếu không lệnh sẽ báo lỗi.
- [ ] **Không trùng ca cũ:** bộ mới phải khác 66 ca (60 main + 6 pilot) của gói Midterm 2 `midterm2-reference-label-audit-20261031-003`, và khác 12 ca Tâm đã chấm. Chọn cohort hoặc tháng khác, hoặc lọc trùng sau khi sinh.
- [ ] **Số ca:** `--per-stratum N`. Strata gồm từng nhãn tracker và từng lý do unresolved, nên tổng số ca xấp xỉ N × số strata. Thử N nhỏ trước (khoảng 5) để ước lượng công chấm, vì một ca có thể rất lớn.
- [ ] **Seed:** một số cố định, ví dụ ngày chốt. Không chạy lại với seed khác khi đã xem ca.
- [ ] **Rubric:** dùng `frozen_v1.1` không thay đổi gì. Nếu cần sửa, ghi phiên bản mới trước khi chấm.
- [ ] **Người giữ answer key:** đề xuất Tâm giữ. Nếu Phúc giữ, Phúc ghi cam kết không mở trước khi khóa phiếu.
- [ ] **Người phân xử** và **cách khóa phiếu** (SHA-256 và gửi cho Tâm qua kênh nào).
- [ ] Ghi các quyết định trên vào một file `decisions.md` trong thư mục review (không commit nếu có dữ liệu nhạy cảm) và gửi cho Tâm.

### Đề xuất chốt Bước 0 (Đăng đề xuất 20/11/2026, chờ Phúc đồng ý)

| Mục | Đề xuất | Lý do |
|---|---|---|
| Nguồn | Chạy mới `week1` từ raw trên `main`: `python -m reddit_sna week1 --config configs/core.toml --run-id label-review-input-20261120`. Đầu vào của `review-labels` là `artifacts/core/label-review-input-20261120/forecast` (forecast) và `artifacts/core/label-review-input-20261120-input` (graph + detection). | `review-labels` cần run forecast/graph/detection đúng định dạng của pipeline `week1`. ZIP frozen Week 4 và snapshot coverage không có định dạng này. Đủ 15 corpus raw (3,2 GB) đã có trong `data/raw`. |
| Không trùng ca cũ | Cohort all15 năm 2015 (01–12/2015). Gói Midterm 2 lấy ca 10/2016–03/2017 nên không trùng. | Cần Tâm xác nhận 12 ca Tâm chấm thay Thanh không thuộc cohort 2015. Nếu có thì loại các ca trùng **trước** khi gửi gói. |
| Số ca | `--per-stratum 5` (mặc định trong doc). | Mỗi nhãn tracker và mỗi lý do unresolved là một stratum. Ước tính khoảng 40–60 ca. |
| Quy tắc giảm tải | Sau khi chạy, chỉ xem **số ca và dung lượng** `cases.json`, chưa mở nội dung. Nếu trên 60 ca hoặc `cases.json` trên 500 MB, chạy lại một lần với `--per-stratum 3` vào thư mục mới. Ghi lại cả hai lần chạy. | Quy tắc đặt trước khi xem ca nên không làm mất tính mù. |
| Seed | `20261120` | Theo quy ước seed là ngày chốt (gói Midterm 2 dùng `20261031`). |
| Rubric | `frozen_v1.1`, không sửa. | Đã dùng ở Midterm 2, nên hai đợt so được với nhau. |
| Người chạy `review-labels` | Phúc | Theo phân công. |
| Người giữ answer key | Tâm. Ngay sau khi chạy, Phúc chuyển thư mục `coordinator/` và `manifest.json` cho Tâm, xóa bản trên máy, ghi SHA-256. | Phúc vừa chạy vừa chấm, nên không giữ đáp án. |
| Người phân xử | Tâm, có biên bản lý do từng ca. | Giống vai trò ở Midterm 2. Tâm không phải reviewer A hay B của đợt này. |
| Cách khóa phiếu | `Get-FileHash -Algorithm SHA256 <phiếu>.csv`, gửi file và hash cho Tâm qua nhóm chat. Tâm ghi thời điểm nhận. Không sửa phiếu sau khi đã gửi. | Có bằng chứng thời gian và nội dung. |
| AI hỗ trợ | Ai có dùng thì khai báo trong `provenance.md` riêng, nộp kèm phiếu. | Báo cáo phân biệt được human với AI-assisted. |
| Mốc thời gian | 21/11 chốt Bước 0 · 22/11 Phúc gửi gói · 26/11 khóa hai phiếu · 28/11 agreement và phân xử xong · 29/11 bàn giao Anh. | Đề xuất, chỉnh theo lịch nhóm. |

## Checklist Phúc

### A. Dựng đầu vào và chạy

- [ ] `git checkout main && git pull`, ghi lại commit hash.
- [ ] Cài môi trường: `python -m pip install -e ".[graph,forecast]"`.
- [ ] Dựng hoặc chọn đúng ba run theo [RUNBOOK.md](RUNBOOK.md). Run mới dùng `python -m reddit_sna week1 --config configs/core.toml --run-id <id-mới>`. Nếu tái dùng run có sẵn, chép lại đường dẫn đã chốt ở Bước 0.
- [ ] Chạy (thư mục output phải mới và nằm dưới `artifacts/`):

```powershell
python -m reddit_sna review-labels --forecast-run <forecast> --graph-run <graph> --detection-run <detection> --output artifacts/review/label-review-<ngày>-001 --per-stratum <N> --seed <S>
```

- [ ] Lưu stdout, commit hash và lệnh đã chạy vào `decisions.md`.

### B. Kiểm tra gói xuất ra

- [ ] Có đủ `reviewer/cases.json`, `reviewer/annotations.csv`, `coordinator/answer_key.json`, `manifest.json`.
- [ ] **Có bằng chứng đồ thị:** mỗi ca trong `cases.json` có `focal_source = "source-0"`, `current_groups` không rỗng, có `source-0`, và có `next_overlapping_groups`. Một ca có target rỗng là hợp lệ, nghĩa là không có thành viên chung. Ghi lại các ca này.
- [ ] **Đã ẩn nhãn tracker:** các khóa của `cases.json` chỉ gồm `case_id, feature_month, label_month, focal_source, current_groups, next_overlapping_groups, evidence_scope`. Không có `label`, `reason`, `community_id`, prediction hay threshold.
- [ ] Token thành viên là hash, không có username thật. ID nhóm dạng `source-i` hoặc `target-i`, không có ID gốc.
- [ ] Số `case_id` trong `cases.json` và `answer_key.json` bằng nhau, không trùng.
- [ ] Ghi SHA-256 của `cases.json`, `annotations.csv`, `answer_key.json` và `manifest.json`.
- [ ] Bàn giao `answer_key.json` cho người giữ đã chốt và **không mở** nó.

### C. Tạo hai phiếu cùng `case_id`

`annotations.csv` gốc chứa cả dòng `reviewer_a` và `reviewer_b` trong một file. Giữ nguyên file gốc.

- [ ] Tạo `reviewer_a.csv` (chỉ dòng `reviewer_a`) và `reviewer_b.csv` (chỉ dòng `reviewer_b`). Cột giữ nguyên: `case_id, reviewer, human_label, confidence, rationale`.
- [ ] Kiểm tra: hai phiếu có cùng tập `case_id`, cùng thứ tự, mỗi phiếu không có ô `human_label` nào đã điền.
- [ ] Ghi SHA-256 của hai phiếu trống.
- [ ] Gửi Đăng **riêng**: `cases.json`, `reviewer_b.csv` và đường dẫn rubric. Không kèm `answer_key.json`, `manifest.json`, `reviewer_a.csv` hay bản gợi ý AI.

### D. Chấm và khóa phiếu A

- [ ] Chấm trên bản sao làm việc của `reviewer_a.csv`. Mỗi ca có `human_label` (stable, grow, shrink, merge, split, dissolve, unresolved), `confidence` (low, medium, high) và `rationale` dựa trên retention, kích thước và predecessor/successor.
- [ ] Nếu dùng AI hỗ trợ: khai báo trong file `provenance` riêng và tách gợi ý AI khỏi quyết định cuối.
- [ ] Kiểm tra không còn ô trống, rồi tính SHA-256.
- [ ] Gửi file và hash cho Tâm, ghi thời điểm nộp. Từ lúc này không sửa file đó nữa.

## Checklist Đăng

### A. Nhận gói

- [ ] Nhận `cases.json` và `reviewer_b.csv`. So SHA-256 với hash Phúc đã ghi.
- [ ] Giữ một bản gốc trống, chấm trên bản sao `reviewer_b-working.csv`.
- [ ] Không mở `answer_key.json`, `manifest.json`, phiếu A hay gợi ý AI của Phúc. Không thảo luận từng ca trước khi khóa.

### B. Chấm và khóa phiếu B

- [ ] Chấm đủ mọi ca theo rubric v1.1, gồm `human_label`, `confidence` và `rationale` cụ thể. Ca thiếu bằng chứng ghi `unresolved` kèm lý do.
- [ ] Khai báo nếu có dùng AI hỗ trợ.
- [ ] Kiểm tra không còn ô trống, nhãn nằm trong 7 nhãn và `case_id` không bị sửa.
- [ ] Tính SHA-256, gửi cho Tâm cùng file, ghi thời điểm nộp. Từ lúc này không sửa nữa.

### C. Script ghép (viết trước, chạy thật sau khi khóa)

Trên `main` chưa có script phù hợp. `study-agreement` chỉ đọc JSON của `study-review`, không đọc CSV của `review-labels`. Đề xuất viết `scripts/merge_label_review.py`:

- [ ] **Đầu vào:** `--cases cases.json --first reviewer_a.csv --second reviewer_b.csv --answer-key answer_key.json --output <thư-mục-mới>`, thêm `--adjudication adjudication.csv` (tùy chọn).
- [ ] **Kiểm tra khóa, dừng nếu lỗi:** `case_id` trùng trong một phiếu; thiếu hoặc thừa so với `cases.json`; nhãn trống hoặc ngoài 7 nhãn; `confidence` sai giá trị; cột `reviewer` không khớp phiếu.
- [ ] **Đồng thuận giữa hai người:** raw agreement, Cohen's kappa (báo *undefined* nếu marginal suy biến), bảng nhầm lẫn 7×7 có `unresolved`, danh sách ca bất đồng.
- [ ] **So với tracker:** nhãn tracker lấy từ `answer_key.json` (`label`, nếu trống thì coi là `unresolved` và giữ `reason`). Lập bảng nhầm lẫn người × tracker cho từng reviewer, và cho nhãn sau phân xử. Báo cả trên toàn bộ ca và trên tập eligible (tracker có nhãn).
- [ ] **Đầu ra:** `summary.json` (số ca, hash các đầu vào, các chỉ số), `confusion_reviewers.csv`, `confusion_vs_tracker_*.csv`, `disagreements.csv`. Không ghi đè file gốc. Thư mục output phải mới.
- [ ] **Test** với dữ liệu giả trong `tests/`: ca trùng, ca thiếu, nhãn lạ, kappa suy biến, một case bất đồng.
- [ ] Mở PR cho script, tách riêng với kết quả thật.

### D. Chạy trên dữ liệu thật (chỉ sau khi cả hai phiếu đã khóa)

- [ ] Xác nhận với Tâm rằng đã nhận đủ hai phiếu, kiểm tra SHA-256 khớp với hash đã nộp.
- [ ] Nhận `answer_key.json` từ người giữ.
- [ ] Chạy script. Nếu kiểm tra khóa lỗi thì dừng và báo, không tự sửa phiếu.
- [ ] Gửi `disagreements.csv` cho người phân xử. Lưu kết quả phân xử ở `adjudication.csv` riêng, không sửa phiếu gốc.
- [ ] Chạy lại với `--adjudication` để có bảng sau phân xử so với tracker.
- [ ] Viết báo cáo ngắn cho Anh: số ca theo stratum, số ca thiếu, số ca bất đồng, số ca `unresolved`, phân bố confidence, raw agreement, kappa, các bảng nhầm lẫn. Nêu rõ đây là kiểm tra tính hợp lý cấu trúc, không phải ground truth xã hội, và nếu có AI hỗ trợ thì không gọi là human validation thuần.

## Thứ tự thực hiện

1. Phúc + Đăng: Bước 0, chốt và ghi `decisions.md`.
2. Phúc: A → B → C, gửi gói cho Đăng.
3. Song song: Phúc chấm phiếu A, Đăng chấm phiếu B. Trong lúc này Đăng có thể viết script ghép và test trên dữ liệu giả.
4. Cả hai khóa phiếu và nộp hash cho Tâm.
5. Đăng: chạy script, gửi bất đồng cho người phân xử, chạy lại sau phân xử, bàn giao cho Anh.

## Câu hỏi còn mở

- Ba run đầu vào cụ thể là gì, và cách loại các ca đã chấm ở Midterm 2?
- Ai giữ answer key, ai phân xử?
- Hạn khóa phiếu và hạn bàn giao cho Anh?
