# Đề xuất nửa đầu slide cuối kỳ — Phúc

Trạng thái: **outline và lời nói dự thảo**, chưa phải slide đã ráp, chưa thống
nhất thời lượng/màu với Đăng. Căn cứ `origin/main` tại `fa97833` ngày 12/12/2026.
Đánh số bên dưới là số slide đề xuất của riêng phần Phúc, không phải số trang
trong bộ slide chung. Ước lượng 5–7 phút; chờ lịch thầy và nhóm xác nhận.

## Mạch trình bày

```mermaid
flowchart LR
    A[Reddit: người dùng trả lời nhau] --> B[Graph reply từng tháng]
    B --> C[Leiden: phát hiện nhóm ở tháng t]
    C --> D[GED adaptation: so nhóm t và t+1]
    D --> E[Nhãn cấu trúc hoặc unresolved]
    B --> F[Đặc trưng biết đến tháng t]
    C --> F
    F --> G[LR hai tầng và baseline]
    E --> H[Đánh giá dự báo theo thời gian]
    G --> H
```

Mũi tên từ dữ liệu `t+1` sang nhãn chỉ dùng để tạo đáp án đánh giá, **không**
đưa thông tin tương lai vào đặc trưng dự báo tại `t`.

## Slide 1 — Bài toán

**Thông điệp trên slide:** Từ tương tác đến tháng `t`, dự báo nhóm thay đổi
cấu trúc thế nào ở `t+1`.

**Hình đề xuất:** Hai hình graph nhỏ ghi `tháng t` và `tháng t+1`, đặt dấu
hỏi trên mũi tên. Trên slide ghi rõ *nhóm được phát hiện từ graph reply*.

**Lời nói:** “Nhóm em muốn biết từ thông tin đang có trong tháng này, liệu có
thể dự báo hình dạng nhóm tương tác tháng sau không. Nhóm ở đây là nhóm tài
khoản được thuật toán phát hiện trong mạng reply, không mặc định là subreddit
hay một nhóm bạn ngoài đời.”

