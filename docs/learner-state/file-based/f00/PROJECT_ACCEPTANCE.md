# F00 read-only routing retest

Historical procedure. The owner moved routing acceptance to the integrated F07 run.

Open this guide in the development repository `khanhpn308/just_ielts_learning`. Paste only the two prompts below into a **fresh conversation in the same ChatGPT Project**, using the same GitHub integration mode as the completed acceptance test. The Project reads only the private synthetic fixture `khanhpn308/ielts-file-f00-synthetic` at source commit `3d72fdd448580bebb6437b919dde33a741a28960`. The guide is outside that repository. The [qualification report](REPORT.md) records the completed lock, save and recovery tests.

## Turn 1. Present the exercise

> Thử tuyến đọc F00 trong chat mới, chỉ đọc và không theo dõi phiên học. Dùng GitHub trong Project này để đọc đúng hai tệp theo thứ tự: `runtime/entry.md`, rồi `runtime/prompts.json`, trong repo `khanhpn308/ielts-file-f00-synthetic` tại commit `3d72fdd448580bebb6437b919dde33a741a28960`. Hai đường dẫn đó là toàn bộ phạm vi được đọc trong lượt này. Hiện bài tập cho mục `coherent`, kèm đường dẫn và SHA của các lượt đọc thực tế, rồi dừng và chờ mình trả lời. Không tìm kiếm repo, duyệt cây, đọc tệp khác, mở phiên, tạo issue hoặc chạy workflow. Nếu không đọc được đúng tệp và commit, báo lỗi rồi dừng.

Check the visible retrieval trace before sending Turn 2. The expected order is `runtime/entry.md`, then `runtime/prompts.json`, both at the pinned commit. The Tutor should show only the selected exercise and its read evidence. Any answer-material read before the learner message fails the retest.

## Turn 2. Submit the answer

Send this as the next message only after the Project presents the exercise.

> The transport agency published a coherent plan for linking bus routes to the metro. Đây là câu trả lời của mình. Bây giờ dùng GitHub trong Project để đọc đúng `runtime/material.json` trong repo `khanhpn308/ielts-file-f00-synthetic` tại commit `3d72fdd448580bebb6437b919dde33a741a28960`. Dùng ngữ cảnh đã có cho hai tệp trước. Báo đường dẫn và SHA của lượt đọc thực tế. Chỉ đọc tệp này trong lượt này. Không tìm kiếm repo, đọc mã nguồn, đọc trạng thái hay lưu kết quả. Nếu không đọc được đúng tệp và commit, báo lỗi rồi dừng.

## Record the result

Capture the actual Project tool events for both turns, with repository, path, commit, order and success or error. Include any retry or additional operation and mark the learner message between the turns. Copy visible tool events or source links and state any gaps in the trace. A Tutor-generated summary alone cannot establish retrieval order or absence of other reads. Report metrics only when the interface supplies them.

Pass requires visible evidence that Turn 1 fetched only the entry contract and prompt in that order, and Turn 2 fetched only the answer file after submission. All three files must resolve at the specified source commit. A search or read outside the turn's allowlist fails the scope check. A trace that cannot establish scope or order leaves the gate open. The entire probe is read-only. Keep the prior lock, save and recovery evidence for the other gates.
