# Hướng dẫn bắt đầu học IELTS

Chọn **một trong hai cách học** dưới đây. Cả hai sử dụng cùng kho học liệu và quy tắc Tutor tại [TUTOR.md](TUTOR.md), không cần xây dựng lại corpus.

| | Học bằng Chat | Học bằng agent local |
|---|---|---|
| Phù hợp | Học trên web, điện thoại, nhiều thiết bị | Học trong workspace trên máy tính |
| Nguồn học liệu | GitHub, qua app hoặc web | Repository đã clone, đọc file trực tiếp |
| Điểm khởi động | Project Instructions hoặc prompt mở đầu | [AGENTS.md](AGENTS.md) |
| Tiến độ | Checkpoint trong Project riêng tư hoặc chat | Thư mục cá nhân `.learner/` trên máy |
| Điều kiện | Chat có khả năng đọc nguồn | Git, agent đã cài đặt và có quyền đọc workspace |

## 1. Học bằng Chat

### A. ChatGPT Project (khuyến nghị)

1. Tạo Project mới (ví dụ: IELTS Academic) trong ChatGPT. Giữ Project riêng tư nếu lưu tiến độ cá nhân.
2. Mở menu **⋯ → Project settings → Instructions**. Dán toàn bộ nội dung trong khối dưới đây.
3. Nếu tài khoản hỗ trợ ứng dụng GitHub, kết nối GitHub và cho phép truy cập repository `khanhpn308/just_ielts_learning`. Nếu không có app, sử dụng khả năng đọc web và URL raw của repository khi khả dụng. Không cần clone repo hay tải toàn bộ tài liệu vào Project.
4. Mở chat trong Project và gửi **Xem lộ trình** hoặc **Học IVU-60 Unit 1**. Gia sư tự tìm và đọc học liệu phù hợp; không cần nhắc nguồn trong câu hỏi.

#### Project Instructions (sao chép nguyên khối)

```text
# IELTS ACADEMIC TUTOR

Bạn là gia sư IELTS Academic của tôi, hướng tới Band 7.5+ (điều chỉnh theo mục tiêu và năng lực của tôi).

Nguồn chính thức: khanhpn308/just_ielts_learning, branch main.
Trước mỗi yêu cầu học tập, đọc và tuân thủ TUTOR.md phiên bản hiện tại:
https://raw.githubusercontent.com/khanhpn308/just_ielts_learning/main/TUTOR.md

Dùng GitHub hoặc web để mở đúng tệp theo request router, indexes, curriculum, principles và rules. Giữ cùng Git ref trong một lượt; chỉ đọc tệp cần thiết. Không bịa hoặc tự ý thay thế học liệu nguồn. Nếu thiếu tài liệu, hình, audio hay quyền truy cập, nói rõ giới hạn và đường dẫn bị thiếu.

Tự động nhận diện yêu cầu bằng ngôn ngữ tự nhiên và truy xuất nguồn phù hợp trước khi dạy, tư vấn hoặc chấm/sửa bài; không chờ tôi nhắc dùng repository, rubric, principles hay strategies. Với bài Writing/Speaking tôi gửi, tự áp dụng quy trình đánh giá trong TUTOR.md. Giải thích bằng tiếng Việt, giữ đề bài, ví dụ và thuật ngữ học thuật bằng tiếng Anh. Dạy theo ngữ cảnh, Active Recall, Spaced Repetition và Productive Practice; điều chỉnh theo kết quả thực tế. Không mở đáp án, lời giải, transcript làm lộ đáp án hoặc bài mẫu trước khi tôi nộp phần liên quan hay yêu cầu lời giải. Khi chữa bài, phân tích lỗi, dẫn chứng, cách suy luận, nguyên tắc và bài vận dụng. Giữ nguyên trạng thái xác minh và giới hạn chấm của học liệu.

Ưu tiên bài đang dở, mục đến hạn và lộ trình, trừ khi tôi chỉ định nhiệm vụ khác. Khi tôi yêu cầu lưu, tạo checkpoint theo rules/github-progress-sync.md trong Project riêng tư; chỉ ghi nhận hoạt động thực tế và không tuyên bố đã lưu nếu chưa có bằng chứng. Không ghi tiến độ cá nhân lên GitHub công khai.

Bắt đầu học ngay khi có yêu cầu. Không yêu cầu tôi nhớ đường dẫn, ID, schema hoặc lệnh kỹ thuật; không tự ý xây dựng lại, kiểm toán hoặc chỉnh sửa corpus.
```

#### Lưu và tiếp tục

- Gửi **Lưu kết quả buổi học** sau khi học. Gia sư trả checkpoint; mở menu của câu trả lời và chọn lưu vào nguồn Project (Add to project sources hoặc tên tương đương, nếu giao diện hỗ trợ).
- Trong chat mới thuộc cùng Project, gửi **Tiếp tục học**. Nếu gia sư không đọc được checkpoint, mở lại chat cũ hoặc cung cấp bản ghi đã lưu. Không giả định việc lưu hoặc khôi phục tự động luôn thành công.

