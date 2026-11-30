# P06.5 implementation report

## Baseline

P06.5 branches from `948607412498d5336e80d997961287f2a9d61487`, the checked-out and remote `feat/v2-learner-state-p06-4` tip of `khanhpn308/just_ielts_learning`. The P05 checkpoint `59fa5948920dac855f25ff163de3a337e524074b` and main `185a986e9e32a0f418fba2cec89d9c809d511f5a` are ancestors. S1 is a preserved side branch at `6bd75ca0be0f398f164dc611db8d19880ce507e4`. The P00 archive matched SHA-256 `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. All 16 P03 artifact hashes matched the policy freeze manifest.

## Acceptance gates

| Gate | Disposition |
| --- | --- |
| A. Durable registration & chunk coupling | `manifests` and `progress` bind grant UUID, initial checkpoint, chunk order, and per-chunk receipt digest; each chunk couples canonical batch, events, P03/P04 projections, P06.3 bridge, owner revision, and deferred constraints in one transaction. |
| B. Owner lock, scope & consent | Owner profile lock serializes execution, consent updates, stop actions, attestations, and `observe`; live GoTrue/Auth session, installation/resource/client scope, expiry, revocation, consent version, exact digests, and legacy RPC blocking are enforced. |
| C. Fail-closed capture & recovery | `DurableIngress` rejects unpersisted observations (`CAPTURE_NOT_DURABLE`) without advancing interaction state and preserves original identity and clock on exact retry; uncertain commits recover via authoritative read-back and restarted gateways resume or verify from persisted state. |
| D. Conflict, reconciliation & no-save | Revision, checkpoint, and identity conflicts freeze the suffix as `CONFLICT` while keeping committed prefixes intact; explicit `reconcile` retires the suffix and links replacements; `stop` revokes prior grants and reconciles visible receipts. |
| E. Final closure & completion report | Authoritative closure requires an authorized `session_end` manifest, ordered verified predecessors, matching current checkpoint, zero unresolved `observed` or `attestations` rows, and verified read-back before reporting `CLOSED_VERIFIED`. |
| F. Replay, privacy & compatibility | Two isolated clone dump/restore replays match across 16 canonical relations and private operational hashes; service logs omit credentials, tokens, and private canaries; predecessor P01–P06.4 and integrated P03–P05 suites pass with P06.5 migrations installed. |

## Inventory

| Path | Purpose |
| --- | --- |
| `docs/learner-state/p06/p06-5/` | Architecture, execution, recovery, closure, tests, reporting and this checkpoint. |
| `supabase/migrations/20261130034706_p06_5_durable_submission.sql` | Additive, disabled-by-default manifest state, owner-scoped execution and receipt verification. |
| `tutor/p06-5/submission.py` | Trusted local confirmation, serial execution, restart and no-save reconciliation. |
| `supabase/p06-5/auth-lab.sql` | Disposable GoTrue-session read grants. |
| `supabase/p06-5/replay.sql`, `supabase/p06-5/operational-manifest.sql` | Clone reconstruction and operational integrity comparison. |
| `supabase/tests/run-p06-5.sh`, `supabase/tests/p06_5_submission.py` | Repeatable restricted runtime and failure injection. |

## Release dependencies

P06.6 must qualify native confirmation and evidence provenance, cross-client assessment visibility, recovery on genuine client restart, current hosted resource and client binding, revocation and safe traces. Hosted execution and production writes stay disabled. The local lifecycle projector uses the approved synthetic policy. For a stale attested revision, the original observation remains pending until a reviewed evidence and authorization contract can qualify a revised event. P07 owns backup completeness, storage overhead and retention. `P02_1B_BLOCKED`, `S1_BLOCKED`, `WAIT_FOR_UPSTREAM`, AC-11 and AC-15 remain open.

[Transaction evidence and commands](TRANSACTION_SECURITY_AND_FAILURE_TEST_REPORT.md) · [Closure and reconciliation](CONFLICT_AND_CLOSURE_INVARIANTS.md) · [P06.4 requirements](../p06-4/MIXED_POLICY_SUBMISSION_MANIFEST.md#p065-execution-requirements)
