# Learner-state CI validation harness

## TRIGGER
Explicit owner-approved validation of a committed checkpoint. Ordinary pushes do not run CI. No scheduled runs. This is an operational harness, not a Tutor instruction.

## MUST READ
Relevant package acceptance criteria, original test runners, and latest validation summary. Never infer an acceptance gate from process exit alone.

## APPLY
- Use only disposable local Docker labs with synthetic fixtures, pinned images, Python 3.12 and existing pinned test requirements.
- No hosted Supabase credentials, learner history, P00 ZIP, production connection, or AI API key.
- Keep stable main, active Tutor, canonical corpus and historical artifacts unchanged.
- Use one profile at a time, only when needed. Check GitHub Actions included usage and spending controls first. Private repository minutes and storage are limited; do not assume free unlimited compute.
- Use standard hosted Linux runners. No self-hosted access to a learner workstation.
- No raw log or database artifact upload. CI produces only bounded numeric summaries, including exit codes, pass-marker counts, unittest counts and elapsed seconds. For detailed diagnostics, rerun the affected suite locally with the same wrapper; raw local logs are private and should not be committed.
- A test profile is evidence, not acceptance or production activation.

## EXECUTE

| Profile | Exact coverage | When |
| --- | --- | --- |
| quick | P06.2 deterministic routing and challenge | Routing or presentation changes |
| p065 | P06.5 runtime and its two clone replays | P06.5 changes |
| regression | P06.2 live MCP (includes deterministic), P06.3, P06.4 | Cross-package routing/evidence/consent changes |
| history | P03–P05 correctness and historical replay with all P06 migrations installed; no scale | Migration / compatibility checkpoint |
| r3-remaining | Integrated history, deterministic routing, live MCP, P06.3 and P06.4 with R3 installed | P06.5 R3 predecessor compatibility |
| scale | Original P05 scale-only runner, original P01–P05 migrations | Explicit performance study; not final AC-11 |

Local: `bash scripts/ci/run-validation.sh p065`. The wrapper returns the failing exit code and stops at the first failed suite. Local output names the summary and private raw-log directory.

Hosted: the workflow is opt-in through an exact commit tag. It must exist in the tagged commit. Example, after the owner has approved using GitHub Actions minutes:

```bash
git status --short
git rev-parse HEAD
tag="ielts-ci/p065/$(git rev-parse --short=12 HEAD)"
git tag "$tag" HEAD
git push origin "refs/tags/$tag"
```

Change only the profile segment to run another profile. Use a unique suffix for a new run; never move an existing evidence tag. View Actions -> Learner-state validation -> run summary. The GitHub CLI (if installed and authenticated) can list and view runs; the ChatGPT GitHub connector can read job summaries/logs given the run ID. No agent polling loop is necessary.

Manual workflow_dispatch is available once the workflow is on the default branch; do not merge to main merely to enable this. The tag route is designed for development branches. A workflow can be skipped or rejected by GitHub policy/permissions; verify the actual run and checked-out SHA.

## AVOID
- Running every suite on every push.
- Treating a zero PASS-marker count as failure when unittest reports a successful exit.
- Treating an incomplete summary or a cancelled run as PASS.
- Reusing evidence for code or migrations that changed without an explicit impact assessment.
- Publishing raw logs, secrets, corpus contents, or private learning data.
- Changing expected results to pass CI.

## LIMIT
The initial harness is a review candidate, not a verified hosted execution. A first opt-in pilot is required. P06.5 R3 remains blocked on known baseline defects; the CI harness does not remediate them. The P06.5 runner must explicitly load any additive corrective migrations and new mandatory challenge tests. The history adapter fails if the original runner structure changes and loads every P06 migration; future migration compatibility must be reviewed. No production, hosted authorization, cross-client verification, independent audit, lint/secret-scan certification, P00 checksum verification or final AC-11 proof is implied. Run those separately as required.

## OUTPUT / TRANSFER
Report exact tested commit, profile, run ID/URL, each suite's exit and counts, and any failed, skipped or unverified gates. Store a short reference to evidence in the package report rather than copying complete logs. Only review/accept the relevant package after the original gates pass.

## R3 integration checkpoint

The first R3 validation branch is based on `c71aed1ab9731ba5dbbce919eee270ea88bdbd38`. Profile `r3-remaining` deliberately excludes scale and the already owner-run P06.5 suite. Its predecessor labs install the complete P06 migration set but retain the original predecessor fixtures and authority paths (the R3 executor is not enabled there). It tests schema coexistence and predecessor behavior, not actual hosted clients. The full P06.5 suite separately covers the enabled local execution path. Baseline negative controls and mutation tests are not implemented by this profile and remain mandatory before acceptance. CI summaries do not replace semantic review or a fresh secret/privacy scan. Run logs and counts must be checked; no result is inferred from creation of this branch.

