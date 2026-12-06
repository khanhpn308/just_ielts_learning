# FINAL_PUBLIC_FORK_ACCEPTANCE_REPORT — Hosted Public Qualification

- **Executed:** 2026-12-06T18:10Z – 18:30Z (2026-12-07T01:10 – 01:30 ICT)
- **Development Runtime Candidate:** `khanhpn308/just_ielts_learning` @ `feat/file-based-persistence` (`fad5b658c53a165c3af3b8326d0d6c3b77490729`, Dev CI [`47683941455`](https://github.com/khanhpn308/just_ielts_learning/actions/runs/47683941455) `SUCCESS`)
- **Data Policy:** 100% disposable public synthetic repositories and synthetic test fixtures (`[SYNTHETIC_FIXTURE]`). Zero real learner data. Zero modification to private qualification repo `ielts-file-final-qualification` or historical F10/F11 repo `ielts-file-integration-synthetic`.

---

## 1. Synthetic Environment & Provenance

| Role | Repository | Repo ID | Visibility | Template Binding | Initial Branches | Final `main` / State SHAs |
|---|---|---:|---|---|---|---|
| **Disposable Public Synthetic Template** | `khanhpn308/ielts-public-template-synthetic` | `1486075027` | Public (`is_template=true`) | Self (canonical synthetic template) | `["main"]` | `v1`: `d77e364171335e19adee14101f6109de92625090`<br>`v2` (D08 release): `fba3d714bbd2fd648fba8a5cf344cdce75d507d5`<br>Branches final: `["main"]` ONLY |
| **Synthetic Installation A** | `khanhpn308/ielts-public-syn-a` | `1486078499` | Public (`is_template=false`) | `template_repository.id=1486075027` | `["main"]` | `main`: `1c8d858b9528dc85ce58f4907ab39b74f0e8e559`<br>`learning-content`: `23113c9ed5e8fa6f6f325ceaeca19a6b36759aac`<br>`learning-state`: `b5657c184e9a4390651ba2b9025cf98e5248603b`<br>`installation_id`: `9c501404-1be2-4f8d-b818-10563c158cfd` |
| **Synthetic Installation B** | `khanhpn308/ielts-public-syn-b` | `1486078605` | Public (`is_template=false`) | `template_repository.id=1486075027` | `["main"]` | `main`: `a78eb5000888fc75e42eb9189e1c86d8d574b3e5`<br>`learning-content`: `c7095ffa9137ff840bf942c1c920e819196ac9cf`<br>`learning-state`: `4e049f99db4eeff3d840d00d5c2cd518a6306c5b`<br>`installation_id`: `8d0342d4-f1ed-4d9a-8cad-0e3dc243cd6f` |

### GitHub Self-Fork Constraint Observed Live (D01)
- Calling `POST /repos/khanhpn308/ielts-public-template-synthetic/forks` while authenticated as `khanhpn308` (sole authorized account; `GET /user/orgs` returned `[]`) returned the template repository itself (`id=1486075027`, `fork=false`, `forks_count=0`) because GitHub prohibits a User account from forking its own repository into the same User namespace.
- Therefore, hosted qualification provisioned two real independent public installations (`ielts-public-syn-a` and `ielts-public-syn-b`) via GitHub's template generation API (`template_repository.id == 1486075027`, bit-for-bit identical Git tree SHA to template `main`).
- **Honest Scope Disclosure:** Live third-party-account `fork=true` workflow execution and live external non-owner Issue/comment attempts are **`NOT_TESTED` on hosted GitHub** due to the single-account environment; both code paths and workflow expressions are verified in deterministic unit tests (`file_learning/test_public_fork.py`).

---

## 2. Hosted Acceptance Execution Matrix (17 Real GitHub Issues + 20 Actions Runs)

| Scenario | Repo & Issue | Actions Run ID | Event / Operation | Observed Result | State / Template Integrity | Status |
|---|---|---|---|---|---|---|
| **Template Cleanliness CI (v1)** | Template push `d77e3641` | `47683948631` | `push` | `success` (audit clean + 113 tests) | Branches `["main"]` only | `PASS` |
| **Template Write Prohibition (D05)** | Template Issue `#1` | `47684325108` | `issues` (`initialize` targeting template) | All 4 jobs **`skipped`** (`request`, `branch_gate`, `branch_request`, `maintenance`) | Zero branches created, zero comments, `main` SHA unchanged (`d77e3641`) | `PASS` |
| **Pre-Init Read-Only (D02)** | Inst A Issue `#1` | `47684365602` | `issues` (`due`) | `NOT_INITIALIZED` (`FORK_NOT_INITIALIZED`) | Branches remained `["main"]` only | `PASS` |
| **First-Use Auto Init A (D02)** | Inst A Issue `#2` | `47684402505` | `issues` (`initialize`) | `INITIALIZED` (`rev=0, seq=0`, UUID `9c501404-...`, zero CLI/vars) | Created fork-local `learning-content` + empty `learning-state`; template untouched | `PASS` |
| **Repeated Init Idempotency (D02)** | Inst A Issue `#3` | `47684445909` | `issues` (`initialize`) | `ALREADY_INITIALIZED` (identical UUID `9c501404-...`) | `learning-state` and `learning-content` SHAs strictly unchanged | `PASS` |
| **Initial Progress Report (D03)** | Inst A Issue `#4` | `47684485814` | `issues` (`report`) | `READ_ONLY` (`rev=0, seq=0`) | State SHA unchanged | `PASS` |
| **Tracked Session Start A (D03)** | Inst A Issue `#5` | `47684518017` | `issues` (`start`) | `LOCKED` (`rev=1`, `generation=1`) | Atomic commit `46bb9d00...` | `PASS` |
| **Invalid Save Rejected (D03 Neg)** | Inst A Issue `#6` | `47684577796` | `issues` (`save` with non-UUIDv5 error `group_id`) | `NOT_SAVED` (`ERROR_GROUP_ID_MISMATCH`) | `learning-state` strictly unchanged at `46bb9d00...`; session lock preserved | `PASS` |
| **Full Learning Save A + SE-07 (D03/D04)** | Inst A Issue `#7` | `47684809229` | `issues` (`save`, 9 obs: 2 intro, 2 encounter, 3 lexical_assess, 1 error_occ, 1 session; edited checkpoint) | `SAVED` (`rev=2, seq=9`, `active=null`), **full SE-07 verified** | Atomic commit `937e7be61f...`, single receipt commit, byte-exact ledger page `000000000001.jsonl` | `PASS` |
| **Comment Retry Replay Suppression (D06)** | Inst A Issue `#7` comment | `47684881554` | `issue_comment` (`retry` exact digest) | `success` (`TERMINAL_REPLAY_SKIPPED`) | Zero duplicate publication; state SHA strictly `937e7be61f...` | `PASS` |
| **Due Review Read-Only (D03)** | Inst A Issue `#8` | `47684916028` | `issues` (`due`) | `READ_ONLY` (ranked items returned) | State SHA unchanged | `PASS` |
| **Error History Read-Only (D03)** | Inst A Issue `#9` | `47684956602` | `issues` (`errors`) | `READ_ONLY` (saved `word_form` error group returned) | State SHA unchanged | `PASS` |
| **Cross-Chat Fresh-Process Recovery (D03)** | Inst A (3 fresh Python procs) | Direct API | Pin `learning-state` HEAD -> `active` & `checkpoint` | Recovered exact edited checkpoint & closed session (`p50=3.062s`) | Read-only | `PASS` |
| **Workload Default Update (D03)** | Inst A Issue `#10` | `47684997166` | `issues` (`set_workload_default=25`) | `PROFILE_UPDATED` (`rev=3`) | Atomic commit `b5657c184e...` | `PASS` |
| **Request-Branch Fallback Gate (D06)** | Inst A `ielts-request/10/.../1` | `47685041672` | `push` (`ielts-request/**`) | `success` (`branch_gate` + `branch_request` verified, replay suppressed) | State SHA strictly `b5657c184e...` | `PASS` |
| **First-Use Auto Init B (D07)** | Inst B Issue `#1` | `47685102146` | `issues` (`initialize`) | `INITIALIZED` (`rev=0, seq=0`, UUID `8d0342d4-...` != Inst A) | Independent branches created in Inst B only | `PASS` |
| **Cross-Installation Rejection (D05/D07)** | Inst B Issue `#2` | `47685174638` | `issues` (`start` using Inst A's `installation_id`) | `failure` (`INSTALLATION_SCOPE`) | Inst B and Inst A state SHAs strictly unchanged | `PASS` |
| **Independent Start & Save B + SE-07 (D07)** | Inst B Issues `#3`, `#4` | `47685217262`, `47685279156` | `issues` (`start` -> `save`, 9 obs) | `LOCKED` -> `SAVED` (`4e049f99db...`), **full SE-07 verified** | Inst A (`b5657c18...`) & Template (`d77e3641...`) strictly untouched | `PASS` |
| **Content Sync E2E (D08)** | Template `v2` (`fba3d714`), Inst A Issues `#11`, `#12` | `47685345352`, `47685350930`, `47685387679` | Controlled static vocab topic -> `sync_preview` -> `sync` | `PREVIEW` (`changed=1`, `review_required=false`) -> `SYNCED` (`23113c9ed5...`) | Inst A `learning-state` strictly unchanged (`b5657c184e...`); Issue `#7` SE-07 receipt re-verified post-sync; Template branches `["main"]` only | `PASS` |

---

## 3. SE-07 Authoritative Receipt Verification Evidence (D04)

| Field | Installation A (Issue `#7`, re-verified post-sync) | Installation B (Issue `#4`) |
|---|---|---|
| **Original Issue & Digest Match** | `true` | `true` |
| **Receipt Path** | `progress/receipts/95/9590a4ad-3d39-450d-86b0-b94f4198ced2.json` | `progress/receipts/73/731013a4-8fba-4e58-852a-e4cd51d3da22.json` |
| **Single Modifying Commit (`per_page=2`)** | `937e7be61f21423ba8c7985517992a91873515e7` | `4e049f99db4eeff3d840d00d5c2cd518a6306c5b` |
| **Single Parent Commit** | `46bb9d0018ec4886d3692859e3dc23a9de7b384f` | `2280a7d78c2bd9253b87853c6f9d84a300e3768d` |
| **Revision / Sequence Transition** | `1 -> 2` / `0 -> 9` | `1 -> 2` / `0 -> 9` |
| **Active Lock Before -> After** | `gen=1` -> `null` | `gen=1` -> `null` |
| **Ledger Page Byte-for-Byte Match (Pub & HEAD)** | `progress/observations/000000000001.jsonl` (`true`) | `progress/observations/000000000001.jsonl` (`true`) |
| **Counts** | `intro:2, enc:2, lex:3, err:1, sess:1` | `intro:2, enc:2, lex:3, err:1, sess:1` |

---

## 4. Effective Permissions Audit (E01)

Across all three public synthetic repositories (`ielts-public-template-synthetic`, `ielts-public-syn-a`, `ielts-public-syn-b`):
- **Collaborators:** `[{"login": "khanhpn308", "role_name": "admin"}]` (owner-only human write/admin).
- **Pending Invitations:** `[]`.
- **Deploy Keys:** `[]`.
- **Actions Default Workflow Permissions:** `default_workflow_permissions="read"`, `can_approve_pull_request_reviews=false`.
- **Installed GitHub Apps (`GET /user/installations`):** HTTP 403 (`You must authenticate with an access token authorized to a GitHub App in order to list installations`). **Remaining Owner Action:** Visually verify Installed GitHub Apps in GitHub Settings for the production repository/installation.
- **Unexercised Hosted Cases (Marked Honestly):**
  - Live external non-owner Issue/comment (`NOT_TESTED` on hosted GitHub; unit-tested + workflow-gated).
  - Live third-party-account `fork=true` workflow enablement & execution (`NOT_TESTED` on hosted GitHub due to single-account environment; unit-tested + workflow-gated).
  - Live ChatGPT Web multi-turn write/adaptive conversation (`NOT_TESTED` in terminal; contract/adapter/hosted persistence verified).
