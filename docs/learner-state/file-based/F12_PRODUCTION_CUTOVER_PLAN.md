# F12_PRODUCTION_CUTOVER_PLAN — JUST IELTS
## Public Repository + Owner-Only Write

- **Updated:** 2026-12-06 ICT
- **Status:** **PREPARED — PUBLIC OWNER-ONLY WRITE VARIANT NOT YET QUALIFIED; F12 NOT AUTHORIZED**
- **Owner visibility decision:** Public learner-state visibility accepted on 2026-12-06. Owner-only write remains mandatory.
- **Development repository:** `khanhpn308/just_ielts_learning`
- **Development branch:** `feat/file-based-persistence`
- **Frozen candidate runtime:** `89307c8dfef88e3dce23ae503a6a754212ca3a6a`
- **Documentation baseline:** `a1aa6fa1cb62aee8839c2966ebf6c88247c92bc4`
- **Existing private synthetic qualification installation:** `khanhpn308/ielts-file-final-qualification`, installation `0ffbe7f4-31d3-43f2-949d-864ee072c5d4`.
- **Authorization boundary:** No production repository has been created or mutated. No F12 cutover, production learner-state write, merge to development `main`, Project instruction switch, or legacy service deletion/suspension/migration is authorized by this plan update.

---

## 1. Owner-Approved Target Decision

### 1.1 Canonical repository visibility

The future personal production installation will use a new, independent **public** GitHub repository owned by `khanhpn308`.

The repository will contain:

- `main`: reviewed runtime and GitHub Actions workflow.
- `learning-content`: pinned learning materials.
- `learning-state`: canonical append-only learner ledger, receipts, indexes, overview, profile, checkpoints and session state.
- GitHub Issues and comments: native request transport and worker results.
- Git commit history: publication and recovery evidence.

**Public disclosure is intentional and accepted by the owner.** Anyone may read, clone, index or copy the repository, all branches, learner progress, answers, mistakes, mastery/SRS state, checkpoints, request Issues, comments, receipts and commit history. Making the repository private later cannot guarantee removal of copies, forks, caches or external archives. This installation provides no confidentiality for learner-state.

### 1.2 Owner-only write definition

The required guarantee is **owner-only human authorization to change canonical learner-state**, not confidentiality.

- `khanhpn308` is the only human account allowed to have repository write/admin permission.
- No other human collaborator, team, pending invitation or write-enabled deploy key may be present.
- Only owner-authorized GitHub integration access may create/read the native request Issues required by the Tutor.
- The repository's GitHub Actions worker is the authorized automated publisher. It may write to `learning-state` only after validating the owner-authored request and all existing installation, payload, digest, session-lock, CAS, idempotency and receipt rules.
- A valid write request must bind the repository ID, installation ID, owner login and numeric owner ID, issue/comment author, operation, approved digest and exact payload.
- Non-owner Issues, comments, branches and other event actors must be skipped or rejected before any learner-state mutation.
- Public read access does not grant push, merge, branch-write or learner-state publication permission.

The Actions workflow is an authorized execution identity acting on an owner-approved request. It is not an additional human collaborator.

### 1.3 Minimal security scope

Retain the existing integrity controls:

- Exact repository and installation binding.
- Owner identity validation by login and numeric ID.
- Owner-authored Issue validation (`author_association=OWNER`).
- Owner-authored retry-comment validation.
- Owner-created request-branch validation if branch fallback is enabled.
- Exact payload SHA-256 and request-envelope binding.
- Session lock and expected-HEAD CAS.
- Atomic publication.
- Idempotent replay suppression.
- Authoritative SE-07 receipt verification.
- Least-privilege workflow permissions and secret redaction.

Do not add elaborate confidentiality infrastructure, mandatory paid rulesets or unrelated security features. Do not weaken owner authorization, data integrity, CAS, receipt verification or replay protection.

### 1.4 Existing qualification boundary

The frozen candidate at `89307c8dfef88e3dce23ae503a6a754212ca3a6a` is **qualified only for the private synthetic installation**. It is not ready for a public learner-state repository.

Direct source inspection at that commit found private-only guards in:

- `file_learning/github_worker.py`: repository metadata validation, publication-time repository revalidation and event repository validation require `private is True`.
- `file_learning/install.py`: installer documentation and post-bootstrap read-back require a private repository.
- `file_learning/installation.yml`: request, branch-gate and maintenance jobs require `github.event.repository.private`.
- `agent-runtime/core.md` RT-06: describes authorized private requests.
- `agent-runtime/contracts/requests.md`: describes a verified private installation.