## First hosted run follow-up

Run [46388995265](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46388995265) on `ac508ccb606292f9d670863d68c25ddd0131a23e` returned exit 0 / 228 PASS markers for integrated history and exit 1 before any counted P06.2 deterministic tests. The workflow installed the P05 requirements alone, whereas P06.1 explicitly requires `supabase/p06-1/requirements.txt` and date-time format validation. This is a confirmed configuration omission and a suspected cause of the failure, not a captured exception. Use the complete pinned P06.1 requirements and preflight the required format checkers. The `r3-resume` profile runs only P06.2 deterministic, integrated MCP, P06.3 and P06.4; history evidence remains linked to its original SHA. It does not imply history was rerun or final acceptance. Failure summaries now include only fixed exception categories and counts (no raw messages). If a failure remains unclassified, inspect private local diagnostics. Mutation testing remains separate.

## Paired recovery controls

Hosted run [46390379609](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46390379609) on `ee6b41a503a63f0997446453f42a0f0ea3a026bc` completed `r3-resume`: 21 deterministic unit tests, 93 live MCP, 63 P06.3 and 59 P06.4 PASS markers. No learning-core files changed from the history-tested commit. The new opt-in `r3-controls` profile runs the two previously reported scenarios on immutable R2 and R3 in separate disposable worktrees and labs; exact adverse outcomes are required on R2, and preserved activity plus rejected closure/disposition on R3. A baseline failure is counted as reproduced only when its specified outcome is reached, not when a setup or import fails. The profile excludes scale, full regression, and full replay. It is not yet executed. Single-guard SQL mutation coverage is still separate and must not be inferred from these paired controls.

## Recovery control pilot follow-up

Run [46391753396](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46391753396) on `603658fc2af795dedb7f3c1546eb6682d87350a5` failed before any R2 PASS marker (exit 1, 25 seconds, UNCLASSIFIED). R3 was not executed. The original control wrapper set umask 077 before creating a worktree, making checked-out source files 0600 rather than 0644 (reproduced independently with a scratch Git repository). The PostgreSQL lab bind-mounts a SQL initialization file that needs normal service readability. This is a plausible setup cause, not a captured runtime exception. Create the checkout with umask 022 under the private 0700 temporary parent; leave credential and log creation under umask 077. Check the init file mode and add allowlisted setup phases and fixed error categories to failure diagnostics. No learning-core or test acceptance changes. Hosted verification remains pending.


## R3 mutation validation (review candidate)

Paired recovery run [46392671158](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46392671158), commit `3c576cc3484b8a013182cfa8d2f68c048d1e84e0`, succeeded: R2 negative control 9 PASS markers / 39 seconds, R3 positive control 7 PASS markers / 19 seconds. This verifies paired controls, not single-guard mutations.

The opt-in `r3-mutations` profile checks the unmodified R3 baseline and three independent temporary variants of `c71aed1ab9731ba5dbbce919eee270ea88bdbd38`. Each uses a distinct detached worktree, disposable synthetic lab and original P06.5 setup/cleanup. It never modifies a tracked migration in the primary checkout or a deployed database. Exact source anchors must occur once. No historical, scale or full replay rerun is included.

| Mutation | Omitted predicate | Required observation |
| --- | --- | --- |
| M1 | Registration-time open activity predicate | Baseline rejects an exact authorization with current activity metadata and no grant/manifest persists; mutant registers it despite coordinated activity. |
| M2 | Confirmation proposal-digest equality | Baseline rejects wrong digest without disposition; mutant records a deferral despite mismatch. |
| M3 | Final SESSION_CLOSED revalidation conditional | Earlier execution guard should still reject the activity-first scenario; a separate valid closure must succeed. If confirmed, this is masked in the tested scenario, **not detected** and not proof of global equivalence. |

M1 supplements existing challenge 11A/11C by isolating the registration path; M2 exercises the wrong-digest assertion of 11D; M3 uses the activity-first closure ordering of 11C with a clean closure control. Setup failure, syntax failure, unrelated exception or an unexpected state fails the profile. A successful profile only establishes these specified observations; M3 remains an explicit acceptance limitation pending review of reachability and alternative scenarios. No claim of completed mutation acceptance is made before hosted execution. Use a unique `ielts-ci/r3-mutations/<suffix>` tag on the exact reviewed CI checkpoint.


