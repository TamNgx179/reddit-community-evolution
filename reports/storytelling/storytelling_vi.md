# Lịch sử tương tác và kiến trúc hai tầng trong dự báo biến động cộng đồng Reddit

## Phần A: Câu chuyện dữ liệu

Khi phân tích mạng xã hội Reddit, một subreddit chỉ là ngữ cảnh hoạt động do nền tảng tạo sẵn và có thể chứa nhiều nhóm tương tác khác nhau. Bằng cách dựng đồ thị từ các lượt trả lời trực tiếp giữa tài khoản trong từng tháng và phân hoạch bằng thuật toán Leiden, chúng ta xác định được các *community* tương tác thực tế. Theo dõi biến động thành viên và cạnh giữa các nhóm qua từng tháng giúp mô tả mạng hội thoại thay đổi thế nào theo thời gian. Các nhóm này biến đổi liên tục khi tài khoản tham gia, rời đi hoặc chuyển hướng trả lời giữa các chủ đề. Do đó, đơn vị dự báo là một *community* nguồn ở cuối tháng hiện tại `t`, không phải cả subreddit hay từng cá nhân. Từ mỗi *community* đó, bài toán đặt ra là dự báo trạng thái tháng kế tiếp `t+1` thuộc sáu sự kiện: giữ nguyên (`stable`), tăng quy mô (`grow`), thu hẹp (`shrink`), hợp nhất (`merge`), tách nhánh (`split`), hoặc phân rã (`dissolve`). Trong hệ thống theo dõi qua các tháng (*tracker* dựa trên phương pháp *Group Evolution Discovery* — GED — thích nghi theo tỷ lệ thành viên chung và trọng số tương tác nội bộ), nhãn `dissolve` chỉ có nghĩa là *tracker* không tìm thấy cộng đồng kế thừa đủ mạnh ở tháng sau, chứ không đồng nghĩa nhóm xã hội ngoài đời thực sự biến mất.

### Hơn một phần ba chuyển tiếp chưa gắn nhãn và 91,96% ca cuối là dissolve

Để đánh giá bài toán thực tế, cần xem xét tỷ lệ chuyển tiếp gắn được nhãn trên toàn bộ 45 tháng của cohort gốc (full-study) và mức độ lệch nhãn trong cửa sổ đánh giá cuối (Hình 1). Toàn bộ 45 tháng ghi nhận 11.562 lượt chuyển tiếp cộng đồng–tháng, trong đó 7.490 lượt (64,78%) phân giải được thành sáu nhãn sự kiện. Phần còn lại gồm 4.072 lượt (35,22%) chưa xác định (`unresolved`), bên cạnh 183 cộng đồng ở tháng cuối bị cắt quan sát (`censored`). Riêng trong cửa sổ đánh giá cuối (9 tháng, 1.269 ca từ 01–09/2018), có 1.167 ca mang nhãn `dissolve` (91,96%), còn `grow` chỉ có 19 ca và `merge` có 15 ca.

![Độ phủ gắn nhãn và mất cân bằng sáu lớp](figures/vi/fig1_scale_and_coverage.png)

*Hình 1. Độ phủ gắn nhãn theo bốn nhóm kích thước trên toàn bộ 45 tháng (trái, tách riêng 183 ca censored) và phân phối sáu lớp trong cửa sổ đánh giá cuối gồm 1.269 ca qua 9 tháng 2018-01..09 (phải).*

Ở biểu đồ bên trái của Hình 1, nhóm quy mô trên 20 thành viên (`>20`) có độ phủ thấp nhất là 60,2% (374/621 lượt), còn nhóm hai người chiếm 7.580 lượt với độ phủ 63,5%. Ở biểu đồ bên phải, nhãn `dissolve` chiếm tỷ trọng rất lớn trong cửa sổ đánh giá cuối. Vì vậy, độ chính xác tổng thể (Accuracy) không đủ để đánh giá: mô hình đoán toàn `dissolve` đạt 91,96% Accuracy nhưng `Macro-F1` đều trên sáu lớp chỉ đạt 0,1597. Ngược lại, tỷ lệ 91,96% này chỉ mô tả riêng cửa sổ đánh giá cuối (9 tháng, 1.269 ca) và không đại diện cho mọi cộng đồng.

