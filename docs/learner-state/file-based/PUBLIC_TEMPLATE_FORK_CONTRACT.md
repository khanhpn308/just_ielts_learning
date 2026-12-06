# Public IELTS Template — Fork Production Contract

- **Status:** Architecture approved; implementation and public synthetic qualification pending.
- **Canonical template (proposed):** `khanhpn308/just-ielts-template` — not yet created.
- **Development source:** `khanhpn308/just_ielts_learning`, frozen private-mode candidate `89307c8dfef88e3dce23ae503a6a754212ca3a6a`.
- **Synthetic qualification:** Existing private synthetic repository remains isolated. Public-mode acceptance must use synthetic-only data in a disposable public template/fork pair.
- **F12:** Not authorized or executed.

## 1. Repository roles

There is exactly one user-facing canonical template repository. It distributes the production-ready tutor runtime and static learning materials. It is **not** a learner's production data store.

| Repository | Role | May contain learner progress? |
|---|---|---:|
| `just_ielts_learning` | Development, source and engineering qualification | No production learner progress |
| `just-ielts-template` | One public, forkable production template | **Never** |
| `<learner>/<fork>` | That learner's independent production installation | Yes, only that learner's own records |
| Disposable synthetic template/fork | Public-mode acceptance fixture | Synthetic test records only |

The canonical template is shared by all new users. Every learner operates against their own fork. There is no shared multi-user learner-state repository.

## 2. Canonical template contents and hard exclusions

At release, the template exposes exactly one branch, `main`. Its default branch contains:

- `agent-runtime/`: tutor runtime, router, contracts and Project instructions;
- `file_learning/`: persistence worker, schemas, installer/bootstrap and tests;
- static, non-personal learning material: `knowledge/`, `curriculum/`, `principles/`, and approved indexes;
- the GitHub Actions workflow and fork onboarding guide;
- synthetic fixtures only where required for deterministic tests.

The template must not contain any learner-specific state or installation artifacts:

- no `learning-state` branch;
- no `learning-content` branch or per-install `learner-config/source.json`;
- no `progress/**`, observations, review schedules, personal errors, receipts, checkpoints, active-session records or profiles;
- no learner-specific `installation_id`, repository variable, secret, token or credential;
- no learner save Issues, retry comments, worker results, Actions artifacts or logs;
- no automatic action that writes to the template repository.

The template workflow must be inert on the canonical template itself. All privileged jobs must require a verified fork event, and the worker must independently reject the template repository. Disable Actions on the template where possible; do not use the template as a test installation. Do not use template Issues for learner requests. Pull-request checks must reject any contribution containing learner-state, `progress/**`, receipts, checkpoints or personal configuration; never merge such a change. Because a public pull request can expose its diff even without merging, the onboarding guide must explicitly prohibit submitting learner progress to the template.

CI may run deterministic tests against synthetic fixtures. Synthetic test fixtures are not production learner records and must not be populated from real users.

## 3. Per-learner fork is the production installation

A learner creates a public fork of the canonical template. GitHub gives the fork its own repository settings, branches, Issues and Actions. The fork is the canonical location for that learner's progress.

The worker must accept a repository only when all of these checks pass:

