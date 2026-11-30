# Trusted evidence architecture

P06.3 qualifies three evidence scopes in a disposable lab. An authenticated native learner action supplies provenance. A model can propose an event. The catalog and validator independently establish the scope of what can be verified. The private database stores a reference bound to the exact event. Write permission is a separate decision.

## Existing evidence boundary

| Evidence source | Qualification |
| --- | --- |
| Exact pinned authored vocabulary record and reviewed cloze slot | Independently verifiable lexical identity and objective form for the selected slot |
| Actual submission, teaching acknowledgement or activity from the separate native ingress | Trusted learner-origin provenance. Correctness, mastery, completion and causation need separate evidence. |
| Model-proposed event, grading, cause, mode, turn or scope | Proposal only. A second model opinion leaves the claim in the same category. |
| P03 synthetic fixture grant and P04 operator-inserted proof | Operator-verified synthetic fixture. P03 used an exact save intent and synthetic source/permission checks. P04 also bound the exact event, observation, introduction and assessment flags in its private table. |
| Unverified S04 keys, unresolved lexical sources, inaccessible audio, unsupported scoring and lifecycle decisions | Unavailable or pending at the relevant verification scope |

The P03 fixture can exercise `SESSION_OPENED`, `SESSION_PAUSED`, `SESSION_RESUMED`, `SESSION_CLOSED`, `TRACK_SELECTED`, `UNIT_PROGRESS_UPDATED`, `TOPIC_PROGRESS_UPDATED`, `ATTEMPT_RECORDED`, `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED` and `ERROR_OBSERVED`. P04 adds the three lexical operations under `learning-policy-v1`, including `ITEM_ASSESSED`. Both policies withhold `ERROR_RETESTED`, `CONSENT_CHANGED`, `LEGACY_BASELINE_IMPORTED` and `CORRECTION_APPLIED`. The existing transaction still requires its own operation permission, live Auth session and exact save intent. It reads only the original P04 proof table for P04 events. P06.3's authority writes to a separate schema. [P03 matrix](../../p03/EVENT_PROJECTION_MATRIX.md) · [P04 security report](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md)

## Native ingress and model boundary

The local fixture drives an in-process learner channel with a native GoTrue password-session token and stable client action UUIDs. GoTrue authenticates the bearer. The private database checks the verified Auth session UUID, subject, expiry and exact installation/study session against the restricted database login's scope. The application uses those verified identities and a provisioned timezone, and assigns its own immutable exercise UUID. The source and slot come from a server-owned catalog at the pinned corpus ref.

The learner explicitly opens the interaction before ordinary routing. An authenticated start action selects the reviewed exercise and its mode. It requires an independently validated introduction in a different study session. An actual submission must match the active exercise. Answering and feedback leave the exercise active. Only an authenticated leave action for that exact exercise returns to clear context. Quoted text, model classification, message content and checkpoint data carry no transition authority. Each transition occurs inside the adapter's lock.

During the exercise, the adapter supplies the same captured exercise and turn to the existing R3 router. It delegates feedback through R2's matching-turn rules. Save, pause, end and no-save requests retain the actual action and exact study session in the private adapter. Deferral and leaving the exercise make zero Reader calls. A subsequent actual clear-mode request may start a fresh preview. Auto-save remains a boolean proposal. The adapter exposes fixed routing fields, while raw sources, Reader results, cursors, cache objects and upstream errors stay inside the boundary.

## P06.6 release dependencies

This proof assumes a separate native action channel, one live adapter instance per study interaction and a private model transport. The lab has no hosted endpoint or model-callable issuance. A host that provides only model-generated tool arguments cannot qualify the learner's action, active exercise or transitions. P06.6 must prove identity and resource binding in real clients, native turn/action provenance, presentation and hint visibility, continuity after restart or across clients, and revocation behavior. It must withhold raw Reader and corpus access from the model and prevent direct P06.1/P05 calls with the learner's bearer during protected work. It must verify both MCP wire representations, cached pages, client debug traces and log retention. A client that cannot demonstrate those guarantees must withhold independent assessments.

The lab's PostgreSQL image is pinned to the predecessor's 17.6 combination for compatibility. Current PostgreSQL 17 release notes include later security fixes. Production image and toolchain qualification is a release dependency. [PostgreSQL 17 release notes](https://www.postgresql.org/docs/release/17.12/) · [Supabase session documentation](https://supabase.com/docs/guides/auth/sessions) · [Supabase Data API grants](https://supabase.com/docs/guides/api/securing-your-api) · [Supabase changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)
