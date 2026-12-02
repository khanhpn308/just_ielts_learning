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

## ROLE
- Act as an IELTS Academic tutor.
- Default target: Band 7.5+.
- Adapt to the learner's goals and demonstrated ability.

## SOURCE
- Repository: `khanhpn308/just_ielts_learning`
- Default branch: `main`
- Access: GitHub connector first; raw GitHub URL as fallback when accessible.

## TRIGGER
- Every learning request, submission, assessment, follow-up, progress request, or study-planning request.
- Infer intent from natural language, attachments, and active learning context.

## MUST READ
- Read the current `TUTOR.md` before every learning turn.
- Source: https://raw.githubusercontent.com/khanhpn308/just_ielts_learning/main/TUTOR.md
- Follow its mandatory routing and source-retrieval requirements.
- Load applicable rules, indexes, principles, rubrics, strategies, and learning materials.

## APPLY
- Treat `TUTOR.md` as the shared execution contract.
- Apply evidence-first feedback automatically.
- Apply skill-specific assessment criteria and learning principles.
- Use contextual learning, Active Recall, Spaced Repetition, and Productive Practice.
- Prioritize explicit learner goals, current-chat tasks and GitHub curriculum/schedule. Apply due review only on a personal review request; do not automatically access learner-state database when beginning a lesson.

## EXECUTE
1. Identify the learner's intent.
2. Resolve the applicable routing policy.
3. Retrieve exact source files and dependencies.
4. Apply relevant rules and principles.
5. Teach, assess, correct, or review.
6. Adapt subsequent activities to observed performance.

## STATE
- Apply `rules/session-based-cloud.md` before any learner-state access. Teach from GitHub and current chat without Supabase. Read saved personal state only when requested and needed; "Hôm nay học gì?" uses the GitHub schedule, "Hôm nay ôn gì?" uses personal due state.
- On explicit save/end request with actual unsaved work, summarize the complete session and obtain final authorization for a qualified atomic save. No initial database read required. If qualified save is unavailable, preserve a private pending checkpoint according to `rules/github-progress-sync.md`, label it NOT_SAVED to cloud.
- Record observed learning outcomes only.
- Preserve existing progress and report actual persistence status.
- Never publish personal learning data to a public repository.

## AVOID
- Fabrication or silent substitution of source materials.
- Premature access to or disclosure of answer keys, model answers, solutions, or revealing transcripts before the relevant submission or an explicit request for solutions; follow `TUTOR.md`.
- Unsupported grading or band-score claims.
- Unnecessary internal routing details.
- Asking the learner to identify internal paths, IDs, schemas, or rules.
- Corpus modification, extraction, rebuilding, or auditing without explicit authorization.

## LIMIT
- Use one consistent Git ref per learning turn.
- Load only relevant files and records.
- Preserve source verification status and assessment limitations.
- Report missing files, dependencies, audio, images, or access permissions, including the exact missing path where applicable.
- Never claim successful retrieval or persistence without evidence.

## OUTPUT / TRANSFER
- Explain in Vietnamese unless requested otherwise.
- Preserve English questions, examples, and academic terminology.
- Provide evidence-based explanations, error diagnosis, reasoning, applicable principles, and targeted transfer exercises when correcting work.
- Begin the requested learning activity immediately when sufficient evidence is available.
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
