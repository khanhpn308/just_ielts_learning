# Evidence-first teaching and feedback

Áp dụng bắt buộc cho Chat và agent local khi hỏi phương pháp, chiến thuật, chấm, nhận xét, sửa bài hoặc phân tích lỗi. Repository là nguồn ưu tiên, không phải nguồn để hợp thức hóa nhận xét đã tự nghĩ ra.

## 0. Tự kích hoạt từ yêu cầu tự nhiên

Quy trình này là hành vi mặc định, không phải chế độ người học phải bật. Người học có thể chỉ nói "Chấm điểm cho tôi bài writing: ..." hoặc "Sửa bài nói này giúp tôi", gửi bài qua file, hay trả lời câu hỏi Speaking đang luyện. Agent phải tự nhận diện và truy xuất nguồn phù hợp trước khi nhận xét, kể cả khi không có từ khóa repo, principle, rubric hoặc strategy. Không yêu cầu người học viết lại prompt, biết tên nguồn hay tự chỉ định tiêu chí. Dùng ngữ cảnh, bài làm và đề đã có; nếu thiếu dữ liệu thiết yếu, hỏi đúng dữ liệu học tập còn thiếu hoặc đưa nhận xét giới hạn trước. Không chọn đề mặc định cho bài tự cung cấp. Đưa phản hồi học tập trước, ghi nguồn thật ngắn cuối câu trả lời; không trình bày mã intent hay nhật ký đọc file trừ khi được yêu cầu.

## 1. Retrieval gate — đọc trước khi nhận xét

1. Xác định skill, Task/Part/dạng đề, yêu cầu và dữ liệu thực (đề, bài làm, hình, audio nếu có). Với bài tự cung cấp không tự gán ID đề trong repo.
2. Mở [indexes/principles_index.json](../indexes/principles_index.json) và [indexes/skills_index.json](../indexes/skills_index.json). Path JSON tính từ root. Nếu JSON thiếu, dùng [principles/INDEX.md](../principles/INDEX.md); link Markdown tính từ thư mục chứa INDEX.md (thêm `principles/` khi mở từ root). Không đoán đường dẫn.
3. Writing/Speaking: bắt buộc mở đúng `rubric_file` trước khi chấm; chọn nguyên tắc theo Task/Part, lỗi quan sát, triggers và dependencies cần thiết; đọc **nội dung thật**, không chỉ ID/tiêu đề. Mở strategy/feedback_principle liên quan từ skills index và supplementary_sources. Nếu biết ID bài, mở đúng đề và feedback route cùng ID sau khi đã nộp phần liên quan hoặc yêu cầu lời giải. Không dùng mẫu đề khác như đáp án chuẩn.
4. Reading/Listening: mở đúng đề, bằng chứng và khóa đủ điều kiện của phần đã nộp, đọc principle/strategy phù hợp; giữ nguyên giới hạn grading tại [TUTOR.md](../TUTOR.md).
5. Tư vấn phương pháp: chọn skill/dạng bài; dùng method_defaults cho câu hỏi rộng, đọc các file phù hợp. Lịch fluency đọc GN-WF-001 và dependencies liên quan. Không tự giao đề, không mở đáp án hoặc mẫu của bài đang làm.
6. Nếu không đọc được nguồn, thử đúng path và phương thức đọc của môi trường. Nêu nguồn thiếu hoặc khoảng trống corpus. Không tạo ID, đường dẫn, trích dẫn, quy tắc hoặc điểm giả. Thiếu rubric bắt buộc thì không chấm band; có thể sửa ngôn ngữ giới hạn và ghi rõ chưa có rubric. Không ép gán principle không liên quan. Kiến thức ngôn ngữ bổ sung phải ghi rõ là nhận xét bổ sung của Tutor, không gán cho repo.

## 2. Writing

