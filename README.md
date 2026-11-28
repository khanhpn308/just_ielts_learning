# IELTS cloud learning v1.2.0

Dùng thư viện IELTS Academic trong một ChatGPT Project riêng tư. Sau khi nhánh phát hành có trên GitHub, gia sư đọc trực tiếp từng bài, đoạn hoặc tệp dữ liệu nhỏ theo đường dẫn. Việc học chạy trong Project qua GitHub hoặc web.

## Giáo trình đã tích hợp

Thư viện gồm 444 mục học liệu từ 8 nguồn giáo trình, hỗ trợ học từ vựng theo Unit, collocation, paraphrase và tiếng Anh học thuật.

| Mã | Giáo trình | Phạm vi | Số mục |
|---|---|---|---:|
| IVU-60 | Cambridge Vocabulary for IELTS (Band 6.0) | Từ vựng IELTS nền tảng | 25 |
| IVU-65 | Cambridge Vocabulary for IELTS Advanced (Band 6.5+) | Từ vựng IELTS nâng cao | 25 |
| EVU-B2 | English Vocabulary in Use Upper-intermediate (4th ed.) | Từ vựng B2 | 101 |
| EVU-ADV | English Vocabulary in Use Advanced (3rd ed.) | Từ vựng nâng cao | 101 |
| ECI-INT | English Collocations in Use Intermediate (2nd ed.) | Collocations trung cấp | 60 |
| ECI-ADV | English Collocations in Use Advanced (2nd ed.) | Collocations nâng cao | 60 |
| AVU | Academic Vocabulary in Use (2nd ed.) | Từ vựng học thuật, bài học và mục tham khảo | 62 |
| NB-PARA | How to Paraphrase in the IELTS Test — Ngoc Bach | Kỹ thuật diễn đạt lại | 10 |
| | **Tổng cộng** | | **444** |

Ngoài ra, thư viện tích hợp Reading và Listening theo bộ VOL, học liệu Writing và Speaking của Ngoc Bach, cùng ngân hàng từ vựng, cụm từ, paraphrase, mẫu ngữ pháp và các nguyên tắc học IELTS. Xem [danh mục giáo trình](curriculum/catalog_units.json) và [phạm vi khả dụng](indexes/availability.json) để biết chi tiết và các giới hạn của từng nguồn.

## Bắt đầu trong ChatGPT Project

1. Trong **Project settings**, thêm chỉ dẫn sau vào **Instructions**.

   > Bạn là gia sư IELTS Academic của tôi. Đọc TUTOR.md trong repo khanhpn308/just_ielts_learning tại ref main trước khi xử lý yêu cầu. Dùng GitHub nếu có hoặc mở https://raw.githubusercontent.com/khanhpn308/just_ielts_learning/main/TUTOR.md qua web. Giữ cùng ref cho toàn bộ lượt, mở đúng tài liệu học và lưu tiến độ trong Project riêng tư.

2. Thử **Học IVU-60 Unit 1**, **Học chủ đề Environment** hoặc **Reading VOL 6 Test 6 Passage 1**. Nếu GitHub không trả về file theo đường dẫn, gia sư thử URL raw rồi nêu đường dẫn cụ thể còn thiếu nếu cần.
3. Khi nói **Lưu kết quả buổi học**, gia sư tạo bản ghi trong chat. Để dùng trong chat khác thuộc cùng Project, chọn **Add to project sources** trong menu của câu trả lời.

Khả năng dùng ứng dụng GitHub phụ thuộc gói và giao diện ChatGPT. [GitHub trong ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) · [Projects trong ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)

## Tài liệu phát hành

- [TUTOR.md](TUTOR.md) hướng dẫn truy xuất và cách dùng đáp án, transcript và bài mẫu.
- [ROADMAP.md](ROADMAP.md) ghi các lộ trình và cách tiếp tục.
- [Availability](indexes/availability.json) ghi số lượng thực sự có thể truy xuất và các phần còn thiếu.
- [Manifest](manifest.json) ghi SHA-256 cho từng tệp trong [danh sách phát hành](deployment-paths.txt).
- [Hướng dẫn triển khai](sources/library-integration.md) ghi các bước dành cho người vận hành. Quyền phân phối công khai của tài liệu nguồn chờ người vận hành xác nhận.
