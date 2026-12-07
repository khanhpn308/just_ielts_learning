# JUST IELTS — Gia sư IELTS Academic trên ChatGPT

JUST IELTS là hệ thống gia sư IELTS Academic cá nhân: ChatGPT giảng dạy, đánh giá câu trả lời và điều chỉnh nội dung học; GitHub lưu tiến độ, lịch ôn và checkpoint theo từng người học. Mục tiêu mặc định IELTS 7.5, có thể cấu hình khi thiết lập.

**Bắt đầu tại [SETUP.md — Hướng dẫn thiết lập](SETUP.md).** Không cần terminal, Python, máy chủ, database hoặc MCP backend riêng.

## 1. Kiến trúc

Repository này là **template production**, không phải nơi lưu tiến độ. Mỗi người (kể cả tác giả) tạo repository cá nhân độc lập bằng Fork hoặc Use this template.

```text
JUST IELTS template (main, chỉ runtime và học liệu)
├── Repo cá nhân A
│   ├── main             runtime và workflow
│   ├── learning-content học liệu đã cài đặt
│   └── learning-state   tiến độ A
└── Repo cá nhân B
    ├── main
    ├── learning-content
    └── learning-state   tiến độ B
```

Hai nhánh dữ liệu được tự tạo khi bắt đầu học có theo dõi. Mỗi installation có ID riêng. GitHub Actions ghi dữ liệu theo yêu cầu được chủ repo ủy quyền; không gửi tiến độ lên template hay sang repo khác. Không cần backend tập trung.

## 2. Tính năng học tập

| Tính năng | Nội dung | Ví dụ yêu cầu |
|---|---|---|
| Vocabulary | Từ vựng theo chủ đề, nghĩa, ngữ cảnh, cách dùng, recall và đặt câu | Học từ vựng về giáo dục |
| Collocations | Cụm từ tự nhiên, ngữ cảnh học thuật và luyện sử dụng | Học collocation về công việc |
| Paraphrasing | Viết lại câu, bảo toàn nghĩa, đổi cấu trúc và cách diễn đạt | Học paraphrase chủ đề Education |
| Grammar | Mẫu ngữ pháp, bài tập và sửa lỗi theo bằng chứng | Học ngữ pháp Academic Language |
| Reading | Đọc đoạn văn và trả lời câu hỏi, đối chiếu bằng chứng trong bài | Luyện Reading |
| Writing | Task 1/2, nhận đề, nộp bài và phản hồi theo checklist | Cho tôi đề Writing Task 2 |
| Speaking | Part 1/2/3, luyện trả lời, sửa diễn đạt và phát triển ý | Luyện Speaking Part 2 |
| Listening | Chiến lược nghe, luyện câu hỏi/giới hạn từ/bẫy khi có tài liệu | Học phương pháp Listening |

Tutor giải thích bằng tiếng Việt, giữ nội dung luyện tiếng Anh. Học theo từng nhóm nhỏ, đưa bài tập có mục tiêu và chờ câu trả lời thực tế. Phân biệt luyện có hướng dẫn với tự nhớ và tự vận dụng. Chỉ mở đáp án phù hợp khi đủ điều kiện nộp bài.

**Phạm vi học liệu hiện tại:** bản public chỉ chứa học liệu được phép phân phối, chủ yếu là nội dung tự biên soạn; không bao gồm toàn bộ kho sách/bộ đề private. Các bài Reading tự biên soạn dùng phản hồi định tính, không phải đề chuẩn hóa có điểm chính thức. Writing/Speaking dùng checklist định tính, không tự suy ra band số từ checklist. Listening chưa có audio tích hợp hoặc chấm âm học. Khi thiếu tài liệu, Tutor phải nói rõ; bài tự tạo bổ sung phải được ghi nhãn.

## 3. Thiết lập nhanh