### Lịch sử tương tác và kiến trúc hai tầng đóng góp được bao nhiêu?

Từ thực tế đó, câu hỏi nghiên cứu đặt ra là khi chỉ dùng thông tin đến cuối tháng hiện tại, kiến trúc hai tầng và chín đặc trưng lịch sử động đóng góp được bao nhiêu? Để kiểm chứng công bằng, mô hình đề xuất **LR hai tầng động** (`hier_lr_dynamic`, tách tầng đầu lọc `dissolve` và tầng hai phân biệt năm sự kiện còn lại) được đối chiếu trên cùng khóa mẫu và ngưỡng cắt huấn luyện. Mô hình sử dụng 37 đặc trưng an toàn theo thời gian và được so sánh với năm *baseline*. Trong đó, `HGB` (*HistGradientBoostingClassifier*, họ mô hình cây phi tuyến tính) được dùng ở hai *baseline* là biến thể tĩnh (`B4`) và động (`B5`). Trong bài toán này, bộ đặc trưng tĩnh gồm 28 trường cấu trúc, ngữ cảnh, hoạt động hiện tại và lịch sử kế thừa từ tháng trước; bộ đặc trưng động bổ sung chín đặc trưng lịch sử động trong cửa sổ tối đa ba tháng. Mọi đối chứng cặp đều dùng `paired moving-block bootstrap` (2.000 lượt rút khối 3 tháng liên tiếp trên ba *seed* — hạt giống ngẫu nhiên khi huấn luyện — 42, 43, 44) để tính khoảng tin cậy 95% (*95% CI*, đo độ bất định thống kê) mà không cộng ba seed thành số ca độc lập.

### Kiến trúc hai tầng cho kết quả thuận lợi, lợi ích của lịch sử chưa rõ

Trên cửa sổ đánh giá cuối (9 tháng, 1.269 ca), kết quả đối chứng tách biệt vai trò của kiến trúc hai tầng và chín đặc trưng lịch sử động (Hình 2). LR hai tầng động đạt 0,4117 `Macro-F1`, cao hơn hai mức sàn đa số (0,1597) và quán tính (0,1562), cao hơn biến thể **HGB hai tầng tĩnh** (`hier_hgb_static`, 0,3728) và hai biến thể LR phẳng. Cụ thể, LR phẳng hiệu chỉnh trên tập phát triển (`flat_lr_dynamic`) đạt 0,3616 (chênh lệch điểm `+0,0501`, chưa có CI), còn LR phẳng khớp cấu hình (`A_flat_matched`) đạt 0,3321. Trong hai biến thể này, chỉ LR phẳng khớp cấu hình dùng cùng tham số với mô hình chính nên là đối chứng công bằng cho kiến trúc hai tầng.

![So sánh năm baseline và khoảng tin cậy đối chứng trên cửa sổ đánh giá cuối](figures/vi/fig2_baselines_and_ablation.png)

*Hình 2. Macro-F1 trung bình qua ba seed trên cửa sổ đánh giá cuối (9 tháng, 1.269 ca, trái) và khoảng tin cậy 95% từ 2.000 lượt bootstrap khối 3 tháng (phải). Ghi chú cấu hình: LR phẳng hiệu chỉnh (`flat_lr_dynamic`) dùng C = 0,1 và không đặt trọng số lớp, còn LR phẳng khớp (`A_flat_matched`) giữ C = 1,0 và class_weight = balanced giống mô hình chính.*

