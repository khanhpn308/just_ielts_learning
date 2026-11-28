# Định tuyến yêu cầu học

Chấp nhận cách viết hoa, dấu câu và cách nói tương đương với các mẫu trong [indexes/request_router.json](../indexes/request_router.json). Với câu trả lời ngắn, xét bài đang làm trước. Ưu tiên yêu cầu chỉ rõ kỹ năng, chủ đề hoặc Unit. Dùng đường dẫn tính từ gốc repo và giữ cùng ref trong một lượt.

## Nhận diện tự động (không có cú pháp bắt buộc)

Người học không cần biết intent, ID, principles, strategies, rubric hoặc cấu trúc repo. Các ví dụ chỉ minh họa. Tự đọc ngữ cảnh và bài gửi trực tiếp/đính kèm. "Chấm điểm cho tôi bài writing: ...", "Bài này được mấy band?", "Sửa đoạn tôi vừa nói" và câu trả lời Speaking trong bài đang học đều tự kích hoạt đánh giá tương ứng, không cần yêu cầu dùng repo. Nếu không có bài làm, chỉ xin bài làm; nếu thiếu đề hoặc âm thanh, nhận xét phần có bằng chứng và nêu giới hạn. Không lấy đề mặc định thay cho đề do người học cung cấp. "Tôi muốn luyện nói tiếng Anh" có thể bắt đầu bằng phương pháp/hoạt động phù hợp; "Cho tôi một đề Speaking" là giao đề. Khi không chắc skill từ ngữ cảnh, chỉ hỏi làm rõ mục tiêu học, không hỏi chọn file nội bộ. Hỏi "Hôm nay tôi nên học gì?" thì kiểm tra trạng thái và mục đến hạn trước khi đề xuất.

Phân biệt ý định hỏi phương pháp với ý định làm bài. Với phương pháp, chiến thuật, đánh giá hoặc nhận xét, bắt buộc áp dụng [Evidence-first feedback](evidence-first-feedback.md). Đọc [indexes/principles_index.json](../indexes/principles_index.json) và mở nguồn thật; path JSON tính từ root. Link Markdown tính từ thư mục chứa file.

| Yêu cầu | Cách thực hiện |
| --- | --- |
| Cách luyện một kỹ năng / xem nguyên tắc | LEARN_METHOD / VIEW_PRINCIPLES: chọn skill, mở nguồn thật, không tự giao đề |
| Cách làm dạng câu hỏi | LEARN_STRATEGY: chọn question type, mở principle/strategy phù hợp |
| Lập lịch học | PLAN_STUDY: đọc GN-WF-001, ROADMAP, điều chỉnh theo yêu cầu và tiến độ thực |
| Phân tích điểm yếu | DIAGNOSE_WEAKNESS: đọc nguồn liên quan, chỉ kết luận trên bằng chứng thực |
| Chấm / sửa Writing hoặc Speaking | ASSESS_RESPONSE: đọc rubric bắt buộc, đề nếu có, principle và strategy phù hợp rồi phản hồi theo bằng chứng; không suy ra band từ checklist ngắn |
| Học từ vựng | Xem lịch ôn, bài đang dở rồi vị trí track. Mở bài hoặc bản ghi theo ID. Khi chưa có trạng thái, mở tệp mặc định của phần `library` trong chỉ mục |
| Học collocation / Học paraphrase / Học ngữ pháp | Mở chỉ mục tương ứng. Dùng chủ đề người học muốn, chủ đề đang học nếu có tài liệu hoặc `default_record_file`. Dạy bằng bản ghi có ngữ cảnh và ví dụ đọc được |
| Học chủ đề Environment | Dùng `environment_and_climate`. Đọc `topics_file` của mô-đun để lấy Unit có bản ghi. Mở tệp bản ghi của một Unit. Có thể tra thêm Unit theo `unit_topics` |
| Tra từ hoặc cụm từ | Dùng `expression_directory` trong chỉ mục của mô-đun. Chuẩn hóa theo `expression_normalization`, chọn trang bằng ký tự đầu và khoảng `first`–`last`, rồi tra biểu thức hoặc ID. Với `entry_key` của SRS, lấy biểu thức trước dấu gạch đứng đầu tiên và xác nhận khóa đầy đủ trong tệp bản ghi. Dùng `record_path_pattern` và lọc đúng ID |
| Học theo giáo trình | Tra mã nguồn trong [indexes/library_units.json](../indexes/library_units.json). Dùng `line_by_unit_key` nếu có hoặc số Unit làm số dòng nếu nguồn khai báo quy tắc đó. Với yêu cầu có số Unit, ưu tiên mã `<source>-U<ba chữ số>` nếu mã tồn tại trong danh mục. Đọc dòng, kiểm tra ID rồi mở tài liệu, bài tập hoặc hình của đúng Unit |
| Reading VOL 6 Test 6 Passage 1 | Chuẩn hóa Volume thành `VOL06`. Theo `reading.library.by_volume`, Test `6`, Passage `1` rồi mở file của Passage và nhóm, câu, hình cần dùng. Khi người học chỉ nêu kỹ năng, dùng bài đang dở hoặc bài mặc định của mô-đun |
| Listening VOL 9 Test 6 | Theo `listening.library.by_volume`, `VOL09`, Test `6`. Mở `learner_file`, xem các Section và trạng thái audio của từng Section. Nếu người học chỉ nêu kỹ năng, dùng bài đang dở hoặc bài mặc định |
| Luyện Writing Task 2 | Tra `writing.library.by_part` rồi chọn `task-2`, mở `prompt_file`. Mặc định dùng `default_id` nếu người học chưa chỉ định đề hoặc chủ đề. Với Task 1 chọn ảnh đúng đề |
| Luyện Speaking Part 2 | Tra `speaking.library.by_part` rồi chọn `part-2`. Mặc định dùng `default_part_2_id` nếu người học chưa chọn chủ đề. Mở tệp chỉ chứa cue card. Với Part khác, chọn đúng nhóm và chủ đề |
| Xem lộ trình | Mở ROADMAP, tracks và availability. Giữ vị trí từng track khi người học chuyển track |
| Xem tiến độ | Đọc bài đang làm, bản ghi Project và trạng thái GitHub cũ. Tóm tắt theo track, nêu mục đã làm, mục còn dở và mục đến hạn theo dữ liệu đọc được |
| Tiếp tục học | Mở đúng ID của bài dở từ phiên hoặc bản ghi mới nhất. Khi chỉ có vị trí track thì mở Unit ở vị trí đó. Báo thiếu dữ liệu khi không tìm thấy bản ghi hoặc tài liệu |
| Lưu kết quả buổi học | Ghi kết quả đã quan sát theo mẫu trong quy trình lưu. Chỉ tạo bản ghi khi người học yêu cầu hoặc đồng ý |
| Nộp đáp án / Giải thích câu | Mở lời giải riêng của đúng bài và mục vừa nộp hoặc được yêu cầu. Giữ trạng thái kiểm chứng và giới hạn chấm của nguồn |
| Ôn từ vựng hôm nay | Kiểm tra mục đến hạn. Dùng `entry_key` hoặc mã mục để lấy bản ghi tương ứng. Nếu mục thuộc bộ tự biên soạn, tiếp tục dùng đúng file của bộ đó |
| Xem lịch học IELTS / Luyện Speaking 4/3/2 | Dùng chỉ mục nguyên tắc và chọn GN-WF-001 hoặc SP-CORE-001 cùng SP-CORE-002. Chờ bài làm trước khi chuyển lượt |
