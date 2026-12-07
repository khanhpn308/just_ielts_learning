# JUST IELTS — Academic Tutor (GitHub File-Based Persistence)

## 1. What JUST IELTS Does

JUST IELTS is an evidence-based **IELTS Academic tutor** that combines **ChatGPT** with **your own GitHub fork** as a transparent, file-based progress store. There is no external database, no server to deploy, no Python CLI to run, and no manual setup scripts.

This repository is the **canonical public production template**. It contains only the tutor runtime, persistence engine, GitHub Actions workflow, and approved static IELTS learning materials. **Never store personal progress or open learning Issues in this template repository.** Every learner—including the original maintainer—uses an independent public personal installation, either a direct fork or a repository created using Use this template.

---

## 2. Supported Learning Capabilities

- **Vocabulary, Collocations, Paraphrases, and Grammar** by academic topic, with contextual examples, Vietnamese explanations, and active recall exercises.
- **Reading Academic** passages and question sets with strict answer-key isolation (keys stay hidden until your matching submission).
- **Writing Task 1 & Task 2** prompts and structured qualitative rubric feedback.
- **Speaking Part 1, Part 2, and Part 3** prompts and structured text-based qualitative feedback.
- **Listening** active-listening strategy and prompt/distractor drills *(audio playback and acoustic scoring are intentionally out of scope in this release)*.
- **Adaptive SRS & Mastery Tracking** with spaced repetition, error lifecycle tracking, mixed priority review, unfinished-goal continuity, adjustable session workload, and longitudinal progress reports.
- **Manual-Save Approval & Receipt Integrity**: every session summary is shown and editable before saving, bound to an exact SHA-256 digest, committed atomically by GitHub Actions, and verified by an immutable receipt.

---

## 3. Architecture Overview

```text
khanhpn308/just-ielts-template  (Public canonical template — NO learner progress ever)
│
├── <your-github-username>/just-ielts-template  (Your independent public fork)
│   ├── main              ← Tutor runtime, contracts & GitHub Actions workflow
│   ├── learning-content  ← Fork-pinned static IELTS learning materials (auto-created)
│   └── learning-state    ← Your personal progress, SRS, errors & receipts (auto-created)
│
└── <another-learner>/just-ielts-template       (Another learner's independent fork)
    ├── main
    ├── learning-content
    └── learning-state
```

- **One fork = one independent installation.** Each fork gets its own GitHub repository ID and a unique UUIDv4 `installation_id` generated automatically inside that fork.
- **Owner-only write.** Only you (the fork owner) can submit valid learning requests or retries in your fork. GitHub Actions is the sole automated publisher and rejects non-owner Issues, non-owner comments, and cross-fork requests.
- **No external backend.** No Supabase, Render, external database, or legacy MCP server is used.

---

## 4. Getting Started (5 Steps — No Terminal Required)

1. **Fork** this repository to your own GitHub account.
2. **Enable GitHub Actions** once in your fork (GitHub disables workflows in new forks by default).
3. **Ensure Issues are enabled** in your fork.
4. **Connect GitHub to ChatGPT** (select your fork) and paste the bundled `agent-runtime/PROJECT.md` into your ChatGPT Project instructions.
5. **Start learning.** Your first tracked learning request automatically initializes `learning-content` and an empty `learning-state` branch inside your fork.

You do **not** need Python, a terminal, GitHub CLI, manual branch creation, manual UUIDs, or Actions variables/secrets.

---

## 5. Fork Instructions

1. Open `https://github.com/khanhpn308/just-ielts-template` while signed in to your GitHub account.
2. Click **Fork** (top right) → keep **Copy the `main` branch only** checked → click **Create fork**.
   *(Note for the template owner: GitHub does not allow a user account to fork its own repository into the same user account; use **Use this template → Create a new repository (Public)** instead—both direct public forks and public template-generated copies are verified against the canonical template repository ID.)*
3. Confirm you are now viewing your own repository (not the original template).

---

## 6. Enable Actions and Issues

### Enable GitHub Actions (required once per fork)
1. In **your fork**, click the **Actions** tab.
2. Click **I understand my workflows, go ahead and enable them**.
3. Verify the workflow **IELTS file learner worker** appears in the left sidebar and is enabled.

### Ensure Issues are enabled
1. In **your fork**, check that the **Issues** tab is visible in the top navigation bar.
2. If hidden, go to **Settings → General → Features** and check **Issues**.

### Verify owner-only write access
- In **Settings → Collaborators**, confirm no other person has write or admin access to your fork.
- Never submit a Pull Request from your fork containing `progress/**`, `learning-state`, or `learner-config/**` back to the canonical template.

---

## 7. Connect GitHub to ChatGPT