## Branch-based explicit dispatch (pilot)

TRIGGER: Owner-approved execution of exactly one existing validation profile against a reviewed commit containing this workflow. Create a new branch named `ci/dispatch/<profile>/<full-40-character-commit-sha>` pointing to that exact commit. Do not modify or delete/recreate a dispatch branch to repeat evidence. The branch is an execution request, not a development branch or merge target. No default-branch changes are required.

APPLY: The push workflow filters only the explicit dispatch namespace and existing tag namespace. Branch jobs require a newly created, non-deleted ref, an exact full SHA in the name matching both the event and checked-out commit, and the existing profile allowlist. Ordinary pushes remain excluded. Existing timeout, permissions, synthetic lab, credential isolation, bounded artifacts, and retention controls remain unchanged. One deterministic branch per profile and checkpoint prevents accidental duplicate creation; it is not a repository-wide spending cap or a guarantee against manual reruns. Never merge dispatch branches into main. Preserve evidence refs.

EXECUTE: Use the GitHub connector's create_branch operation with the explicit SHA. Confirm the resulting ref and look for the corresponding actual Actions run. GitHub API ref creation may not deliver a matching push event; connector permissions or workflow policy can also prevent execution. This is a pilot until a real run is observed. Do not create another branch or tag for the same request without checking whether a run already exists. A failed job can be retried using the authorized rerun operation when appropriate. Existing tag activation remains the fallback.

OUTPUT: Record the exact ref, commit, selected profile, run URL/ID, conclusion, and bounded summary. Branch creation alone is not execution evidence. No production activation or additional infrastructure is implied.


## Verified branch-dispatch pilot and mutation evidence

Run [46395585963](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46395585963), workflow run number 5, was triggered by GitHub connector branch creation (push event) on `ci/dispatch/r3-mutations/ef2065440127bb6d07beb15c574886f1a68d0d6a`. Run metadata and checkout logs confirm exact SHA `ef2065440127bb6d07beb15c574886f1a68d0d6a`. The job completed successfully; artifact `15366366109` contains the bounded summary. The job logs report:

| Suite | Exit | PASS markers | Seconds |
| --- | ---: | ---: | ---: |
| r3-mutation-baseline | 0 | 9 | 86 |
| r3-m1-registration-detected | 0 | 5 | 56 |
| r3-m2-confirmation-detected | 0 | 6 | 58 |
| r3-m3-masked-control | 0 | 6 | 58 |

`profile_result=PASS`; `mutation_m3=MASKED_IN_TESTED_SCENARIO_NOT_DETECTED`. M1 and M2 demonstrated the specified adverse outcomes in independently mutated disposable labs. M3's earlier execution gate still rejected the activity-first scenario; the clean closure control succeeded. M3 is not killed and global equivalence is not established. Review reachability and any remaining unique final-closure predicates before final acceptance. Do not rerun the completed profile solely to update reports.

Branch dispatch is verified for this repository and checkpoint. It does not imply support for arbitrary repositories or identities. Preserve the dispatch branch as an evidence reference. The GitHub connector's generic authenticated GET for repository workflow runs can retrieve push-triggered runs by exact head SHA and event; the commit workflow-runs convenience operation is PR-filtered. Verify the exact branch, SHA, run ID, job conclusion and log summary before accepting any future run. No manual WSL activation is required for this verified dispatch path.


## Targeted M3 closure-identity fault control (pending execution)

The `r3-m3-fault` profile runs only two isolated labs: unchanged R3 and M3 (same final closure conditional omitted). An otherwise legitimate registered one-chunk closure is subjected to privileged synthetic corruption of the persisted close_event_id, with the outer manifest digest recomputed but the confirmed digest and chunk preserved. The exact read must still identify an eligible next chunk, with no pending activities or observations. The intact guard must return FINAL_CLOSURE_INCOMPLETE without a close event or progress; the M3 mutant must commit the close event and progress despite the mismatch. Both labs must execute an independent clean closure. This demonstrates the distinct final identity predicate under a controlled integrity fault, not an authorized user exploit or global reachability proof. The ordinary activity-race case remains masked as previously verified. Never inject faults into a deployed database. No repetition of M1/M2, full regression, scale or replay is required. No result is claimed until an exact hosted run is verified.

## Verified M3 fault result