Ở biểu đồ khoảng tin cậy bên phải của Hình 2, chênh lệch trước LR phẳng khớp cấu hình trên cohort gốc là `+0,0796` với CI 95% nằm trên 0 (`[+0,0291; +0,1106]`), còn chênh lệch trước HGB hai tầng tĩnh tham chiếu là `+0,0390` (`[+0,0056; +0,0744]`). Tuy nhiên, mức tăng trước LR phẳng khớp cấu hình đi kèm đánh đổi ở lớp hiếm: số ca `dissolve` dự báo đúng tăng từ 664 lên 1.103 trên 1.167 ca, nhưng recall lớp `grow` giảm từ 52,6% xuống 15,8%. Khi mở rộng đối chứng với LR phẳng khớp cấu hình, chênh lệch dương ở cả năm cohort, với CI nằm trên 0 ở cohort gốc, cohort tuyển sinh và cohort Hockey.

Ngược lại, đóng góp của nhóm lịch sử động chưa rõ ràng. Khi giữ nguyên kiến trúc hai tầng và chỉ bỏ chín đặc trưng lịch sử động (`A_no_dynamics_matched`, đạt 0,3643), `Macro-F1` trên cohort gốc giảm 0,0474 nhưng CI 95% (`[-0,0124; +0,0955]`) vẫn chứa 0. Hơn nữa, việc bỏ chín đặc trưng lịch sử động trên cohort chính trị còn cho `Macro-F1` cao hơn (0,3777 so với 0,3690). Do đó, dữ liệu hiện tại chưa đủ để khẳng định đóng góp riêng của chín đặc trưng lịch sử động.

### Chưa xác lập được ưu thế ổn định của LR trước HGB qua năm cohort

Khi đặt LR hai tầng động cạnh mô hình so sánh dùng cùng 37 đặc trưng là **HGB hai tầng động** (`hier_hgb_dynamic`, đạt 0,3880 trên cửa sổ đánh giá cuối), CI 95% (`[-0,0828; +0,0984]`) đã chứa 0. Câu hỏi tiếp theo là liệu thứ hạng này có giữ nguyên qua các nhóm cộng đồng (`cohort`) khác chủ đề hay không (Hình 3). Phép kiểm tra mở rộng gồm năm `cohort`: cohort gốc (1.269 ca), cohort chính trị (political, 286 ca) và cohort hệ tư tưởng (ideological, 493 ca) trong 9 tháng; cùng cohort tuyển sinh (ApplyingToCollege, 843 ca) và cohort Hockey (914 ca) trong 21 tháng.

![Đối chiếu LR hai tầng và HGB động trên năm cohort](figures/vi/fig3_cross_cohort_lr_vs_hgb.png)

*Hình 3. Macro-F1 trung bình của LR hai tầng động và HGB hai tầng động (trái) cùng khoảng tin cậy 95% của chênh lệch LR trừ HGB qua 2.000 lượt bootstrap khối 3 tháng trên năm cohort (phải).*

Ở nửa phải của Hình 3, điểm ước lượng của LR hai tầng động cao hơn ở bốn `cohort` (`+0,0237`, `+0,0190`, `+0,0095`, `+0,0106`) nhưng đảo chiều thành `-0,0398` trên cohort hệ tư tưởng (0,3646 so với 0,4044 của HGB). Đáng chú ý, cả năm khoảng tin cậy 95% đều cắt qua mốc 0. Xét theo từng tháng, LR hai tầng động chỉ dẫn HGB hai tầng động ở 5/9 tháng trên cohort gốc và 7/21 tháng trên mỗi tập cohort tuyển sinh, cohort Hockey. Kết quả này cho thấy chưa xác lập được ưu thế ổn định của LR trước HGB qua năm `cohort`, và mọi đối chứng đều mang tính hồi cứu trên dữ liệu đã quan sát.

### Quy tắc chọn mô hình theo lịch sử không đạt bốn phép kiểm tra nghiệm thu

