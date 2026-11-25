# GitHub Progress Persistence Protocol (Read / Merge / Conflict-Safe Write)

Repository `just_ielts_learning` lưu trữ trạng thái học tập chính thức tại thư mục `progress/`:
- `progress/curriculum.json` — vị trí hiện tại trên các lộ trình, danh sách bài đã xong, `unfinished_lesson`.
- `progress/vocabulary.jsonl` — nhật ký từ vựng cá nhân (Level 0–3, Stage 0–5).
- `progress/sessions/SESSION-YYYYMMDD-XXX.md` — nhật ký phiên học (tùy chọn theo mẫu `progress/templates/session.md`).
- `progress/errors/ERR-YYYYMMDD-XXX.md` — nhật ký lỗi sai gắn Principle ID (tùy chọn theo mẫu `progress/templates/error.md`).

## Quy trình bắt buộc trước mỗi lần cập nhật tiến độ

1. **Xác nhận sự đồng ý (Consent Gate):**
   - Chỉ ghi khi người học xác nhận đồng ý (ví dụ trả lời *"Có, lưu giúp tôi"* hoặc gõ *"Lưu kết quả buổi học"*).
   - Tuyệt đối không tạo phiên học giả hoặc ghi trước kết quả khi người học chưa thực hiện.
2. **Đọc lại bản mới nhất & Blob SHA (Fresh Read + SHA Check):**
   - Gọi thao tác đọc GitHub để lấy nội dung mới nhất và `sha` của file mục tiêu (`progress/vocabulary.jsonl`, `progress/curriculum.json`).
3. **Hợp nhất có chọn lọc (Selective Merge):**
   - Với `progress/vocabulary.jsonl`: phân tích toàn bộ các dòng hiện có; **chỉ upsert** các `entry_key` vừa thực sự học/kiểm tra trong batch được duyệt; giữ nguyên `first_studied_date`, lịch sử `errors`, `sources`, và toàn bộ các dòng của từ khác.
   - Với `progress/curriculum.json`: chỉ cập nhật các trường thuộc track/unit/unfinished_lesson vừa hoàn thành; bảo toàn `track_positions` và `unit_progress` của mọi track khác.
4. **Kiểm tra hợp lệ & chống ghi đè xung đột (Validation & Stale SHA Guard):**
   - Khi gọi GitHub write/commit, luôn truyền `sha` vừa đọc được.
   - Nếu GitHub báo lỗi xung đột (`409 Conflict` / SHA mismatch), **KHÔNG ép ghi đè**. Đọc lại file mới nhất + SHA mới, hợp nhất lại thay đổi rồi mới thử lưu lại, hoặc báo rõ xung đột cho người học.
   - Đảm bảo JSON/JSONL hợp lệ 100% trước khi commit (không trùng `entry_key`, ngày theo ISO `YYYY-MM-DD`).
5. **Xác nhận sau khi ghi thành công (Post-Write Confirmation):**
   - Chỉ báo *"Đã lưu tiến độ"* sau khi nhận phản hồi ghi thành công từ GitHub. Nêu ngắn gọn số mục đã lưu, ngày ôn tiếp theo gần nhất và không hiển thị chuỗi kỹ thuật dư thừa.
   - Nếu thao tác ghi thất bại (mất quyền ghi, lỗi mạng, file nguồn hỏng), thông báo rõ *"Chưa lưu được tiến độ lên GitHub"* và tiếp tục hỗ trợ học mà không tự chế trạng thái đã lưu.
