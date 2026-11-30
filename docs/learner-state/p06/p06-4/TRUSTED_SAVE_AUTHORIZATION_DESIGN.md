# Trusted save authorization

P06.4 qualifies a private local preparation grant under `learning-policy-v1`. The grant binds the complete plan. The local submission check validates it under the owner lock and returns a pending disposition. Canonical event submission for enrolled learners requires P06.5.

## Existing authorization

| Path | Authority and behavior |
| --- | --- |
| P03 fixture writer | Verifies the native Auth issuer, subject, expiry and live session. For a new batch it locks the owner profile and requires a current synthetic permission and an exact, expiring and revocable fixture intent. Existing batches can return exact receipts with current receipt-read rights. |
| P04 projector | Dispatches by the original policy. The lexical projector requires a separate operator-supplied proof of the exact event, including the introduction or assessment dependencies. It validates time and session status before updating vocabulary state and history. |
| P06.3 evidence | Uses a restricted native interaction and a pinned verifier. The append-only reference binds the owner, installation, Auth and study sessions, exact event, original time, source and evidence digests. It carries no save authority. |
| P06.4 preparation | A separate native action and confirmation bind the exact verified proposal under the owner lock. The legacy fixture RPC cannot insert a submission batch for an enrolled learner. The original receipt path still works and non-enrolled fixture owners retain the historical writer. |

[P03 transaction](../../p03/TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md) · [P04 transaction and replay](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md) · [P06.3 evidence](../p06-3/OBSERVATION_AND_ATTESTATION_CONTRACT.md)

The P04 projector consumes the operator proof table. P06.3 writes a different private attestation format. The historical event constructor always stamps explicit consent, and historical replay rejects standing-consent events. P06.5 needs a reviewed bridge for those differences before canonical writes can use this boundary.

## Grant contract

The [private v1 schema](schemas/v1/authorization.schema.json) defines the context, action, confirmation, manifest and grant. Grant storage contains the verified learner, installation, resource, client and native Auth session, plus the exact plan, selected study session, expected initial owner and session revisions or expected absence, lifecycle operation, policy, consent basis and version, immutable evidence references and authorization timestamps. A later check requires a live scoped credential, a matching manifest digest and exactly one stored document. A change to the plan, operation, source, payload, order or revision needs new validation and a fresh authenticated action and confirmation. The grant excludes imports, compensating corrections, deletion and administration.

Validate bearer identity at GoTrue, then independently check the live Auth session after acquiring the same profile lock used by P03/P04. A database login is provisioned to an enrollment and an exact resource and client. Save and settings logins are distinct. They have no direct table access. Only the trusted service uses these credentials, which can assert a successful native verification within their provisioned scope. SQL never treats a model, a client-supplied owner UUID, an OAuth bearer by itself or a historical fixture approval as this authority.

The migration adds a restrictive policy on the historical writer's batch insert. The enrollment change serializes on the owner profile and the legacy check reads current state under the already-held lock. Historical exact receipt retries reach no insertion. The historical RPC and preparation authority use Read Committed ordering. The guarded insertion fails at other isolation levels. The migration creates NOLOGIN roles and empty tables. The disposable lab supplies restricted logins and the Auth column and row grants separately. The private schema stays outside exposed REST profiles.

Operational proposal for review. Grants expire after five minutes or at the bearer expiry, whichever comes first. The lab deletes its isolated volume at teardown. A future deployment should start with a proposed 30-day retention for non-executable grant metadata, subject to privacy review, disposition/recovery needs and P07. Retention for execution and receipt state must cover the reviewed recovery window. The timing choices are operational settings outside D06. No hosted TTL, retention job, or production grant issuer is enabled.

[Supabase session verification](https://supabase.com/docs/guides/auth/sessions) · [Supabase API privileges](https://supabase.com/docs/guides/api/securing-your-api) · [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) · [PostgreSQL row locks](https://www.postgresql.org/docs/current/explicit-locking.html) · [PostgreSQL definer permissions](https://www.postgresql.org/docs/current/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY)