Nhằm kiểm tra giả thuyết lịch sử chỉ hữu ích khi cộng đồng có hoạt động ở cả tháng hiện tại và tháng liền trước, nhóm thực hiện kiểm tra hồi cứu quy tắc chọn mô hình theo lịch sử (`history_conditional_lr_v1`) trên cohort tuyển sinh (843 ca) và Hockey (914 ca) (Hình 4). Quy tắc này chọn LR hai tầng động khi có đủ hoạt động hai tháng, ngược lại chọn biến thể bỏ chín đặc trưng lịch sử động. Điều kiện nghiệm thu đòi hỏi cận dưới CI 95% lớn hơn 0 và không làm tăng số ca `dissolve` bị đoán nhầm ở mọi seed.

![Kết quả kiểm tra hồi cứu quy tắc lịch sử trên tuyển sinh và Hockey](figures/vi/fig4_history_rule_check.png)

*Hình 4. Bốn khoảng tin cậy 95% của quy tắc lịch sử trừ đối chứng (trái) và số ca dissolve thật bị dự báo sai tại seed 42 (phải; ba seed 42, 43, 44 giống nhau; điều kiện không tăng ca báo nhầm dissolve không đạt ở ba trên bốn phép so sánh).*

Kết quả ở Hình 4 cho thấy quy tắc mới không đạt cả bốn phép kiểm tra hồi cứu. Chênh lệch trước LR hai tầng động hơi âm (`-0,0036` trên tuyển sinh và `-0,0004` trên Hockey), và cả bốn khoảng tin cậy đều chứa 0. Ngoài ra, số ca `dissolve` báo nhầm tăng lên ở ba trên bốn phép so sánh, chẳng hạn tăng từ 80 lên 110 ca so với LR trên Hockey. Bằng chứng thực nghiệm vì vậy không ủng hộ việc thay LR hai tầng động bằng quy tắc này.

### Nhiều trường hợp grow và merge bị dự báo thành dissolve

Hiện tượng dự báo nhầm thành `dissolve` có thể quan sát trên các ca minh họa tại `seed 42` (chỉ để quan sát lỗi chứ không dùng để ước lượng tần suất). Trước hết, ở cohort tuyển sinh (`2017-02` sang `2017-03`), cộng đồng `c26` có 2 thành viên mang nhãn thật `grow`, nhưng cả hai mô hình động đều dự báo thành `dissolve` (quy tắc `3_both_wrong_grow_to_dissolve` chọn ca `grow` đầu tiên bị cả hai mô hình đoán sai). Ở chiều phân biệt giữa hai mô hình, cộng đồng `c26` là một cộng đồng có 3 thành viên tại cohort Hockey (`2017-07` sang `2017-08`) cũng mang nhãn `grow`: LR hai tầng động dự báo đúng `grow`, còn HGB hai tầng động dự báo `dissolve` (quy tắc `1_lr_only_win_grow_merge` chọn ca `grow`/`merge` kích thước lớn nhất và tháng sớm nhất mà LR đúng còn HGB sai). Để xem tần suất thực tế trên toàn mẫu, Hình 5 trình bày hiệu năng sáu lớp ở cửa sổ đánh giá cuối (9 tháng, 1.269 ca) và tỷ lệ ca `grow` cộng `merge` bị dự báo thành `dissolve` trên ba `cohort`.

![Hiệu năng sáu lớp và tỷ lệ ca grow/merge bị dự báo thành dissolve](figures/vi/fig5_rare_class_dissolve_errors.png)

*Hình 5. F1 của sáu lớp trên cửa sổ đánh giá cuối gồm 1.269 ca qua 9 tháng (trái) và tỷ lệ phần trăm các ca grow cộng merge bị dự báo thành dissolve tại seed 42 trên ba cohort (phải; ba seed 42, 43, 44 giống nhau).*

