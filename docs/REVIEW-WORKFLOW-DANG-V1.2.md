# Quy trình chấm main của Đăng — Reviewer 2 v1.2

**Vai trò:** Event, Observation & Agreement  
**Phạm vi:** 60 ca main; pilot được xử lý riêng  
**Rubric:** v1.2, chỉ dùng sau khi Phúc và Đăng cùng xác nhận freeze  
**Mục tiêu:** đánh giá structural event quan sát được từ `t` sang `t+1`

Tài liệu này là workflow thao tác dành riêng cho Đăng. Nó không thay thế
rubric chung và không tạo nhãn máy.

## 1. Nguyên tắc không thương lượng

- Chấm từng case độc lập; không dùng quota main để chọn label.
- Không xem answer key, machine label, prediction, threshold, follow-up hoặc
  phiếu của Phúc trước khi khóa submission.
- Không dùng script để tự quyết định label.
- Không chuyển hàng loạt `dissolve` hoặc `split` thành `unresolved` chỉ vì
  một metadata status chung.
- `unresolved` chỉ được chọn khi evidence của chính case đó không phân biệt
  được các diễn giải.
- `dissolve` chỉ mô tả observed-network structural discontinuity.
- Giữ CSV gốc và bản làm việc riêng; adjudication không ghi đè judgment gốc.

## 2. Bốn artifact làm việc

Giữ bốn file tách biệt:

1. **Worksheet judgment:** `case_id,label,confidence,rationale`.
2. **Evidence checklist:** số liệu và trạng thái quan sát của từng case.
3. **Issue log:** suspected leakage, denominator, ID/lineage hoặc packet issue.
4. **Provenance:** reviewer, rubric, packet hash, exposure và timestamp.

`censored`, `data_issue` và các trạng thái điều kiện quan sát không được ghi
vào cột `label`.

## 3. Quy trình cho một case

### Bước A — Xác định transition

Ghi:

```text
case_id
feature_month = t
label_month = t+1
source_size
```

Nếu `t+1` không tồn tại vì terminal cutoff, đặt `censored = true`, ghi lý do
và không suy ra `dissolve`. Nếu file/tháng bị thiếu bất thường, đặt
`data_issue = true` và báo điều phối.

### Bước B — Kiểm tra điều kiện quan sát

Ghi riêng ba trạng thái:

```text
observation_scope_status = confirmed | not_confirmed | unknown
filter_status = confirmed | not_confirmed | unknown
completeness_status = confirmed | not_confirmed | unknown
```

Đọc được JSON, CRC đúng và HTML mở được chỉ xác nhận tính toàn vẹn kỹ thuật,
không tự xác nhận scope hoặc filter.

Nếu các trạng thái chưa được xác nhận, ghi đúng là `unknown`; không mặc định
`confirmed` và cũng không đổi label tự động. Status này chỉ giới hạn các kết
luận cần dựa vào absence of observation.

### Bước C — Tách hai kênh observation

Đếm riêng:

```text
authored_observed_count
reply_network_observed_count
```

Không coi các phát biểu sau là tương đương:

- không có authored record;
- không có reply-network membership;
- không có overlap;
- không có successor.

Nếu một member có authored record nhưng không có reply-network membership, ghi
đúng hai trạng thái riêng biệt.

### Bước D — Lập successor table

Với từng successor có focal overlap, ghi:

```text
target_id
focal_overlap
target_size
focal_observation
```

Không chỉ ghi target có overlap lớn nhất. Ghi tất cả successor liên quan có
trong packet.

### Bước E — Lập predecessor table

Với mỗi successor đáng chú ý, ghi:

```text
predecessor_id
overlap_with_target
relative_contribution
supporting_edges
```

Target lớn hoặc có nhiều predecessor chạm vào không tự động là `merge`.

### Bước F — Viết các diễn giải cạnh tranh

Trước khi chọn label, viết tối đa ba giả thuyết phù hợp nhất:

```text
H1: one-to-one continuation (stable/grow/shrink)
H2: merge hoặc split
H3: dissolve hoặc missing observation
```

Mỗi giả thuyết phải có evidence ủng hộ và evidence chống lại. Nếu không có
một giả thuyết nào rõ hơn, chọn `unresolved`.

## 4. Quy tắc chọn nhãn

Không áp dụng thứ tự cứng giữa `split`, `merge` và continuation. Sau các bước
biên, so sánh các diễn giải bằng toàn bộ membership, topology, observation và
edges trong packet.

### `stable`, `grow`, `shrink`

Chỉ chọn khi có một successor chính với continuation một-một hợp lý:

- `stable`: quy mô gần tương đương;
- `grow`: successor lớn hơn;
- `shrink`: successor nhỏ hơn.

