# P06.4 implementation report

The checked-out and remote P06.3 tip was `4cab1f5994dd525b22e14763b22cc1487abc9499`. Its parent was P06.2 R3 `6d94fba4447b42eda8d2b9a782525a875258db16`. P05 `59fa5948920dac855f25ff163de3a337e524074b` and stable main `185a986e9e32a0f418fba2cec89d9c809d511f5a` are ancestors. GitHub still reported the supplied main and S1 tips. S1 `6bd75ca0be0f398f164dc611db8d19880ce507e4` is a preserved side branch with merge base `484b433da7573a48b4d7cac3bb276549fc2a66d2`. All 16 historical P03 artifact hashes and P00 archive SHA-256 `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e` matched.

The implementation leaves the active Tutor, canonical corpus, earlier migrations and checkpoints unchanged. The local authority issues revocable authorizations to prepare exact proposals. Production grant issuance, canonical P06.4 writes, ordinary `CONSENT_CHANGED`, hosted OAuth and Tutor cutover remain disabled. A homogeneous proposal reaches the guarded submission decision and stays pending. A mixed or oversized proposal stays pending as an ordered manifest. P06.5 owns execution, mandatory projections, durable receipt coupling, recovery and final closure. P06.6 owns hosted client provenance and confirmation qualification.

| Gate | Local disposition |
| --- | --- |
| A | A genuine authenticated learner action and independent final confirmation bind the proposal. A model provides no authorization. |
| B | Manual stays open, an explicit end forms the exact lifecycle proposal, and Auto-save uses an independent versioned opt-in. |
| C | Grant checks enforce scope, exact documents, policy, revisions, lifetime and revocation under the profile lock. |
| D | Chunk planning preserves immutable identities, original observed time, policy runs, dependency order and bounds. |
| E | The historical writer refuses new batches for enrolled owners. The private boundary keeps all canonical execution pending. |
| F | End without save stops locally, reports the stored state, and preserves previously committed records. |
| G | Historical submission, replay and retrieval remain separately exercised. |

## Artifact inventory

Paths are relative to the repository root.

| Path | Purpose |
| --- | --- |
| `docs/learner-state/p06/p06-4/TRUSTED_SAVE_AUTHORIZATION_DESIGN.md` | Existing authorization audit, grant and runtime boundaries |
| `docs/learner-state/p06/p06-4/CONSENT_AND_CONFIRMATION_CONTRACT.md` | Learner actions, consent settings and confirmation |
| `docs/learner-state/p06/p06-4/SESSION_END_PLANNING_CONTRACT.md` | D14 selection and bounded lifecycle proposal |
| `docs/learner-state/p06/p06-4/MIXED_POLICY_SUBMISSION_MANIFEST.md` | Chunk and identity rules with P06.5 handoff |
| `docs/learner-state/p06/p06-4/CONSENT_SECURITY_AND_TEST_REPORT.md` | Reproduction, security review and test results |
| `docs/learner-state/p06/p06-4/P06_4_IMPLEMENTATION_REPORT.md` | Baseline, acceptance gates and inventory |
| `docs/learner-state/p06/p06-4/schemas/v1/authorization.schema.json` | Grant, action, confirmation and manifest schema |
| `docs/learner-state/p06/p06-4/fixtures/planning.json` | Validation fixtures for oversized, mixed and unsupported plans |
| `supabase/migrations/20261130025051_p06_4_save_authorization.sql` | Additive authorization, owner lock and direct historical RPC barrier |
| `supabase/p06-4/auth-lab.sql` | Narrow disposable native Auth-session privilege |
| `supabase/tests/p06_4_consent.py` | Restricted authorization, policy, planning and isolation tests |
| `supabase/tests/run-p06-4.sh` | Repeatable isolated runtime and scoped service-log validation |
| `tutor/p06-4/consent.py` | Native intent, confirmation, settings and session selection |
| `tutor/p06-4/planning.py` | Deterministic immutable plan builder |

`P02_1B_BLOCKED`, `S1_BLOCKED`, `WAIT_FOR_UPSTREAM`, AC-11, AC-15 and the P07 capacity and recovery dependency remain open.

[Test report](CONSENT_SECURITY_AND_TEST_REPORT.md) · [P06.5 execution requirements](MIXED_POLICY_SUBMISSION_MANIFEST.md#p065-execution-requirements)
