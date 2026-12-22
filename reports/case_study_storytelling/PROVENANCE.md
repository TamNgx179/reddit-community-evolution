# Provenance — Storytelling case figures

## Cách tính

Các số liệu trong ba hình được tính bằng script riêng theo định nghĩa
`src/reddit_sna/visualization/frames.py`. Với c1 và c11, các trường
`old_members_still_observed` và `retained_internal_edges` chưa được đối chiếu
với Atlas ở tháng t+1 vì Atlas export đang có chỉ ghi nhận tháng t và
`loaded_range_boundary`. Với c20, các số đếm lineage nêu dưới đây khớp JSON
export từ Community Atlas theo các trường trong `frames.py`.

Các hình sử dụng số đếm từ snapshot Release v1.
Biểu đồ không phải ảnh chụp layout Atlas.

## ZIP source và SHA-256

| ZIP | SHA-256 |
|---|---|
| college-2016.zip | `ab8fae238b64d7468016683cc454f6ebd9c0209960fe4ced2707966a7a1dc923` |
| college-2017.zip | `f3f0268a1f5aa767ffc31b1213407cb75515c908d53b0602e243e89122f17400` |
| hockey-2016.zip | `83a651059a22225b977286576f371367bcc260d778793082d1a0c5b6ef940ddf` |
| hockey-2017.zip | `de95890e83060896fe02809da502b7af55216085f7b242129eb7782d839c6360` |
| hockey-2018.zip | `77de050baebdb606731091745adb6f0113f929cae9b8e1e507c58a4a94fe5261` |

Các SHA-256 trên đã được xác minh khớp `catalog.json` và
`CATALOG_SHA256SUMS.txt` của tag `community-explorer-data-v1` (kiểm
2026-12-22). Giá trị `f268a6abc182fc5543c3d2f9689322310b0c7fc5444d4aa62775786b850c148a`
là `bundle_id` của archive Hockey 2018, **không phải SHA-256 của ZIP**.

## Case mapping

| Case | Cohort | Period |
|---|---|---|
| College c1 | college-admissions-001 | 2016-12 → 2017-01 |
| Hockey c11 | hockey-community-001 | 2016-12 → 2017-01 |
| Hockey c20 | hockey-community-001 | 2018-01 → 2018-02 |

## JSON export và ảnh UI

| Case | Tên file JSON export | Ngày xuất | Tên file ảnh UI |
|---|---|---|---|
| College c1 | evidence-college-2016-12-c1 | 2026-12-22 | c1_college_2016-12_ui.png |
| Hockey c11 | evidence-hockey-2016-12-c11 | 2026-12-22 | c11_hockey_2016-12_ui.png |
| Hockey c20 | evidence-hockey-2018-01-c20 | 2026-12-22 | c20_hockey_2018-01_ui.png |

## Atlas exports

`bundle_id` dưới đây là định danh bundle trong JSON export, **KHÔNG phải
SHA-256 của ZIP**. SHA-256 ZIP đã được xác minh ở mục “ZIP source và SHA-256”.
Tên file export và ngày xuất chưa được cung cấp nên giữ placeholder.

| Case | Cohort | Tháng | File export | Ngày xuất | bundle_id (rút gọn) | community.key | size | full_counts (nodes / edges) | display_counts (nodes / edges) | status |
|---|---|---|---|---|---|---:|---:|---|---|---|
| College c1 | college | 2016-12 | [ ] CẦN: tên file export | [ ] CẦN: ngày xuất | `1b12b197…5140` | `prospective-ideological-v1:a3706b412806cd2fc59bcbb10880b648cfe9151d7977b87cd8265ac1c53c1340`, `2016-12`, `c1` | 242 | 2.878 / 12.756 | 242 / 536 | `loaded_range_boundary` |
| Hockey c11 | hockey | 2016-12 | [ ] CẦN: tên file export | [ ] CẦN: ngày xuất | `91af2379…fbd8` | `prospective-ideological-v1:489310f897b7807f8ae97e01adf9482bb2fa15e1b0738ea45af5b4db04dfcb5a`, `2016-12`, `c11` | 903 | 25.276 / 195.136 | 500 / 1.196 | `loaded_range_boundary` |
| Hockey c20 | hockey | 2018-01 | [ ] CẦN: tên file export | [ ] CẦN: ngày xuất | `f268a6ab…148a` | `prospective-ideological-v1:489310f897b7807f8ae97e01adf9482bb2fa15e1b0738ea45af5b4db04dfcb5a`, `2018-01`, `c20` | 4 | 28.151 / 217.353 | 4 / 3 | `resolved`; successor `c0` (2018-02), size=13.776 |

