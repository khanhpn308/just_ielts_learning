# FINAL_SECURITY_REPORT — JUST IELTS (Q03 Security, Q04 Erasure & Data Protection)

- **Generated:** 2026-12-06T17:20+07:00
- **Development Candidate:** `khanhpn308/just_ielts_learning` (`feat/file-based-persistence`) @ `89307c8dfef88e3dce23ae503a6a754212ca3a6a`
- **Synthetic Qualification Installation:** `khanhpn308/ielts-file-final-qualification` (Repo ID `1482214923`, Installation ID `0ffbe7f4-31d3-43f2-949d-864ee072c5d4`)
- **Verified `learning-state` HEAD:** `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec`
- **Scope Basis:** Owner-approved minimal Q03 security scope and Q04 backup waiver recorded in `FINAL_QUALIFICATION_SCOPE.md`.

---

## 1. E01 — Q03 Minimal Security Qualification

| Control | Requirement / Scope | Verification Method & Actual Evidence | Status |
|---|---|---|---|
| **Private learner-state visibility** | Private independent repository, non-fork | `gh api repos/khanhpn308/ielts-file-final-qualification`: `private=true`, `fork=false`, `id=1482214923`. Runtime `GitHub.__init__` and `_publish` re-verify before every publish. | `PASS` |
| **Owner identity** | Independent `User` account | `owner.login="khanhpn308"`, `owner.id=239589999`, `owner.type="User"`. | `PASS` |
| **Effective human write/admin access** | No other human collaborator or pending invite | `gh api repos/.../collaborators` returned exactly 1 user (`khanhpn308`, `role_name=admin`); `gh api repos/.../invitations` returned `[]`; `gh api repos/.../keys` (deploy keys) returned `[]`. | `PASS` |
| **Operational GitHub Actions permissions** | Minimal default permissions, pinned actions, hash-locked packages | `gh api repos/.../actions/permissions/workflow`: `default_workflow_permissions="read"`, `can_approve_pull_request_reviews=false`. Installed `ielts-file-learning.yml` sets top-level `permissions: {}`, pins `actions/checkout@34e11487...` & `actions/setup-python@a26af69b...`, installs via `pip install --require-hashes`. Prior FA05-G02 (`run 47101459972`) verified real provider token denial with `contents:read`. | `PASS` |
| **Owner-authorized GitHub App / Connector access** | Verify only owner-authorized GitHub Apps have repo access | `gh api user/installations` returned **HTTP 403** (`You must authenticate with an access token authorized to a GitHub App in order to list installations`). Cannot enumerate installed GitHub Apps via OAuth `gh` CLI token. | **OWNER_VERIFY_REQUIRED** |
| **Unauthorized write & actor rejection** | Reject non-owner issues/comments/branches, edited issues/comments | Unit tests (`test_storage.py`, `test_transport.py`, `test_final_integration_security_invariants.py`) + Phase E live worker check rejected stranger actor (`OWNER_ISSUE_REQUIRED`, `OWNER_RETRY_REQUIRED`, `OWNER_BRANCH_REQUIRED`). | `PASS` |
| **Installation & repository binding** | Reject wrong installation ID or cross-repo source | `authorize()` rejects wrong `installation_id` (`INSTALLATION_SCOPE`); `GitHub.verify_source()` rejects foreign repo or disallowed path (`SOURCE_REPO_SCOPE`, `SOURCE_PATH_SCOPE`); workflow gates on `github.repository_id == '1482214923'`. | `PASS` |
| **Digest binding & replay protection** | Canonical SHA-256 payload digest + full-envelope branch hash + terminal replay suppression | Verified in unit/negative suite + hosted write-path replay suppression (`run 47636582292`, `TERMINAL_REPLAY_SKIPPED`) + SE-07 `_verify_receipt` checks. | `PASS` |
| **CAS publication** | Expected-HEAD GraphQL `createCommitOnBranch` | Verified in `test_storage.py`, `test_transport.py`, FA02 (`47049045500`), FA04 (`47088257797`), FA05-G02 (`47101459972`), R05 (`46932715243`), and live Issues #7–#14. | `PASS` |
| **Secret & credential redaction** | Zero tokens/keys in code, fixtures, logs, or reports | Regex scan across `file_learning/`, `agent-runtime/`, `docs/learner-state/file-based/` returned `NO_SECRETS_FOUND=TRUE`. `SaveShapeError` diagnostics emit schema paths/rules only, never raw submitted text. | `PASS` |
| **Untrusted source & answer-key isolation** | Reject path traversal, symlinks, partial-submission key reads, unverified keys | Verified in `test_fa03.py`, `test_fa04_identity.py`, `test_q02_qualification.py`, `test_final_integration_security_invariants.py` (partial Reading submission returns `None` for key route; `QSET-AUTH-RD01` rejects objective scoring before reading key). | `PASS` |
| **Expanded ruleset / revocation tests** | Waived per minimal Q03 scope | `rulesets=[]`, `protected=false` on branches; residual risk of absent branch protection explicitly acknowledged in `FINAL_QUALIFICATION_SCOPE.md`. | `WAIVED_BY_OWNER` |
| **Public template / per-learner fork model** | Owner-approved 2026-12-06 | Template must remain free of learner-state; each learner's direct public fork is their independent production store. Current candidate rejects forks and requires private visibility; public fork mode is not qualified. | **NOT_QUALIFIED_PENDING_REQUALIFICATION** |