Biểu đồ trái của Hình 5 cho thấy cả hai mô hình đều đạt `F1` bằng 0,0000 ở lớp `stable` (4 ca). HGB hai tầng động cao hơn ở `grow` (0,1277 so với 0,0968), `shrink` (0,4667 so với 0,4444) và `dissolve` (0,9640 so với 0,9587), còn LR hai tầng động cao hơn ở `merge` (0,2308 so với 0,1132) và `split` (0,7397 so với 0,6567). Ở biểu đồ phải, tỷ lệ ca `grow+merge` bị dự báo thành `dissolve` ở mức cao trên cửa sổ đánh giá cuối của cohort gốc (LR là 22/34 = 64,7%; HGB là 21/34 = 61,8%) và Hockey (LR là 30/40 = 75,0%; HGB là 34/40 = 85,0%), còn trên cohort tuyển sinh tỷ lệ này ở LR thấp hơn (5/12 = 41,7% so với 9/12 = 75,0%). Bên cạnh đó, khi hạ ngưỡng `dissolve` của *tracker* từ 0,10 xuống 0,05 trên toàn bộ 11.562 lượt chuyển tiếp, có 623 ca chuyển sang `unresolved`; riêng trong cửa sổ đánh giá cuối chỉ có 68 ca rời tập tính điểm và `Macro-F1` trên 1.201 ca giữ lại gần như không đổi (từ 0,4117 lên 0,4136). Tuy nhiên, nhóm chưa có thí nghiệm tách riêng ảnh hưởng của độ nhạy ngưỡng nhãn với hiện tượng dự báo `dissolve` ở tầng đầu.

### Giữ LR hai tầng làm mô hình chính với phạm vi kết luận có điều kiện

Tổng hợp bằng chứng hiện có, LR hai tầng động (0,4117 `Macro-F1`) được giữ làm mô hình chính của đồ án. Quyết định này dựa trên chênh lệch dương trong bootstrap trước LR phẳng khớp cấu hình (`+0,0796`) và trước HGB hai tầng tĩnh (`+0,0390`), đồng thời tránh giữ quy tắc lịch sử đã không đạt kiểm tra hồi cứu. Tuy nhiên, phạm vi kết luận phải nêu rõ rằng chưa xác lập được ưu thế ổn định của LR trước HGB hai tầng động qua năm `cohort`. Năng lực nhận diện lớp hiếm `grow` và `merge` vẫn bị giới hạn bởi tỷ lệ dự báo thành `dissolve` cùng 35,22% chuyển tiếp chưa phân giải được nhãn.

---

## Phần B: Đầu ra bàn giao

### Bảng Storyboard

| Bước | Mục ở Phần A | Thông điệp | Hình |
| :--- | :--- | :--- | :--- |
| Context | Hơn một phần ba chuyển tiếp chưa gắn nhãn và 91,96% ca cuối là dissolve | Chỉ 64,78% chuyển tiếp gắn được nhãn trên 45 tháng (nhóm `>20` thấp nhất, 60,2%) và 91,96% ca cuối là `dissolve`. | `figures/vi/fig1_scale_and_coverage.png` |
| Question & Approach | Lịch sử tương tác và kiến trúc hai tầng đóng góp được bao nhiêu? | Đối chiếu `hier_lr_dynamic` với năm *baseline* và các biến thể khớp cấu hình trên cùng khóa mẫu qua 2.000 lượt bootstrap khối 3 tháng. | Không |
| Evidence 1 | Kiến trúc hai tầng cho kết quả thuận lợi, lợi ích của lịch sử chưa rõ | LR hai tầng đạt `0,4117` với CI nằm trên 0 trước LR phẳng khớp và HGB tĩnh (nhưng giảm recall `grow`), còn khi bỏ lịch sử thì CI chứa 0 và chính trị tăng điểm. | `figures/vi/fig2_baselines_and_ablation.png` |
| Evidence 2 | Chưa xác lập được ưu thế ổn định của LR trước HGB qua năm cohort | LR dẫn ở 4/5 `cohort` nhưng đảo chiều trên hệ tư tưởng (`-0,0398`), mọi CI đều chứa 0 và chỉ dẫn 5/9 hoặc 7/21 tháng. | `figures/vi/fig3_cross_cohort_lr_vs_hgb.png` |
| Evidence 3 | Quy tắc chọn mô hình theo lịch sử không đạt bốn phép kiểm tra nghiệm thu | Kiểm tra hồi cứu `history_conditional_lr_v1` không đạt cả bốn đối chứng trên tuyển sinh và Hockey vì CI chứa 0. | `figures/vi/fig4_history_rule_check.png` |
| Insight | Nhiều trường hợp grow và merge bị dự báo thành dissolve | Tỷ lệ `grow+merge` bị đoán `dissolve` cao ở cohort gốc (`64,7%` LR, `61,8%` HGB) và Hockey (`75,0%` LR, `85,0%` HGB); hạ ngưỡng giữ F1 gần như không đổi. | `figures/vi/fig5_rare_class_dissolve_errors.png` |
| Conclusion | Giữ LR hai tầng làm mô hình chính với phạm vi kết luận có điều kiện | Giữ LR hai tầng làm mô hình chính nhưng chưa khẳng định thắng HGB động qua mọi miền và cần cải thiện lớp hiếm. | Không |

