# F12_PRODUCTION_CUTOVER_PLAN — JUST IELTS (Prepared, NOT Executed)

- **Generated:** 2026-12-06T17:21+07:00
- **Status:** **PREPARED — BLOCKED PENDING EXPLICIT OWNER GO AUTHORIZATION**
- **Candidate Development Commit:** `khanhpn308/just_ielts_learning` @ `feat/file-based-persistence` (`89307c8dfef88e3dce23ae503a6a754212ca3a6a` runtime / final doc commit recorded in `FINAL_PRODUCT_QUALIFICATION.md`)
- **Authorization Boundary:** No production repository created or mutated; no merge to `main`; no ChatGPT Project instruction switch; no legacy Supabase/Render/MCP deletion, suspension, or database migration performed.

---

## 1. Cutover Scope & Architecture Decisions (Owner-Approved)

- **Selected Canonical Store:** Independent **private** GitHub repository using File-Based Persistence (`main` = reviewed runtime + workflow, `learning-content` = pinned learning materials, `learning-state` = canonical append-only ledger, receipts, indexes, overview, profile).
- **Clean-Start Policy:** Per `FINAL_QUALIFICATION_SCOPE.md`, Supabase and legacy IELTS MCP runtime are dropped from the learning architecture. **Zero legacy database migration** will be executed. Existing legacy services/data remain untouched and isolated until the owner separately decides their lifecycle.
- **Visibility Requirement:** The production learner-state repository **MUST remain `private`**. If public sharing of learning content/source is desired, keep `khanhpn308/just_ielts_learning` (or a separate public content repo) distinct from the private learner-state installation.
- **Backup & Maintenance Scope:** Daily scheduled maintenance (`00:15 Asia/Bangkok`, `--authorize-maintenance`) enabled per owner consent. Independent off-provider backup waived per owner decision; on-demand `python3 -m file_learning.export` remains available.

---

## 2. Target Production Installation Specification

| Parameter | Value / Requirement |
|---|---|
| **Canonical Production Repository** | New empty **private** GitHub repository owned independently by `khanhpn308` (e.g., `khanhpn308/ielts-learning-personal`, `private=true`, `fork=false`, `owner.type=User`). Never reuse `ielts-file-final-qualification` or `ielts-file-integration-synthetic`. |
| **Production Installation ID** | Fresh lowercase UUIDv4 generated once by `file_learning.install` and stored in Actions repository variable `IELTS_FILE_INSTALLATION_ID` and `progress/manifest.json` + `progress/profile.json`. |
| **Runtime Version** | Exact reviewed & frozen commit SHA from `khanhpn308/just_ielts_learning` (`feat/file-based-persistence` merged to `main` only after owner PR review/approval, or bootstrapped directly from the owner-approved candidate SHA). |
| **Learning-Content Version** | Pinned immutable commit from `khanhpn308/just_ielts_learning` (note: local uncommitted exports in `just_ielts` are NOT included unless separately reviewed, committed, and imported into `just_ielts_learning`). |
| **Initial Learner-State** | Clean empty baseline via `init_files`: `revision=0`, `sequence=0`, `active=null`, `checkpoint=null`, `coverage=complete`, `band_target=7.5`, `timezone=Asia/Bangkok`, `maintenance_authorized=true`, optional `default_session_minutes` unset (`null`) until learner chooses. |
| **Single-Writer Binding** | Only the new private production repo's `.github/workflows/ielts-file-learning.yml` writes `learning-state`; legacy MCP/Supabase connectors must be disconnected from the active ChatGPT Project so zero dual writes can occur. |

---

## 3. Step-by-Step Cutover Execution Procedure (Owner-Authorized Only)

### Step 1 — Pre-Cutover Owner Decisions & Repository Provisioning
1. Owner reviews `FINAL_PRODUCT_QUALIFICATION.md` and issues explicit written **F12 GO** authorization.
2. Owner optionally merges reviewed `feat/file-based-persistence` PR into `khanhpn308/just_ielts_learning:main` (preserving `185a986e...` in history). Record the exact approved source commit SHA `<APPROVED_SHA>`.
3. Owner creates a brand-new **empty private** GitHub repository `khanhpn308/<PROD_REPO>` (no README, no license, no `.gitignore`).

### Step 2 — Atomic Bootstrap (Owner-Authenticated CLI)
Run from clean `just_ielts_learning` checkout at `<APPROVED_SHA>` with CPython 3.12 (`Unicode 15.0.0`) and `gh auth status` verified as `khanhpn308`:
```bash
python3 -m file_learning.install khanhpn308/<PROD_REPO> \
  --source <APPROVED_SHA> \
  --timezone Asia/Bangkok \
  --authorize-maintenance
```
Verify installer JSON output:
- `repository`: `khanhpn308/<PROD_REPO>`
- `installation_id`: `<PROD_INSTALLATION_ID>`
- Atomic push succeeded for `main`, `learning-content`, and `learning-state` with post-push readback match and `private=true`.