The public deployment model therefore requires implementation changes and a separate public synthetic qualification before production provisioning. Existing private synthetic evidence remains valid for the private candidate only; it does not prove public-mode readiness.

---

## 2. Target Production Installation Specification

| Parameter | Target |
|---|---|
| Canonical repository | New empty public repository owned by `khanhpn308`, e.g. `khanhpn308/<PROD_REPO>` |
| Visibility | Public; GitHub API must report `private=false` |
| Repository identity | `fork=false`, `owner.login=khanhpn308`, `owner.type=User` |
| Issues | Enabled; required for native request transport |
| Branches | `main`, `learning-content`, `learning-state` |
| Installation ID | Fresh lowercase UUIDv4 generated once by `file_learning.install`, stored in Actions variable `IELTS_FILE_INSTALLATION_ID` and the installed manifest/profile |
| Runtime | Exact reviewed and frozen development commit, approved by owner after public-mode qualification |
| Learning content | Exact immutable, reviewed content commit; local uncommitted exports in `just_ielts` are excluded unless separately reviewed, committed and imported |
| Initial learner-state | `revision=0`, `sequence=0`, `active=null`, `checkpoint=null`, `coverage=complete`, `band_target=7.5`, `timezone=Asia/Bangkok` |
| Maintenance | Preserve the existing 00:15 Asia/Bangkok schedule, consent, catch-up, CAS and idempotency semantics |
| Human write access | Owner only |
| Automated write access | The installed GitHub Actions worker, using narrowly scoped job permissions and owner-validated requests |
| Data confidentiality | None; all repository content and history are public |

### Single-writer rule

Only the installed workflow may publish learner-state as an automated executor, and only after a request initiated and approved by the owner. Direct human write/admin access remains limited to the owner. No legacy MCP, Supabase or Render service may write to the canonical state.

---

## 3. Required Implementation Before Public Cutover

Do not run the current installer against a public repository. It will reject public visibility. Complete and qualify the following changes first.

### 3.1 Worker and repository validation

Update `file_learning/github_worker.py`:

1. Replace private-only visibility checks with an explicit public-installation check: repository ID matches the installation, `private is False`, `fork is False`, and owner type is `User`.
2. Apply the same checks at worker startup, event-payload validation and immediately before publication.
3. Preserve owner login and numeric-ID checks.
4. Preserve `issue_request` checks requiring owner login/ID to match the event actor, sender and Issue author, plus `author_association=OWNER`.
5. Preserve `retry_request` checks requiring the retry commenter, sender and actor to be the owner.
6. Preserve request-branch checks requiring an owner-created branch at the trusted runtime commit and exact request-envelope digest.
7. Reject non-owner events before setting a writable request context, posting worker results or calling the publication path.

Do not treat public visibility as authorization.

### 3.2 Installer

Update `file_learning/install.py`:

- Change the installer contract from private-only to public owner-only.
- Require an empty, non-fork public repository owned by the authenticated owner.
- Require the authenticated CLI actor to match the repository owner by numeric ID and owner type.
- Preserve atomic creation of `main`, `learning-content` and `learning-state`.
- Verify after push that the repository remains public, non-fork and owner-controlled.
- Verify all three branch heads by read-back.
- Return explicit visibility and owner metadata in the installer result.
- Keep the current bootstrap command shape unless the implementation introduces a documented, tested argument. The repository must be created as Public before bootstrap.

### 3.3 GitHub Actions workflow

Update `file_learning/installation.yml`:

- Change the request, branch-gate and maintenance visibility predicates from private to public (`private == false`).
- Retain repository ID and owner-actor gates.
- Retain the Issue title gate and exclude pull-request comments from retry handling.
- Retain the request-branch naming, created/not-deleted and owner-sender gates.
- Keep top-level workflow permissions empty and grant only the existing job-level permissions required by the worker.
- Do not add `pull_request` or `pull_request_target` privileged execution paths.
- Ensure public Issues, comments or branches created by non-owners cannot start a privileged write job.
- Ensure no untrusted fork code is checked out or executed with write permissions.

### 3.4 Runtime contracts and Project instructions

Update the runtime contract language:

- `agent-runtime/core.md` RT-06: replace private-request wording with owner-authorized request wording.
- `agent-runtime/contracts/requests.md`: describe a verified public owner-only installation and require owner-authored Issues/retry comments.
- Update `agent-runtime/PROJECT.md` and any installation instructions that state private visibility is mandatory.
- State explicitly that public visibility is not write authorization.
- Preserve explicit payload approval, exact digest, receipt verification, pending-request handling and truthful NOT_SAVED/PENDING reporting.