Run [46398493514](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46398493514), SHA `7e00e8b393ed1f471a64f2358991ad2ea171e9be`, completed successfully. Job logs: baseline 7 PASS markers / exit 0 / 84 s; mutant 7 PASS markers / exit 0 / 67 s. Artifact `15368312852`. Summary reports `mutation_m3_fault=DETECTED_UNDER_PRIVILEGED_SYNTHETIC_FAULT` and `profile_result=PASS`. The intact final guard rejected the corrupted close identity, the mutant committed, and the clean closure controls succeeded. The ordinary activity-first M3 result remains masked; the privileged fault proves a distinct defensive predicate, not ordinary authorization bypass. No full regression rerun.

## U1 legacy reconciliation upgrade diagnostic (pending)

Profile `r3-upgrade-provenance` reproduces the actual bare-UUID R2 retirement with zero committed observation and without closing, applies exact R3 migration to the same disposable lab, inspects backfilled activity/disposition provenance, and attempts closure through the exact R3 gateway. It targets one source-level finding. Exit 0 with the fixed finding summary would mean the defect was reproduced, NOT that the acceptance gate passed. Any setup/unknown failure remains inconclusive. No production or canonical changes.

## U1 verified reproduction and corrective candidate

Run [46399433463](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46399433463), SHA `c53e823cbb5ab16d896cb13f88abcbb6c57fa45d`, completed with exit 0, 9 PASS markers, 38 seconds, `finding_u1=REPRODUCED_NOT_ACCEPTANCE_PASS`. U1 is a confirmed acceptance blocker. The additive SQL candidate in `scripts/ci/r3-u1-candidate.sql` conservatively restores unqualified historical deferrals to pending activity, increments both activity and intake revisions, and preserves canonical history and old fences. It refuses ambiguous already-closed history and unexpected provenance before writing. Profile `r3-u1-fix` verifies open-history recovery, idempotence, genuine qualified deferral and closure, and atomic refusal of ambiguous closed history in separate synthetic labs. Candidate is not a release migration and has not yet passed execution. No production writes. The local environment lacks the Supabase CLI; generate the release migration via the CLI after candidate verification. Final acceptance remains blocked.

## Autonomous CI verification rule

The agent must discover push runs through the authenticated repository workflow-run GET filtered by exact head SHA and event, verify the run branch, job conclusion and bounded summary, and record evidence before marking completion. Do not request manual WSL activation or screenshots when connector operations suffice. A pending run stays pending; a successful reproduction profile is not acceptance. Never imply continuous background monitoring in an ordinary chat session.


## Verified U1 corrective candidate result

Run [46400879838](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46400879838), SHA `d90efc1a1b23d82c2ea660a4c1cf707fa07c0a96`, exact push branch `ci/dispatch/r3-u1-fix/d90efc1a1b23d82c2ea660a4c1cf707fa07c0a96`, completed successfully. Job `141786725293`; artifact `15369014656`. The bounded log summary reports:

| Suite | Exit | PASS markers | Seconds |
| --- | ---: | ---: | ---: |
| r3-u1-open-history | 0 | 12 | 33 |
| r3-u1-closed-history | 0 | 9 | 15 |

`finding_u1_fix=CANDIDATE_VERIFIED`; `profile_result=PASS`. The open-history test verifies restoration of pending activity, preservation of historical records, idempotence, qualified deferral and subsequent verified closure. The closed-history test verifies atomic refusal of an ambiguous legacy closure. This is verification of the candidate in isolated synthetic labs, not a released migration, comprehensive upgrade coverage, or final P06.5 acceptance. Integrate the additive migration with the production-disabled development migration sequence, verify affected regression, upgrade and replay, and complete final integrity checks before acceptance. Do not automatically reopen already closed history. No live database modifications.

## U1 additive migration integration (validation pending)

CI [46403756553](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46403756553), SHA `64d26a9957bcb767a34eca169983937a24904e20`, generated `20261130105056_p06_5_u1_legacy_provenance.sql` using the pinned Supabase CLI 2.79.0 without database access. The official migration preserves the verified SQL body from the candidate (header comments only differ). The release profile uses that exact migration in open/closed upgrade fixtures, and applies all migrations in the full runtime, clone replay and upgrade runner. Replay now additionally verifies every qualified deferred activity has a matching scoped disposition and selected activity ID. The final integrity profile checks protected paths against R3, syntax, lint and scoped secret scanning. Both profiles must be inspected before acceptance. No live database is connected or modified; ambiguous closed history remains a maintenance blocker, not automatically repaired.



## Final release validation — 2026-11-30

