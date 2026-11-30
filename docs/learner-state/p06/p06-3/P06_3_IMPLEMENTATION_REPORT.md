# P06.3 implementation report

## Verified baseline

Local HEAD and remote `feat/v2-learner-state-p06-2` resolved to reviewed R3 `6d94fba4447b42eda8d2b9a782525a875258db16`. R3's committed implementation and challenge reports record the pedagogical boundary and all six predecessor gates. The fresh local deterministic and live commands verified the selected baseline before branch creation. Git confirmed P05 `59fa5948920dac855f25ff163de3a337e524074b` and stable main `185a986e9e32a0f418fba2cec89d9c809d511f5a` in the ancestry. Remote main and the preserved S1 side branch `6bd75ca0be0f398f164dc611db8d19880ce507e4` matched their recorded values. All 16 historical P03 hashes matched. The P00 archive SHA-256 matched `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. [R3 implementation review](../p06-2/P06_2_IMPLEMENTATION_REPORT.md#r3-acceptance-gates) · [Historical manifest](../../p03-1/P03_1_POLICY_FREEZE_REPORT.md#committed-p03-manifest)

## Scope and gate evidence

| Gate | Verification |
| --- | --- |
| A. Actual provenance | Native learner/Auth channel supplies scoped actions and maintains the current exercise. Model proposals carry no transition authority or response content. |
| B. Lexical identity | Lab qualification is restricted to one pinned authored vocabulary identity and linked reviewed activity. CPython 3.12 P04 normalization and exact metadata checks apply. |
| C. Assessment | Recalled, assisted and failed require a supported actual response and objective evidence. Productive use, ambiguous response forms, IELTS grades and error resolution stay pending. |
| D. Stable observation | Original action time, one observation and exercise binding, append-only private evidence, exact retries and cross-owner denial. |
| E. Least privilege | Dedicated private functions, forced RLS, restricted credentials, disabled default, and a live denial from the existing write RPC without save intent. |
| F. Compatibility | Additive private schema. Compare historical P03 hashes, unchanged prior migrations and canonical corpus, and compare all 18 learning relations across the P06.3 run. Exercise P03–P06.2 predecessor correctness. |

P06.3's exact-event evidence may enter a proposed P06.4 save plan only under the private verification and reconciliation contract. Standing consent, canonical writes, lifecycle closure, verified accuracy and retention remain gated. P06.6 owns client visibility and production trusted ingress qualification. `P02_1B_BLOCKED`, `S1_BLOCKED`, `WAIT_FOR_UPSTREAM`, AC-11, AC-15 and P07 storage and backup dependencies remain open. [P06.4 contract](OBSERVATION_AND_ATTESTATION_CONTRACT.md#p064-handoff) · [P06.6 dependencies](TRUSTED_EVIDENCE_ARCHITECTURE.md#p066-release-dependencies)

## Exact artifact inventory

| Path | Purpose |
| --- | --- |
| `docs/learner-state/p06/p06-3/TRUSTED_EVIDENCE_ARCHITECTURE.md` | Trust model, audit and deployment boundary |
| `docs/learner-state/p06/p06-3/OBSERVATION_AND_ATTESTATION_CONTRACT.md` | Versioned binding and P06.4 prerequisites |
| `docs/learner-state/p06/p06-3/LEXICAL_AND_ASSESSMENT_VALIDATION.md` | Pinned sources, eligible claims and limitations |
| `docs/learner-state/p06/p06-3/EVIDENCE_IDENTITY_AND_DEDUPLICATION.md` | Identity, retries, replay and retention |
| `docs/learner-state/p06/p06-3/EVIDENCE_SECURITY_AND_TEST_REPORT.md` | Commands and verification results |
| `docs/learner-state/p06/p06-3/P06_3_IMPLEMENTATION_REPORT.md` | Baseline, scope, gates and artifact inventory |
| `docs/learner-state/p06/p06-3/schemas/v1/evidence.schema.json` | Draft 2020-12 contracts reusing the P01 event schema |
| `supabase/migrations/20261130020501_p06_3_evidence.sql` | Disabled private authority, exact binding, restricted grants and RLS |
| `supabase/p06-3/auth-lab.sql` | Disposable Auth session policy and column grant |
| `supabase/tests/p06_3_evidence.py` | Positive, negative, retry and privacy checks over real restricted paths |
| `supabase/tests/run-p06-3.sh` | Isolated PostgreSQL, GoTrue and PostgREST runner |
| `tutor/p06-3/evidence.py` | Pinned catalog, exact proposal validation and pending outcomes |
| `tutor/p06-3/ingress.py` | Native learner action capture and R3 adapter |
