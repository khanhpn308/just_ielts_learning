# F12_PRODUCTION_CUTOVER_PLAN — PUBLIC TEMPLATE + PER-USER FORKS

- **Updated:** 2026-12-06 ICT
- **Status:** **ARCHITECTURE APPROVED — IMPLEMENTATION / PUBLIC SYNTHETIC QUALIFICATION PENDING; F12 NOT AUTHORIZED**
- **Development repository:** `khanhpn308/just_ielts_learning`
- **Development branch:** `feat/file-based-persistence`
- **Frozen private-mode candidate:** `89307c8dfef88e3dce23ae503a6a754212ca3a6a`
- **Documentation baseline:** `2d67dd15e5a3d2189dbea7c027db4338b6f09aa2`
- **Proposed single public template:** `khanhpn308/just-ielts-template` (**not created**)
- **Existing private synthetic qualification installation:** `khanhpn308/ielts-file-final-qualification` — retained as private historical evidence only.
- **Authorization boundary:** This update records the final architecture. It does not create the template, create a learner fork, initialize learner-state, merge development `main`, switch Project instructions, modify F10/F11, or execute F12.

---

## 1. Final Architecture Decision

The owner requires **one public production template repository, forked by each new learner**. The template distributes the complete reviewed tutor/runtime and static learning content. Each learner's fork is that learner's independent production installation and canonical progress store.

There is no shared multi-user learner-state repository.

### 1.1 Repository roles

| Repository | Role | Learner progress |
|---|---|---|
| `khanhpn308/just_ielts_learning` | Development and engineering source | No production learner progress |
| `khanhpn308/just-ielts-template` | One canonical public template, proposed only | **Never** |
| `<learner>/<fork>` | One learner's public production installation | That learner's records only |
| Disposable synthetic template/fork | Public-mode acceptance fixture | Synthetic records only |

The proposed template name is a planning value, not an existing repository. The existing development and synthetic repositories are not user-facing production templates.

### 1.2 Canonical template — no progress by design

At release, the template exposes exactly one branch, `main`, containing:

- `agent-runtime/` and `file_learning/`;
- static learning materials (`knowledge/`, `curriculum/`, `principles/`, approved indexes);
- the GitHub Actions workflow;
- onboarding and Project instructions;
- synthetic-only deterministic test fixtures.

The template must not contain, on any branch, tag, ref, Issue, pull request, Action artifact or log:

- a `learning-state` branch or a `learning-content` branch;
- any `progress/**` paths, observations, receipts, checkpoints, SRS/review records, personal errors, profile or active-session state;
- per-install `learner-config/source.json`, installation IDs, user-specific Actions variables/secrets or credentials;
- learner save Issues, retry comments, worker results, learner Actions artifacts or logs;
- any worker publication path that can write to the template.

The workflow must be inert on the canonical template itself. The worker must reject the template repository even if a workflow is manually dispatched or an event is forged. Disable Actions on the template where possible. Synthetic fixtures used by CI must be clearly test-only and must never contain real learner data.

### 1.3 Each learner's fork is production

Each new learner forks the canonical public template. The fork has independent GitHub settings, branches, Issues and Actions. Its repository ID, owner identity and installation ID are bound to that learner.

The fork is expected to be:

- `fork=true`;
- `private=false` (public);
- a direct child of the canonical template (`parent.id` equals the approved template repository ID);
- owned by the supported GitHub User account;
- controlled by its owner as the only authorized human requester/writer.

The GitHub Actions worker is the only automated publisher. It writes only to the current fork after owner identity, request author, installation, payload digest, session lock, CAS, idempotency and authoritative receipt checks. It must never write to the template or another learner's fork.

### 1.4 Fork-only first-use initialization

The template contains only `main`, so a learner may fork the default branch only. The user's fork initially has no learner progress.

On the first tracked learning request, the Tutor automatically sends a dedicated owner-authenticated initialization request. The worker verifies the fork and then creates, **inside that fork only**:

1. `learning-content`: pinned approved static content copied from the template's exact source commit, plus fork-specific `learner-config/source.json`;
2. `learning-state`: empty initial state with `revision=0`, `sequence=0`, `active=null`, `checkpoint=null`, no observations and no receipts.

The worker generates a fresh UUIDv4 installation ID for that fork and binds it in the fork's manifest/source metadata. Initialization must be atomic or safely recoverable and idempotent. It must not create synthetic learner observations or count initialization as an assessment. The Tutor reads back both branch heads and the manifest before continuing with the requested session.

Read-only requests must not silently initialize or mutate the fork. A progress query before initialization returns a clear NOT_INITIALIZED result. The first tracked learning request may initialize and continue without asking the user to run a local command or create branches manually.

### 1.5 GitHub onboarding boundary

GitHub does not run workflows in new forks by default. The fork owner must enable GitHub Actions once in the fork's Actions tab. This is a GitHub platform requirement and cannot be removed by repository code.

The supported onboarding is:

1. Fork the one public template.
2. Enable GitHub Actions once in the fork.
3. Ensure Issues are enabled.
4. Connect the GitHub integration to the fork and use the bundled `agent-runtime/PROJECT.md` in the learner's ChatGPT Project.
5. Start learning; first-use initialization runs automatically inside the fork.

No local CLI, hand-created branch, manual UUID or Actions variable should be required. If Actions are not enabled, the Tutor reports that the request has not run and preserves the pending request; it must never claim a save.

### 1.6 Public visibility and privacy

A fork of a public repository remains public and cannot independently be made private. Therefore the learner's progress, answers, mistakes, SRS/mastery state, checkpoints, Issues/comments, receipts and commit history are publicly readable.

Owner-only write is an integrity control, not a confidentiality control. The public fork model is intentionally non-confidential. A private create-from-template deployment would be a separate product path and is outside this fork-only default.

---

## 2. Upstream Update and Isolation Rules

- The single canonical template is the only upstream source for runtime and static learning content.
- `file_learning/sync.py` must stop using `khanhpn308/just_ielts_learning` as the production upstream and instead use the approved template repository.
- Runtime updates affect only the fork's `main` through a reviewed runtime update process.
- Content synchronization affects only the approved data-only allowlist on the fork's `learning-content` branch.
- `learning-state`, `progress/**`, receipts, Issues/comments, checkpoints and personal configuration are never upstream-synced, merged, pushed or submitted back to the template.
- A learner must never create a pull request containing their progress or learner-state to the template.
- Template CI/publication must never read learner forks or use real learner records.

---

## 3. Current Candidate Is Not Fork-Ready

The frozen candidate `89307c8dfef88e3dce23ae503a6a754212ca3a6a` is qualified only for the existing private synthetic installation. Direct source inspection confirms:

| Exact path | Current private-only assumption | Required change |
|---|---|---|
| `file_learning/github_worker.py` | Requires `private=true` and `fork=false`; reads installation ID from environment | Require public direct fork, exact parent template ID and dynamic fork identity; derive installation identity from fork state |
| `file_learning/install.py` | Bootstraps an empty independent private repo; creates all branches locally; sets a repo Actions variable | Replace with fork-only first-use bootstrap executed by the fork worker; no template write |
| `file_learning/installation.yml` | Hardcodes repository ID, requires private repo and `IELTS_FILE_INSTALLATION_ID` variable | Dynamic fork-aware event gates; no privileged jobs on template; owner-only request/retry/push/schedule gates |
| `file_learning/sync.py` | Production upstream is the development repo | Point to the one approved template; preserve data-only content allowlist |
| `agent-runtime/core.md` RT-06 | Describes private requests | Describe owner-authorized requests in the learner's fork; forbid template writes |
| `agent-runtime/router.json` | Assumes state branch already exists | Add bounded first-use initialization route; read-only intents do not initialize |
| `agent-runtime/contracts/requests.md` | Requires private installation and pre-existing installation ID | Define owner-authenticated `initialize` request and subsequent fork-bound requests |
| `agent-runtime/PROJECT.md` | Configures one private installation | Explain template/fork roles, onboarding, branch bindings and public-data warning |