1. `fork == true`;
2. `private == false` (public fork);
3. `parent.id == <canonical-template-repository-id>` (direct fork of the approved template, not a fork of an arbitrary repository or another learner's fork);
4. repository ID matches the current GitHub event/repository context;
5. owner type and owner login/numeric ID are supported and match the authenticated actor;
6. the event is an owner-authored learning request or an owner-authorized retry;
7. the exact installation identity, request digest, session lock, expected HEAD/CAS, idempotency and authoritative receipt checks pass.

The owner of each fork is the only authorized human requester/writer for that fork. The GitHub Actions worker is the sole automated publisher. Public read access is not write authorization.

The worker must never push to the canonical template or to another learner's fork. It must use the current fork's repository identity for every read/write and reject cross-repository or cross-installation requests.

## 4. First-use initialization — automatic inside the fork

The template contains only `main`; therefore a fork can be created with the default branch only. The fork must not need a local Python installation, manual branch creation, hand-written Actions variables or manual editing of runtime files.

On the learner's first tracked learning request:

1. ChatGPT detects that the fork has not yet been initialized and sends a dedicated owner-authenticated `initialize` request.
2. The worker verifies that the repository is a direct public fork of the canonical template and that the event actor is the fork owner.
3. The worker generates a fresh UUIDv4 installation ID for this fork.
4. In the fork only, the worker creates:
   - `learning-content`: a pinned copy of approved static content from the template commit, plus fork-specific source metadata (`learner-config/source.json`);
   - `learning-state`: the empty initial state created by `init_files` (`revision=0`, `sequence=0`, no active session, no checkpoint, no observations or receipts).
5. Branch creation must be atomic or recoverable and idempotent. A retry must discover and verify the same installation identity rather than create a second one.
6. The Tutor reads back the fork's manifest and exact branch SHAs, then proceeds with the requested tracked session. Initialization itself must not invent learning observations or assessments.

A read-only request must not silently initialize or mutate a fork. If the learner asks for progress before initialization, report that the fork has not started a tracked session; do not write state. The first tracked learning request may initialize automatically and continue.

The installation ID is authoritative in the fork's manifest/source metadata. The template must not contain a shared ID. Remove dependence on a pre-created `IELTS_FILE_INSTALLATION_ID` repository variable unless a later design proves it is necessary and can create it safely inside the fork.

## 5. GitHub Actions and first-use onboarding

GitHub currently does not run workflows in forked repositories by default. The fork owner must enable GitHub Actions once in the fork's Actions tab. This is an unavoidable GitHub platform step for the selected Actions-based architecture.

User onboarding:

1. Fork `khanhpn308/just-ielts-template` to the learner's own GitHub account.
2. Open the fork's Actions tab and enable workflows once.
3. Ensure Issues are enabled in the fork.
4. Connect the GitHub integration used by ChatGPT to this fork and add/use the bundled `agent-runtime/PROJECT.md` instructions in the learner's ChatGPT Project.
5. Start learning. The first tracked request automatically initializes the two learner branches in that fork.

No local CLI, manual UUID generation, manual branch creation or manual Actions variable is required. If Actions have not been enabled, the Tutor must report that the request has not run and preserve the pending request; it must not claim that initialization or saving succeeded.

## 6. Public data and privacy

A fork of a public repository remains public and cannot independently be changed to private. Therefore, every learner's fork exposes that learner's progress, answers, mistakes, mastery/SRS state, checkpoints, Issues/comments, receipts and commit history to public readers.

Owner-only write protects integrity, not confidentiality. This architecture is intentionally public. Do not describe it as private or confidential.

If a learner requires private progress, the fork workflow is not suitable. A separate create-from-template deployment with private visibility would be a different product path and is outside this approved fork-only default.

## 7. Upstream updates and isolation

- The canonical template is the only upstream source for runtime and static learning materials.
- `sync.py` must point to the canonical template, not the development repository.
- Runtime updates may be synced to the fork's `main` only through a separately reviewed update procedure.
- Content synchronization may update only the approved data-only allowlist in the fork's `learning-content` branch.
- `learning-state`, `progress/**`, receipts, Issues/comments, checkpoints and personal configuration are never upstream-synced, pushed, merged or submitted back to the template.
- Never create a pull request from a learner's production fork containing learner-state or progress paths.
- Template publication and CI must not read from learner forks.

## 8. Required implementation changes

The current frozen candidate is private-only and cannot be used as the public fork template without changes:

| Path | Current behavior | Required fork-template behavior |
|---|---|---|
| `file_learning/github_worker.py` | Requires `private=true`, `fork=false` | Require public direct fork, exact parent template ID, dynamic fork owner/repository identity |
| `file_learning/install.py` | Bootstraps an empty independent private repository | Replace with in-fork, first-use initialization; never initialize or write upstream |
| `file_learning/installation.yml` | Hardcodes repository ID, requires private repository and Actions variable | Dynamic fork-aware gates; no privileged jobs on template; owner-only issue/comment/push/schedule checks |
| `file_learning/sync.py` | Uses development repository as upstream | Use the canonical template as upstream; data-only content allowlist only |
| `agent-runtime/core.md` | RT-06 describes private requests | Describe owner-authorized requests in the learner's fork and forbid template writes |
| `agent-runtime/router.json` | Assumes learner-state already exists | Add a bounded first-use initialization route; read-only intents do not auto-initialize |
| `agent-runtime/contracts/requests.md` | Requires a private installation and pre-existing installation ID | Define the owner-authenticated first-use `initialize` request and subsequent fork-bound requests |
| `agent-runtime/PROJECT.md` | Configures one private installation | Explain template vs learner fork, fork branches, onboarding and public-data warning |

Do not weaken SHA-256 binding, owner login/ID, request author checks, CAS, atomic publication, replay suppression, receipt verification or exact-path reads.

## 9. Public synthetic acceptance — mandatory before template publication

Use synthetic data only. Create a disposable public synthetic template/fork pair; do not use real learner data or the existing private qualification installation as the public test target.

Acceptance evidence must include:

1. **Template cleanliness:** only `main`; no `learning-state` or `learning-content` branch; no `progress/**`, receipts, installation IDs, personal records, learner Issues/comments or learner workflow results.
2. **Template immutability:** capture template main SHA before and after the entire test; it must remain identical. No worker job may publish to the template.
3. **Fork identity:** public, `fork=true`, correct direct `parent.id`, unique repository ID and owner identity.
4. **First-use bootstrap:** first owner request creates fork-only `learning-content` and empty `learning-state`; unique installation ID; revision 0, sequence 0, no observations/receipts, no active session and no checkpoint before the tracked start.
5. **Actions behavior:** verify workflows do not run in a fresh fork until enabled; after owner enables Actions, owner requests run through the fork's workflow.
6. **Owner-only authorization:** owner Issue and owner retry accepted; non-owner Issue/comment/branch rejected before state mutation; compare state SHA before/after each negative case.
7. **Cross-fork isolation:** two disposable forks have distinct repository IDs and installation IDs; neither can read or mutate the other's state; neither writes to template.
8. **Save integrity:** approved synthetic save creates one atomic publication, exact receipt and checkpoint; duplicate/concurrent triggers produce no duplicate effects.
9. **Recovery:** pending request retry and approved fallback remain bound to the same fork, Issue, digest and receipt.
10. **Sync isolation:** template content update preview/sync changes only allowlisted content in the fork; no progress or receipt path is touched.
11. **Protected-source check:** no workflow from a fork pull request is given privileged write access; no `pull_request_target` or untrusted fork-code execution.
12. **End-to-end regression:** existing F10/F11 private evidence and protected refs remain unchanged; public acceptance uses synthetic-only records.

A successful private synthetic run does not qualify this public fork model. A successful unit test does not replace hosted fork acceptance.

## 10. F12 sequence and authorization boundary

1. Implement the fork-aware worker, bootstrap, workflow, sync source and runtime contracts.
2. Run all local regression and security tests.
3. Build the single clean public template candidate from the reviewed runtime and static learning content.
4. Run the dedicated public synthetic template/fork acceptance suite.
5. Verify the template has no learner-state branch, progress, installation ID or learner request data.
6. Publish the one public template repository only after its candidate and acceptance evidence are reviewed.
7. Obtain explicit F12 GO before any owner-specific production instance or real learner progress is initialized.
8. New users then fork the template, enable Actions once, connect ChatGPT and start learning; their fork is their production state store.

The template repository is not a production learner instance. The learner's fork is. The template is never the destination of a save.

**Current disposition (Updated 2026-12-07 ICT):** Implementation (`fad5b658c53a165c3af3b8326d0d6c3b77490729`), 113/113 regression, clean template audit (`PRODUCTION_TEMPLATE_CLEANLINESS_REPORT.md`), and hosted public synthetic qualification (`FINAL_PUBLIC_FORK_ACCEPTANCE_REPORT.md`) are **COMPLETE** (`CONDITIONAL_GO`).

**Provider Compatibility Amendment (2026-12-07 ICT):** Live GitHub API evidence on `khanhpn308/ielts-public-template-synthetic` (`id=1486075027`) established that GitHub prohibits a User account from forking its own repository into the same User account (`POST .../forks` returned the template itself with `forks_count=0`). Accordingly, the worker and workflow enforce template write prohibition (`TEMPLATE_WRITE_DENIED` whenever `id == template_id`, `full_name == template_repo`, or `is_template == true`) and accept independent public User-owned installations bound to the exact immutable `template_repository_id` via EITHER:
- Direct public fork (`private=false`, `fork=true`, `parent.id == template_id`), OR
- Public template-generated installation (`private=false`, `fork=false`, `template_repository.id == template_id`, verified identical Git tree SHA at initialization).

`khanhpn308/just-ielts-template` is confirmed available and ready for publication upon a single explicit owner GO. F12 real-learner initialization remains unauthorized until explicit owner GO.