**Nguồn:** [Báo cáo kỹ thuật, mục 1](../reports/TECHNICAL_REPORT_DRAFT.md#1-introduction).

## Slide 2 — Câu hỏi nghiên cứu

**Thông điệp trên slide:** Lịch sử tương tác và mô hình hai tầng có giúp dự
báo tốt hơn trên cùng tập ca không?

- RQ1: Lịch sử có thêm thông tin so với đặc trưng hiện tại không?
- RQ2: Mô hình hai tầng so với mô hình dự báo trực tiếp như thế nào?
- RQ3: Kết quả phụ thuộc phạm vi quan sát, nhóm và cohort ra sao?

**Lời nói:** “Bọn em không chỉ hỏi điểm cao bao nhiêu. Bọn em còn so mô hình
trên cùng dữ liệu và xem phần nào của mạng đủ điều kiện đánh giá.”

**Nguồn:** [Báo cáo kỹ thuật, mục 1.3](../reports/TECHNICAL_REPORT_DRAFT.md#13-research-questions-and-hypotheses).

## Slide 3 — Dữ liệu và graph reply

**Thông điệp trên slide:** User là node; một lượt trả lời hợp lệ tạo tương
tác giữa hai user.

**Hình đề xuất:** `A → B` có 3 reply; `B → A` có 1 reply; cạnh vô hướng `A—B`
có trọng số 4. Đây là **ví dụ minh họa**, không phải một ca đã trích từ Reddit.

**Lời nói:** “Mỗi tài khoản có reply hợp lệ là một node. Mỗi lượt trả lời tạo
cạnh có hướng; khi phát hiện cộng đồng, hai hướng được cộng trọng số. Chẳng hạn
A trả lời B ba lần và B trả lời A một lần thì cạnh có trọng số bốn.”

**Nguồn:** [Báo cáo nghiên cứu, mục 2–3](../reports/WEEK1_REPORT.md#3-network-construction).
Trong bộ full-study gốc: 15 corpus, 45 snapshot từ 01/2015–09/2018. Đó là
phạm vi dữ liệu, không phải 45 mẫu đánh giá độc lập cho mọi thí nghiệm.

## Slide 4 — Từ graph tới nhóm theo tháng

**Thông điệp trên slide:** Leiden phân nhóm từng tháng; muốn biết nhóm tiếp
tục ra sao phải theo dõi qua các tháng.

**Hình đề xuất:** Cùng graph với 2–3 màu, nhãn “Independent Leiden / month t”,
rồi một graph khác ở `t+1`. Không nối hai nhóm chỉ vì ID trùng.

**Lời nói:** “Leiden chia những tài khoản tương tác trong graph tháng đó thành
các cộng đồng. Mã nhóm chỉ có ý nghĩa trong tháng của nó; để nối qua tháng sau,
nhóm em dùng tracker dựa trên thành viên chung và mức đóng góp.”

**Nguồn:** [Định nghĩa community](METHODS.md#operational-meaning-of-a-community).

## Slide 5 — Nhãn là phép đo cấu trúc

**Thông điệp trên slide:** Tracker tạo nhãn từ hai snapshot; có ca không đủ
rõ nên là `unresolved`.

**Hình đề xuất:** Nhóm `t` nối với một hoặc nhiều nhóm `t+1` kèm sáu nhãn
`stable`, `grow`, `shrink`, `merge`, `split`, `dissolve`. Ghi riêng
`unresolved` và `censored` không thuộc sáu lớp dự báo.

**Lời nói:** “Reddit không cung cấp sẵn nhãn nhóm tăng hay tan rã. Tracker
của nhóm tạo nhãn cấu trúc từ các nhóm liên tiếp. Nếu bằng chứng nối yếu hoặc
mơ hồ thì để unresolved; nếu không có snapshot tháng sau thì là censored.
Dissolve chỉ nói về tiếp nối trong mạng quan sát.”

**Nguồn:** [Nhãn và giới hạn](../reports/WEEK1_REPORT.md#4-labels-origin-rules-and-limits).

## Slide 6 — Ví dụ t → t+1

**Thông điệp trên slide:** Kích thước bằng nhau không có nghĩa thành viên giống
nhau hoàn toàn.

**Ví dụ minh họa:** `t: {A,B,C,D}`; `t+1: {A,B,C,E}`. Giả sử cả bốn thành
viên có mức quan trọng bằng nhau, inclusion mỗi chiều là `(3/4)² = 0,5625`;
nếu chỉ có một liên kết được chấp nhận theo cả cấu trúc nối, hai nhóm bằng
kích thước thì nhãn theo quy tắc là `stable`. Vẽ một vài cạnh **giả định**
và chú thích chúng chỉ minh họa graph, không phải bằng chứng cạnh thực tế.

**Lời nói:** “Ba trong bốn người còn xuất hiện trong nhóm kế tiếp. Theo ví dụ
giả định này, hai nhóm được nối một-một và cùng kích thước, nên tracker ghi
stable, dù D đã rời và E xuất hiện.”

**Nguồn:** [Ví dụ GED trong báo cáo](../reports/WEEK1_REPORT.md#4-labels-origin-rules-and-limits).
**Việc còn lại:** Nhờ Anh cung cấp một ca thật t→t+1 có nguồn, membership và
cạnh; thay ví dụ giả định này nếu nhóm yêu cầu ca thực tế.

## Slide 7 — Phương pháp và baseline

**Thông điệp trên slide:** So LR hai tầng với các baseline trên cùng mẫu và
cùng mốc thời gian.

**Hình đề xuất:** Đặc trưng biết đến `t` → tầng 1 `dissolve / sự kiện khác` →
tầng 2 dự báo loại sự kiện còn lại. Cạnh bên là danh sách ngắn: B1 Majority,
B2 Persistence, B3 flat LR, B4 static hierarchical HGB, B5 dynamic hierarchical
HGB. Đây là cách đặt tên trong báo cáo nghiên cứu; cần đối chiếu report cuối
trước khi xuất slide vì các giai đoạn trước từng dùng tên B khác nhau.

**Lời nói:** “Tầng đầu ước lượng nhóm rơi vào dissolve hay nhóm sự kiện khác;
tầng sau phân loại sự kiện còn lại. Các baseline kiểm tra từ cách đoán phổ
biến, dựa vào quá khứ, tới mô hình tuyến tính và boosting. Bọn em chỉ dùng
đặc trưng biết đến tháng dự báo và chia tập theo thời gian.”

**Nguồn:** [Baseline và mô hình](../reports/WEEK1_REPORT.md#5-baselines-and-proposed-forecast),
[protocol đánh giá](../reports/TECHNICAL_REPORT_DRAFT.md#33-evaluation-protocol).

## Chuyển sang phần Đăng

“Vậy những dự báo này đúng đến đâu, áp dụng được cho bao nhiêu nhóm và có
những trường hợp nào chưa rõ? Đăng sẽ trình bày kết quả và giới hạn.”

Đăng phụ trách kết quả, coverage, CI, error analysis và kết luận; không suy
diễn LR ổn định vượt HGB khi CI còn chứa 0. Ghi nguồn và denominator ngay trên
mỗi hình. Chưa có kết quả đồng thuận cuối cho panel 31 ca trong trạng thái
coordinator trên `main`, không tự thêm con số.

## Việc cần phối hợp

1. Đăng: chốt số slide, thứ tự, màu, thuật ngữ và thời lượng; xác nhận điểm
   chuyển từ phương pháp sang kết quả.
2. Anh: bàn giao 2–3 ca thật có quy tắc chọn, nguồn graph, thành viên/cạnh,
   và phạm vi quan sát, để thay ví dụ giả định.
3. Trâm–Anh: cung cấp storyboard và hình nguồn để tránh hai phần kể trùng.
4. Tâm: xác nhận report cuối, template và nơi lưu slide; chưa có thông tin
   thời gian thầy cho từng phần trong tài liệu hiện tại.