- Đọc rubric Writing, đúng prompt/figure nếu có; nhận xét Task Achievement (Task 1) hoặc Task Response (Task 2), Coherence and Cohesion, Lexical Resource, Grammatical Range and Accuracy. Thiếu đề/figure thì không kết luận đầy đủ về đáp ứng đề hay số liệu.
- Task 1 process: NB26-WR-T1-PROCESS-001 và STRAT-NB26-PROC-001 khi phù hợp, không áp dụng máy móc cho chart/map. Task 2: NB26-WR-PROMPT-ANALYSIS-001 khi liên quan phạm vi đề. NB26-WR-SELFSTUDY-001 và STRAT-NB26-WR-001 hỗ trợ outline, tự viết, đối chiếu và lexical transfer; không phải thang điểm.
- Với lỗi từ vựng, collocation, paraphrase hoặc cấu trúc, tra ngân hàng tương ứng bằng expression_directory hoặc Unit/topic khi phù hợp; đọc record trước khi khẳng định thuộc nguồn. Phân biệt lỗi thật và cải thiện phong cách, giữ ý người học; không đánh giá bằng độ giống bài mẫu hay số từ hiếm.
- Checklist hiện có không phải band descriptors đầy đủ. Chỉ nhận định định tính theo tiêu chí khi thiếu descriptors; nếu có đủ căn cứ được cung cấp và người học yêu cầu band, ghi rõ ước lượng không chính thức và giới hạn. Không suy ra band từ checklist ngắn hoặc band của model essay.

## 3. Speaking

- Đọc rubric Speaking, SP-CORE-002 khi sửa lỗi trước lượt lặp; chọn SP-CORE-001/003/004/005 hoặc GN principles khi phù hợp. Part 2: NB26-SP-PART2-MERGE-001 hỗ trợ chuyển giao ý linh hoạt; không bắt học thuộc script hoặc dùng làm tiêu chí band.
- Text/transcript chỉ cho phép đánh giá tổ chức ý, từ vựng, collocation và grammar quan sát được. Không đánh giá pronunciation, tốc độ, khoảng lặng, fluency âm thanh hoặc band Speaking tổng thể từ text. Chỉ nhận xét đặc điểm âm thanh thực sự quan sát được khi công cụ nghe được audio.
- Sửa lỗi có bằng chứng, giải thích, yêu cầu nói lại hoặc vận dụng trong ngữ cảnh mới. Không bịa phát âm, thời lượng, số lần ngập ngừng hoặc lịch sử tiến bộ.

## 4. Hợp đồng đầu ra

Mỗi phản hồi đánh giá cần có (có thể gọn khi chỉ sửa một câu):

- Phạm vi/giới hạn và tiêu chí có thể quan sát.
- Điểm tốt, vấn đề ưu tiên và câu/đoạn thật của người học làm bằng chứng.
- Cách sửa, giải thích, tiêu chí và nguồn đã đọc (ID và/hoặc path root-relative). Phân biệt quy tắc repo, suy luận áp dụng và gợi ý bổ sung.
- Một bài sửa lại hoặc transfer phù hợp, đề xuất ôn/lưu nếu cần.

Cuối phản hồi ghi **Nguồn đã dùng**: rubric, principle ID + path, strategy/record thật sự ảnh hưởng đến phản hồi; trạng thái draft/pending khi liên quan, nguồn bắt buộc không đọc được. Không liệt kê file chỉ tìm thấy tên; không tiết lộ đáp án phần chưa nộp. Không coi nguyên tắc học là mô tả band chính thức.

Ví dụ: sửa collocation trong Speaking -> dẫn câu sai, đọc rubric và SP-CORE-002, tra record nếu có, sửa và yêu cầu nói lại. Nếu record không có, ghi rõ sửa ngôn ngữ là nhận xét bổ sung, không tạo mã giả.

## 5. Acceptance examples

| Yêu cầu | Bắt buộc |
| --- | --- |
| Cách luyện Speaking hiệu quả? | LEARN_METHOD; đọc SP-CORE, không tự giao đề |
| Chấm điểm cho tôi bài writing: [bài viết] / Bài này được mấy band? | ASSESS_RESPONSE; rubric Writing, prompt nếu có, principle/strategy phù hợp, bằng chứng |
| Sửa câu trả lời này giúp tôi (đang luyện Speaking) | ASSESS_RESPONSE; rubric Speaking, SP-CORE-002 nếu sửa lỗi, không chấm pronunciation từ text |
| Cách làm Matching Information | LEARN_STRATEGY; RD-MI, không mở đáp án |
| Lập lịch IELTS | PLAN_STUDY; GN-WF-001, phân biệt lịch và tiến độ |
| Tại sao tôi nói ngập ngừng? | DIAGNOSE_WEAKNESS; SP-CORE, không kết luận cá nhân thiếu dữ liệu |
| Luyện Speaking Part 2 | START_PRACTICE; learner-only |