The existing private hosted Issues, F10/F11 evidence, receipts and 106/106 test result do not qualify this public fork architecture.

---

## 4. Required Public Fork Security Model

### 4.1 Repository identity and owner authorization

At worker startup and immediately before publication, verify:

- current repository ID equals the event repository ID;
- repository is public and `fork=true`;
- `parent.id` equals the exact canonical template repository ID;
- owner type/login/numeric ID match the authenticated fork owner;
- Issue author, retry commenter and actor are that same owner;
- installation ID matches the fork's own manifest and source metadata;
- approved digest, operation, exact payload and session lock match;
- expected-HEAD CAS succeeds;
- one authoritative publication and matching SE-07 receipt are verified.

Reject non-owner Issues, comments and request-branch events before a write context or state mutation is created. Do not use `pull_request` or `pull_request_target` as privileged persistence triggers. Never execute untrusted fork code with write permissions.

### 4.2 Dynamic workflow

Remove the template-time `__REPOSITORY_ID__` and shared installation variable. The workflow must derive the current repository from GitHub event context, gate on `fork=true` and owner actor, and leave exact parent/template verification to the worker's repository metadata read. Keep top-level permissions empty and grant only the existing job-level permissions needed for Issues and Contents. The template itself must not satisfy the fork gate.

### 4.3 No shared installation identity

Every fork receives a fresh UUIDv4. The template has no installation ID. The worker reads the fork's ID from its own manifest/source metadata after initialization; no shared value may be copied from the template or another fork.

---

## 5. Mandatory Public Synthetic Qualification

Use synthetic data only. Do not modify the existing private qualification installation, F10/F11, production records or real learner state.

A disposable public synthetic template/fork pair must prove:

1. Template has only `main`; no `learning-content` or `learning-state` branch and no `progress/**`, receipts, installation IDs or learner request data.
2. Template main SHA is unchanged before/after all fork tests; no workflow job can publish to it.
3. A fresh fork is public, `fork=true`, direct child of the template and has a unique repository ID.
4. Workflows do not run before the fork owner enables Actions; after enabling, owner requests execute in the fork.
5. First tracked request creates fork-only `learning-content` and empty `learning-state`, with unique installation ID and zero observations/receipts.
6. Owner requests and retries pass; non-owner Issue/comment/branch attempts are rejected with unchanged state SHA.
7. Two synthetic forks have different installation IDs and cannot read or mutate each other's state.
8. Owner-approved synthetic save creates one atomic publication and one exact receipt; duplicate/concurrent triggers create no duplicate effect.
9. Recovery retries remain bound to the same fork, Issue, digest and receipt.
10. Content sync updates only allowlisted files in `learning-content`; no progress or receipt path is changed.
11. No privileged pull-request/fork execution path exists.
12. Full regression passes and all existing F10/F11 protected refs remain unchanged.

A private synthetic pass does not substitute for public fork qualification. Unit tests alone do not prove GitHub Actions fork behavior.

---

## 6. F12 Execution Sequence

1. Implement the fork-aware worker, bootstrap, workflow, sync upstream and runtime contracts.
2. Run local regression, negative, concurrency and security tests.
3. Assemble one clean public template candidate from the reviewed runtime and static learning content.
4. Verify template cleanliness: no state branch, progress, receipts, IDs, learner Issues/comments or user-specific settings.
5. Create a disposable public synthetic template/fork pair and pass the full acceptance suite.
6. Review the exact template commit, Actions behavior, owner-only-write evidence and public-data warning.
7. Publish the single public template only after the candidate and acceptance evidence pass.
8. Obtain explicit F12 GO before initializing any owner-specific real production state.
9. New users fork the template, enable Actions once, connect ChatGPT and start learning. Their fork is their production store; the template never receives their progress.

