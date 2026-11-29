# RLS validation report

The lab contains one synthetic row per owner in all 18 personal tables. All personal tables have RLS enabled and forced. The global `policy_versions` table has no learner identity and is outside the RLS assertion. It is accessible internally to the P01 worker only among the listed non-administrative roles.

| Execution path | Expected and observed |
| --- | --- |
| Local operator | Both owners are visible under `postgres` privileges. |
| `anon`, `authenticated`, `service_role` | No direct private reads. `anon` cannot execute the API. Private schema and helper ACLs deny direct learner access. |
| Learners A and B with genuine JWTs | Both read their own profile and receipt. The other owner's receipt has the same null response as a missing receipt. The internal PostgREST API exposes only the RPC schema. |
| `ielts_p02_reader` | No identity produces zero rows. The two selected policies use `learner_id = auth.uid()` under the non-bypassing role. Column ACLs deny raw ledger payload. INSERT, ledger UPDATE/DELETE and DDL fail with SQLSTATE 42501. |
| Dormant `ielts_learner_worker` with role simulation in genuine Postgres | Separate A and B checks return exactly one owned row per table. Normal import ACL denies even own reads. A rollback-only temporary SELECT grant shows the import policy separately filters each owner. |
| Dormant worker write policy | Cross-owner INSERT and ownership reassignment fail `WITH CHECK` with SQLSTATE 42501. Cross-owner UPDATE affects zero rows because of `USING`. Own UPDATE affects one row. DELETE and ledger rewrite fail at the ACL. |

The SQL fixture confirms extra defense under real database role attributes using trusted test-only claims. Actual client authorization is exercised separately through GoTrue and PostgREST. `auth.uid()` derives its subject from API-managed transaction context. Production clients must have no access to the underlying login, arbitrary SQL, role selection, or claim-setting GUCs.

The two definer RPCs use fixed `search_path=pg_catalog`, qualified references, and a function owner with limited SELECT over those same RLS tables. Their API authorization requires explicit EXECUTE. The SQL profile predicate and invoker receipt helper both require the verified subject to match the row owner. A non-bypassing owner prevents the wrapper from escaping RLS. The private helpers are invokers, and catalog inspection confirmed no learner views. [PostgreSQL RLS](https://www.postgresql.org/docs/17/ddl-rowsecurity.html) · [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)