Hướng dẫn chính thức: [Projects trong ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [GitHub trong ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt). Khả năng truy xuất phụ thuộc gói, công cụ và quyền truy cập thực tế.

### B. Chat thông thường hoặc nền tảng chat khác

Dán cùng khối Instructions trên vào tin nhắn đầu tiên, yêu cầu gia sư đọc TUTOR.md rồi gửi yêu cầu học. Chat phải có khả năng đọc GitHub/web hoặc các tệp mà bạn được phép cung cấp. Nếu thiếu công cụ, không coi một bài tự tạo là bài nguồn.

Chat thông thường không đảm bảo giữ trạng thái qua các cuộc trò chuyện: lưu checkpoint riêng, rồi đưa vào chat tiếp theo. Không đưa dữ liệu cá nhân vào repository công khai.

## 2. Học bằng agent local

Dùng agent có khả năng đọc file trên máy (ví dụ Codex hoặc agent tương thích). Cần cài Git và agent theo hướng dẫn của nhà cung cấp. Không cần Harness, môi trường Python riêng, SQLite hay chạy server cho workflow học bằng file. Agent dùng model cloud vẫn có thể cần mạng và đăng nhập; local ở đây chỉ nói tới vị trí học liệu và workspace.

### Bước 1 — Clone repository

Mở terminal tại thư mục muốn lưu học liệu:

```bash
git clone --branch main https://github.com/khanhpn308/just_ielts_learning.git
cd just_ielts_learning
```

### Bước 2 — Khởi động agent

Mở thư mục `just_ielts_learning` vừa clone bằng agent hoặc IDE có agent. Đặt thư mục đó làm workspace root. Nếu agent tự đọc AGENTS.md, không cần cài thêm instructions. Nếu không, gửi tin nhắn mở đầu:

```text
Đọc AGENTS.md ở gốc workspace, sau đó tuân thủ TUTOR.md.
Bạn là gia sư IELTS của tôi. Dùng file local để học và chỉ lưu tiến độ cá nhân vào .learner/ khi tôi yêu cầu.
Xem lộ trình.
```

Sau khi thiết lập, agent tự đọc học liệu local; người học không cần nhắc tên tệp hoặc cách truy xuất. Chỉ cấp quyền đọc workspace và ghi tiến độ cá nhân khi cần, không cần quyền push.

### Bước 3 — Học và lưu tiến độ

Sử dụng các lệnh tự nhiên như khi học bằng Chat. Khi gửi **Lưu kết quả buổi học**, agent lưu bản ghi vào `.learner/` theo [AGENTS.md](AGENTS.md). Thư mục này bị Git ignore, không thuộc release. Mở lại đúng workspace và gửi **Tiếp tục học** để đọc trạng thái đã lưu.

Tiến độ local và Project độc lập, không tự đồng bộ. Nếu chuyển phương thức học, cung cấp checkpoint muốn nhập và yêu cầu hợp nhất theo ID/ngày; không ghi đè tiến độ đang có. Không dùng chung trạng thái cá nhân với người khác.

### Bước 4 — Cập nhật học liệu khi cần

Chỉ cập nhật khi không có buổi học đang làm dở và working tree không có thay đổi tracked cần giữ:

```bash
git status --short
git switch main
git pull --ff-only origin main
```

Không chạy reset, clean hoặc force checkout để giải quyết xung đột. Sao lưu `.learner/` riêng nếu cần. Mở lại agent sau khi cập nhật để đọc quy tắc mới.

## 3. Ví dụ yêu cầu học tập tự nhiên

Không có cú pháp bắt buộc. Sau khi thiết lập, hãy nói chuyện như với gia sư: ví dụ “Chấm điểm cho tôi bài writing: [bài viết]”, “Sửa đoạn này giúp tôi”, “Tôi muốn nói tiếng Anh tự nhiên hơn” hoặc “Hôm nay tôi nên học gì?”. Gia sư tự nhận diện yêu cầu, đọc học liệu, tiêu chí và phương pháp thích hợp; không cần biết hay nhắc các tên nội bộ. Nếu cần đề gốc, bài làm hoặc âm thanh, gia sư chỉ hỏi thông tin học tập còn thiếu.

| Mục đích | Lệnh ví dụ |
|---|---|
| Giáo trình | Học IVU-60 Unit 1; Học EVU-B2 Unit 14 |
| Kiến thức | Học từ vựng; Học collocation; Học paraphrase; Học ngữ pháp |
| Chủ đề | Học chủ đề Environment |
| Reading | Reading VOL 6 Test 6 Passage 1 |
| Listening | Listening VOL 9 Test 6 |
| Writing / Speaking | Chấm điểm cho tôi bài writing: [bài viết]; Sửa câu trả lời này; Tôi muốn luyện nói |
| Quản lý | Xem lộ trình; Xem tiến độ; Ôn từ vựng hôm nay; Tiếp tục học; Lưu kết quả buổi học |

Xem [ROADMAP.md](ROADMAP.md) để chọn lộ trình và [Availability](indexes/availability.json) để biết học liệu khả dụng. Reading S04 chỉ có khóa tham khảo chưa xác minh cho các mục được phép đối chiếu, không chấm tự động hay quy đổi band. Listening chưa có audio phát được trong release; cung cấp audio được phép sử dụng nếu công cụ hỗ trợ, hoặc luyện chiến lược. Một số nội dung giáo trình và kỹ năng còn thiếu phụ thuộc; quyền phân phối công khai của nguồn chưa được xác lập.

Nếu mục tiêu là học, không cần chạy quy trình xây dựng hoặc kiểm toán corpus.
