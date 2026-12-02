# Cloud durable save engineering checkpoint

The Cloud continuation candidate is on `feat/cloud-durable-save-e2e`, based on integration commit `38cd1c6cb7975e15454ace50d112c9fb2b940984`. The accepted read branch still points to `3c0bdf7d911a59dccedd388e7338aaaa3a00f66c`. Follow the [deployment runbook](DSE_DEPLOYMENT.md) for the isolated candidate.

## Hosted evidence

- Supabase reported learner revision 2, exactly two events, one active learning session at session revision 1, and the previously committed opening and introduction in order. Both activity rows were accounted for, with zero unresolved activity fences. The enrollment and immutable source matched, and direct and synthetic P03 writes were disabled.
- The hosted runtime catalog audit returned `PASS_CATALOG_ONLY` for all four ingress/save login and group roles. It verified role attributes, membership, function ACLs and absence of direct relation access.
- The hosted P064 and P065 bodies matched the A07 fingerprints in the continuation rehearsal. The existing RLS operator insert policy was scoped to revision 0.
- The Supabase SQL connector ran the exact [rollback-only continuation policy rehearsal](../pilot/chatgpt-issuer/r04-hosted-continuation-policy.sql) and returned `DSE_CONTINUATION_POLICY_REHEARSED`. A separate query found the new policy absent, revision 2 and two events, with one existing manifest and three existing approval rows. This verifies transaction compatibility and rollback on the actual database.
- The accepted authenticated ChatGPT read test remains the one recorded in [the live read checkpoint](CHECKPOINT_2026-12-02.md). The current IELTS Cloud connector returned `oauth_refresh_token_missing` and requires reauthentication before another authenticated read. Render reports the original deployment `dep-dc7fp6mtlv9c73fjcso0` live at the accepted commit. Its HTTPS health, two-tool discovery and unauthenticated denial passed a fresh smoke test. No changes were made to this service.

- My Workspace contains a separate Singapore Free Docker service, `just-ielts-dse-candidate`, with auto-deploy off. Render deployment `dep-dc7mpb95efls73dup8t0` is live at `1f969608ceb47a20b5da411d9dd03cca313ea892`, which contains the CI-tested implementation plus documentation. The candidate reported healthy with both learner paths disabled and returned HTTP 503 for MCP discovery. Its initial deploy has no Supabase or OAuth credentials. [Candidate service](https://dashboard.render.com/web/srv-dc7mpb15efls73dup6dg)

## Stage acceptance

| Stage | Implemented | Test and qualification status |
| --- | --- | --- |
| DSE-02 | Issuer calls the private preflight before issuing a pilot review link. The child checks the borrowed Supabase session, TLS and role identity, exact ingress context and P064 snapshot, and data-free enrollment denials. | Unit and container checks. Restricted login and TLS through the candidate hosting service await a real authenticated request. |
| DSE-03 | Prepare one revision-2 re-encounter of the pinned authored item, linked to the actual committed introduction. Bind the proposal to the existing active session, stable attestation and activity state. | Disposable PostgreSQL builds the proposal on the recovered A07 history. Hosted baseline verified. No hosted continuation proposal has been prepared. |
| DSE-04 | A private operator terminal reviews the exact candidate and authenticates as the existing insert-only role. P065 claims the authorized revision, scope, body and live approval atomically with registration. | Hosted owner policy rehearsal and rollback verified. Actual hosted operator login and independent decision remain external. |
| DSE-05 | Use exact registration and P065 execution, reconcile by manifest ID and digest, and require the matching P05 event receipt. | Disposable tests cover the revision 2 to 3 commit, loss of an execution response, restart lookup and repeat receipt. A fresh native Auth session can verify a committed save. |
| DSE-06 | Candidate MCP exposes only `open_pilot_save` and `get_pilot_save_status` in addition to the two accepted reads. The learner reauthenticates in the private browser and an independent operator supplies the approval. | Candidate transport tests and disabled hosted startup passed. Real Project OAuth, review, save and P05 readback require interactive qualification. |
| DSE-07 | Acceptance and stop/recovery procedures are in the runbook. | Live acceptance remains open. The pilot has no continuation event. |

## Candidate CI

Tested implementation commit `5657ee9b8c3079c41e5de02708ddb9dd4a817c27`.

- The locked container built successfully. It ran the MCP authorization, private browser, preflight, pinned-catalog and dependency tests, then passed disabled HTTP startup and non-root checks. [GitHub Actions 46782063560](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46782063560)

- The disposable P06.6 regression passed 55 unit tests and 155 runtime checks. The added fixture used the restricted operator role and exact continuation insert policy. It verified decline with unchanged revision, denial before approval, substitution rejection, one commit at revision 3, exact P05 receipt recovery after response loss, no duplicate events and rejection of a separately approved stale revision-2 request. Existing native lifecycle, mixed replay and read regressions also passed. [GitHub Actions 46782064302](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46782064302)

## Prior evidence verified

- The DSE-02 container run completed successfully at `e43505637c4de64c6595f95d05687e0ff0336bf4`. [GitHub Actions 46702733203](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46702733203)
- The prior P06.6 integrated A07 recovery run completed successfully at `52a725d388895c9fa320b01f3925ee4133124`. [GitHub Actions 46678749047](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46678749047)

## Remaining external gates

1. Privately provision the existing candidate with the restricted OAuth storage, ingress and save connections, CA file, exact OAuth callback and publishable key.
2. Private rotation of the exposed synthetic password, revocation of affected native sessions and OAuth grants, and interactive reauthentication of the isolated ChatGPT Project with the candidate.
3. After live native preflight passes, install the exact rehearsed owner policy and use the separately authenticated operator credential to review and approve the real frozen request. No real human consent was supplied during implementation.
4. The actual Project save, matching P05 receipt at revision 3, duplicate prevention, decline, expired or revoked credential denial, hosted interruption/restart recovery and new-chat progress/read regression. Keep the accepted live deployment until those checks pass.

The capture reservation blocks a second attempt if a worker stops before storing the exact proposal. This preserves unresolved activity for operator investigation. The implementation supports restart recovery once it has the archived request and supports a fresh authorized grant for committed readback. A fresh native Auth session cannot resume uncommitted continuation work.