### Step 3 — Owner-Controlled Security Verification (Q03 Checklist)
Before connecting ChatGPT or entering any personal data:
1. Verify `gh api repos/khanhpn308/<PROD_REPO>` shows `private=true`, `fork=false`, `owner.login=khanhpn308`.
2. Verify `gh api repos/khanhpn308/<PROD_REPO>/collaborators` returns ONLY `khanhpn308`; `invitations` = `[]`; `keys` = `[]`.
3. Verify `gh api repos/khanhpn308/<PROD_REPO>/actions/permissions/workflow` shows `default_workflow_permissions=read`, `can_approve_pull_request_reviews=false`.
4. In **GitHub Settings → Applications → Installed GitHub Apps**, grant the GitHub Connector app access ONLY to `khanhpn308/<PROD_REPO>` (removing synthetic qualification repos if desired) and verify no unauthorized third-party apps have write access.
5. *(Optional, if paid plan supports private rulesets)* Apply narrow rulesets blocking force-push and branch deletion on `main`, `learning-content`, and `learning-state` while preserving expected-HEAD fast-forward CAS commits.

### Step 4 — ChatGPT Project Configuration & Legacy Isolation
1. Copy `agent-runtime/PROJECT.md` (at `<APPROVED_SHA>`) into the ChatGPT Project instructions, explicitly configuring:
   - Repository: `khanhpn308/<PROD_REPO>`
   - Installation ID: `<PROD_INSTALLATION_ID>`
   - Branches: `main` (runtime), `learning-content` (materials), `learning-state` (progress)
2. Ensure **legacy IELTS MCP / Supabase tools are disabled/removed** from the active Project so all reads and writes route exclusively through GitHub Connector + native GitHub Issues. Do **NOT** delete or shut down legacy Supabase/Render resources during cutover.
3. Note on branch fallback: per `agent-runtime/contracts/requests.md`, keep native `issue_comment` retry as the primary recovery path on production; do not enable ad-hoc request-branch fallback in production instructions without an isolated smoke test on `<PROD_REPO>`.

### Step 5 — Production Smoke Test Checklist (Read-Only First)
1. **Read-Only Startup & Progress Smoke (Fresh ChatGPT Chat):**
   - Request: `"Xem tiến độ hiện tại hướng tới IELTS 7.5 và gợi ý học 12 phút (chỉ đọc, không tạo session hay Issue)."`
   - Verify Tutor pins exact `main`, `learning-content`, and `learning-state` SHAs; reads only the 5 overview files; reports empty state honestly (`revision=0, sequence=0, recall=null, band=null`); creates zero Issues; `learning-state` SHA unchanged.
2. **Read-Only Worker Smoke:**
   - Open one authorized `due` or `report` Issue on `khanhpn308/<PROD_REPO>`; verify worker responds `READ_ONLY` / `VERIFIED` and `learning-state` HEAD remains at initial commit.
3. **First Real Tracked Session Smoke:**
   - Start tracked session (`start` -> `LOCKED`, `revision=1, sequence=0`), study a short vocabulary batch, review editable summary, approve finalized payload, verify `SAVED` + **SE-07 receipt verification** (`revision=2`, active session closed, checkpoint saved), and confirm cross-chat resume (`"Tiếp tục học"`) in a new ChatGPT chat.

---

## 4. Safe-Stop & Rollback Procedure

### Safe-Stop Triggers (Halt Cutover Immediately If Any Occur)
- Repository visibility is not `private=true` or unexpected collaborator/app access is detected.
- Installed workflow SHA/content does not match `workflow_for(<PROD_REPO_ID>, "Asia/Bangkok", True)`.
- Worker returns `INVALID_INSTALLATION_STATE`, `PRIVATE_INSTALLATION_REQUIRED`, `PUBLICATION_UNCERTAIN`, or `RECEIPT_LEDGER_MISMATCH`.
- Any duplicate publication, stale HEAD loop, or unintended state write occurs during read-only smoke.

### Safe Rollback Procedure (Zero Data Loss, Non-Destructive)
1. **Pause Writes:** Disconnect GitHub Connector from `khanhpn308/<PROD_REPO>` in ChatGPT Project settings and/or disable Actions workflow on `khanhpn308/<PROD_REPO>`.
2. **Preserve Evidence:** Export current `learning-state` locally with owner credentials:
   ```bash
   python3 -m file_learning.export khanhpn308/<PROD_REPO> learning ./prod-rollback-snapshot.zip
   ```
   Do **NOT** force-push, delete `learning-state`, or delete Issues/receipts.
3. **Revert Project Instructions:** If reverting to non-persistent study or prior setup, restore prior Project instructions without touching legacy databases.
4. **Post-Incident Audit:** Inspect worker run logs, Issue comments, and pinned commits on `learning-state` before authorizing any re-cutover.

---

## 5. Verification Checklist Before Signing GO

- [ ] Owner reviewed `FINAL_PRODUCT_QUALIFICATION.md` and accepts residual limitations (Listening audio deferred, BR-085 empirical IELTS frequency unverified beyond local authored relevance, no off-provider backup, single-owner private visibility required, live ChatGPT Web multi-turn E2E beyond read-only smoke remains to be observed during pilot).
- [ ] Owner verified Installed GitHub Apps in GitHub Settings.
- [ ] Owner confirmed clean-start private repo name `khanhpn308/<PROD_REPO>` and approved `<APPROVED_SHA>`.
- [ ] Explicit owner F12 GO recorded.
