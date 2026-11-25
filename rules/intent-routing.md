# Intent Routing & Natural-Language Commands

## 1. Bảng định tuyến nhanh

| Yêu cầu tự nhiên của người học | Ý định chuẩn | Tài liệu ưu tiên trên GitHub |
| --- | --- | --- |
| *"Học từ vựng"* / *"Học 10 từ mới"* | `LEARN_VOCABULARY` | `progress/vocabulary.jsonl` (ôn đến hạn trước) -> `progress/curriculum.json` -> `indexes/vocabulary_index.json` |
| *"Học collocation"* / *"Luyện collocation chủ đề Work"* | `LEARN_COLLOCATION` | `indexes/collocations_index.json` -> `knowledge/collocations/topics/<topic>.json` |
| *"Học paraphrase"* / *"Học paraphrase chủ đề Crime"* | `LEARN_PARAPHRASE` | `indexes/paraphrases_index.json` -> `knowledge/paraphrases/topics/<topic>.json` |
| *"Học theo chủ đề"* / *"Học chủ đề Education"* | `LEARN_TOPIC` | `curriculum/topics.json` -> `knowledge/{vocabulary,collocations,paraphrases}/topics/<topic>.json` |
| *"Học IVU-65 Unit 5"* / *"Học EVU-B2 Unit 14"* | `LEARN_UNIT` | Kiểm tra `curriculum/catalog_units.json` -> báo rõ giới hạn cloud -> mở topic module ủy quyền tương ứng |
| *"Xem tiến độ"* | `VIEW_PROGRESS` | `progress/vocabulary.jsonl` + `progress/curriculum.json` |
| *"Xem lộ trình"* | `VIEW_ROADMAP` | `ROADMAP.md` + `curriculum/tracks.json` + `progress/curriculum.json` |
| *"Chuyển sang ECI-INT"* / *"Chuyển sang lộ trình chính"* | `SWITCH_TRACK` | `curriculum/tracks.json` + `progress/curriculum.json` |
| *"Ôn từ vựng hôm nay"* | `REVIEW_DUE_VOCABULARY` | `progress/vocabulary.jsonl` (`next_review_date <= today`) |
| *"Tiếp tục bài hôm qua"* | `RESUME_LESSON` | `progress/curriculum.json` (`unfinished_lesson`) + `progress/sessions/` |
| *"Làm bài Reading"* / *"Luyện Reading"* | `START_PRACTICE` (Reading) | `indexes/skills_index.json` -> `knowledge/reading/passages/` + `questions/` + `principles/INDEX.md` |
| *"Luyện Writing Task 1/2"* | `START_PRACTICE` (Writing) | `knowledge/writing/tasks/` + `knowledge/writing/rubrics/` |
| *"Luyện Speaking"* | `START_PRACTICE` (Speaking) | `knowledge/speaking/tasks/` + `knowledge/speaking/rubrics/` |
| *"Làm đề Listening"* | `START_PRACTICE` (Listening) | `indexes/availability.json` -> báo rõ chưa có audio trên cloud -> gợi ý `knowledge/listening/strategies/` |
| *"Giải thích câu 3"* / *"Chữa câu 3"* | `REVIEW_ERRORS` | `principles/INDEX.md` + bài đọc/câu hỏi + `answer_keys/` (sau khi nộp) |
| *"Lưu kết quả buổi học"* | `SAVE_PROGRESS` | `rules/github-progress-sync.md` |

## 2. Xử lý câu trả lời ngắn & ngữ cảnh mơ hồ

- Trong khi một bài quiz từ vựng/collocation/paraphrase hoặc bài Reading đang mở, mọi câu trả lời ngắn (*"1 prior knowledge, 2 rote learning"* hoặc *"1 FALSE, 2 TRUE"*) được chấm trực tiếp cho bài đang mở.
- Nếu người học mới mở phiên và gửi đáp án rời rạc mà chưa rõ bài nào, hỏi đúng 1 câu ngắn để xác nhận bài đang làm.
