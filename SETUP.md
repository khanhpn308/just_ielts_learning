# Thiết lập JUST IELTS trong ChatGPT

[Giới thiệu và cách sử dụng các tính năng](README.md) · [Project Instructions](agent-runtime/PROJECT.md)

## 1. Chuẩn bị

- Một tài khoản GitHub của bạn và ChatGPT có tích hợp GitHub được cấp quyền đọc repository, tạo Issue và comment dưới danh tính chủ repository.
- Một ChatGPT Project dành riêng cho việc học IELTS Academic.
- Không cần cài Python, GitHub CLI, server, database, tạo branch hoặc installation ID thủ công.

## 2. Tạo repository học tập cá nhân

Mở [repository mẫu JUST IELTS](https://github.com/khanhpn308/just-ielts-template).

- Người dùng khác: chọn **Fork**, giữ **Copy the main branch only**, chọn tài khoản của mình và **Create fork**.
- Nếu bạn là chủ repository mẫu và không thể tự fork, chọn **Use this template → Create a new repository**, chọn tài khoản của bạn và **Public**. Cách tạo từ template cũng được hỗ trợ.

Đặt tên tùy ý, ví dụ `my-ielts`. Sau khi tạo xong, mở trang chủ repository mới và sao chép URL trên thanh địa chỉ, có dạng `https://github.com/TEN_TAI_KHOAN/TEN_REPO`. Đây là link repository cá nhân cần dùng ở bước 5, không phải link repository mẫu.

Không chỉnh sửa file hoặc branch main của bản sao mới trước khi khởi tạo: hệ thống xác minh nội dung với commit nguồn của template.

**Lưu ý:** tiến độ, câu trả lời, lỗi sai và lịch sử trong repository Public có thể được đọc công khai. Chỉ chủ repo và tác nhân được ủy quyền có quyền ghi hợp lệ. Không đưa thông tin nhạy cảm vào bài làm. Repository mẫu không lưu tiến độ.

## 3. Bật Actions và Issues

Trong repository cá nhân:

1. Mở tab **Actions**. Nếu GitHub yêu cầu, chọn bật workflows (ví dụ **I understand my workflows, go ahead and enable them**). Kiểm tra workflow **IELTS file learner worker** có sẵn.
2. Mở **Settings → General → Features** và bật **Issues** nếu chưa bật.
3. Giữ quyền ghi của repo cho chủ tài khoản; không cấp write/admin cho cộng tác viên hoặc app không cần thiết.

## 4. Kết nối GitHub với ChatGPT

1. Trong ChatGPT, mở phần cài đặt tích hợp GitHub (Apps/Plugins tùy giao diện), kết nối tài khoản sở hữu repository cá nhân.
2. Cho phép tích hợp truy cập đúng repo cá nhân vừa tạo; cần quyền đọc file/metadata và tạo Issue/comment. Nếu công cụ chỉ đọc, vẫn có thể học không theo dõi nhưng không thể lưu bằng workflow này.
3. Tạo Project mới tên tùy ý (ví dụ JUST IELTS). Chọn tích hợp GitHub trong Project/chat nếu giao diện yêu cầu.

Không chọn repository mẫu làm nơi học. Không cần kết nối Supabase, Render hoặc IELTS MCP cũ.

## 5. Cấu hình Project Instructions — bắt buộc

1. Mở file [agent-runtime/PROJECT.md](agent-runtime/PROJECT.md) trong repo cá nhân (hoặc file cùng phiên bản trong template).
2. Sao chép toàn bộ nội dung file.
3. Trong ChatGPT Project, mở menu **⋯ → Project settings → Instructions** và dán nội dung; thay thế instructions cũ nếu có.
4. Thay ba dòng cấu hình ở đầu bằng giá trị thực tế. **Bắt buộc thay placeholder URL bằng link repo cá nhân bạn vừa sao chép ở bước 2.**

Mẫu chưa điền:

```text
Personal repository URL: https://github.com/<OWNER>/<PERSONAL_REPO>
Learner timezone: <IANA_TIMEZONE>
IELTS Academic target: 7.5
```

Ví dụ minh họa (không sao chép nguyên link giả định này):

```text
Personal repository URL: https://github.com/your-github-name/my-ielts
Learner timezone: Asia/Ho_Chi_Minh
IELTS Academic target: 7.5
```

- URL phải trỏ đến trang gốc của **repo cá nhân thực tế**, không phải URL raw, URL file, repo mẫu, repo phát triển hay repo của người khác.
- Chọn múi giờ IANA phù hợp. Có thể điều chỉnh mục tiêu band trước khi khởi tạo.
- Giữ nguyên toàn bộ phần hướng dẫn còn lại. Chỉ chỉnh cấu hình trong **ChatGPT Project Instructions**, không commit link cá nhân vào repository mẫu hay sửa PROJECT.md trong bản sao chưa khởi tạo.
- Lưu instructions. Không cần nhập ID, SHA hay tự tạo installation.

## 6. Bắt đầu và kiểm tra lần đầu

Trong chat thuộc Project vừa cấu hình, gửi:

> Bắt đầu buổi học.

Tutor sẽ tự xác minh nguồn repo, thực hiện khởi tạo được chủ repo cho phép, đọc lại installation và mở phiên học. Nếu cần xác nhận quyền khởi tạo hoặc công khai dữ liệu, thực hiện ngay trong chat. Hai nhánh `learning-content` và `learning-state` được tạo tự động; không tạo bằng tay. Nếu chỉ gửi `Xem tiến độ` trước khi khởi tạo, kết quả NOT_INITIALIZED là bình thường và không ghi dữ liệu.

Khi đã có phiên được xác minh, học và nộp câu trả lời thật. Cuối buổi gửi `Lưu kết quả buổi học`, xem bản tổng kết, chỉnh nếu cần và xác nhận nội dung cuối cùng. Chỉ khi có SAVE_VERIFIED mới coi kết quả đã lưu. Trong chat mới của cùng Project, gửi `Tiếp tục học` để kiểm tra khôi phục tiến độ.

## 7. Nếu gặp lỗi

| Tình huống | Cách xử lý |
|---|---|
| Tutor không biết repo nào | Kiểm tra URL cá nhân trong Project Instructions, không gửi link template. |
| Không xác minh được nguồn | Tutor kiểm tra metadata Fork hoặc Use this template; nếu nội dung main đã khác release nguồn, cần bản cập nhật runtime được xem xét. Không bỏ qua xác minh. |
| Không tạo được Issue | Kiểm tra Issues và quyền của tích hợp GitHub. |
| PENDING_TRIGGER / PENDING / UNKNOWN | Yêu cầu Tutor kiểm tra Issue và workflow hiện có; chỉ retry đúng yêu cầu khi được phép. Không tạo Issue trùng. |
| TEMPLATE_SOURCE_COMMIT_INVALID | Source SHA phải thuộc template chuẩn, không phải SHA riêng của bản sao Use this template. Yêu cầu Tutor chẩn đoán theo requests.md; không tự sửa payload đã duyệt. |
| NOT_SAVED | Kết quả chưa được xác minh lưu; yêu cầu kiểm tra lỗi cụ thể, giữ nguyên dữ liệu đang có. |
| RESUME_ACTIVE | Tiếp tục phiên đang mở; không tạo khóa phiên mới. |
| Thiếu audio hoặc học liệu | Dùng nội dung thực sự có hoặc bài bổ sung được ghi nhãn; không coi tài liệu không có là đã truy xuất. |

Không xóa/reset learning-state để sửa lỗi. Xem [README](README.md) để biết các lệnh học, ôn tập, báo cáo, cập nhật học liệu và cách lưu.

## 8. Người dùng đã có installation

Không khởi tạo lại, không xóa tiến độ. Khi có bản cập nhật hướng dẫn, sao chép PROJECT.md mới và điền lại URL repo cá nhân trong ChatGPT. Nếu cần cập nhật runtime, xem mục cập nhật trong README; không dùng lệnh cập nhật học liệu để thay đổi executable code.