Target lớn hơn source không đủ để chọn `grow`; phải loại trừ merge. Việc mất
vài member không đủ để chọn `shrink`; phải loại trừ missing observation.

### `merge`

Chọn khi một successor nhận đóng góp thành viên có ý nghĩa từ focal source và
ít nhất một predecessor khác, đồng thời hội tụ giải thích evidence tốt hơn
continuation một-một.

Ghi rõ focal overlap và predecessor overlap. Một predecessor chỉ có overlap
đơn lẻ hoặc target rất lớn không đủ.

### `split`

Chọn khi focal source có ít nhất hai successor và mỗi nhánh có evidence
continuation đủ rõ về member hoặc tương tác. Vài focal member rơi vào nhiều
group lớn không đủ; nếu các nhánh cạnh tranh thì chọn `unresolved`.

### `dissolve`

Chọn khi:

- `t+1` tồn tại;
- không có continuation cấu trúc hợp lý;
- việc không quan sát được hoạt động có thể được diễn giải trong đúng scope,
  filter và completeness đã được xác nhận; hoặc member được quan sát rõ nhưng
  bị phân tán/đứt cấu trúc;
- missing observation, merge và split không giải thích tốt hơn.

Nếu `0/N` observation nhưng scope/filter/completeness là `unknown` hoặc
`not_confirmed`, chọn `unresolved`, không gọi `dissolve`.

Nếu `0/N` observation và cả ba điều kiện đã `confirmed`, có thể chọn
`dissolve` nếu không còn continuation hợp lý. Đây là kết luận về network quan
sát, không phải social disappearance.

### `unresolved`

Chọn khi:

- thiếu hoặc mâu thuẫn observation flags;
- scope/filter/completeness chưa đủ để diễn giải absence;
- overlap quá yếu;
- có nhiều topology cạnh tranh;
- nghi ngờ ID/lineage chưa được xác minh;
- không phân biệt được missing observation với structural discontinuity.

Rationale phải nói rõ thiếu gì hoặc hai diễn giải nào đang cạnh tranh.

## 5. Confidence và rationale

### Confidence

- `high`: topology đơn giản, observation đủ, một diễn giải áp đảo;
- `medium`: nhãn chính có căn cứ nhưng còn một giới hạn hoặc diễn giải phụ;
- `low`: overlap yếu, observation thiếu, status chưa xác nhận hoặc case nằm ở
  ranh giới hai nhãn.

### Rationale tối thiểu

Mỗi dòng phải nêu:

1. `source_size`, observation counts;
2. successor/predecessor và overlap chính;
3. label được chọn;
4. diễn giải cạnh tranh và lý do không chọn.

Mẫu:

> Source có N member; t+1 quan sát K member trong reply graph và A member có
> authored record. Target X giữ M/N member, target Y giữ P/N; predecessor Z
> đóng góp Q member vào X. Tôi chọn LABEL vì ... Diễn giải cạnh tranh là ...
> nhưng không đủ vì ...

## 6. Workflow pilot và main

### Pilot

1. Đăng ghi judgment ban đầu độc lập.
2. Phúc ghi judgment ban đầu độc lập.
3. Hai người so sánh cách hiểu evidence, không xem answer key.
4. Chỉ sửa rubric ở decision boundary thực sự lộ ra.
5. Ghi version/hash rubric chung.

### Main

1. Dùng packet riêng và rubric frozen.
2. Chấm đủ 60 case độc lập.
3. Không trao đổi case cụ thể.
4. Tự kiểm tra CSV và metadata.
5. Tạo submission JSON và hash.
6. Gửi bản gốc cho điều phối.
7. Chỉ sau khi cả hai khóa mới chạy agreement.

## 7. Kiểm tra trước khi khóa

- Đủ 60 case, không duplicate.
- Bảy labels hợp lệ.
- Confidence và rationale không rỗng.
- Mọi case `dissolve` có evidence điều kiện quan sát phù hợp.
- Mọi case `unresolved` nêu rõ lý do.
- Censored nằm ngoài event label.
- Không có answer key/machine label/prediction.
- Packet hash và rubric hash được ghi.
- Exposure history trung thực.
- Không ghi trạng thái “human-only” nếu có AI assistance.

## 8. Sau khi hai reviewer khóa

Chạy `study-agreement` để tạo:

- raw agreement;
- confusion matrix 7 x 7;
- Cohen's kappa;
- disagreement list.

Không mở machine labels hoặc coverage snapshot có nhãn trước bước này. Sau
agreement, adjudication là file riêng; sau adjudication mới làm machine
comparison và coverage handoff.