### 3.5 Required tests

Add or update tests for:

| Scenario | Expected result |
|---|---|
| Correct public, non-fork repository owned by authenticated owner | Accepted |
| Private repository in public-only installation mode | Rejected |
| Forked repository | Rejected |
| Wrong repository ID or installation ID | Rejected |
| Non-owner Issue | Rejected before write; state SHA unchanged |
| Non-owner retry comment | Rejected before write; state SHA unchanged |
| Non-owner request branch/push event | Rejected before write; state SHA unchanged |
| Owner Issue with mismatched sender or Issue author | Rejected |
| Owner Issue with incorrect digest or payload | Rejected |
| Owner-approved valid save | One atomic publication and one authoritative receipt |
| Duplicate/concurrent owner trigger | No duplicate publication |
| Public read-only progress request | Read succeeds; state SHA unchanged |
| Pull request or fork event | No privileged worker execution |

The tests must cover both worker-level validation and workflow-level event gates. Do not claim that a unit test alone proves GitHub permissions.

### 3.6 Dedicated public synthetic qualification

Before production:

1. Use a separate disposable **public synthetic repository** containing synthetic data only.
2. Do not reuse or change the existing private qualification installation.
3. Do not use real learner answers, personal progress or private records in the public test repository.
4. Run the complete relevant unit, integration, workflow-contract, negative, concurrency, hosted save, receipt and recovery tests.
5. Verify the public worker accepts owner requests and rejects non-owner event fixtures with no state mutation.
6. Verify the repository is public, non-fork and owner-owned.
7. Verify no human other than the owner has write/admin access; inspect invitations and deploy keys.
8. Verify installed GitHub Apps and their effective repository permissions. If OAuth cannot enumerate installations, retain the owner visual check.
9. Verify the public synthetic workflow uses least-privilege permissions and does not execute untrusted pull-request code.
10. Record actual commits, workflow runs, state SHA before/after, receipts and test evidence.

Only after this gate passes may the public candidate be considered for F12.

---

## 4. Step-by-Step Production Cutover (Explicit F12 GO Required)

### Step 1 — Review and approve the public candidate

1. Review the updated `FINAL_PRODUCT_QUALIFICATION.md`, public synthetic acceptance report and this plan.
2. Review the exact public-qualified source commit and CI result.
3. Resolve any remaining public-mode security or data-integrity blocker.
4. Issue explicit written **F12 GO**. Approval of public visibility alone is not F12 GO.

### Step 2 — Provision an empty public production repository

Create a new empty repository `khanhpn308/<PROD_REPO>` with:

- Public visibility.
- `fork=false`.
- Owner `khanhpn308`.
- Issues enabled.
- No README, license or `.gitignore` that would make bootstrap non-empty.

Never reuse `ielts-file-final-qualification` or `ielts-file-integration-synthetic`.

### Step 3 — Atomic bootstrap

Run from a clean `just_ielts_learning` checkout at the exact owner-approved public-qualified commit, using CPython 3.12 and authenticated `gh` CLI:

```bash
python3 -m file_learning.install khanhpn308/<PROD_REPO> \
  --source <APPROVED_SHA> \
  --timezone Asia/Bangkok \
  --authorize-maintenance
```

The command must only be run after the installer has been changed and qualified for Public mode.

Verify:

- Repository ID and owner.
- `private=false`, `fork=false`.
- Fresh installation UUID.
- Atomic publication of `main`, `learning-content` and `learning-state`.
- Exact post-push branch read-back.
- Actions variable `IELTS_FILE_INSTALLATION_ID`.
- No personal learner data was copied from synthetic installations.

### Step 4 — Owner-only write verification

Before connecting the Tutor:

1. Verify repository collaborators contain only `khanhpn308`.
2. Verify pending invitations are empty.
3. Verify no write-enabled deploy keys exist.
4. Inspect GitHub Settings → Applications → Installed GitHub Apps. Grant the authorized GitHub Connector access to this repository as required for the native Issue/read workflow; do not grant unrelated apps write access.
5. Verify Actions default workflow permissions remain read-only and only the required worker jobs receive write permissions.
6. Verify the installed workflow has no privileged pull-request or fork execution path.
7. Verify public non-owner event fixtures are skipped/rejected and leave `learning-state` unchanged.

The Installed GitHub Apps visual check is required because the current OAuth CLI route returned HTTP 403 when attempting to enumerate installations. This check confirms the intended integration is connected; it does not make repository data private.