**Tested implementation checkpoint:** `2ec26f19f5297213c452b60c5e44f01cf763afe5` (R3 + additive U1 correction). Both push-triggered runs and their jobs completed successfully on the exact SHA and profile-specific dispatch branches. Verified bounded job-log summaries and artifact metadata:

| Profile / suite | Run | Job | Artifact | Exit | PASS markers | Seconds |
| --- | --- | --- | --- | ---: | ---: | ---: |
| r3-u1-release-open | [46404042813](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46404042813) | 141797609510 | 15370793524 | 0 | 12 | 30 |
| r3-u1-release-closed | 46404042813 | 141797609510 | 15370793524 | 0 | 9 | 14 |
| r3-runtime-replay-upgrade | 46404042813 | 141797609510 | 15370793524 | 0 | 98 | 136 |
| r3-final-integrity | [46404047230](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46404047230) | 141797624150 | 15370218319 | 0 | 4 | 3 |

Both summaries end in profile_result=PASS. The release runner executes the tested U1 open/closed fixtures with the actual additive migration, the P06.5 submission and 11A–G challenge entry points, two deterministic replay passes on one isolated restored clone, and an isolated historical upgrade fixture. Its assertions cover ledger and projection atomicity, explicit consent, ordering, exact receipts, activity lifecycle and restart, closure, and synthetic privacy canaries. The integrity runner checks protected paths relative to R3, Python and shell syntax, diff whitespace, scoped Ruff lint, and scoped Gitleaks scanning. These are scoped checks, not proof of absence of all defects or secrets. Artifacts are retained for three days; the bounded summary above is the durable record. Artifact contents were not independently downloaded.

**U1 disposition:** fixed and verified for the reproduced legacy reconciliation scenario. The migration restores unqualified deferrals to pending state, preserves history and bumps revisions; it is idempotent and refuses ambiguous already-closed history rather than fabricating authority or changing canonical closure. Replay checks qualified deferral linkage. An ambiguous closed-history installation still requires operator review before migration; this is a deliberate fail-closed maintenance condition. Other historical observation/fence combinations are not exhaustively tested.

**Evidence scope:** predecessor history and P06.2–P06.4 regression evidence is from the exact earlier R3 CI checkpoints. The release diff changes no predecessor source, R3 gateway, canonical corpus, or earlier migration; it adds a data-only U1 correction and replay/runner changes. Reuse earlier evidence within that scope; do not claim that every predecessor suite was rerun with U1. The original R3 mutation evidence remains applicable to the unchanged R3 function bodies; M3 remains masked in the ordinary activity scenario and is detected only under the tested privileged synthetic fault. No deployment or production database writes occurred. Main remains at 185a986e9e32a0f418fba2cec89d9c809d511f5a; the original R3 feature ref remains at c71aed1ab9731ba5dbbce919eee270ea88bdbd38.

**Decision:** P06.5 local/synthetic implementation acceptance PASS for the defined and exercised A–G gates, with explicitly bounded evidence. Not a P09 independent audit, not approval for hosted or production execution, not final AC-11/AC-15 acceptance. P06.6 development may use the tested release checkpoint as its baseline; actual client adapters, cross-client receipts and native confirmation, operational response bounds, P07 backup/restore and installation-specific upgrade review, P08 hosted proof and P09 audit remain separate. Do not merge into main or activate production without the separately required owner decision.


## P06.6 initial capability profile

`p066-preflight` executes only deterministic, credential-free capability checks and a protected-path comparison to the accepted P06.5 checkpoint `fe81ec41dd90b9dce14352c42d3d8bb001bb44d1`. It is not a live client conformance run or a hosted proof. See [P06.6 plan](p06/p06-6/P06_6_IMPLEMENTATION_PLAN.md). Execute with the existing exact-SHA branch dispatch; record actual results before completion.


## P06.6A verified result

Run [46412325328](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46412325328), exact SHA `b4610bd0a47d11c704ecdb665a5c78049fbce8a3`, job 141826120995, artifact 15375730911, completed successfully. The bounded job log summary reports p066-capability-preflight exit 0, 2 PASS markers, 9 unittest cases, 1 second; profile_result=PASS. Verified artifact metadata, not downloaded contents. Protected baseline comparison passed. This completes P06.6A offline only; all actual live operations remain blocked until per-client qualification. No platform was connected and no learner data or backend changes occurred.



## Initial CI result — verified