### Bảng thông điệp–bằng chứng

| Thông điệp | Nguồn | Cohort | Số ca | Số tháng | Metric | Điều kiện so sánh |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Hơn một phần ba chuyển tiếp chưa gắn nhãn (nhóm >20 thấp nhất, 60,2%) và đa số ca cuối là dissolve. | S1, S2 | cohort gốc | 11.562; 1.269 | 45; 9 | Coverage; Support | Tách riêng 183 ca censored |
| Mô hình đề xuất đạt Macro-F1 cao hơn LR phẳng khớp ở cả 5 cohort (CI>0 ở gốc, tuyển sinh, Hockey; giảm recall grow). | S2, S3, S4, S9, S14 | 5 cohort | 286–1.269 | 9; 21 | Macro-F1; Recall; CI 95% | Cùng khóa mẫu, 2.000 lượt bootstrap |
| Bỏ chín đặc trưng lịch sử động giảm điểm ở cohort gốc (CI chứa 0) nhưng tăng từ 0,3690 lên 0,3777 ở chính trị. | S4, S11 | cohort gốc; chính trị | 1.269; 286 | 9 | Delta Macro-F1; CI 95% | Giữ nguyên hai tầng, chỉ bỏ chín đặc trưng lịch sử động |
| Mô hình tuyến tính dẫn bốn cohort, đảo chiều ở hệ tư tưởng, mọi CI chứa 0 và dẫn 5/9 hoặc 7/21 tháng. | S4, S5, S12 | 5 cohort | 286–1.269 | 9; 21 | Delta Macro-F1; CI 95% | Đánh giá hồi cứu, 3 seeds |
| Quy tắc chọn mô hình theo lịch sử không đạt cả bốn kiểm tra hồi cứu nghiệm thu. | S6, S7 | tuyển sinh; Hockey | 843; 914 | 21 | Delta; Guard dissolve | Cận dưới CI > 0 ở mọi seed |
| Lỗi lớp hiếm thành dissolve cao ở cohort gốc và Hockey; hạ ngưỡng 0,10→0,05 giữ F1 0,4117→0,4136. | S2, S8, S10, S13 | cohort gốc; tuyển sinh; Hockey | 34; 12; 40; 68 | 9; 21 | Class F1; Tỷ lệ nhầm | Tập ca duy nhất ở seed 42; 1.201 ca chung |

