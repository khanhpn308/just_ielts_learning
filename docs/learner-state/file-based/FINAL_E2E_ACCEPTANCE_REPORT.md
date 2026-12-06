# FINAL_E2E_ACCEPTANCE_REPORT — JUST IELTS (Hosted Synthetic Qualification)

- **Generated:** 2026-12-06T17:19+07:00
- **Synthetic Qualification Repository:** `khanhpn308/ielts-file-final-qualification` (Private, Repo ID `1482214923`, Non-fork)
- **Installation ID:** `0ffbe7f4-31d3-43f2-949d-864ee072c5d4`
- **Development Source Commit (Pre-Opt E2E):** `dbaa1636f0061aa6f95296fbe7e9c2f5c987d086` -> Synced Runtime `main`: `5f73f597de4fa163ebd630da2338f4b193660f25`
- **Development Source Commit (Post-Opt Read-Only Verification):** `89307c8dfef88e3dce23ae503a6a754212ca3a6a` -> Synced Runtime `main`: `a45d2c4db1b5f7e4b70d416adbef4266aec3e534`
- **Pinned `learning-content`:** `60c562fd852214c3af42808ba1151364eaa44494` (unchanged throughout)
- **Initial `learning-state`:** `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` (Revision 0, Sequence 0, Active `null`, Checkpoint `null`)
- **Final `learning-state`:** `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` (Revision 7, Sequence 24, Active `null`, Last Save `c85c5827-63f4-4c25-a5ab-3d5f5f15d259`)
- **Provenance Disclosure:** All learner responses, observations, and supplied scores executed in this campaign are explicitly labeled **synthetic test fixtures** submitted through the authorized owner-attributed native GitHub transport. No personal learner records, production state, or F10/F11 protected refs were modified.

---

## 1. D01 — Synthetic Environment Verification

- **Repository Metadata:** `khanhpn308/ielts-file-final-qualification`, `id=1482214923`, `private=true`, `fork=false`, `owner=khanhpn308` (`id=239589999`, `type=User`).
- **Workflow Configuration:** `.github/workflows/ielts-file-learning.yml` matches `workflow_for(1482214923, "Asia/Bangkok", True)` with pinned action commit SHAs and hash-locked Python packages; `IELTS_FILE_INSTALLATION_ID` Actions variable verified `0ffbe7f4-31d3-43f2-949d-864ee072c5d4`.
- **Initial 5-File Bounded Startup Read:** 5 GitHub raw API calls (`manifest.json`, `profile.json`, `active-session.json`, `checkpoint.json`, `analytics/overview.json`), `1,461` bytes total, `4,068.42 ms` (remote API round-trip). Verified `revision=0`, `sequence=0`, `coverage=complete`, `band_target=7.5`, `timezone=Asia/Bangkok`.

---

## 2. D02 / D03 / D06 — Native GitHub Hosted Execution Ledger (`learning-state`)