Run [46413161845](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46413161845), SHA `4ef14a981abd72f0acbcbeb9481b8d4e2f5269c0`, job 141829020920, artifact metadata 15376206595, passed: p066-bridge-unit exit 0 / 9 unittest cases; p066-bridge-runtime exit 0 / 10 PASS markers / 84 seconds. profile_result=PASS. Artifact contents not independently downloaded. Initial slice only.

## Extended reference bridge (implementation; CI verified below)

Add native-only settings delegation, exact manifest selection from authoritative list with separate read and resume, qualified manifest and activity reconciliation, and an inert complete JSON preview renderer. The native caller owns explicit approval, actual display and trusted ingress; no model tool exposes these operations. A new native action or settings operation invalidates outstanding bridge preview; cross-kind confirmation is refused. Recovery uses exact current list membership, never guessed IDs or silently selected latest plans. An incomplete list remains explicitly marked; no completeness claim. The preview renderer is bounded, preserves all fields and escapes control characters; it is not a tested actual platform UI. Current tests include read-only selection after restart, explicit resume, qualified reconciliation and settings. The backend, previous migrations and corpus remain unchanged. Actual client UI and provenance, protected cache/trace boundaries and cross-client evidence remain open. Do not mark P06.6B fully accepted solely on these tests.

## Extended reference bridge — verified CI evidence (2026-11-30)

- Run [46414060289](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46414060289); profile `p066-bridge`; tested SHA `a71f7d983c623756561b81355f606e88ed9ca795`; run and job `141832124272` completed successfully.
- Bounded summary (tab-separated fields, preserved exactly):

```text
p066-bridge-unit	0	0	14	0
p066-bridge-runtime	0	15	0	64
profile_result	PASS
```

- Unit: 14 cases, exit 0. Runtime: 15 PASS markers, exit 0, 64 seconds. Profile PASS at 2026-11-30T11:59:12.0492374Z.
- Artifact metadata: ID `15376147799`, name `validation-46414060289-1`, 307 bytes, digest `sha256:c66b59ae2f5e16eeb1e8bbbcedaece5c2988d0ad81d960ad680340feef153903`, created 2026-11-30T11:59:13Z, expires 2026-12-03T11:59:12Z, not expired at verification; associated run and head SHA match. Artifact contents were not independently downloaded.

Disposition: `EXTENDED_REFERENCE_BRIDGE_PASS`. This verifies the local synthetic reference implementation only. Actual native UI, trusted platform confirmation/provenance, cache/trace isolation, OAuth/hosted execution and cross-client qualification remain unverified. P06.6B is not declared fully accepted; no live access, production deployment or main merge is authorized by this evidence.


## P06.6C initial Codex read qualification

`p066-codex-read` runs the pinned actual Codex CLI against existing P02 synthetic loopback fixture on a disposable GitHub-hosted runner. No model turns or hosted authentication. See [qualification scope](p06/p06-6/CODEX_LOCAL_QUALIFICATION.md). Pending actual CI evidence.


## P06.6C initial Codex read — verified CI evidence (2026-11-30)

Run [46419272604](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46419272604), profile `p066-codex-read`, tested SHA `bb20013e2a6d7519b43b6a8dd7cec1729153297d`, job `141849902857`: completed successfully. Bounded summary (exact tab-separated fields):

```text
p066-codex-read	0	7	0	46
profile_result	PASS
```

Exit 0, seven PASS markers, zero unittest cases, 46 seconds; profile PASS at 2026-11-30T12:31:25.2064702Z. The tested runner gates on Codex CLI 0.172.0 and successful historical P02 synthetic read fixture, including exact three-tool discovery, own profile and receipt, cross-owner receipt denial and administrative denial. Artifact metadata verified: ID `15377439375`, name `validation-46419272604-1`, 294 bytes, digest `sha256:2680973165b8ced84876e40022c75063d3f1a1b2a9ada91ca2a07e1e4af52fbb`, created 2026-11-30T12:31:26Z, expires 2026-12-03T12:31:25Z, not expired at verification; associated run and SHA match. Artifact contents not independently downloaded.

Disposition: `P06_6C_HISTORICAL_READ_PASS`. Actual CLI transport against historical P02 synthetic fixture only. P06 learner-state read contract, P06.6 writes, native UI/confirmation, cache/trace isolation, hosted OAuth and cross-client qualification remain open. No production or main merge authorized.


## Stage 2 — P06.1 retrieval through actual Codex (pending CI)

