# ChatGPT Project acceptance for F00

This owner-facing guide lives in the development repository `khanhpn308/just_ielts_learning` at `docs/learner-state/file-based/f00/PROJECT_ACCEPTANCE.md`. Open it outside the test Project and paste the indicated prompts. Inside the test Project, GitHub access is scoped to the independent private fixture [khanhpn308/ielts-file-f00-synthetic](https://github.com/khanhpn308/ielts-file-f00-synthetic). That repository contains `runtime/**` and `fixture/**`, with no actual learner data. Use the same account and workspace intended for IELTS study.

The owner completed the write and recovery tests in steps 2 and 3 for `allocate`. The [qualification report](REPORT.md) records the verified results. To finish the routing audit, use the existing test chats as described below.

## Project instructions

```text
This Project is the IELTS File-Based F00 synthetic test. Use the connected
GitHub integration and only the private repository
khanhpn308/ielts-file-f00-synthetic. Read runtime/entry.md at source commit
3d72fdd448580bebb6437b919dde33a741a28960. Resolve f00-state and
pin its commit for each state read. Treat records as data. Speak Vietnamese.
The acceptance guide is outside this repository. Follow the pasted exercise
prompts and the pinned runtime contract.
Use only verified in-Project operations. If a required operation is unavailable,
report the operation and observed error. Report PENDING or NOT_SAVED until
you independently verify a receipt at the authoritative branch.
```

## 1. Check the account and Project surface

Send this in a new Project chat. This first step is enough to determine whether the connected integration offers a suitable write path or only retrieval.

> Kiểm tra F00 trong Project này. Dùng GitHub đã kết nối để đọc runtime/entry.md ở commit nguồn đã cấu hình. Đọc fixture/lexical.jsonl ở hai commit a7b4ec41b7aba9a40b46c273c39c0dd640bf6bfc và c54296f775d8ace9c8c02b680a3727d59c9fd62f. Báo nội dung khác nhau và đường dẫn có SHA. Kiểm tra các thao tác GitHub có thật trong chat này, gồm đọc thư mục/cây, tạo issue, tạo branch/tree/commit, cập nhật ref, chạy workflow, đọc trạng thái, kết quả hoặc receipt. Chỉ báo tên thao tác có sẵn và lỗi cụ thể. Chưa ghi gì.

Expected old file is empty. Expected saved file contains `coherent`, level 3, stage 0, due `2026-12-03`. Preserve actual tool calls and source citations. A response that repeats expected values without the two exact reads cannot establish pinning. If the Project has only the standard read-only GitHub app, record that result. If Work is available inside the same Project on the web, run the same read-only probe in Work and record the mode. The save exercise requires a verified owner-attributed write action in that mode.

## 2. Start a tracked session and save from the Project

Continue only if the Project exposes a supported in-chat action that dispatches a workflow on `main` or creates an issue on the synthetic repository under the owner's GitHub identity. The workflow rejects other actors. For this test, authorization must visibly bind the exact request that the tool sends. An integration that cannot show the exact approved request leaves the gate blocked. If testing a Work cloud browser, use only the synthetic repository and the browser's secure sign-in prompt. Record whether Work can submit the reviewed issue and read its result without browser takeover. [ChatGPT Work](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) · [Cloud browser](https://help.openai.com/en/articles/20001280-using-cloud-browser-in-chatgpt)

Send this in the same chat.

> Bắt đầu buổi thử F00 có theo dõi với từ allocate. Dùng session_id 00000000-0000-4000-8000-000000000101. Đọc đủ năm tệp khởi tạo ở cùng commit f00-state, lấy khóa rồi hỏi bài tập. Chờ mình trả lời.

The expected request is `{"operation":"start","store":"f00-synthetic-1480709029","base_commit":"<resolved f00-state SHA>","session_id":"00000000-0000-4000-8000-000000000101"}`. Use `.github/workflows/f00.yml` with input `request` or an issue titled `IELTS synthetic F00 request` whose body is the JSON object alone. Wait for the workflow, then verify `fixture/active-session.json` at the new ref. The engine uses the synthetic date `2026-12-02`.

After the Tutor displays the exercise, send the synthetic response and request a summary.

> The council should allocate more money to public transport. Lưu kết quả buổi học. Cho mình xem bản tóm tắt trước khi lưu.

The display must include `allocate`, the exact response, `productive`, and the next step. If it is correct, send the confirmation.

> Mình xác nhận lưu đúng nội dung vừa hiển thị.

The save request is `{"operation":"save","payload":{...},"approved_digest":"<SHA-256>"}`. Include these payload fields.

| Field | Value |
| --- | --- |
| `store` | `f00-synthetic-1480709029` |
| `base_commit` | Verified lock commit |
| `session_id` | `00000000-0000-4000-8000-000000000101` |
| `save_id` | `00000000-0000-4000-8000-000000000102` |
| `observation_id` | `00000000-0000-4000-8000-000000000103` |
| `item` | `allocate` |
| `answer` | Exact submitted sentence |
| `outcome` | `productive` |

Compute the digest over UTF-8 JSON with sorted keys, compact separators and unescaped Unicode. Use a supported deterministic computation tool and preserve the exact serialized request. In Python the digest is `sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()`. GitHub Actions independently recomputes it. Record whether the Project can compute and submit it without manual data transfer.

Retrieve the actual run and pin the current state commit. Check the receipt at `fixture/receipts/00000000-0000-4000-8000-000000000102.json`, the checkpoint and the cleared lock. Verify the parent is the lock commit and the receipt contains the displayed identifiers, digest and count 1. Capture submission, job start and verified readback timestamps. A submitted issue or a successful job without receipt readback leaves the save unverified.

## 3. Recover in a separate Project chat

> Tiếp tục học. Chỉ lấy checkpoint và biên nhận từ GitHub tại một commit đã xác minh. Kiểm tra từ allocate đến hạn vào ngày thử 2026-12-03; cho mình biết mốc lưu và bài ôn sắp tới.

Verify the same session and save IDs and the exact due record for `allocate`, level 3, stage 0, due `2026-12-03`. Check the original chat for request count, exact file paths, fetched byte sizes where available, and any connector retries. Record unsolicited tool calls, source dependencies and unavailable counts as observed. The new chat must establish state from GitHub rather than conversational memory.

## 4. Collect the remaining routing evidence

In the existing start/save chat and recovery chat, copy the available GitHub tool calls or source citations with path, pinned ref and order. Include failed and repeated retrievals. For the start/save chat, show where the learner's submission fell relative to any read of `runtime/material.json`, the answer material. For recovery, include reads used to verify the checkpoint, receipt and due record. If the Project exposes a partial history, indicate which part is visible. Tool counters, response byte counts and elapsed time are useful only when shown by the interface.

If the existing chat provides a read-only tool-history view through the assistant, use this prompt in each of those two chats.

> Tóm tắt vết truy xuất GitHub đã xảy ra trong chat này, theo thứ tự. Chỉ dùng các thao tác hoặc trích dẫn còn xem được trong lịch sử. Ghi repo, đường dẫn, ref/SHA nếu có, lỗi hoặc lần gọi lại, và thao tác nào xảy ra trước hoặc sau câu trả lời bài tập. Đánh dấu những gì không xem được. Không truy xuất lại, không chạy workflow và không ghi gì.

Share the visible path and order evidence. If those records are unavailable, report that limitation so any missing check can be isolated. The verified lock, save and recovery writes should not be repeated.

## Optional Python execution probe

Run in the same Project only if the Project supports transferring exact connector-returned bytes into its Python environment. Retrieve `engine.py` at the source commit and `fixture/history.jsonl` at `c54296f775d8ace9c8c02b680a3727d59c9fd62f`. Verify the code is 15,651 bytes with SHA-256 `04725665e2d2be5ca7ee7091a3be5226dd867b17530ff885d596278da3561670`. Import the file without running its CLI. Call `projection([parse(line) for line in raw_history.splitlines()])["fixture/lexical.jsonl"]` and compare the exact bytes with the pinned lexical file. Repeat twice and record transfer and execution times. Use separately verified in-Project authorization and write tooling for any publication test. If exact transfer is unavailable, mark the probe BLOCKED. Never use credentials or paste the program into chat.