**Current disposition (Updated 2026-12-07 ICT):** Implementation (`fad5b658c53a165c3af3b8326d0d6c3b77490729`, CI `47683941455`), 113/113 regression, clean template assembly/audit (`PRODUCTION_RELEASE_MANIFEST.json`, 156 files, `799,732 B`, `clean=true`, zero `library/private/**`), and hosted public synthetic qualification (`FINAL_PUBLIC_FORK_ACCEPTANCE_REPORT.md`) are **COMPLETE** with verdict **`CONDITIONAL_GO`**. `khanhpn308/just-ielts-template` is confirmed available (HTTP 404) and **has not yet been created** pending a single explicit owner GO decision. No real learner progress has been written. F12 personal installation remains unexecuted until owner authorization.

### 6.1 Single-Command Production Template Publication Procedure (Upon Owner GO)

Once owner issues explicit GO to publish `khanhpn308/just-ielts-template`:

```bash
# 1. Create empty public GitHub Template Repository and capture immutable numeric ID
TPL_ID=$(gh api -X POST user/repos \
  -f name=just-ielts-template \
  -f description="JUST IELTS — Academic Tutor (GitHub File-Based Persistence Template)" \
  -F private=false -F is_template=true -F auto_init=false --jq .id)

# 2. Assemble audited single-commit main artifact bound to exact TPL_ID
TMP=$(mktemp -d)
python -m file_learning.release_template \
  --assemble-to "$TMP/just-ielts-template" \
  --template-repo khanhpn308/just-ielts-template \
  --template-repo-id "$TPL_ID" \
  --source-commit fad5b658c53a165c3af3b8326d0d6c3b77490729 \
  --release-tag v1.0.0

# 3. Publish clean main branch + signed/annotated release tag (zero learner-state)
git -C "$TMP/just-ielts-template" tag -a v1.0.0 -m "JUST IELTS v1.0.0 public production template"
git -C "$TMP/just-ielts-template" push "https://github.com/khanhpn308/just-ielts-template.git" main:refs/heads/main refs/tags/v1.0.0

# 4. Post-publish verification: branches==["main"], cleanliness CI SUCCESS, zero progress/**
gh api repos/khanhpn308/just-ielts-template/branches --jq '.[].name'
```

*(Note: Because GitHub prohibits a User account from forking its own repository into its own User account, external learners click **Fork** while the template owner `khanhpn308` clicks **Use this template → Public** — or hosts the template under a dedicated GitHub Organization if self-forking is desired. Both direct public forks and public template-generated copies are verified by immutable `template_repository_id`.)*

### 6.2 Production Template Publication Executed (`v1.0.0` — 2026-12-07 ICT)

Under explicit owner **F12 GO**, the canonical public production template was published on 2026-12-07 ICT:

- **Repository:** [`khanhpn308/just-ielts-template`](https://github.com/khanhpn308/just-ielts-template) (Repository ID `1486112672`, Public, `is_template=true`, `allow_forking=true`, `has_issues=true`)
- **Published `main` SHA:** `a243eba58c30b56acf155eaef958466922446159` (single clean root commit, 156 files, `799,738 B`, `tree_digest=2f51a375664d3f89a6311bcc1ceaf516198869ba0f9ecf7ee1f80d1f4f879f02`)
- **Release Tag & URL:** [`v1.0.0`](https://github.com/khanhpn308/just-ielts-template/releases/tag/v1.0.0) (tag object `14ad3205026ccb268641898469619802493fc95e`)
- **Source Provenance:** Frozen runtime candidate `fad5b658c53a165c3af3b8326d0d6c3b77490729`, qualification checkpoint `177c5d542358fa63c4dc2c6c575059da7e467518`
- **Live Verification:** Branches `["main"]` only, `issues=0`, `FORBIDDEN_COUNT=0`, `Template cleanliness and contract verification` CI run [`47687717191`](https://github.com/khanhpn308/just-ielts-template/actions/runs/47687717191) **`SUCCESS`**, `IELTS file learner worker` runs = `0`, owner-only admin collaborator (`khanhpn308`), `default_workflow_permissions="read"`.
- **Boundary Preserved:** No personal learning installation was created, no real learner data was written, no historical repository was modified, and no synthetic repository was deleted. All previously disclosed `CONDITIONAL_GO` acceptance limitations remain unchanged.