Profile `p066-codex-retrieval` installs the same pinned Codex CLI 0.172.0 and uses the actual app-server on a disposable GitHub runner, with no model turns. It exercises exact discovery of the 17 read tools and four representative reads (profile, session, receipt and due reviews) against the existing P06.1 synthetic MCP service; responses must match the authoritative protocol client. The historical P06.1 scenario also checks the complete read contract and unchanged owner revisions and history hashes. The accepted U1 migration sequence is installed, but no new backend changes are introduced. No user account, hosted OAuth, native confirmation or write capability is qualified. No claim that all 17 tools were called via Codex. Results pending.


## Stage 2 — verified Codex retrieval CI evidence (2026-11-30)

Run [46420080992](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46420080992), job `141852678477`, tested SHA `e423cd5c857355d3d4b246d0813647e459674149`, profile `p066-codex-retrieval`: workflow and job completed successfully, including summary publication and artifact upload. Exact bounded summary:

```text
p066-codex-retrieval	0	75	0	80
profile_result	PASS
```

Exit 0, 75 PASS markers, zero unittest cases, 80 seconds; profile PASS at 2026-11-30T12:36:58.1705593Z. The pinned Codex CLI 0.172.0 runner gates on exact discovery of 17 P06.1 read tools and four representative actual app-server reads (profile, session summary, event receipt, due reviews), matching the direct protocol client, with surrounding synthetic fixture integrity assertions. This is not 75 Codex calls or 17 actual Codex tool calls.

Artifact metadata verified: ID `15377974587`, name `validation-46420080992-1`, 298 bytes, digest `sha256:99772f82e974a5d94418482e8756f0f88cd47bae43c3eca98484bf4f70bdd9d1`, created 2026-11-30T12:36:59Z, expires 2026-12-03T12:36:58Z, not expired at verification; associated run and SHA match. Artifact bytes were not independently downloaded.

Disposition: `P06_6C_RETRIEVAL_PASS` for synthetic local read qualification only. Native UI and confirmation, write and receipt lifecycle qualification, live learner/account qualification, hosted OAuth and cross-client validation remain open. No production or main merge authorized.


## Stage 3A — private native review and receipt lifecycle (pending CI)

The separate reference review function displays the full bounded inert save preview to private caller-owned streams, flushes it, and requires an exact explicit approval line bound to the displayed digest. Decline, EOF, wrong digest and display failures cannot register through this function. A successful approval only registers a plan; native selection and execution are separate. The real P06.5 synthetic lab tests refusal without writes, registration, restart, explicit execution and exact receipt retry/recovery. The scripted CI learner is not a human or a Codex UI; the reference function cannot authenticate its streams. Do not register it as a model tool or connect untrusted input. The actual Codex native interaction channel, user identity and model/client trace boundary are still unqualified. No live write capability or production connection is enabled. Profile `p066-native-review` runs unit and synthetic runtime tests. Pending CI evidence.


## Stage 3A — verified reference native review evidence

Run [46429247879](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46429247879), job 141884265818, profile p066-native-review, tested SHA `48f40053f53c46d140ac8103499f2a7ba26fc306`: completed successfully. Bounded log summary: p066-native-review-unit exit 0 / 6 unittest cases / 0 seconds; p066-native-review-runtime exit 0 / 9 PASS markers / 60 seconds; profile_result=PASS. Artifact metadata verified: 15384616551, validation-46429247879-1, not expired; contents not independently downloaded. The tested private reference function requires an explicit exact review response; refusal and display failure tests do not authorize a save, and the real synthetic runtime verifies registration, selection, execution and exact receipt recovery without duplicate events. Main and the accepted P06.5 reference were verified unchanged. Disposition: P06_6C_STAGE3A_REFERENCE_PASS. Scripted learner streams are not a genuine Codex native UI or identity boundary. Actual Codex interaction, cross-client receipt read-back and cache/trace evidence remain open. No real learner data, production change or live write qualification. Next: combine actual pinned Codex read-back and the independent private native save path in a single synthetic installation; retain the actual client UI qualification limitation.


## Stage 3B — integrated Codex read-back (pending CI)

The `p066-codex-readback` profile combines the previously verified private reference review and actual pinned Codex CLI 0.172.0 in one disposable synthetic P06.5/P05 installation. A new validated vocabulary encounter and session closure are prepared; the actual Codex app-server reads profile, session, both exact event receipts and item state before approval, after registration and after explicit execution. Each new client process compares structured read results with direct MCP; verifies active/closed checkpoint, absent/present exact receipts, revision, canonical history stability across reads and retry, and another synthetic learner's empty scoped reads. The independent scripted native channel performs the save, not Codex tools. This is not a real human confirmation, an actual Codex UI, a live write client, or hosted OAuth qualification. No production connection. Pending evidence.


