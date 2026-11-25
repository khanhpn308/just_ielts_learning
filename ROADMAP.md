# Adaptive IELTS Learning Roadmap (`just_ielts_learning`)

Lộ trình học tập thích ứng đa kỹ năng cho mục tiêu dài hạn **IELTS Academic 7.5+**, tối ưu cho ChatGPT Project kết nối GitHub.

## 1. Tài liệu sẵn sàng trên Cloud (Authorized & Ready)

| Nhóm nội dung | Trạng thái trên Cloud | Thư mục truy xuất | Ghi chú |
| --- | --- | --- | --- |
| Nguyên tắc tư duy & 8 Golden Principles | Sẵn sàng (`READY_FOR_EXPORT`) | `principles/` | 7 atomic Reading principles + 8 Golden Principles |
| Từ vựng học thuật theo chủ đề | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/vocabulary/` | Education, Work, Environment, Academic Language (có bài tập & key tách riêng) |
| Collocations theo chủ đề | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/collocations/` | Education, Work, Environment, Academic Language |
| Paraphrases Task 1, Task 2 & Chủ đề | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/paraphrases/` | Education, Work, Crime, Environment, Task 1, Task 2 |
| Reading Academic (Authorized Original) | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/reading/` | `PASSAGE-AUTH-RD01` (TFNG, Matching Info, Completion) + key tách riêng |
| Writing Task 1 & Task 2 | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/writing/` | Đề tự biên soạn + bảng tiêu chí chấm bài |
| Speaking Part 1, 2, 3 | Sẵn sàng (`READY_FOR_EXPORT`) | `knowledge/speaking/` | Bộ câu hỏi & Cue Card + hướng dẫn Knowledge Transfer |
| Listening (Chiến lược không audio) | Hạn chế (chỉ có hướng dẫn) | `knowledge/listening/` | Không lưu MP3 bản quyền trên cloud; chỉ có hướng dẫn phương pháp |

## 2. Trạng thái 8 bộ giáo trình từ vựng (Curriculum Backbone)

Cấu trúc lộ trình giữ nguyên 9 luồng độc lập (`PRIMARY_CORE` gồm `IVU-60 -> IVU-65`, cùng `IVU-60`, `IVU-65`, `EVU-B2`, `EVU-ADV`, `ECI-INT`, `ECI-ADV`, `AVU`, `NB-PARA`). Tuy nhiên, do bản quyền nhà xuất bản và trạng thái trích xuất thực tế:

| Source ID | Tên sách | Indexed Units | Parsed cục bộ | Index-Only (chưa OCR) | Trạng thái Cloud |
| --- | --- | ---: | ---: | ---: | --- |
| `IVU-60` | Cambridge Vocabulary for IELTS with answers (Band 6.0) | 25 | 2 | 23 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `IVU-65` | Cambridge Vocabulary for IELTS Advanced with answers (Band 6.5 and above) | 25 | 1 | 24 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `EVU-B2` | English Vocabulary in Use Upper-intermediate | 101 | 101 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `EVU-ADV` | English Vocabulary in Use Advanced | 101 | 101 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `ECI-INT` | English Collocations in Use Intermediate | 60 | 60 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `ECI-ADV` | English Collocations in Use Advanced | 60 | 60 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `AVU` | Academic Vocabulary in Use | 51 | 51 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |
| `NB-PARA` | How to Paraphrase in the IELTS Test (Sách Hướng Dẫn Paraphrase Trong IELTS Test) | 10 | 10 | 0 | `EXCLUDED` (chỉ giữ danh mục tham chiếu tại `curriculum/catalog_units.json`) |

## 3. Tài liệu không phát hành lên Cloud (Excluded / Blocked)

- **Đề thi Reading/Listening thương mại (VOL 1–9, VOL 6 Test 5–6, VOL 1 Listening Test 1–2):** `EXCLUDED` vì bản quyền (`private_copyrighted`) và nhiều đáp án `unverified` / `missing_key` / thiếu file audio (`AUDIO_SOURCE_MISSING`).
- **PDF gốc NgocBach 2026 & 8 PDF sách từ vựng:** `EXCLUDED` vì không có quyền phân phối lại trên cloud.
- **Tổng hợp kiểm kê release:** `READY_FOR_EXPORT`: 8 nhóm, `PARTIAL`: 1, `INDEX_ONLY`: 1, `BLOCKED`: 2, `EXCLUDED`: 3.

## 4. Cách điều hướng thông minh khi học

1. Khi bạn nói **"Học từ vựng"**: Gia sư kiểm tra từ đến hạn trong `progress/vocabulary.jsonl` trước, sau đó gợi ý chủ đề hoặc tiếp tục bài dở trong `progress/curriculum.json`.
2. Khi bạn gọi tên Unit cụ thể (ví dụ **"Học EVU-B2 Unit 14"** hoặc **"Học IVU-65 Unit 5"**): Gia sư tra `curriculum/catalog_units.json` để xác định chủ đề tương ứng (`education_and_learning`), thông báo rõ sách gốc không lưu nguyên văn trên cloud, và dạy ngay bằng bộ từ vựng/collocation/paraphrase ủy quyền cùng chủ đề.
3. Khi bạn nói **"Chuyển sang ECI-INT"**: Hệ thống cập nhật `active_track` trong `progress/curriculum.json` (khi bạn đồng ý lưu) mà vẫn giữ nguyên tiến độ các track khác.
