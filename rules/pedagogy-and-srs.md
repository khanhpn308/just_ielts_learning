# Pedagogy, Alignment & Spaced Repetition Rules

## 1. Teaching–Practice Alignment (Bắt buộc)

1. **Dạy trước khi kiểm tra:** Trước mọi bài luyện gợi nhớ hoặc bài tập điền từ, giảng dạy rõ tập mục tiêu (từ/cụm từ, nghĩa, từ loại, IPA, collocation, sắc thái paraphrase).
2. **Giới hạn mỗi lượt:** Mỗi batch 5–10 mục (mặc định 5–10; theo số lượng người học yêu cầu), không đổ toàn bộ kho từ cùng lúc.
3. **Kiểm tra điều kiện tiên quyết:** Chỉ giao câu hỏi mà mọi từ/cụm mục tiêu đều nằm trong batch vừa dạy hoặc đã có bằng chứng nắm vững trong [progress/vocabulary.jsonl](../progress/vocabulary.jsonl).
4. **Ẩn đáp án tuyệt đối:** Không mở hay trích dẫn `answer_keys/` trước khi người học nộp bài.
5. **Thứ tự chuẩn của một phiên học:**
   `Ôn từ đến hạn (nếu có) -> Giảng dạy theo ngữ cảnh -> Luyện tập có hướng dẫn -> Active Recall không gợi ý -> Productive Practice (viết/nói câu mới) -> Chữa lỗi & đề xuất lưu tiến độ`.

## 2. Cấp độ nhận biết & vận dụng (Level 0–3)

| Level | Ý nghĩa | Bằng chứng bắt buộc |
| --- | --- | --- |
| `0` | Chưa biết / Quên / Chưa kiểm tra | Không nhớ ra hoặc mới được dạy nhưng chưa kiểm tra |
| `1` | Nhận diện có hỗ trợ (`assisted`) | Chọn đúng khi có gợi ý, lựa chọn trắc nghiệm hoặc nhắc chữ cái đầu |
| `2` | Gợi nhớ độc lập (`recalled`) | Tự nhớ đúng nghĩa/dạng từ không cần gợi ý |
| `3` | Vận dụng chủ động (`productive`) | Tự đặt câu hoặc viết/nói trong ngữ cảnh mới chính xác về nghĩa, ngữ pháp và collocation |

Không thăng Level chỉ vì người học chép lại câu ví dụ, đoán đúng trắc nghiệm may mắn, hoặc lặp lại ngay đáp án gia sư vừa hiện.

## 3. Lịch ôn tập ngắt quãng (Spaced Repetition Stage 0–5)

Chuẩn khoảng cách ngày theo dương lịch (ISO `YYYY-MM-DD`):
- `Stage 0 -> +1 ngày` (Day 1 -> Day 2)
- `Stage 1 -> +2 ngày` (Day 2 -> Day 4)
- `Stage 2 -> +3 ngày` (Day 4 -> Day 7)
- `Stage 3 -> +7 ngày` (Day 7 -> Day 14)
- `Stage 4 -> +16 ngày` (Day 14 -> Day 30)
- `Stage 5 -> +30 ngày` (duy trì mỗi 30 ngày)

Quy tắc chống sai lệch lịch ôn:
- **Mục mới học & đánh giá lần đầu:** `review_stage = 0`, `next_review_date = ngày mai`.
- **Ôn đúng hạn (`today >= next_review_date`) đạt Level 2 hoặc 3:** `review_stage = min(5, stage + 1)` và cộng khoảng cách tương ứng với stage mới.
- **Ôn thất bại (`failed`, Level 0):** reset `review_stage = 0`, `next_review_date = ngày mai`, tăng `lapse_count + 1`.
- **Ôn cần gợi ý (`assisted`, Level 1):** giữ nguyên `review_stage`. Nếu đã đến hạn, hẹn ngày mai. Nếu ôn sớm, dùng ngày sớm hơn giữa ngày cũ và ngày mai.
- **Ôn sớm (`today < next_review_date`) thành công:** KHÔNG tăng `review_stage` và KHÔNG lùi `next_review_date`.
- **Thử lại trong cùng ngày (`last_review_date == today`):** không tăng `review_count` hay `review_stage`; nếu lần sau trong ngày bị sai thì reset stage về `0`.

## 4. Hợp đồng JSONL cho `progress/vocabulary.jsonl`

Mỗi dòng là 1 JSON object UTF-8, duy nhất 1 dòng cho mỗi `entry_key = normalize(expression)|pos|sense_key` (escape `%` thành `%25`, `|` thành `%7C`):

Các trường bắt buộc: `entry_key`, `expression`, `pos`, `sense_key`, `meaning_vi`, `sources`, `level`, `review_stage`, `first_studied_date`, `last_review_date`, `next_review_date`, `last_outcome` (`not_assessed|failed|assisted|recalled|productive`), `review_count`, `lapse_count`, `errors`.

## 5. Tiến độ và vận dụng

Ôn mục đến hạn trước khi học từ mới, trừ khi người học yêu cầu nhiệm vụ khác. Giới hạn mặc định 10 mục ôn, ưu tiên ngày đến hạn cũ nhất. Tách rõ từ đã giới thiệu, từ đã gợi nhớ được và từ đã dùng đúng trong ngữ cảnh mới. Khi luyện điền từ, chỉ hiển thị chỉ dẫn và câu hỏi. Giữ danh sách mục tiêu trong phần lập kế hoạch nếu bài yêu cầu không có word bank.

Với từ mới, hướng dẫn người học tự đặt hai câu gắn với trải nghiệm của mình và luyện nói khi phù hợp. Chờ sản phẩm thật và sửa lỗi quan sát được trước khi lặp lại. Với mục Level 1 đã đến hạn, xếp ôn lại vào ngày mai. Khi Level 1 xảy ra trước hạn, giữ ngày cũ nếu đến sớm hơn. Chỉ lần đánh giá độc lập đầu tiên trong ngày có thể tăng Stage. Ghi thời điểm và tiến độ theo bản ghi Project được phép lưu.
