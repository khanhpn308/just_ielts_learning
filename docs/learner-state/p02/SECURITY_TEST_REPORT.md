# Security test report

Run the full lab with `bash supabase/tests/run-p02.sh --codex`. All data is synthetic. Case names and outcome checks are in [HTTP and client tests](../../../supabase/tests/p02_http.py) and [SQL assertions](../../../supabase/tests/p02_rls.sql). The final run exited 0 with 70 PostgreSQL checks and 95 additional named checks for Auth, HTTP, bindings, pooling, the Codex client and logs. It includes a batch of 24 alternating pool reads. The suite prints named PASS lines only after matching the expected outcome. It records Docker bindings, SQLSTATEs and sanitized results without printing credentials. The catalog and service logs stay under ignored `supabase/p02/.local/`.

| Credential or execution path | Probe | Expected and observed |
| --- | --- | --- |
| No bearer or invalid bearer | Gateway discovery | Missing and malformed bearer return HTTP 401. |
| Lab signer, derived Auth session claims | Expired token, incorrect issuer or audience, administrative role, anonymous flag | Each correctly signed negative fixture returns HTTP 401. |
| Bad signature and modified subject | Signature changed or learner B subject substituted into A's unmodified signature | HTTP 401 in both cases. |
| GoTrue password and refresh credentials | Auth sign-in, incorrect credentials, email/anonymous sign-up, refresh | Separate A and B sign-ins return 200. Bad password returns 400 and sign-up attempts return 422. Refresh returns 200 with the same subject and session. |
| GoTrue user A and B JWTs | Tool inventory, own profile and receipt, read other owner's receipt, nonexistent receipt | Three tools. One bounded profile or receipt. Other and missing both return null. |
| GoTrue user A and B JWTs | Direct private table cross-owner SELECT/INSERT/UPDATE/DELETE and ownership reassignment | Internal PostgREST returns 406 for the disallowed schema. Gateway offers no write or private table route. |
| GoTrue user A and B JWTs | Attempt to alter/delete the ledger, execute SQL or DDL, set role or claim GUC, call unauthorized function | Gateway returns JSON-RPC -32602 on unknown tools. Internal unknown RPC returns 404. SQL-level ACL tests report 42501 on disallowed operations. |
| User A JWT and refreshed metadata | Forge `learner_id` in the request, update editable metadata with B's ID and `service_role`, send forged identity/role headers to PostgREST | Request field rejected with -32602. Refreshed owner remains A. Internal cross-owner reads with forged headers return null. |
| A and B JWTs, one connection in PostgREST pool | Alternate own and foreign receipts across requests | 24 reads return exclusively the corresponding own receipt or null. |
| User A JWT | SQL-looking string in UUID field, missing required input, malformed and duplicate-key JSON, oversized body, cross-origin call | Input treated as data and rejected with -32602 or HTTP 400. Oversize returns 413 and disallowed origin 403. |
| User A logged out, user B active | Check A's pre-expiry access, revoked refresh, and continued B access | GoTrue revokes A's refresh session. The gateway returns HTTP 401 for A's already-issued token before expiry. B still reads their profile. Direct PostgREST session revocation was outside this guarantee. It stays internal. |
| Operator using genuine PostgreSQL | Check ACLs, memberships, profile/ledger policies and worker's owner filter | Observer sees both owners. Worker checks cover both `USING` and `WITH CHECK`. Reader and worker cannot edit or delete the ledger. See [RLS results](RLS_VALIDATION_REPORT.md). |
| Codex CLI with learner A JWT | Actual MCP inventory and calls, including cross-owner and denied admin action | Discovers three tools. Reads A's profile and receipt. Foreign receipt is null. Administrative tool call denied. |
| Operator log scan and client response assertions | Look for issued tokens, synthetic passwords, subject IDs, emails and private payload canary | Tested strings absent from gateway responses and configured container logs. Auth returns tokens at its intended login endpoint. Test process and Docker host remain trusted. |

## Security advisor equivalents and findings

The isolated Compose database does not register with the CLI stack manager. P02 uses catalog queries and assertions against that database in place of the hosted Advisor service or linked CLI calls. The assertions cover forced RLS, exposed schema contents and function grants, role escalation, effective table/column grants, invoker and definer ownership, fixed search paths and the absence of views and sequences in the learner schemas.

| Finding | Disposition |
| --- | --- |
| `postgres` has BYPASSRLS and elevated role administration. `service_role` also bypasses RLS. Authenticator can enter platform roles as designed. | Credentials remain in the management and trusted platform services. Learners use only a verified Auth bearer. Neither learner role can inherit or SET an internal or administrative role. |
| Auth-owned schema grants from the P01 migration role produced warnings without the intended USAGE. | Apply the scoped [platform-owner bootstrap](../../../supabase/p02/auth-grants.sql) in the lab. Review the hosted grant path separately. |
| Changing function owner requires SET permission. Post-transfer grants by the old owner do not apply. | Grant and revoke function ACLs while the migration owner owns them. Temporarily grant SET with inheritance off for transfer, then disable SET. Verify final ACL and membership. |
| Future PostgreSQL functions default to PUBLIC EXECUTE and the Supabase platform supplies broad defaults in `public`. | Only the reviewed RPC schema is exposed. Current learner functions pass PUBLIC ACL assertions. Apply explicit transactional revokes and rerun checks on any later migration. |
| PostgreSQL reports `policy_versions` without RLS. | Deliberate global draft metadata without learner information. It is private and learner client roles have no table access. |
| Local services use loopback HTTP and an internal Compose bridge. | Restrict this prototype to synthetic local use. Hosted TLS, rate limits, signing-key policy and hosted security findings remain deployment gates. |
