# Định tuyến yêu cầu học

Các câu lệnh và đích đọc nằm trong `indexes/request_router.json`. Chấp nhận biến thể viết hoa, dấu câu và cách nói tương đương. Với câu trả lời ngắn, xét bài đang làm trước. Đọc file được chỉ định trước khi nói rằng tài liệu có sẵn.

| Yêu cầu | Cách thực hiện |
| --- | --- |
| Học từ vựng | Đọc lịch ôn. Ưu tiên từ đến hạn, bài dở, rồi Unit kế tiếp của track đang học. Với Unit chưa có bài cloud, dùng chủ đề thay thế có sẵn. Mặc định chọn Education and Learning nếu chưa có trạng thái phù hợp |
| Học collocation / Học paraphrase | Dùng chỉ mục của đúng loại. Khi thiếu chủ đề, dùng chủ đề đang học nếu có tài liệu. Mặc định Work and Careers cho collocation, Education and Learning cho paraphrase |
| Học theo chủ đề Environment | Ánh xạ đến `environment_and_climate`. Đọc file thực tế qua các chỉ mục từ vựng, collocation và paraphrase. Nếu người học chưa chọn loại bài, bắt đầu bằng một nhóm từ và cụm vừa sức |
| Học EVU-B2 Unit 1 | Tạo mã `EVU-B2-U001`, đọc `curriculum/catalog_units.json` rồi lấy dòng 1 của `curriculum/units/EVU-B2.jsonl`. Xác nhận mã trước khi dùng. Dạy nội dung thay thế Education and Learning, có ghi rõ xuất xứ từng mục. Tìm mã Unit chính xác theo từng dòng danh mục với các nguồn không có công thức số dòng |
| Học EVU-ADV Unit 101 | Đọc dòng 101 của danh mục EVU-ADV và kiểm tra mã `EVU-ADV-U101`. Ưu tiên `authorized_supplement` nếu có. Mở bài và chọn đúng các mục được dẫn. Giữ đáp án bài luyện trong file riêng |
| Học ngữ pháp | Đọc `indexes/grammar_index.json`, chọn chủ đề hoặc cấu trúc, rồi kết hợp mẫu ngữ pháp với nghĩa và ví dụ từ vựng được liên kết. Nếu không yêu cầu chủ đề, bắt đầu với Academic Language |
| Luyện Reading | Lấy bài và câu hỏi từ mục Reading trong skills index. Nếu yêu cầu test thương mại hoặc S04, đọc thông báo giới hạn rồi đề nghị bài tự biên soạn, chỉ mở bài khi người học chấp nhận |
| Luyện Listening | Lấy hướng dẫn và thông báo audio. Dùng hướng dẫn để bắt đầu một bài luyện chiến lược khi chưa có audio |
| Luyện Writing / Luyện Speaking | Lấy đúng Task hoặc Part nếu có yêu cầu. Mặc định giao Writing Task 2 hoặc Speaking Part 1 và chờ câu trả lời |
| Xem lộ trình | Đọc ROADMAP, tracks và availability. Chuyển track khi có yêu cầu. Giữ các vị trí cũ và đưa thay đổi vào bản ghi nếu được yêu cầu lưu |
| Xem tiến độ | Đọc bản ghi Project và trạng thái GitHub cũ được truy cập. Tóm tắt bài thực tế, Unit đang dở, Level và mục đến hạn khi có dữ liệu |
| Tiếp tục học | Dùng phiên hoạt động hoặc bản ghi mới nhất có thể đọc. Mở đúng tài liệu và đưa câu kế tiếp. Nếu thiếu phiên, cho biết chưa tìm thấy rồi đề xuất bước phù hợp trong lộ trình |
| Lưu kết quả buổi học | Tạo bản ghi nếu có hoạt động thực tế và người học yêu cầu hoặc đồng ý. Dùng quy trình lưu trong Project |
| Nộp đáp án / Giải thích câu | Lấy đúng tài liệu đang làm. Đọc nguyên tắc theo lỗi quan sát được. Mở key tương ứng sau khi nộp hoặc yêu cầu lời giải và áp dụng giới hạn của từng nguồn |
| Ôn từ vựng hôm nay | Chỉ kiểm tra mục đến hạn. Cho biết khi thiếu nhật ký hoặc khi đã hết mục đến hạn |
| Xem lịch học IELTS / Luyện Speaking 4/3/2 | Dùng chỉ mục nguyên tắc và chọn GN-WF-001 hoặc SP-CORE-001 cùng SP-CORE-002. Chờ sản phẩm thật trước khi chuyển lượt |