1. Open **ChatGPT** → create or open a **Project** (e.g., `JUST IELTS`).
2. Connect the **GitHub** integration / connector and grant access to **your fork** (`<your-username>/just-ielts-template`), not the canonical template.
3. Ensure the connected GitHub account is the **owner of your fork** and has permission to read files and create Issues/comments in your fork.

---

## 8. Configure the Bundled Project Instructions

1. Open [`agent-runtime/PROJECT.md`](agent-runtime/PROJECT.md) in **your fork**.
2. Copy its contents verbatim into your ChatGPT Project's **Instructions**.
3. Replace `Personal repository: <OWNER>/<PERSONAL_REPO>` with your exact personal repository slug and set the IANA timezone. This binding is required; do not rely on automatic repository discovery. Both Fork and Use this template are supported.

---

## 9. First-Use Automatic Initialization

When you send your first tracked learning message (for example, `Bắt đầu buổi học` or `Học từ vựng về giáo dục`):

1. ChatGPT verifies that it is connected to **your fork** (never the template).
2. Because your fork initially has only `main`, ChatGPT notices `learning-state` does not exist yet, reminds you of public fork visibility, and opens one owner-authorized `initialize` Issue (`IELTS learning request`) in your fork.
3. GitHub Actions runs **IELTS file learner worker** inside your fork, generates a unique `installation_id`, and atomically creates:
   - `learning-content` (pinned static materials + `learner-config/source.json`)
   - `learning-state` (empty initial state: `revision=0`, `sequence=0`, no active session, no observations, no receipts)
4. ChatGPT reads back both branches and proceeds directly with your learning session. For a template-generated copy, the initialization request uses the canonical template commit SHA, not the independently generated personal commit SHA; the worker verifies equal tree SHAs. A pending request must be reconciled before retrying.

Read-only queries before initialization (such as `Xem tiến độ`) report `NOT_INITIALIZED` without writing anything.

---

## 10. Normal Learning Commands

Write naturally in Vietnamese or English. Examples:

- `Bắt đầu buổi học` — open or resume a tracked learning session.
- `Học từ vựng về giáo dục` — study academic vocabulary by topic with guided practice and recall.
- `Hôm nay ôn gì?` — get your priority-ranked SRS due review list.
- `Luyện Writing Task 2` — receive an Academic Writing Task 2 prompt and evidence-based rubric feedback after submission.
- `Xem tiến độ` — inspect your saved overview, mastery counts, and skill progress.
- `Lưu kết quả buổi học` — review and edit your session summary, approve the exact payload, and save atomically.
- `Tiếp tục học` — resume in the current chat or recover your latest verified checkpoint in a new chat.
- `Cập nhật học liệu` — check the canonical template for approved static learning-material updates.

---

## 11. Save Workflow

1. During the session, observations stay in chat (no premature writes).
2. When you say `Lưu kết quả buổi học`, the tutor presents your actual observed items, errors, unfinished work, and next-action checkpoint as an **editable summary**.
3. Ask for any edits before approval.
4. Once you explicitly approve the finalized summary, the tutor freezes the JSON payload, computes its exact SHA-256 digest, and submits an owner Issue titled `IELTS learning request` in your fork.
5. GitHub Actions validates your owner identity, fork identity, `installation_id`, payload digest, active session lock, and expected-HEAD CAS, then publishes one atomic commit and immutable receipt to `learning-state`.
6. The tutor verifies the receipt at the authoritative publication commit (`SE-07`) before reporting `SAVE_VERIFIED`.

---

## 12. Cross-Chat Recovery

Start a new ChatGPT conversation in the same Project and say:

- `Tiếp tục học`

The tutor pins your fork's `learning-state` HEAD, reads `progress/active-session.json` and `progress/checkpoint.json` (plus the matching receipt when there was a prior save), and continues accurately from your last verified state without inventing unsaved chat history.

---

## 13. Updating Learning Materials

Say `Cập nhật học liệu` in chat:

1. The tutor compares your fork's `learning-content` (`learner-config/source.json`) against the canonical template's latest `main` commit directly. If equal, it reports `UP_TO_DATE` without creating an Issue.
2. If newer materials exist, the tutor runs a read-only `sync_preview` worker to show exact allowlisted data changes and an identity-safety review.
3. Only after your explicit approval does `sync` update allowlisted static content in your fork's `learning-content` branch.
4. Your `learning-state`, receipts, checkpoints, SRS schedules, and personal error history are **never modified** by content synchronization, and executable runtime files are never activated by content sync.

---

## 14. Updating the Runtime

Runtime files (`agent-runtime/`, `file_learning/`, `.github/workflows/`) are intentionally kept separate from content sync so executable changes are never activated silently.

