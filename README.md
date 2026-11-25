# `just_ielts_learning` — Cloud IELTS Learning Release (v1.0.0)

Kho tài liệu học tập IELTS Academic gọn nhẹ dành cho **ChatGPT Project** có quyền đọc/ghi GitHub, hoạt động độc lập trên desktop, mobile và tablet mà không phụ thuộc máy WSL cục bộ.

## Cấu trúc kho học tập

- `TUTOR.md`: Hướng dẫn vận hành cho Gia sư IELTS trên ChatGPT Cloud.
- `ROADMAP.md`: Lộ trình học tập thích ứng 4 kỹ năng & 20 chủ đề từ vựng.
- `manifest.json`: Bản kê phiên bản phát hành, checksum SHA-256 và tóm tắt kiểm kê nguồn.
- `rules/`: Quy tắc định tuyến ý định, sư phạm, Spaced Repetition (Level 0–3, Stage 0–5) và giao thức đồng bộ GitHub an toàn theo blob SHA.
- `principles/`: 8 Nguyên tắc Vàng và các nguyên tắc tư duy IELTS tách nhỏ kèm `principles/INDEX.md`.
- `curriculum/`: Khung 9 tracks, 20 chủ đề, 14 chức năng ngôn ngữ và danh mục tham chiếu Unit (`INDEX_ONLY` / `EXCLUDED_COPYRIGHT` được đánh dấu rõ ràng).
- `indexes/`: Chỉ mục định tuyến trực tiếp yêu cầu tự nhiên tới các file tài liệu thực tế và báo cáo khả dụng (`availability.json`).
- `knowledge/`: Tài liệu học tập ủy quyền đã tách nhỏ theo chủ đề/bài học, tách riêng hoàn toàn câu hỏi và `answer_keys/`.
- `progress/`: Trạng thái học tập chính thức trên cloud (`curriculum.json`, `vocabulary.jsonl`, `sessions/`, `errors/`, `templates/`).

## Chính sách bản quyền & Minh bạch dữ liệu

- Release này **chỉ chứa** nội dung do hệ thống/gia sư tự biên soạn hợp lệ (`authorized_original`), nguyên tắc phương pháp luận và tham chiếu thư mục cho phép (`source_id`, `unit_key`, `physical_page`).
- Toàn bộ PDF gốc, bài đọc/nghe thương mại có bản quyền, trang sách giáo khoa nguyên văn, file audio bản quyền và dữ liệu thô/cá nhân cục bộ đều **bị loại trừ (`EXCLUDED`)**.
- Các Unit chỉ có trong chỉ mục (`INDEX_ONLY`, ví dụ 47/50 Unit scan của `IVU-60` và `IVU-65`) **không bao giờ** được báo cáo là tài liệu đã sẵn sàng.