### Step 5 — ChatGPT Project configuration

Only after the public-qualified runtime is installed:

1. Copy the matching `agent-runtime/PROJECT.md` from `<APPROVED_SHA>` into the active ChatGPT Project instructions.
2. Set the exact production repository, installation ID and three branch bindings.
3. Ensure all reads and writes use GitHub File-Based Persistence.
4. Remove legacy IELTS MCP/Supabase tools from the active learning path, without deleting or shutting down those external services.
5. Keep native `issue_comment` retry as the primary production recovery path. Do not enable request-branch fallback in production unless it has passed the dedicated public synthetic test.

### Step 6 — Production smoke tests

Run in this order:

1. **Read-only startup:** in a fresh ChatGPT chat, request current progress and a short study recommendation. Verify exact pinned SHAs, bounded overview reads, honest empty-state reporting, zero Issues and unchanged `learning-state` SHA.
2. **Owner read-only worker:** submit an owner-authored `due` or `report` Issue. Verify `READ_ONLY`/`VERIFIED` and unchanged state SHA.
3. **First real tracked session:** start a session, study a small batch, show an editable summary, obtain explicit approval of the exact payload, save through the native request path, verify SE-07 receipt and closed session, then resume in a fresh chat.
4. **Post-save verification:** verify revision, sequence, checkpoint, receipt, ledger and active-session state by read-back.
5. **No synthetic-to-production contamination:** confirm only real owner-approved learning observations were written.

---

## 5. Safe-Stop and Non-Destructive Rollback

### Safe-stop triggers

Stop cutover immediately if:

- The repository is not public (`private != false`), is a fork, or has the wrong owner/repository ID.
- A human other than the owner has write/admin access.
- An unauthorized app or deploy key has an unapproved write path.
- A non-owner event starts a privileged worker or changes `learning-state`.
- An owner-authored request is rejected unexpectedly.
- Workflow permissions exceed the approved job-level scope.
- Workflow code or runtime SHA differs from the approved candidate.
- Worker returns `INVALID_INSTALLATION_STATE`, `PUBLIC_INSTALLATION_REQUIRED`, `OWNER_ISSUE_REQUIRED`, `OWNER_RETRY_REQUIRED`, `OWNER_BRANCH_REQUIRED`, `PUBLICATION_UNCERTAIN` or `RECEIPT_LEDGER_MISMATCH`.
- Any duplicate publication, stale-head loop or unintended state write occurs.

### Safe rollback

1. Pause writes by disabling the production Actions workflow and/or disconnecting the GitHub Connector from the production repository.
2. Preserve current evidence and export learner-state using owner credentials.
3. Do not force-push, reset, delete the learner-state branch, or delete Issues/receipts as a rollback shortcut.
4. Restore prior Project instructions if needed; do not touch legacy databases or services.
5. Audit workflow runs, Issues/comments, publication commits and receipts before any re-cutover.

---

## 6. Residual Risks Accepted by the Owner

- All learner-state, progress, mistakes, answers, receipts, Issues/comments and repository history are publicly readable.
- Anyone may clone or copy the data. Later changing repository visibility or deleting files cannot guarantee removal of external copies.
- Public users may create unrelated Issues or comments. Workflow gates must ensure these events do not start privileged jobs or mutate learner-state.
- GitHub account compromise or compromise of an owner-authorized integration/Actions execution path remains a residual write risk.
- Public visibility does not protect against disclosure; the required control is integrity of the canonical progress branch.
- GitHub provider retention and physical deletion limits remain as documented in Q04/BR-135.

No additional confidentiality or backup system is required by this owner decision. Existing data-integrity, owner authorization, CAS, receipt, idempotency and erasure semantics remain in force.

---

## 7. Final Owner Checklist

- [x] Owner accepted Public visibility for learner-state on 2026-12-06.
- [x] Owner confirmed that public read access is acceptable and owner-only write is the required control.
- [ ] Public-mode installer, worker, workflow and runtime contracts implemented.
- [ ] Dedicated public synthetic qualification passed with synthetic data only.
- [ ] Owner verified effective collaborator, deploy-key and installed-app access.
- [ ] Owner reviewed proposed latency budgets and remaining product limitations.
- [ ] Exact public-qualified source commit approved.
- [ ] Explicit **F12 GO** issued.
- [ ] Empty public production repository provisioned.
- [ ] Atomic bootstrap and production smoke tests passed.

**Current disposition:** Public visibility decision is resolved. Public owner-only-write implementation and qualification remain pending. F12 has not been authorized or executed.