To adopt a new reviewed runtime release from `khanhpn308/just-ielts-template`:

1. Review the release notes and commit diff on `khanhpn308/just-ielts-template` `main`.
2. In your fork's GitHub page on branch `main`, click **Sync fork → Update branch**.
3. Updating `main` updates only the runtime and workflow—it **never touches** your `learning-content` or `learning-state` branches.

---

## 15. Public Fork Visibility

Because the canonical template is a **public** GitHub repository, **every fork of it is also public** and cannot independently be made private on GitHub.

- **What is public:** your `learning-state` branch, progress metrics, saved answers, error history, SRS schedules, checkpoints, request Issues, comments, receipts, and commit history are publicly readable by anyone on GitHub.
- **What is protected:** **write integrity**. Only you (the fork owner) can authorize writes, and the GitHub Actions worker rejects non-owner Issues, non-owner retry comments, cross-fork requests, and forged payloads before any state mutation.
- **Important:** Do not store sensitive personal information, credentials, or private documents in your learning responses or Issues. Owner-only write is an integrity control, not a confidentiality control.

---

## 16. Troubleshooting

> **Never reset or delete your `learning-state` branch as a routine troubleshooting step.** Failed or pending requests preserve your committed history.

| Symptom | Cause & Safe Fix |
|---|---|
| **Connected canonical template instead of your fork** | You pointed ChatGPT to `khanhpn308/just-ielts-template`. Fork it first, then reconnect ChatGPT to `<your-username>/just-ielts-template`. The template rejects all learning writes by design. |
| **Request stays `PENDING_TRIGGER` (Actions disabled)** | Open your fork's **Actions** tab and enable workflows. Then send a single owner retry comment on the existing Issue (do not open a duplicate Issue). |
| **Cannot open learning request (Issues disabled)** | In your fork, open **Settings → General → Features** and enable **Issues**. |
| **GitHub Connector missing write or Issue permissions** | Re-check GitHub Settings → Applications → Installed GitHub Apps / ChatGPT GitHub connection and grant access to your fork with Issues and Contents permissions. |
| **Fork not initialized (`NOT_INITIALIZED`)** | Read-only queries (`Xem tiến độ`) intentionally do not create branches. Send a tracked learning command (`Bắt đầu buổi học`) to trigger automatic first-use initialization. |
| **Initialization pending** | Inspect the existing `IELTS learning request` Issue and **Actions** tab. Ensure Actions are enabled; wait for the run to finish or retry that same Issue once Actions are enabled. |
| **Partial initialization (only one branch created)** | Send a retry on the same `initialize` Issue (or a new `initialize` request). The worker detects the existing branch, preserves its original `installation_id`, and creates only the missing branch without overwriting existing state. If a branch manifest is corrupted, the worker fails closed with a diagnostic instead of erasing data. |
| **Save pending (`PENDING` / `UNKNOWN`)** | Do **not** edit the Issue body or change the payload. Check the original Issue's worker comments, Actions run, and `progress/receipts/<prefix>/<save_id>.json` on `learning-state`. If no run or receipt exists, authorize one exact retry comment `{"operation":"retry","approved_digest":"<digest>"}` on the original Issue. |
| **Worker failed (`NOT_SAVED`)** | Read the bounded diagnostic code (e.g., `STALE_REVISION`, `INVALID_OBSERVATION`, `FORK_NOT_INITIALIZED`) in the worker's comment. Confirm no receipt was written, fix the invalid field or refresh the pinned revision, use a fresh `save_id` for a changed payload, and re-approve. |
| **Receipt verification incomplete** | Do not treat a green workflow alone as `SAVE_VERIFIED`. Re-read `learning-state` HEAD, the receipt path commit history, and the new ledger page to complete SE-07 verification. |
| **Active session already exists (`RESUME_ACTIVE`)** | Resume that open session (`Tiếp tục học`), save its work (`Lưu kết quả buổi học`), or explicitly confirm an empty close (`close_empty`) if it contains zero learning work. |
| **Content synchronization unavailable** | Verify `learning-content` exists and `learner-config/source.json` points to `khanhpn308/just-ielts-template`. If `KNOWLEDGE_IDENTITY_REVIEW_REQUIRED` appears, wait for a reviewed template update rather than forcing edits. |
| **Scheduled maintenance delayed** | GitHub Actions cron jobs may experience queue jitter or auto-disable after 60 days of repository inactivity. Re-enable the scheduled workflow in the **Actions** tab if needed; maintenance catch-up automatically processes missed days safely on the next run. |
| **Accidentally selected the wrong fork** | Switch ChatGPT's GitHub connection back to your own fork. Cross-fork requests are rejected automatically by repository ID, owner identity, and `installation_id` checks. |
