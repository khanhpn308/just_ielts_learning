# Security and concurrency report

## Apply the isolated boundary

Use the pinned P02 images and disposable databases. Keep Auth and REST loopback-only on ephemeral ports. PostgreSQL has no published port. Provision synthetic Auth identities through the existing lab operator workflow. The learner path uses ordinary password-session bearer credentials. PostgREST checks the signature. PostgreSQL checks issuer, audience, role, expiry, owner, active local Auth session and separate operation permission. It denies OAuth client claims on this lab path.

Grant API execution explicitly in the P03 fixture. Keep tables and the projector in private schemas. The API is owned by `ielts_p03_writer` with NOLOGIN, NOINHERIT and NOBYPASSRLS. Use `pg_catalog, pg_temp` as the fixed search path and qualify database objects. Restrict grants to named operations and columns. The writer lacks update/delete on ledger, batch and source records, and the ordinary authenticated role lacks direct table access. P01 personal tables and P03 personal fixture tables use forced RLS. The migration's default state has no learner RPC grant or synthetic deployment policy.

## Verify on PostgreSQL

| Test area | Verified behavior |
| --- | --- |
| Transaction failure | Invalid second event, projector exception and injected deferred-FK exception left no batch, event receipts or revision change. |
| Idempotency | Exact single and ordered multi-event retries retained the original receipt fields. Changed payload, source, observation time, order and cross-batch ID reuse conflicted. A simulated client-side response loss after real commit resolved through targeted receipt lookup. |
| Same owner | Two genuine authenticated requests waited on the same owner row. After release, one committed and the other reported `STALE_REVISION`. The stream retained contiguous revisions. |
| Different owners | Learner B committed while learner A's row remained locked. A reached the lock timeout without mutation and committed later with the same IDs. |
| Authorization | Anonymous, invalid and expired signatures/claims, wrong issuer, foreign Auth installation, inactive or mismatched session, OAuth claim, absent operation permission and attempted identity override were denied. Direct RPCs applied the gate independently of MCP. SQL role checks denied direct writes, DDL and a privilege change. |
| Consent | Missing, revoked, expired and superseded grants failed. An exact retry survived a consent version change only with current receipt-read rights. The draft SRS policy and an erroneously promoted synthetic policy could not authorize a normal write. |
| Evidence and wire | Duplicate JSON keys at root and nested levels, invalid UTF-8, excessive nesting/size, unsupported assessment and unsubstantiated completion failed. No schedule or review state was created. |
| Leak checks | Runtime logs were checked for synthetic tokens, credentials and learner evidence canaries. Source files and test output were scanned separately. |

This is local synthetic security evidence. The loopback RPC checks the body budget after PostgREST receives it. A hosted adapter would also need a pre-parse transport limit, approved consent issuance, resource binding, TLS and rate controls, and distributed authorization-state verification.

[Transaction contract](TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md) · [P02 security evidence](../p02/SECURITY_TEST_REPORT.md) · [P02.1B security evidence](../p02-1/p02-1b/OAUTH_SECURITY_TEST_REPORT.md)
