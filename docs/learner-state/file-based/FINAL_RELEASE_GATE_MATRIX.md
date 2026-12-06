# FINAL_RELEASE_GATE_MATRIX — JUST IELTS (File-Based Persistence)

- **Generated:** 2026-12-06T17:24+07:00
- **Final Frozen Development Runtime Candidate:** `khanhpn308/just_ielts_learning` @ `feat/file-based-persistence` (`89307c8dfef88e3dce23ae503a6a754212ca3a6a` runtime; documentation commit follows)
- **Synced Synthetic Qualification Runtime:** `khanhpn308/ielts-file-final-qualification` @ `main` (`a45d2c4db1b5f7e4b70d416adbef4266aec3e534`)
- **Synthetic `learning-content`:** `60c562fd852214c3af42808ba1151364eaa44494`
- **Synthetic `learning-state`:** `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` (Revision 7, Sequence 24, Active `null`)

---

## Release Gate Matrix (G03)

| Gate | Requirement Summary | Candidate Commit / Runtime | Actual Evidence | Status | Remaining Limitation / Blocker | Owner Decision Needed |
|---|---|---|---|---|---|---|
| **FA-01 Runtime Integration** | Source parity, date rollover, full regression incl. F10 baseline | Dev `89307c8d` / Syn `a45d2c4d` | Byte-identical `agent-runtime/` & `file_learning/`; Dev CI `47637601619` `SUCCESS`; 106/106 local tests PASS (incl. F10 archive `947c9a56...`); rollover optimized 8.15× | **`PASS`** | None for runtime integration. | None |
| **FA-02 Scheduled Maintenance** | 00:15 local decay, catch-up, consent, CAS, no scheduled sync | Dev `89307c8d` / Syn `a45d2c4d` | FA02 `47049045500` PASS; D04 longitudinal decay PASS; **6 actual native `schedule` runs now observed** (`47178226085`, `47450526089`, `47581421400`, `47303967663`, `47450414775`, `47581418160`, incl. real decay commits `833bb8c` & `9320cd0`); maintenance batch optimized 7.52× | **`PASS_SCOPED`** *(delivery blocker `WAIVED_BY_OWNER`)* | GitHub Actions cron exhibits multi-hour delivery jitter (handled by catch-up). | Waiver already recorded in `FINAL_QUALIFICATION_SCOPE.md`. |
| **FA-03 Skills & Assessment** | Exact prompt routing, answer-key isolation, score provenance, score pagination | Dev `89307c8d` / Syn `a45d2c4d` | `test_fa03.py`, `test_q02_qualification.py`, hosted Issues #9/#12/#18/#19 (Reading qualitative partial scope, Writing qualitative + official 7.0, Speaking text-only qualitative, paginated `score_page`) | **`PASS_SCOPED`** | Listening audio `DEFERRED_OUT_OF_SCOPE`; no verified objective Reading/Listening keys in current content corpus; live multi-turn ChatGPT grading trace not executed in terminal. | Listening audio deferral already recorded. |
| **FA-04 Content Synchronization** | Explicit-only sync, allowlist, hash verification, identity protection, CAS | Dev `89307c8d` / Syn `a45d2c4d` | FA04 `47088257797` (560 identity files, 10/10 IDs), `test_fa04_identity.py`, SY-03, hosted Issue #20 `sync_preview` (`PREVIEW/VERIFIED`) | **`PASS_SCOPED`** | Cross-repo content-write sync intentionally not executed to preserve pinned synthetic content. | None |
| **FA-05 Security, Erasure & Recovery** | SE-07 receipt, Q03, Q04 and native recovery | Dev `89307c8d` / Syn `a45d2c4d` | Historical private synthetic receipts, owner-authenticated export, scoped erasure and retry/replay evidence remain valid for the private candidate only | **`PASS_SCOPED` (Private Candidate)** | Public template/fork model requires new fork-aware authorization, automatic fork bootstrap, template immutability and cross-fork isolation qualification. BR-135 provider purge limits and backup/rulesets waivers unchanged. | Pass public synthetic template/fork acceptance. |
| **FA-06 Release Qualification** | Frozen candidate, 147-BR traceability, final regression, gate review | Dev `89307c8d` / Syn `a45d2c4d` | 147/147 BRs traced (99 PASS, 40 PASS_SCOPED, 5 PARTIAL, 3 WAIVED_BY_OWNER, 0 FAIL/BLOCKED/NOT_TESTED); 106/106 tests PASS; protected refs intact | **`PASS_SCOPED`** | 5 PARTIAL BRs (`BR-119`, `121`, `135`, `136`, `138`) + ChatGPT Web multi-turn pilot observation. | Owner GO/NO-GO decision for Personal Pilot. |
| **Q01 Native Integration** | Native Issue, comment retry, branch fallback, replay suppression on writes | Syn `5f73f597` & `a45d2c4d` | Issues #1–#6 (read-only) + Issues #7–#23 (writes + reads + staged native comment write retry #10 + staged native branch write fallback #12 + write replay suppression `47636582292`) | **`PASS_SCOPED`** | Recovery tests used deterministic staged trigger suppression rather than natural GitHub outage. | None |
| **Q02 Tutor & Assessment** | BR-085, 104, 105, 117, 118, 125 + live Tutor integration | Dev `89307c8d` / Syn `a45d2c4d` | BR-104/105/117/125 proven natively on hosted Issues #9/#10/#12/#18/#19; BR-118 proven on real-GitHub multi-week fixture `qualification/d04-longitudinal-20261206`; BR-085 Writing/Speaking/Reading + curriculum relevance verified; Q02 independent read-only ChatGPT Web smoke retained | **`PASS_SCOPED`** | BR-085 empirical real-IELTS frequency unavailable without external corpus; live ChatGPT Web multi-turn write/adaptive sessions not executable from terminal; Listening audio `DEFERRED_OUT_OF_SCOPE`. | Accept scoped Q02 limits for Personal Pilot. |
| **Q03 Security (Template/Fork)** | Template has no learner-state; each direct public fork has owner-only write and isolated learner-state | No public template/fork evidence yet | Existing private candidate only; public fork acceptance has not been executed | **`NOT_QUALIFIED`** | Current worker rejects forks and requires private visibility; first-use bootstrap, parent-template binding, dynamic workflow and cross-fork isolation remain unimplemented. | Complete public synthetic template/fork qualification. |
| **Q04 Backup / Erasure** | Owner export, scoped erasure, recovery (backup waived) | Dev `89307c8d` / Syn `a45d2c4d` | Backup/encryption/retention `WAIVED_BY_OWNER`; owner-authenticated `export.py` PASS across all 3 scopes (`0o600`); offline erasure dependency fail-closed + leaf erasure preserving unrelated data PASS | **`PASS_SCOPED`** *(backup `WAIVED_BY_OWNER`)* | `provider_erasure=false` (GitHub unreachable objects/Issues/clones not purged). | Backup waiver already recorded. |
| **Q05 Hosted Performance** | Benchmarks, latency decomposition, profiling, optimization | Dev `89307c8d` / Syn `a45d2c4d` | Local Small/Medium/Design BEFORE vs AFTER (rollover **8.15×**, maint **7.52×**, warm due **2.90×**, exact **1.87–4.49×**, `git cat-file --batch` **8.27×**); Hosted BEFORE vs AFTER reads (worker **3.30s→2.41s**, E2E **26s→18s**); Hosted writes E2E p50 **22.0s**, p95 **31.25s**, 0% errors | **`PASS_SCOPED`** *(thresholds `PROPOSED_NOT_APPROVED`)* | No pre-approved numeric thresholds in frozen BRs; target-size (30k/100k) measured locally rather than on live 30k hosted repo; ChatGPT Web model latency unavailable; `_report` scans full ledger. | Owner accepts proposed latency budgets for Personal Pilot. |
| **Q06 Cutover Decision** | One clean public template; each learner forks to create their own production store | `F12_PRODUCTION_CUTOVER_PLAN.md` + `PUBLIC_TEMPLATE_FORK_CONTRACT.md` | Architecture documented; template not created; public synthetic template/fork acceptance not run; no real learner data used | **`BLOCKED_PENDING_TEMPLATE_FORK_QUALIFICATION`** | Fork-aware worker/workflow, first-use initialization, template immutability, owner-only write and cross-fork isolation are not yet implemented or hosted-tested. | Complete public synthetic acceptance, then obtain explicit F12 GO. |


