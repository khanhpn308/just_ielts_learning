# FINAL_FORK_IMPLEMENTATION_REPORT — Public Template + Per-User Forks

- **Date:** 2026-12-07 ICT
- **Development Repository:** `khanhpn308/just_ielts_learning` (`feat/file-based-persistence`)
- **Starting Checkpoint:** `1decf0fbaf557436bf1abc3362bad2e533dfda33` (CI `47649369291` `SUCCESS`)
- **Frozen Public-Fork Runtime Candidate:** `fad5b658c53a165c3af3b8326d0d6c3b77490729` (CI [`47683941455`](https://github.com/khanhpn308/just_ielts_learning/actions/runs/47683941455) `SUCCESS`)
  - Commit 1 (`ebe065bafa10473d9ff0cf24a72f881a7e0a5bff`, CI `47683489418` `SUCCESS`): core public template/fork architecture, automatic first-use initialization, dynamic workflow, template-upstream sync, runtime contracts, release assembler/auditor, and test suite.
  - Commit 2 (`fad5b658c53a165c3af3b8326d0d6c3b77490729`, CI `47683941455` `SUCCESS`): dual provenance binding supporting both direct public forks (`fork=true, parent.id == template_id`) and public template-generated installations (`fork=false, template_repository.id == template_id`) after live GitHub API confirmed a User account cannot fork its own repository into its own User account.

---

## 1. Architecture Changes Implemented

1. **Single Public Canonical Template + Independent Per-User Public Installations:**
   - Replaced private-only, non-fork, hardcoded-repository-ID worker/workflow assumptions with dynamic fork-aware identity resolution bound to immutable numeric `template_repository_id` in `file_learning/template.json`.
   - Enforced multi-layer **Template Write Prohibition**:
     1. Tutor instructions & router (`agent-runtime/PROJECT.md`, `core.md`, `contracts/requests.md`) forbid opening requests against the canonical template.
     2. Workflow gates (`file_learning/installation.yml`) skip all privileged jobs on the canonical template (`(fork == true || !is_template) && !private`).
     3. Worker startup (`GitHub.__init__` / `validate_repository_metadata`) rejects `id == template_id`, `full_name == template_repo`, or `is_template == true` with `TEMPLATE_WRITE_DENIED`.
     4. Event validation (`verify_event_repository`) re-verifies event repo ID and non-template status.
     5. Publication-time (`GitHub._publish` and `GitHub.create_initial_branches`) re-fetches `repos/{repository}` and re-validates repository identity immediately before writing.
     6. Content sync (`sync.py`) rejects `store.repository == upstream` (`TEMPLATE_WRITE_DENIED`) and requires `branch == "learning-content"` (`CONTENT_BRANCH_REQUIRED`).
2. **GitHub Self-Fork Constraint Resolution (Real Provider Evidence):**
   - Live GitHub API testing on `khanhpn308/ielts-public-template-synthetic` (`id=1486075027`) proved that `POST /repos/khanhpn308/<repo>/forks` by `khanhpn308` returns the original repository itself (`forks_count=0`, `fork=false`) — GitHub prohibits a User account from forking its own repository into the same User account.
   - To enable BOTH external learners (who click **Fork**) AND the product owner `khanhpn308` (who clicks **Use this template → Public** on `khanhpn308/just-ielts-template`), `validate_repository_metadata()` accepts an independent public User-owned repository (`id != template_id`, `private == false`, `is_template != true`) if and only if:
     - `fork == true` AND `parent.id == template_id` AND `parent.full_name == template_repo`, **OR**
     - `fork == false` AND `template_repository.id == template_id` AND `template_repository.full_name == template_repo`.
   - Unrelated public repositories, forks of other learners' forks, private repositories, organization repositories, and the canonical template itself are all rejected fail-closed.
3. **Automatic First-Use Initialization (`initialize`):**
   - Eliminated manual CLI bootstrap, manual UUID creation, manual branch creation, and manual `IELTS_FILE_INSTALLATION_ID` Actions variables.
   - Added explicit `initialize` authorization contract (`authorize_initialize`) bound to `repository_id`, `template_repository_id`, `source_commit`, `request_id`, profile options (`timezone`, `band_target`, `maintenance_authorized` with documented defaults `UTC`, `7.5`, `true`), owner actor/author identity, and canonical SHA-256 `approved_digest`.
   - Implemented atomic branch creation via `git push --atomic --force-with-lease=refs/heads/learning-content: --force-with-lease=refs/heads/learning-state:` with recoverable state machine:
     - Fresh fork: generates fresh UUIDv4 `installation_id`, creates fork-local `learning-content` (workflows stripped, `learner-config/source.json` pinned) and orphan empty `learning-state` (`revision=0`, `sequence=0`, `active=null`, `checkpoint=null`), and verifies both branches via read-back.
     - Repeated initialization / concurrent race (`BRANCH_EXISTS_RACE`): returns `ALREADY_INITIALIZED` preserving the original `installation_id` and existing progress without reset.
     - Partial initialization (only one branch exists): recovers original `installation_id` from the existing valid branch and creates only the missing branch (`recovered=true`).
     - Corrupt or mismatched existing branches: fails closed (`PARTIAL_INITIALIZATION_INVALID_STATE`, `PARTIAL_INITIALIZATION_INVALID_CONTENT`, `INCOMPATIBLE_INSTALLATION_STATE`) without overwriting state.
   - Read-only queries (`due`, `errors`, `report`, `sync_preview`) and `schedule` maintenance before initialization report `NOT_INITIALIZED` (`FORK_NOT_INITIALIZED`) with zero writes; mutating operations fail closed (`FORK_NOT_INITIALIZED`).
4. **Dynamic Installation ID & Owner-Only Write Workflow:**
   - Removed `__REPOSITORY_ID__` placeholder and `IELTS_FILE_INSTALLATION_ID` Actions variable from `file_learning/installation.yml`.
   - Worker resolves `installation_id` authoritatively from the fork's `learning-state` `progress/manifest.json` and enforces `authorize(request, installation_id)` (rejecting cross-fork requests with `INSTALLATION_SCOPE`).
   - Preserved `permissions: {}` top-level, job-level minimal permissions, pinned action SHAs, `--require-hashes` dependencies, per-Issue concurrency across Issue/comment-retry/branch-fallback, and zero `pull_request_target` triggers.
5. **Template-Upstream Content Sync & Clean Release Assembler:**
   - Updated `file_learning/sync.py` default upstream to `khanhpn308/just-ielts-template`, added `template_repository_id` verification against `repos/{upstream}`, and preserved strict data-only allowlist and identity-safety checks (`sync_identity.py`).
   - Added `file_learning/release_template.py`, `file_learning/template_cleanliness.yml`, and `file_learning/TEMPLATE_README.md` to build and audit a clean single-commit `main` production template from an explicit public-redistribution-approved allowlist (excluding `library/private/**`, `progress/**`, private manifests, and dev directories).

---

## 2. Modified and Added Files

| Path | Change Summary |
|---|---|
| `file_learning/template.json` | New canonical template metadata config (`mode`, `template_repository`, `template_repository_id`, defaults). |
| `file_learning/github_worker.py` | Fork/template-generated repository validation, template write prohibition, dynamic `installation_id` resolution, `initialize` & pre-init `NOT_INITIALIZED` execution, `create_initial_branches`, `verify_template_commit`, `commit_tree`, `execute_worker_event`, historical `mode="private"` compatibility. |
| `file_learning/install.py` | Added `authorize_initialize` and `initialize_fork` recoverable atomic state machine; preserved legacy `bootstrap` (`mode="private"`). |
| `file_learning/installation.yml` | Dynamic public fork/template-generated workflow gates, strict owner actor/issue/comment checks, no `__REPOSITORY_ID__`, no `IELTS_FILE_INSTALLATION_ID`, no `pull_request_target`. |
| `file_learning/sync.py` | Default upstream `khanhpn308/just-ielts-template`, `template_repository_id` check, template write prohibition, `learning-content`-only guard. |
| `file_learning/transport.py` | Added `initialize` to `RECOVERABLE`; added `INITIALIZED`, `ALREADY_INITIALIZED`, `NOT_INITIALIZED` to `SUCCESS`. |
| `file_learning/export.py` | Auto-selects `private` vs `public_fork` mode so owner export works on both historical private and new public installations. |
| `file_learning/routing.py` | Added `initialized` parameter to `plan()`, prepending `INITIALIZE_FORK` only for tracked intents when uninitialized. |
| `file_learning/release_template.py` | Allowlist template assembler, forbidden-path/secret/personal-leak auditor, and deterministic `PRODUCTION_RELEASE_MANIFEST.json` generator. |
| `file_learning/template_cleanliness.yml` | Read-only (`contents: read`) PR/push template cleanliness and regression CI workflow. |
| `file_learning/TEMPLATE_README.md` | Complete 16-section user onboarding and 14-scenario troubleshooting README for `just-ielts-template`. |
| `file_learning/policies/SRS_TEST_CASES.json` | Bundled deterministic synthetic SRS vectors so tests run standalone inside the clean template without `docs/`. |
| `file_learning/test_srs.py` | Fallback lookup for `SRS_TEST_CASES.json` in `file_learning/policies/`. |
| `file_learning/test_public_fork.py` | New test suite covering repository identity, template rejection, owner auth, initialization races/partial recovery, cross-fork isolation, sync isolation, release cleanliness, and real local Git `--atomic --force-with-lease` race tests. |
| `agent-runtime/PROJECT.md`, `core.md`, `router.json`, `contracts/requests.md`, `contracts/session.md`, `contracts/sync.md` | Generic public-fork Project instructions, `INITIALIZE_FORK` route, public-safe Listening default route (`knowledge/listening/`), `initialize` request contract, template write prohibition, and `khanhpn308/just-ielts-template` upstream sync contract. |

---

## 3. Defects Resolved During Verification

1. **Template Auditor Self-Match (`release_template.py`):** `PRODUCTION_RELEASE_MANIFEST.json` initially included the literal substring `library/private/**` in its `excluded_categories` description, triggering `PRIVATE_CONTENT_REF`. Reworded exclusion prose cleanly without relaxing the auditor.
2. **Standalone Template Test Vector Path (`test_srs.py`):** 3 historical vector tests referenced `docs/learner-state/file-based/srs/SRS_TEST_CASES.json`, which is intentionally excluded from the clean public template. Bundled the synthetic vectors at `file_learning/policies/SRS_TEST_CASES.json` with fallback lookup; all 113 tests now pass inside the isolated template artifact.
3. **GitHub Self-Fork Constraint (`github_worker.py`, `install.py`, `installation.yml`):** Live GitHub API proved a User account cannot fork its own repo into its own User account. Extended validation to support both direct public forks (`parent.id == template_id`) and public template-generated copies (`template_repository.id == template_id` with verified identical Git tree SHA at initialization).

---

## 4. Preserved Capabilities & Remaining Limitations

- **Preserved:** All 106 historical tests + 7 new comprehensive fork test methods (**113/113 PASS** with F10 archive; **112 PASS + 1 expected skip** standalone), SRS/mastery/error lifecycle, adaptive workload, SE-07 receipt integrity, incremental indexes, maintenance catch-up, and all protected historical repos/refs (`just_ielts_learning` `main`, `just_ielts`, `ielts-file-final-qualification`, `ielts-file-integration-synthetic`).
- **Remaining Limitations:**
  - Single-account GitHub environment (`khanhpn308`) prevents testing a live third-party-user `fork=true` workflow run or live external non-owner Issue/comment without a second authorized GitHub account; both code paths are fully unit-tested and workflow-gated.
  - Installed GitHub Apps enumeration (`GET /user/installations`) returns HTTP 403 on OAuth `gh` tokens and requires visual verification by each owner in GitHub Settings.
  - Live multi-turn ChatGPT Web conversational write sessions remain external to terminal automation.