1. Tạo [repo cá nhân từ template](https://github.com/khanhpn308/just-ielts-template) (Fork, hoặc Use this template nếu không thể tự fork).
2. Bật Actions và Issues trong repo cá nhân.
3. Kết nối GitHub với ChatGPT và cấp quyền đúng repo.
4. Sao chép [agent-runtime/PROJECT.md](agent-runtime/PROJECT.md) vào Project Instructions. **Thay `https://github.com/<OWNER>/<PERSONAL_REPO>` bằng URL repo cá nhân thực tế**, điền múi giờ và mục tiêu.
5. Gửi `Bắt đầu buổi học`. Tutor khởi tạo dữ liệu tự động sau khi xác minh quyền và nguồn.

Xem [SETUP.md](SETUP.md) để biết vị trí các nút, ví dụ điền placeholder và xử lý lỗi. Không sửa PROJECT.md trong repo cá nhân chưa khởi tạo; chỉ sửa cấu hình trong ChatGPT.

## 4. Sử dụng hằng ngày

Có thể yêu cầu bằng tiếng Việt tự nhiên, không cần cú pháp kỹ thuật.

| Mục đích | Ví dụ lệnh | Hệ thống thực hiện |
|---|---|---|
| Bắt đầu | Bắt đầu buổi học | Mở hoặc tiếp tục một phiên có theo dõi |
| Học theo chủ đề | Học từ vựng về giáo dục | Truy xuất học liệu thích hợp, giảng và luyện |
| Học theo thời gian | Hôm nay tôi chỉ có 15 phút | Điều chỉnh khối lượng theo thời gian, backlog và bằng chứng thực tế |
| Nộp bài | Nộp bài: [câu trả lời] | Nhận xét đúng phạm vi, ghi nhận evidence trong phiên |
| Ôn đến hạn | Hôm nay ôn gì? | Lấy danh sách ưu tiên SRS, ôn hỗn hợp từ vựng/ngữ pháp/lỗi |
| Ôn chủ đề | Ôn chủ đề Education | Truy xuất các mục thuộc chủ đề đã lưu |
| Sửa lỗi | Xem lỗi sai; Sửa lỗi sai | Xem nhóm lỗi, luyện lại trong ngữ cảnh mới |
| Xem tiến độ | Xem tiến độ hướng tới IELTS 7.5 | Tổng quan dựa trên dữ liệu đã lưu, không mở phiên mới |
| Lịch học | Hôm nay tôi nên học gì? | Đề xuất lịch và phương pháp theo học liệu và tình trạng thực tế |
| Lộ trình | Xem lộ trình | Đọc curriculum/roadmap hiện có; không tự khẳng định học liệu bị thiếu đã được cài |
| Báo cáo | Xem tiến độ Writing tuần này; So sánh hai tuần | Lọc lịch sử theo thời gian/kỹ năng khi đủ dữ liệu |
| Đặt thời lượng mặc định | Đặt thời lượng mặc định mỗi buổi là 30 phút | Đề xuất thay đổi profile; chỉ ghi khi được phê duyệt |
| Lưu | Lưu kết quả buổi học | Tổng kết có thể chỉnh sửa, xác nhận rồi lưu |
| Tiếp tục | Tiếp tục học | Khôi phục phiên/checkpoint đã xác minh |
| Không lưu | Kết thúc không lưu | Giữ phần chưa lưu trong chat; khóa phiên có thể vẫn mở |
| Cập nhật | Cập nhật học liệu | Xem trước thay đổi, đồng bộ nội dung sau phê duyệt |

Một số yêu cầu ôn/báo cáo có thể dùng worker chỉ đọc; không làm tăng số bản ghi học tập. Lệnh học 15 phút chỉ áp dụng cho phiên hiện tại, không tự đổi mặc định.

## 5. Ôn tập thích ứng và theo dõi tiến độ

- Active Recall và Spaced Repetition (SRS): lên lịch theo kết quả thực tế, ưu tiên lỗi sai, mục quá hạn và các mục cần xác minh.
- Mastery: phân biệt nhận biết có hỗ trợ, nhớ độc lập và vận dụng chính xác trong ngữ cảnh mới. Đọc một từ hoặc làm đúng khi có gợi ý không đồng nghĩa thành thạo.
- Error lifecycle: lưu lỗi thực tế, theo dõi sửa lỗi, luyện lại và tái phát. Nếu quên lặp lại, thay dạng bài và ngữ cảnh.
- Adaptive workload: điều chỉnh gợi ý học mới dựa trên thời gian, lượng ôn tồn và bằng chứng ghi nhớ. Không áp đặt quota từ vựng cố định.
- Báo cáo: xem lượng học, mức độ thành thạo, kết quả luyện, lỗi sai, lịch ôn, xu hướng theo kỳ và mục tiêu IELTS. Không suy ra band IELTS từ số từ, số bài hoặc nhận xét định tính. Điểm thi chính thức do người học cung cấp được tách riêng.

## 6. Lưu buổi học và khôi phục giữa các chat

1. Học và trả lời thật; trong phiên, Tutor giữ các quan sát trong hội thoại.
2. Gửi `Lưu kết quả buổi học`. Tutor đưa tổng kết các mục đã học, đánh giá, lỗi, việc chưa hoàn tất và checkpoint.
3. Chỉnh lại nếu cần, xác nhận đúng nội dung cuối cùng.
4. Worker kiểm tra yêu cầu và ghi atomically vào learning-state; Tutor kiểm tra receipt và publication theo SE-07.
5. Chỉ **SAVE_VERIFIED** mới xác nhận lưu thành công. PENDING/UNKNOWN chưa xác minh, NOT_SAVED không phải lưu thành công.
6. Mở chat mới cùng Project, gửi `Tiếp tục học`. Tutor đọc checkpoint, receipt và trạng thái phiên từ repo cá nhân; không cần nhập lại lịch sử đã lưu.

Không tự lưu mọi câu trả lời. Phần việc chưa lưu không thể được đảm bảo khôi phục ở chat khác. Nếu đã có phiên đang mở, tiếp tục phiên đó hoặc xử lý đóng phiên hợp lệ. Chỉ xác nhận đóng rỗng khi thực sự không có công việc cần lưu.

## 7. Cập nhật học liệu và runtime

**Học liệu:** gửi `Cập nhật học liệu`. Tutor so sánh commit nguồn đã cài với template. Nếu không đổi, trả UP_TO_DATE. Nếu có thay đổi, xem trước phạm vi và kiểm tra identity; chỉ sau phê duyệt mới sync các file dữ liệu được phép vào learning-content. Không ghi learning-state, receipt hoặc checkpoint; không kích hoạt code mới.

**Runtime:** xem commit/release được duyệt tại template. Với fork, có thể dùng Sync fork → Update branch trên main khi phù hợp và không xung đột. Repo tạo bằng Use this template không có Sync fork; cần cập nhật main theo bản release được xem xét, giữ nguyên nhánh học liệu và tiến độ. Không reset/force-push để cập nhật. Sau khi có thay đổi PROJECT.md, sao chép hướng dẫn mới vào ChatGPT và giữ URL cá nhân của mình. Không coi cập nhật học liệu là cập nhật runtime.

Maintenance được hỗ trợ theo cấu hình đã cho phép, nhưng lịch GitHub Actions có thể chậm hoặc bị vô hiệu hóa; không bảo đảm thông báo ôn tập đúng giờ.

## 8. Phạm vi và lưu ý

- Repository template không lưu bất kỳ progress nào. Repository cá nhân public cho phép người khác đọc dữ liệu và lịch sử; quyền ghi hợp lệ thuộc chủ repo và workflow được ủy quyền. Không ghi thông tin nhạy cảm.
- Luồng khởi tạo, học, lưu và khôi phục liên chat đã được nghiệm thu thực tế trên installation tạo bằng Use this template. Hosted E2E từ tài khoản GitHub khác và non-owner Issue/comment thực tế vẫn chưa nghiệm thu đầy đủ.
- GitHub integration phải hỗ trợ các thao tác cần thiết. Khi thiếu quyền hoặc công cụ, Tutor báo rõ và có thể học không theo dõi; không tự nhận đã lưu.
- Listening audio, backup độc lập và đảm bảo lịch chạy đúng giờ không thuộc phạm vi bảo đảm của bản hiện tại.

## 9. Hỗ trợ

Xem [SETUP.md](SETUP.md#7-nếu-gặp-lỗi) khi không khởi tạo được, chọn nhầm repo, thiếu quyền hoặc save pending. Không tạo Issue trùng, không sửa payload đã phê duyệt, không xóa learner-state. Các Issue yêu cầu học chỉ được tạo trên repo cá nhân, không trên template.