---

## Public Owner-Only Write Amendment (2026-12-06 ICT)

The owner has accepted a **Public** learner-state repository and requires that only the owner can authorize progress changes. This supersedes the prior unresolved public-visibility preference for the future production target, but it does not change the scope or results of the existing private synthetic qualification.

The private candidate's Q03 evidence remains valid only for that private installation. Public mode is **NOT QUALIFIED** because the frozen candidate still requires `private=true` in the worker, installer and workflow. A separate public synthetic repository with synthetic-only data must pass the owner-only write acceptance suite before F12.

Required public-mode acceptance:
- public non-fork repository, correct owner and installation binding;
- only owner human write/admin access and no unauthorized write-enabled app/key;
- workflow job gates for owner-authored Issues, owner retry comments and owner-created request branches;
- worker-level owner login/ID and author-association validation;
- non-owner events rejected before any learner-state mutation;
- no privileged pull-request or fork execution path;
- successful owner-approved save, CAS, single publication, SE-07 receipt and recovery;
- unchanged learner-state SHA after every unauthorized attempt.

**Q06 remains blocked pending public-variant qualification.** The owner’s acceptance of public visibility is not F12 GO. No production repository creation, production data write or Project instruction switch has occurred.


---

## Public Template / Per-Learner Fork Gate Amendment (2026-12-06 ICT)

The target is one public template with no learner progress, no `learning-state` branch, no per-install IDs and no learner request data. Each learner's direct public fork is their production installation. First-use initialization must create fork-specific `learning-content` and empty `learning-state` branches only inside that fork.

The current frozen candidate is private-only and rejects forks. The template/fork architecture is therefore **NOT QUALIFIED**. Q03 and Q06 remain blocked until the fork-aware worker/workflow, automatic first-use bootstrap, template immutability, public owner-only-write checks, cross-fork isolation, save/receipt/recovery and content-sync isolation all pass on a disposable public synthetic template/fork pair.

GitHub Actions must be enabled once by each fork owner. Public fork data is publicly readable. No production template or learner fork has been created by this documentation update.
