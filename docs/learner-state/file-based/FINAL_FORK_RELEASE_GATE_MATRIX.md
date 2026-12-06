# FINAL_FORK_RELEASE_GATE_MATRIX — Public Template + Per-User Forks

- **Date:** 2026-12-07 ICT
- **Frozen Development Runtime Candidate:** `khanhpn308/just_ielts_learning` @ `feat/file-based-persistence` (`fad5b658c53a165c3af3b8326d0d6c3b77490729`, CI `47683941455` `SUCCESS`)
- **Production Template Candidate:** `khanhpn308/just-ielts-template` (`v1.0.0-public-fork-rc1`, 156 files, `799,732 B`, `clean=true`, **not yet published pending owner GO**)
- **Final Qualification Verdict:** **`CONDITIONAL_GO`** *(Ready for single owner GO to publish `khanhpn308/just-ielts-template`; residual scope items explicitly documented below)*

---

## Architecture Acceptance Gates (FT-01 – FT-18)

| Gate | Mandatory Requirement | Actual Evidence | Status | Remaining Limitation |
|---|---|---|---|---|
| **FT-01** | Clean canonical template | `release_template.py` builds 156-file single-commit `main` (`clean=true, violations=[]`); hosted synthetic template CI `47683591356`, `47683948631`, `47685345352` `SUCCESS`; branches `["main"]` only | **`PASS`** | None. |
| **FT-02** | Public direct fork supported | `validate_repository_metadata` & `installation.yml` accept direct public forks (`fork=true, parent.id==template_id`) AND public template-generated copies (`template_repository.id==template_id`); unit-tested in `test_public_fork.py`; hosted verified on two public template-generated installations (`ielts-public-syn-a`, `ielts-public-syn-b`) | **`PASS_SCOPED`** | GitHub forbids single User account (`khanhpn308`) from self-forking into its own User account (verified live); live third-party-account `fork=true` workflow run is `NOT_TESTED` in single-account env. |
| **FT-03** | Automatic first-use initialization | Hosted Inst A `#2` (`47684402505`) and Inst B `#1` (`47685102146`) atomically created `learning-content` + empty `learning-state` (`rev=0, seq=0`) with zero CLI/manual vars; pre-init `#1` (`47684365602`) returned `NOT_INITIALIZED`; repeated `#3` (`47684445909`) returned `ALREADY_INITIALIZED`; partial/concurrent race recovery unit-tested | **`PASS`** | None. |
| **FT-04** | Unique and stable installation identity | Inst A UUID `9c501404-...` != Inst B UUID `8d0342d4-...`; unchanged across repeated init, saves, workload update, and content sync; partial init recovery preserves original UUID | **`PASS`** | None. |
| **FT-05** | Owner-only write | Collaborators/invites/deploy-keys/workflow-perms audited clean (`khanhpn308` sole admin, `default_workflow_permissions="read"`); hosted template write skipped (`47684325108`); hosted cross-install rejected (`47685174638`); non-owner actor/sender/comment/PR-event unit tests PASS | **`PASS_SCOPED`** | Live external second-account non-owner Issue/comment `NOT_TESTED` (single account); `user/installations` HTTP 403 requires visual owner check of Installed GitHub Apps. |
| **FT-06** | No learner-state writes to template | Hosted Issue `#1` on synthetic template skipped all 4 jobs (`47684325108`); template `main` SHA strictly `d77e3641...` before/after all learning tests; zero `learning-state`/`learning-content` branches; 6 independent code/workflow layers enforce `TEMPLATE_WRITE_DENIED` | **`PASS`** | None. |
| **FT-07** | Independent fork state and routing | Inst A (`1486078499`, `9c501404-...`) and Inst B (`1486078605`, `8d0342d4-...`) ran independent saves (`937e7be6...` vs `4e049f99...`); cross-install request rejected (`47685174638`); cross-fork `source_refs` rejected in unit tests | **`PASS`** | Public read access is intentional per owner decision. |
| **FT-08** | Native GitHub Actions execution | 19 hosted worker workflow runs across `issues`, `issue_comment`, and `push` (`ielts-request/**`) + 3 cleanliness CI runs executed natively with pinned Actions & `--require-hashes` | **`PASS_SCOPED`** | Live `schedule` delivery on public fork inherits prior `WAIVED_BY_OWNER` schedule-delivery scope (unit-tested for pre-init no-op and post-init maintenance). |
| **FT-09** | Manual-save approval | Explicit SHA-256 digest binding (`APPROVAL_MISMATCH` on tamper), pre-approval checkpoint edit exercised on Inst A `#7`, invalid save `#6` (`47684577796`) rejected without state change | **`PASS`** | Live conversational approval UX in ChatGPT Web to be observed in pilot. |
| **FT-10** | Atomic publication and authoritative receipt | Atomic GraphQL CAS + full SE-07 verification passed on Inst A `#7` (`937e7be6...`, re-verified post-sync) and Inst B `#4` (`4e049f99...`) with byte-exact ledger & single receipt commit checks | **`PASS`** | None. |
| **FT-11** | Retry, recovery and idempotency | Hosted comment retry replay suppression (`47684881554`), native `ielts-request/**` branch fallback (`47685041672`), repeated init idempotency (`47684445909`), plus local real-Git `--atomic --force-with-lease` race test PASS | **`PASS`** | Natural GitHub outage trigger suppression not simulated live. |
| **FT-12** | Cross-chat recovery | Fresh-process cross-chat recovery verified live on Inst A (3 samples, `p50=3.062s`, exact edited checkpoint & closed session) | **`PASS_SCOPED`** | Live multi-chat ChatGPT Web UI recovery external to terminal tooling. |
| **FT-13** | Content synchronization isolation | Controlled template `v2` (`fba3d714`) detected by `sync_preview` (`47685350930`) and applied by `sync` (`47685387679`) to Inst A `learning-content` (`23113c9e...`) with `learning-state` (`b5657c18...`) and SE-07 receipt untouched; runtime/workflow paths excluded | **`PASS`** | None. |
| **FT-14** | Final regression | Dev suite: **113/113 PASS** (with F10 archive, 0 failed, 0 skipped); Dev CI `47683941455` `SUCCESS` (112 PASS + 1 expected skip); Isolated production candidate suite: 112 PASS + 1 expected skip, 0 failed | **`PASS`** | None. |
| **FT-15** | Performance verification | Local fork overhead `< 1 ms`; hosted reads **28–39% faster**, writes **23–25% faster**, `sync_preview` **3.4× faster** than prior private baseline; 0% error rate | **`PASS_SCOPED`** | Numeric latency budgets remain `PROPOSED_NOT_APPROVED`; target-size 30k/100k measured locally. |
| **FT-16** | Complete user onboarding | Complete 16-section README (`file_learning/TEMPLATE_README.md`) with 8 Vietnamese examples, 14 troubleshooting scenarios, public-visibility disclosure, and generic `agent-runtime/PROJECT.md` | **`PASS`** | None. |
| **FT-17** | Production artifact cleanliness and public redistribution review | 100% of unapproved `library/private/**` (175 MB / 4,672 files), private manifests, and `progress/**` excluded; only `authorized_original` / tutor-authored materials included; `--audit-dir` clean (`violations=[]`); `PRODUCTION_RELEASE_MANIFEST.json` generated | **`PASS`** | None. |
| **FT-18** | Protected historical evidence preserved | `just_ielts_learning` `main` (`185a986e`), `just_ielts` local (`d5c00596`, 28 dirty files untouched), `ielts-file-final-qualification` (`private=true`, `learning-state=3f7b9556`), `ielts-file-integration-synthetic` (`main=595ac9b8`, F11 `781fa252`) verified intact | **`PASS`** | None. |