**Danh sách file nguồn:**
- `S1`: `docs/RESULTS.md` và `reports/combined-midterm2-20261111/B_coverage_by_size.csv`
- `S2`: `reports/tables/report-evidence-closure/per_class_mean.csv`
- `S3`: `reports/tables/report-evidence-closure/overall.csv`
- `S4`: `reports/tables/report-evidence-closure/cohort_contrasts.csv`
- `S5`: `reports/tables/report-evidence-closure/cohort_inventory.csv`
- `S6`: `reports/tables/history-rule-closure-v1/decisions.csv`
- `S7`: `reports/tables/history-rule-closure-v1/event_diagnostics.csv`
- `S8`: `reports/tables/tram_cohort_paired_analysis_20261206/grow_merge_to_dissolve_summary.csv`
- `S9`: `reports/tables/report-evidence-closure/method_details.json`
- `S10`: `reports/tables/tram_cohort_paired_analysis_20261206/representative_12_cases.csv` (dòng 3 và dòng 7)
- `S11`: `reports/tables/sna-feedback-20261111/external_history_replication_results.json` và `notebooks/core/05_temporal_activity_study.ipynb`
- `S12`: `reports/tables/week4-comparison-20261111/per_month_macro_f1.csv` và `reports/tables/history_rule_baselines_20261130/evaluation_results/monthly.csv`
- `S13`: `reports/tables/sna-feedback-20261111/ged_frozen_prediction_sensitivity.csv`
- `S14`: `reports/tables/cross-cohort-evidence/comparisons.csv`

### Kết quả chủ đạo theo cấu trúc 3 quan sát, 2 diễn giải và 1 kết luận

Trên 1.269 trường hợp của cửa sổ đánh giá cuối thuộc cohort gốc, mô hình `hier_lr_dynamic` đạt Macro-F1 0,4117, cao hơn mô hình phẳng cùng bộ đặc trưng 0,0796 điểm (95% CI `[+0,0291; +0,1106]`). Khi loại chín đặc trưng lịch sử động, điểm số giảm 0,0474, song khoảng tin cậy `[-0,0124; +0,0955]` vẫn chứa 0. So với `hier_hgb_dynamic`, mức chênh 0,0237 cũng đi kèm khoảng tin cậy chứa 0 (`[-0,0828; +0,0984]`).

Các kết quả này cho thấy bằng chứng ủng hộ kiến trúc hai tầng rõ hơn bằng chứng về đóng góp riêng của chín đặc trưng lịch sử động, dù kiến trúc này đi kèm đánh đổi ở recall lớp `grow` (số ca `dissolve` đoán đúng tăng từ 664 lên 1.103 trên 1.167 ca nhưng recall `grow` giảm từ 52,6% xuống 15,8%). Đồng thời, việc đạt điểm ước lượng cao hơn chưa đủ để xác lập ưu thế của mô hình tuyến tính trước mô hình phi tuyến được cung cấp cùng thông tin.

Do đó, `hier_lr_dynamic` là lựa chọn phù hợp để giữ làm mô hình chính, nhưng chưa thể được xem là vượt trội so với `hier_hgb_dynamic` hay là bằng chứng rằng chín đặc trưng lịch sử động chắc chắn cải thiện dự báo.

### Phụ lục: Đối chiếu hai ca minh họa (`S10`)

Hai ca minh họa (cùng mang ID cục bộ `c26`, trích từ dòng 3 và dòng 7 trong `reports/tables/tram_cohort_paired_analysis_20261206/representative_12_cases.csv`; toàn bộ 47 cột đầy đủ được lưu trong repo):

| Cohort | Tháng | ID cộng đồng | Seed | Nhãn thật (`y_true`) | Dự đoán LR | Dự đoán HGB | Quy tắc chọn (`selection_rule`) |
| :--- | :--- | :--- | ---: | :--- | :--- | :--- | :--- |
| `college-admissions-001` | `2017-02 -> 2017-03` | `c26` | 42 | `grow` | `dissolve` | `dissolve` | True grow misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic. |
| `hockey-community-001` | `2017-07 -> 2017-08` | `c26` | 42 | `grow` | `grow` | `dissolve` | True grow/merge where hier_lr_dynamic is correct and hier_hgb_dynamic fails (largest size, earliest month). |
