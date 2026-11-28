# IELTS cloud learning v1.2.0

Thư viện IELTS Academic dùng cho hai hình thức học: Chat qua GitHub/web hoặc agent local đọc trực tiếp file trong repository đã clone. Cả hai sử dụng chung học liệu, lộ trình và quy tắc Tutor.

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

## Bắt đầu học

Đọc [SETUP.md — Hướng dẫn thiết lập](SETUP.md) và chọn cách học phù hợp:

| Hình thức | Bắt đầu | Tiến độ |
|---|---|---|
| ChatGPT Project / Chat | Sao chép Instructions trong SETUP.md, truy xuất GitHub hoặc web | Checkpoint riêng tư |
| Agent local | Clone repository, mở workspace và đọc [AGENTS.md](AGENTS.md) | Thư mục `.learner/` local (Git ignore) |

Cả hai dùng chung [TUTOR.md](TUTOR.md). Thử **Xem lộ trình**, **Học IVU-60 Unit 1** hoặc **Reading VOL 6 Test 6 Passage 1**.

## Tài liệu phát hành

- [TUTOR.md](TUTOR.md) hướng dẫn truy xuất và cách dùng đáp án, transcript và bài mẫu.
- [ROADMAP.md](ROADMAP.md) ghi các lộ trình và cách tiếp tục.
- [Availability](indexes/availability.json) ghi số lượng thực sự có thể truy xuất và các phần còn thiếu.
- [Manifest](manifest.json) ghi SHA-256 cho từng tệp trong [danh sách phát hành](deployment-paths.txt).
- [Hướng dẫn triển khai](sources/library-integration.md) ghi các bước dành cho người vận hành. Quyền phân phối công khai của tài liệu nguồn chờ người vận hành xác nhận.