All 14 real-clock native GitHub Issues (#7–#20) executed on `2026-12-06` UTC (ICT `2026-12-06`) against runtime `5f73f597de4fa163ebd630da2338f4b193660f25`:

| Issue | Scenario / Gate | Operation | Transport | GitHub Run ID | Status / Transport | Trigger (s) | Worker (s) | E2E (s) | Publication Commit / Verification |
|---:|---|---|---|---|---|---:|---:|---:|---|
| [#7](https://github.com/khanhpn308/ielts-file-final-qualification/issues/7) | D02 S1 Start | `start` | Native `issues` | `47636240203` | `LOCKED` / `VERIFIED` | 3.0 | 4.516 | 19.0 | `5b2bc8d58b4e49aff94843994b7ad40e76cb3432` (rev 1, seq 0, gen 1) |
| [#8](https://github.com/khanhpn308/ielts-file-final-qualification/issues/8) | BR-128/140 Active Lock Conflict | `start` | Native `issues` | `47636275562` | `RESUME_ACTIVE` / `VERIFIED` | 3.0 | 2.109 | 19.0 | Unchanged `5b2bc8d5...` (rejected second session) |
| [#9](https://github.com/khanhpn308/ielts-file-final-qualification/issues/9) | D02/D03 Natural Learning + BR-104/117/125 | `save` | Native `issues` | `47636318220` | `SAVED` / `VERIFIED` | 3.0 | 12.272 | 28.0 | `999bf362baca7d52c8feaf10de325392d6c084b6` (rev 2, seq 18) — **SE-07 VERIFIED** (`51ee666a-f202-4dfc-a9a0-9eb70b1c3566`) |
| [#10](https://github.com/khanhpn308/ielts-file-final-qualification/issues/10) | BR-105 + D06 Native Comment Retry WRITE | `set_workload_default` | Native `issue_comment` retry (staged skip `47636379876`) | `47636403428` | `PROFILE_UPDATED` / `VERIFIED` | 3.0 | 6.491 | 22.0 | `d9eeb7cddec441d318e2f17e6048c1af71bf5a6e` (rev 3, seq 18, `default_session_minutes=25`, checkpoint untouched) |
| [#11](https://github.com/khanhpn308/ielts-file-final-qualification/issues/11) | D02 S2 Start | `start` | Native `issues` | `47636443260` | `LOCKED` / `VERIFIED` | 3.0 | 4.142 | 23.0 | `ae50ff72cd1c2248cc11c70e935f07273abcc254` (rev 4, seq 18, gen 4) |
| [#12](https://github.com/khanhpn308/ielts-file-final-qualification/issues/12) | D06 Native Branch Fallback WRITE + BR-103/115/117 | `save` | Native `push` `ielts-request/12/d322c2bc.../1` (staged skip `47636483273`) | `47636511671` | `SAVED` / `VERIFIED` | 2.247 | 8.607 | 31.247 | `617591c266284e056428afb3e4f80ed6688402d9` (rev 5, seq 24) — **SE-07 VERIFIED** (`c85c5827-63f4-4c25-a5ab-3d5f5f15d259`) |
| [#12 (retry)](https://github.com/khanhpn308/ielts-file-final-qualification/issues/12) | D06 Write Terminal Replay Suppression | `retry` comment (`7455598460`) | Native `issue_comment` | `47636582292` | `TERMINAL_REPLAY_SKIPPED` | — | — | — | HEAD strictly unchanged `617591c2...` (single publication) |
| [#13](https://github.com/khanhpn308/ielts-file-final-qualification/issues/13) | D02 S3 Start | `start` | Native `issues` | `47636621492` | `LOCKED` / `VERIFIED` | 2.0 | 8.749 | 24.0 | `e78315953c8ac31382f1e84333514f3dd1786860` (rev 6, seq 24, gen 6) |
| [#14](https://github.com/khanhpn308/ielts-file-final-qualification/issues/14) | D02 S3 Close Empty | `close_empty` | Native `issues` | `47636666210` | `CLOSED_EMPTY` / `VERIFIED` | 3.0 | 5.649 | 21.0 | `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` (rev 7, seq 24) — **SE-07 VERIFIED** (`d274d0c7-...`), prior checkpoint & `last_save` preserved |
| [#15](https://github.com/khanhpn308/ielts-file-final-qualification/issues/15) | D05 Hosted Mixed Due (`as_of=2026-12-07`) | `due` | Native `issues` | `47636717536` | `READ_ONLY` / `VERIFIED` | 4.0 | 3.112 | 22.0 | Read-only; returned mixed `lexical` + `grammar` + `error` priority stream |
| [#16](https://github.com/khanhpn308/ielts-file-final-qualification/issues/16) | D05 Hosted Topic Due (`education_and_learning`) | `due` | Native `issues` | `47636759614` | `READ_ONLY` / `VERIFIED` | 3.0 | 2.845 | 18.0 | Read-only; topic filter applied, `overdue_outside_topic` preserved |
| [#17](https://github.com/khanhpn308/ielts-file-final-qualification/issues/17) | D02 Hosted Error Groups List | `errors` | Native `issues` | `47636792392` | `READ_ONLY` / `VERIFIED` | 3.0 | 3.945 | 27.0 | Read-only; returned `rote learning` spelling error group (`status=corrected`) |
| [#18](https://github.com/khanhpn308/ielts-file-final-qualification/issues/18) | BR-117 Hosted Populated Report | `report` | Native `issues` | `47636837561` | `READ_ONLY` / `VERIFIED` | 2.0 | 3.891 | 26.0 | Read-only; Reading 1, Writing qualitative + official 7.0 (gap 0.5 to 7.5), Speaking text-only 1, Listening `NO_EVIDENCE`, `estimated_overall_band=null`, duration 15m |
| [#19](https://github.com/khanhpn308/ielts-file-final-qualification/issues/19) | BR-116 Hosted Writing Score Drill-down | `report` (`skill=writing`) | Native `issues` | `47636883379` | `READ_ONLY` / `VERIFIED` | 3.0 | 3.302 | 26.0 | Read-only; paginated `score_page`, other skills `NOT_REQUESTED` |
| [#20](https://github.com/khanhpn308/ielts-file-final-qualification/issues/20) | SY-03/04 Hosted Sync Preview | `sync_preview` | Native `issues` | `47636928689` | `PREVIEW` / `VERIFIED` | 2.0 | 10.477 | 27.0 | Read-only; `learning-content` unchanged at `60c562fd...` |

### Key Acceptance Verifications Confirmed on Hosted State (`3f7b9556...`)
- **D03 / SE-07 Authoritative Receipt Verification:** All 3 write receipts (`51ee666a-...` S1 save, `c85c5827-...` S2 save, `d274d0c7-...` S3 close_empty) passed full `_verify_receipt()` against exact approved requests, 2-entry receipt commit history (`len(commits)==1`), single parent lock/generation check, exact revision/sequence delta, byte-identical ledger page match at both publication commit and current HEAD, checkpoint digest, and closed active lock.
- **BR-125 Pre-Approval Summary Edit:** Draft payload (19 observations, `draft_digest=0c2cb0eb...`) had 1 item (`higher education`, ID `54fb276a-6e04-5afb-a77c-398d2f3eccc1`) removed and checkpoint edited before approval (`final_digest=b4fe1d3e...`). Post-save state readback confirmed `54fb276a-...` is **absent** from state and ledger.
- **BR-104 Persisted Unmet Goal:** Session 1 checkpoint stored `"Goal: 6; completed: 4; unmet: 2; no quota carry-over."` with zero fake filler observations and `carry_forward_quota=0`, bound by `checkpoint_digest` in S1 receipt.
- **BR-008 / BR-010 Boundaries:** Incidental Reading encounter (`bioswale`) did NOT create an SRS projection; `self_declared_known` (`prior knowledge`) stayed unscheduled (`due=None`).
- **BR-105 Persisted Workload Default:** `default_session_minutes=25` persisted via native `issue_comment` retry (`Issue #10`, commit `d9eeb7cd...`) without modifying sequence, ledger, or checkpoint.
- **D06 Staged Write-Path Recovery Disclosure:** Issues #10 and #12 used Q01's deterministic staged trigger-suppression method (temporary nonmatching title so primary `issues` run skipped, then restored canonical title without editing JSON body) to exercise native `issue_comment` write retry and native `ielts-request/**` branch-fallback write without altering workflows. This proves the native recovery execution paths, not a naturally occurring GitHub outage.

---

## 3. D07 — Fresh-Process Cross-Chat Recovery

- **Execution:** Launched a fresh isolated Python subprocess (`zero shared memory`) querying only `khanhpn308/ielts-file-final-qualification` at `learning-state` HEAD `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec`.
- **Result (3,357.53 ms):** Recovered exact `revision=7`, `sequence=24`, `active=null`, `last_save=c85c5827-63f4-4c25-a5ab-3d5f5f15d259`, `checkpoint.next_action`, `default_session_minutes=25`, `overview.sessions=2`, and both historical receipts (`rev 2`, `rev 5`).
- **Honest Scope Boundary:** An isolated process proves the deterministic cross-chat data recovery contract end-to-end. It does NOT replace an independent fresh ChatGPT Web UI conversational session (no live ChatGPT model invocation interface exists in this terminal workspace; prior independent read-only ChatGPT Web smoke remains documented in `FINAL_QUALIFICATION_Q02.md` §13).

---

## 4. D04 / BR-118 — Multi-Week Longitudinal Chronology (Isolated Fixture Branch)

To avoid backdating observations on real-clock `learning-state`, multi-week chronological validation executed on an isolated fixture branch `qualification/d04-longitudinal-20261206` in `khanhpn308/ielts-file-final-qualification` (Installation ID `11111111-2222-4333-8444-555555555555`, real GitHub GraphQL CAS, real Git objects, real `_verify_receipt`, real `process(..., report)`, and real `q02_progress.trends()`):

- **Root Commit:** `b44ac90ed67f7cf977c3420b06e01f6d39db36e5`
- **Period 1 (`2026-11-16` to `2026-11-23`, 7 days):**
  - 2 sessions (Nov 16, Nov 18) + maintenance decay (Nov 22, 2 decay events) -> pinned historical commit **`cdd95ecd870ef93194136ef9346b840ac16a2519`** (`snapshot_date=2026-11-22`, rev 5).
  - Metrics: `learned_vocabulary=1` (`0.143/day`), `independent_recall=1/4 (25%)`, `grammar_independent_use=1/2 (50%)`, `recurrence=0`, `skill_practice={W:1, R:0, S:0, L:0}`, `backlog_due=5` (`overdue=5`).
- **Period 2 (`2026-11-23` to `2026-11-30`, 7 days):**
  - 3 sessions (Nov 24, Nov 25, Nov 27) + `set_workload_default(20m)` -> pinned historical commit **`b984d3a3e253b84c802ecb5b20daacc73bf844ef`** (`snapshot_date=2026-11-29`, rev 12, seq 31).
  - Verified lifecycles: grammar reached **G4** across 3 distinct sessions; spelling error progressed `detected → corrected → practising → resolved → reopened` (`recurrence_count=1`); post-decay lexical restoration to L3; Writing qualitative + supplied official 7.0 + Reading qualitative + Speaking text-only qualitative; `estimated_overall_band=null`; `default_session_minutes=20`.
  - Metrics: `learned_vocabulary=4` (`0.571/day`), `independent_recall=5/5 (100%)`, `grammar_independent_use=2/2 (100%)`, `error_independent_success=2/2 (100%)`, `recurrence=1`, `skill_practice={R:1, L:0, W:2, S:1}`, `backlog_due=6` (`overdue=5`).
- **Verified Longitudinal Deltas (`trends(report_p1, report_p2)`):**
  - `coverage`: `"complete"`
  - `learned_vocabulary`: `+3` (`+0.429/day`)
  - `recall_rate`: `+0.75` (`0.25 → 1.00`)
  - `grammar_independent_use_rate`: `+0.50` (`0.50 → 1.00`)
  - `error_independent_success_rate`: `null` (Period 1 denominator was 0 -> unknown preserved, never coerced to `0`!)
  - `recurrence`: `+1`
  - `skill_practice`: `{reading: +1, listening: 0, writing: +1, speaking: +1}`
  - `backlog_due`: `+1` (computed across two distinct pinned historical commits `cdd95ecd... != b984d3a3...` with explicit attested `snapshot_date` provenance).

---

## 5. Remaining E2E Limitations

1. **Independent Live ChatGPT Web Conversational Suite:** Only the bounded read-only smoke (`FINAL_QUALIFICATION_Q02.md` §13) was executed in ChatGPT Web; multi-turn live conversational adherence across all adaptive branches and write flows cannot be executed autonomously from a terminal-only environment without a ChatGPT Web model interface.
2. **Listening Audio:** `DEFERRED_OUT_OF_SCOPE` per owner decision; zero audio assets present in pinned content.
3. **Natural GitHub Outage / Unstaged Trigger Failure:** Staged trigger suppression exercised native comment retry and branch fallback code paths deterministically; it does not simulate a natural GitHub webhook outage.