---

## Affected Business Requirements Mapping (Preserving Original 147-BR Register)

- **No historical `PASS_SCOPED`, `PARTIAL`, or `WAIVED_BY_OWNER` status was silently upgraded.**
- **Amended / Re-Verified BRs for Public Template + Per-User Fork Architecture (see also `FINAL_BR_TRACEABILITY_ADDENDUM.md`):**
  - `BR-124 / BR-125` (Atomic session commit, SE-07 receipt, pre-approval edits): Re-verified natively on hosted public Inst A `#7` (`47684809229`) & Inst B `#4` (`47685279156`) — status remains `PASS_SCOPED` (ChatGPT Web interactive turn external).
  - `BR-126` (Failed save `NOT_SAVED`, retry/fallback without duplicates): Re-verified natively on hosted public Inst A `#6` (`47684577796`), `#7` comment retry (`47684881554`), and `#10` branch fallback (`47685041672`) — status remains `PASS_SCOPED`.
  - `BR-127` (Cross-chat resume from verified checkpoint): Re-verified via 3 fresh-process recovery runs (`p50=3.062s`) — status remains `PASS_SCOPED`.
  - `BR-128 / BR-139 / BR-140` (Exclusive active session lock per installation): Re-verified independently across Inst A & Inst B — `PASS`.
  - `BR-129 / BR-053` (Scheduled maintenance): `WAIVED_BY_OWNER` delivery blocker preserved; template skip & pre-init `NOT_INITIALIZED` no-op verified.
  - `BR-134` (Owner portable export / backup waiver): `WAIVED_BY_OWNER` preserved; `export.py` updated to support public fork installations.
  - `BR-135` (Scoped deletion): Unchanged (`PARTIAL` — public visibility and GitHub history/Issue retention limits disclosed in README §15).
  - `BR-136 / BR-138` (GitHub outage / target-size connector read): Unchanged (`PARTIAL`).
  - `BR-137` (Independent copy with learning materials, progress, and upstream sync — amended by owner 2026-12-06 to Public Template + Per-User Fork/Template-Generated Installation): Re-verified with **live hosted content-write sync** (`sync_preview` `47685350930` -> `sync` `47685387679`, `learning-state` unchanged) and independent Inst A/B isolation — status remains `PASS_SCOPED` (single-account GitHub self-fork limit & external non-owner hosted check documented).
  - `BR-147` (Explicit-only upstream sync): Re-verified natively on Inst A `#11`/`#12` — `PASS`.
