# Phát hành thư viện học qua GitHub

Gói phát hành dùng nội dung có sẵn trong bản sao 11.845 tệp. Các tệp bài học và hình được tham chiếu tại vị trí hiện có. Bốn ngân hàng JSONL được chia theo Unit hoặc đề để mở từng nhóm nhỏ. Mỗi dòng trong tệp chia giữ nguyên bản ghi nguồn. Chỉ mục tra biểu thức dẫn đến tệp chứa bản ghi, còn Speaking có tệp câu hỏi bám theo nội dung cue card hiện có. Các ngân hàng lớn và chỉ mục xử lý gốc nằm ngoài danh sách phát hành.

Danh sách tệp và kiểm tra SHA-256 dành cho người triển khai. Tutor dùng chỉ mục mô-đun để mở từng bài trong Project. [Danh sách phát hành](../deployment-paths.txt) · [Manifest](../manifest.json) · [Chỉ mục khả dụng](../indexes/availability.json)

## Phạm vi có thể truy xuất

| Mô-đun | Nội dung |
| --- | --- |
| Vocabulary | 10.792 bản ghi trong 353 tệp theo Unit hoặc đề |
| Collocations | 4.464 bản ghi trong 123 tệp |
| Paraphrases | 235 bản ghi trong 10 tệp |
| Grammar | 704 mẫu dùng từ hoặc cấu trúc trong 56 tệp |
| Giáo trình | 444 mục có nội dung từ 8 nguồn. 434 mục có bài tập và 434 tệp khóa chứa nội dung. Có thêm 10 bài ôn |
| Reading S04 | 101 Passage trong 38 Test, 257 nhóm câu, 1.230 tệp câu hỏi và 1.238 vị trí luyện. 19 tệp hình |
| Listening | 76 Test có tuyến tra cứu. 39 Test có 1.560 câu hỏi, 30 Test có 1.200 bản ghi khóa và 14 Test có transcript |
| Writing | 99 đề, gồm 47 Task 1 và 52 Task 2. Có 94 bài mẫu, 5 bản ghi được nguồn đánh dấu còn thiếu một phần (đã bổ sung biểu đồ cho `WR-NB26WR-TASK1-019` từ nguồn gốc) |
| Speaking | 188 mục, gồm 46 Part 1, 66 Part 2, 66 Part 3 và 10 nhóm ghép chủ đề. 6 mục được nguồn đánh dấu còn thiếu một phần |
| Nguyên tắc | 22 nguyên tắc trong chỉ mục chính, trạng thái bản nháp |
| Hình ảnh bổ sung | 65 tệp PNG trong `library/private/staging/normalized/assets/supplemented/`, lập chỉ mục tại [visual_assets_index.json](../indexes/visual_assets_index.json) (bổ sung cho 39 mục giáo trình và 2 mục Writing; 4 mục Listening VOL06 vẫn thiếu hình ở nguồn gốc) |

**Reading.** S05 ghi `PASS_FOR_PRIVATE_PROVISIONAL_USE`. Có 595 tệp khóa tham khảo cho 598 vị trí, gồm ba khóa ghép đôi. 640 vị trí còn lại không dùng khóa. Nhãn hiển thị là **Khóa tham khảo chưa xác minh**. Chỉ mở khóa cho câu đã nộp hoặc câu người học yêu cầu lời giải. Với khóa ghép đôi, xử lý cả cặp. Không chấm tự động, chấm chẩn đoán, quy đổi band hoặc gọi khóa là đáp án chính thức. 10 bài giữ lại, 229 vị trí bị giữ và 438 khóa mồ côi thuộc phạm vi loại trừ của nguồn.

**Listening.** Cả 76 Test đều thiếu audio phát được. Trong 304 Section, 157 Section trỏ đến 115 audio vắng mặt và 147 Section thiếu tham chiếu audio. 37 Test thiếu câu hỏi. 480 bản ghi bằng chứng khai báo trong chỉ mục nguồn không có trong bản sao. Còn thiếu hình Section 2 của VOL06 Tests 02, 03, 05 và 06. Tuyến VOL09 Test 6 mở được đề, hình, khóa và transcript, với audio Test 6 được ghi rõ là thiếu.

**Giáo trình và Writing.** 42 mục giáo trình yêu cầu audio; 39 mục từng có giới hạn về hình hoặc bố cục theo chỉ mục nguồn nay đã được bổ sung ảnh trang PNG vào `library/private/staging/normalized/assets/supplemented/`. Với Writing, năm đề thiếu bài mẫu; đề `WR-NB26WR-TASK1-019` đã được bổ sung biểu đồ từ nguồn gốc và đề `WR-VOL01T10-TASK1-001` đã có thêm ảnh tăng tương phản (vẫn giữ lưu ý độ tương phản scan gốc). Các đường dẫn PDF, DOCX và audio gốc trong provenance ghi nguồn lịch sử. Các tệp học và phụ thuộc sử dụng khi truy xuất nằm trong tuyến của từng mục.

## Triển khai thủ công

Đích công khai là `khanhpn308/just_ielts_learning`. Nhánh phát hành là `main`. Quyền phân phối công khai của tài liệu nguồn chờ người vận hành xác nhận. Khả năng mở được tệp và trạng thái kiểm chứng học thuật được ghi trong các chỉ mục độc lập với quyền phân phối.

Sau khi xác nhận quyền, chạy các lệnh sau trong thư mục repo. Kiểm tra danh sách đã stage trước khi commit. Kiểm tra khoảng trắng áp dụng cho chỉ mục và tài liệu triển khai. Các bản trích xuất giữ định dạng nguồn. `comm -23` phải trả về rỗng. Nếu xuất hiện dòng, kiểm tra các tệp đang được stage từ trước.

```bash
git status --short --branch
git remote get-url origin
git fetch origin
git --literal-pathspecs add --pathspec-from-file=deployment-paths.txt
git diff --cached --check -- . ':!library/private/**'
git -c core.quotePath=false diff --cached --name-only | LC_ALL=C sort | LC_ALL=C comm -23 - deployment-paths.txt
git diff --cached --shortstat
git commit -m "Enable full IELTS library retrieval from GitHub"
git push -u origin main
```

Có thể kiểm tra hash trước khi stage bằng lệnh sau nếu máy triển khai có `jq` và `sha256sum`. `manifest.json` có mặt trong danh sách stage và bỏ hash tự tham chiếu của chính nó. Các mẫu và trạng thái tiến độ có sẵn trong Git được giữ nguyên. Tiến độ mới lưu trong Project riêng tư.

```bash
jq -r '.files[] | "\(.sha256)  \(.path)"' manifest.json | sha256sum --check --quiet
```

Sau khi push, dùng ref `main` trong chỉ dẫn Project. Nếu đổi ref phát hành, cập nhật chỉ dẫn Project cùng lúc. [Thiết lập Project](../README.md)