---

## 2. E02 — Q04 Controlled Erasure, Owner Export & Recovery (Non-Waived Scope)

Per `FINAL_QUALIFICATION_SCOPE.md`, independent off-provider backup, backup encryption/key custody, and retention policy are **`WAIVED_BY_OWNER`** as release blockers. The following non-waived obligations were verified directly:

### 2.1. Owner-Authenticated Portable Export (`file_learning/export.py` — Preserved Capability)
Executed directly with owner credentials (`khanhpn308`) against live hosted `khanhpn308/ielts-file-final-qualification` at pinned `learning-state` `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` into a temporary directory (subsequently cleaned up):

| Scope | Pinned Commit | Files Archived | Archive Bytes | POSIX Mode | Result |
|---|---|---:|---:|---|---|
| `overview` | `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` | 1 | 732 | `0o600` | `PASS` |
| `receipts` | `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` | 3 | 2,192 | `0o600` | `PASS` |
| `learning` | `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` | 49 | 31,530 | `0o600` | `PASS` |

*(Closes the earlier FA05-G03 gap where only an Actions-token adapter was tested rather than real owner credentials.)*

### 2.2. Controlled Scoped Erasure Verification (BR-135 — Offline Copy of Hosted Snapshot)
Tested on an isolated offline copy of actual hosted state `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` (24 ledger rows: 18 in Session 1, 6 in Session 2) AND in unit test `test_BR135_controlled_scoped_erasure_preserves_unrelated_records`:
- **Dependency Safety (Fail-Closed):** Attempting to erase Session 1 alone while retaining Session 2 (which assesses knowledge IDs introduced in Session 1) failed closed during replay with `UNKNOWN_KNOWLEDGE_ID` — preventing silent dangling references.
- **Independent Scoped Erasure:** Erasing independent leaf Session 2 (6 rows) and rebuilding state/indexes/overview from retained Session 1 (18 rows):
  - All 6 Session 2 observation IDs completely absent from every reconstructed state, index, and overview blob (`independent_leaf_erasure_s2_removes_all_s2_ids=true`).
  - All 18 unrelated Session 1 observations and projections strictly preserved (`unrelated_s1_preserved=true`).
  - Original receipts were NOT forged or rewritten; no `git reset` or force-push was performed.
- **Provider Retention & Privacy Limitations (Honest Disclosure):**
  - `provider_erasure=false`. Offline/reconstructed branch state does NOT erase GitHub unreachable Git objects, historical commits on other refs, private GitHub Issues/comments (closing an Issue does not delete its body), or existing local clones.
  - Because no automated production deletion command or provider-level physical purge exists, **BR-135 remains `PARTIAL` / `PASS_SCOPED`** for logical current-state/index/analytics reconstruction with explicit provider-retention limits.