### Stage 3B first execution (not accepted)

Run [46430242635](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46430242635), tested SHA `1a13d6c9284915ae43b055b2b701078bb4329ca3`, job 141887749329, artifact metadata 15382713974: exit 1, five PASS markers, 69 seconds, last phase lab_start, diagnostic UNCLASSIFIED. This does not establish a backend defect or an adapter regression. Add bounded phase and test-source-line diagnostics without emitting raw fixture values, tokens, exception messages or learner data. Re-run the same substantive assertions; no backend/schema changes.


### Stage 3B fixture correction (pending verification)

Run [46430770063](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46430770063), SHA `7d9dc9df0801a9b97a0d29906582d9887da256e8`, job 141889618531, exit 1 / five PASS markers / 69 seconds, reached readback_decline and failed at _ci_p066_readback.py:43. Source inspection found that the new encounter fixture used owner_revision + 1 even though ChallengeContext has already opened the session. The accepted planning contract requires current revision for the first new event of an existing active session (see planning.py:134 and the established active-session fixture in p06_5_challenge.py). Correct only this test input; no acceptance assertions or backend controls changed. Runtime confirmation of this diagnosis is pending.


## Stage 3B — verified integrated read-back (2026-11-30)

Run [46431231605](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46431231605), exact SHA `d30360e370919434942d23add43d80fcde41fec9`, job 141891248412, profile p066-codex-readback: completed successfully. Bounded job log: `p066-codex-readback\t0\t32\t0\t140`; `profile_result\tPASS`. Artifact metadata verified: 15384414262, validation-46431231605-1, not expired at verification; artifact bytes not independently downloaded. The corrected active-session revision fixture passes without changes to the accepted backend or acceptance assertions. Exact actual CLI discovery and fresh-process reads match direct MCP before approval, after registration, and after explicit execution; committed learning and closure receipts match P03 wire semantics, and retry/recovery and cross-owner isolation assertions pass. 32 is the count of PASS markers, not a count of actual Codex calls. Disposition: P06_6C_STAGE3B_SYNTHETIC_PASS. Actual learner-facing Codex confirmation, model turns, desktop/hosted qualification, and cache/trace evidence remain open.


## Stage 4A — actual client continuity probe (pending CI)

Extend the verified synthetic read-back profile with a persistent actual Codex app-server and ephemeral thread held open across approval, registration and explicit execution. Compare its profile, session, learning receipt, closure receipt and item state with the fresh-process reads at each checkpoint. Keep all Stage 3B assertions and the other-owner probe. No model turns, human UI, authentication changes or production use. This is a client continuity probe, not proof that real conversation/model caches are refreshed, nor qualification of a native Codex approval UI. Stage 4B requires an eligible actual learner-facing client and separately established native authority/visibility evidence; no simulated approval is credited as human approval. AC-15 and AC-17 remain open. Continue independent ChatGPT capability work when actual client qualification is blocked.


## Stage 4A — verified actual CLI thread continuity (2026-11-30)

Run [46432242794](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46432242794), exact SHA `d4fd8ad09dcf2c951ae85e9efd96797b47bf55fe`, job 141894756952, profile p066-codex-readback: workflow and job completed successfully. Bounded summary: `p066-codex-readback\t0\t51\t0\t101`; `profile_result\tPASS`. Artifact metadata: 15385178841, validation-46432242794-1, not expired; artifact bytes not independently downloaded. All Stage 3B assertions remain present. The same actual pinned Codex app-server and ephemeral thread sees the exact five scoped reads before approval, after registration and after execution, matching independent fresh-process reads each time. The test additionally retains retry/recovery, canonical history checks and separate synthetic learner isolation. 51 counts PASS markers, not actual Codex requests. Disposition: P06_6C_STAGE4A_SYNTHETIC_PASS. Explicit MCP calls in an app-server thread are not model turns, proof of conversation cache behavior, or evidence of a human-facing Codex UI. The scripted native reference review is not actual client-native authority. No live write, personal data, hosted OAuth, production deployment or AC-15/17 acceptance. Main and P06.5 baseline refs verified unchanged before this documentation update.


## P06.6E / Gemini CLI connection and core read-back

Profile `p066-gemini-readback` adds pinned actual Gemini CLI connection and explicit core transport reads to the existing synthetic Codex/native read-back scenario. No model turns or live account. Pending CI.