Chỉ hai export tháng 2016-12 (College c1 và Hockey c11) được dùng để xác
nhận A(3) có giới hạn ở tháng t. Hai export tháng 2017-12 — Hockey c11
`size=431` và College c1 `size=448` — là community/tháng khác, **KHÔNG
dùng và KHÔNG trích** trong báo cáo này.

Atlas hiển thị mẫu tối đa 500 nút / 2.000 cạnh. Vì vậy, không dùng
`display_counts` để kiểm số cạnh nội bộ của community lớn; riêng Hockey c11,
1.196 connections là số cạnh của mẫu hiển thị, không phải 3.310 internal
edges của toàn community.

## Ảnh chụp Community Atlas UI

| Case | Ảnh chụp | Nội dung xác nhận |
|---|---|---|
| College c1 | `c1_college_2016-12_ui` | Community c1, tháng 2016-12; trạng thái A(3) có giới hạn ở tháng t. |
| Hockey c11 | `c11_hockey_2018-12_ui` | Community c11, tháng 2016-12; trạng thái A(3) có giới hạn ở tháng t. |
| Hockey c20 | `c20_hockey_2018-01_ui` | Community c20, tháng 2018-01: 4 people, 3 connections; successor c0 tháng 2018-02. |

## Giới hạn diễn giải

- `Không có trong nodes t+1` không đồng nghĩa với rời nhóm ngoài đời.
- Community ID chỉ có ý nghĩa trong snapshot của tháng tương ứng.
- Phân bố community đích là assignment thô của snapshot, không phải
  successor được tracker chấp nhận.
- Cạnh không còn xuất hiện trong edge set t+1 không chứng minh quan hệ
  ngoài đời đã chấm dứt.
- Riêng c20: `retained_internal_edges=0` nghĩa là 0/3 cạnh nội bộ cũ còn
  xuất hiện trong **toàn bộ edge set tháng t+1**, không chỉ edge set của successor c0.
- Riêng c20, `retained_members` và `old_members_still_observed` cùng bằng 3;
  sự trùng nhau này chỉ được xác nhận ở c20, không khái quát sang ca khác.
- Nhãn tracker là kết quả của quy tắc vận hành, không phải ground truth.
- A(3): c1 và c11 **ĐẠT có giới hạn (tháng t)**; Atlas chưa hiển thị t+1.
  c20 **ĐẠT** cho đúng cặp tháng 2018-01→2018-02 theo JSON export Atlas và
  ảnh chụp UI `c20_hockey_2018-01_ui` (c20: 4 people, 3 connections; successor c0).

## Trạng thái nghiệm thu khác

- A(1): **ĐẠT** — 5/5 ZIP dùng cho các ca đã khớp SHA-256 catalog và
  checksum file của tag `community-explorer-data-v1` (kiểm 2026-12-22);
  phạm vi chỉ là toàn vẹn archive, không xác nhận script đúng hoặc đã đối
  chiếu `prepare_cohort`.
- A(3): College c1 và Hockey c11 **ĐẠT có giới hạn (tháng t)**; Hockey c20
  **ĐẠT** cho cặp tháng 2018-01→2018-02 theo JSON export và ảnh chụp UI.
- Chưa có ca grow/merge nào được xác định là ca rõ.
- 52 ứng viên grow/merge đều có quy mô 2–4 thành viên.
- c20 được chọn vì có quy mô lớn nhất trong nhóm ứng viên đủ điều kiện, không phải chọn ngẫu nhiên.