### 2.3. Pending-Request Recovery
- Verified end-to-end on hosted `ielts-file-final-qualification` via staged native `issue_comment` write retry (Issue #10) and staged native `ielts-request/**` branch-fallback write (Issue #12) plus terminal replay suppression (`run 47636582292`), alongside prior Q01 read-only recovery (Issues #2–#5) and FA05-G04 arbitration (`run 47107849616`).

---

## 3. E03 — Data Protection & Protected-Ref Regression

- **Excluded Legacy Dependencies:** `grep` scan confirmed zero references to Supabase, Render, or legacy IELTS MCP in `file_learning/` and `agent-runtime/`. No legacy services or databases were accessed, modified, or deleted.
- **Historical Receipts & Append-Only Ledger:** All 3 synthetic receipts on `ielts-file-final-qualification` verified via SE-07; F10 receipts on `ielts-file-integration-synthetic` verified byte-identical between `947c9a56...` and `9320cd0c...`.
- **Protected Refs Verified Intact:**
  - `just_ielts_learning` `main`: `185a986e9e32a0f418fba2cec89d9c809d511f5a`
  - `just_ielts` local `main`: `d5c00596ca55b94f6932f80c3ffbbb59e812aec2` (ahead 2, 28 local files untouched)
  - `ielts-file-integration-synthetic` `main`: `595ac9b8bf14213b9f9ea557e78f9756e2f0cd97`
  - `ielts-file-integration-synthetic` F10 pin: `947c9a56c639c5da48e16307fb453afd9c23132e` (verified ancestor of `9320cd0c157e2c0a3eaea0317ebdd70d4627e65a`)
  - `ielts-file-integration-synthetic` F11 pin: `781fa2527763c67fa575ba1a13dee0c6fc34a6ff`
- **Owner Action Required Before Template/Fork Release (Q03):**
  1. Inspect **GitHub Settings → Applications → Installed GitHub Apps** and grant the authorized GitHub Connector access to each learner fork that will be used (the current OAuth `gh` token cannot enumerate all installations because GitHub returned HTTP 403).
  2. Keep each learner fork owner-only for human write/admin access; verify no extra collaborators, pending invitations or write-enabled deploy keys.
  3. Pass the public synthetic template/fork acceptance before publishing the template.
  4. Confirm that public progress, answers, Issues/comments, receipts and commit history are intentionally readable in each fork.


---

## 4. Historical Amendment — Single Public Learner-State Repository (Superseded 2026-12-06 ICT)

This section records the immediately preceding architecture proposal. It is superseded by §5, which defines one progress-free public template and a separate production fork for each learner.

The owner had approved public visibility for a single personal production learner-state repository and accepted public disclosure of its content and history. That single-repository target is no longer the selected architecture.

The existing Q03 evidence in this report was collected against the **private** synthetic installation. It proves the private candidate's owner, collaborator, deploy-key, worker identity, digest, CAS and receipt controls only. It does not qualify public operation.

Source inspection at candidate `89307c8dfef88e3dce23ae503a6a754212ca3a6a` confirms that public mode is currently blocked by private-only checks in `file_learning/github_worker.py`, `file_learning/install.py` and `file_learning/installation.yml`. Runtime request language also requires a private installation.

Before public production, the public variant must prove:
- public non-fork repository and exact owner/repository/installation binding;
- owner-only human write/admin access;
- owner actor, Issue author and retry commenter identity checks;
- non-owner issue/comment/branch events skipped or rejected before any state mutation;
- no privileged pull-request/fork workflow path;
- authorized Actions-only publication after exact digest, CAS and receipt validation;
- successful hosted save, read-only report and recovery on a separate public synthetic repository containing synthetic data only.

The owner decision does not waive owner authorization, data integrity, CAS, idempotency, receipt verification or applicable erasure semantics. No production repository has been created and F12 has not been executed.


---

## 5. Public Template / Per-Learner Fork Security Amendment (2026-12-06 ICT)

The approved target is one public template containing runtime and static learning materials only. The template is never a learner-state store. It must have no `learning-state` branch, no `progress/**`, receipts, installation ID, user-specific settings, learner Issues/comments or production workflow results.

Each learner's direct public fork is their production repository. The worker must require `fork=true`, `private=false`, exact `parent.id` of the canonical template, current fork repository ID, and the fork owner's login/numeric ID. The worker must reject the template itself, unrelated forks, forks of another learner's fork, cross-fork requests and non-owner events before any state mutation.

First-use initialization creates a unique installation ID, `learning-content` and an empty `learning-state` branch inside the learner's fork only. The template SHA and all template refs must remain unchanged throughout initialization, learning saves, retries, maintenance and sync.

Existing Q03 evidence in this report was gathered on a private synthetic independent repository. It does not prove public fork operation. The current frozen worker requires `private=true` and `fork=false`; the installer assumes an empty independent repository; the workflow hardcodes a repository ID and a pre-created installation variable. A dedicated public synthetic template/fork pair must qualify all new behavior before production template publication.

GitHub Actions does not run in new forks by default; the fork owner must enable Actions once. Public forks remain publicly readable, including learner progress and Issues/comments. Owner-only write is not confidentiality. The template must never accept or execute a privileged write originating from a learner fork.
