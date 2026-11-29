# Role and privilege matrix

Observed in the genuine Supabase PostgreSQL lab. Queries in [p02_catalog.sql](../../../supabase/tests/p02_catalog.sql) print actual attributes, role memberships, ACLs, owners, column grants, helpers, defaults and policies. Assertions in [p02_rls.sql](../../../supabase/tests/p02_rls.sql) check effective and inherited rights.

| Role | LOGIN / INHERIT / BYPASSRLS | Effective learner access |
| --- | --- | --- |
| `postgres` | Yes / Yes / Yes | Non-superuser operator with CREATEROLE, CREATEDB and REPLICATION. Owns the learner schemas and tables. Sees both learners even under forced RLS. |
| `authenticator` | Yes / No / No | Trusted PostgREST login. Can SET the platform roles `anon`, `authenticated` and `service_role` without inheriting them. No membership in either IELTS role and no direct private schema grants. The credentials are confined to PostgREST. |
| `anon` | No / Yes / No | No learner schema USAGE or CREATE, no private tables, no RPC EXECUTE. |
| `authenticated` | No / Yes / No | API schema USAGE and EXECUTE on two RPCs. No schema CREATE, private table/column grants, private helper access, or membership in either IELTS role. |
| `service_role` | No / Yes / Yes | No private schema USAGE, table grants or API execute in the lab. Bypass remains a privileged platform attribute. The gateway rejects its token class. |
| `ielts_learner_worker` | No / No / No | Dormant P01 internal role. Private USAGE and owner-scoped SELECT except imports, selected INSERT/UPDATE, no ledger UPDATE/DELETE, no schema CREATE. No reachable Tutor credential. |
| `ielts_p02_reader` | No / No / No | Private and Auth schema USAGE. Explicit SELECT columns on profile and event tables, EXECUTE on `auth.uid()` and the invoker receipt helper. No table or sequence writes, table ownership or schema CREATE. Owns only the two API functions. |

`postgres` owns both learner schemas and all 19 learner tables, including the global version catalog. No views or sequences exist there. Supabase owns `auth`. `postgres` retains role administration for its created roles. Those memberships grant neither inheritance nor SET at the end of the P02 migration.

The default PostgreSQL PUBLIC function privilege still applies to future functions unless revoked. Both learner schemas have zero effective PUBLIC EXECUTE on existing functions. Apply explicit revokes while the migration role still owns new functions and within the creation transaction. The scoped checks fail if a third RPC, a bypass role or a PUBLIC callable learner helper appears. Supabase also ships broad default grants for `public`, which is outside the internal Data API allowlist. `auth.uid()` is PUBLIC-executable at the function level. Schema USAGE controls access and the two private roles get explicit grants. The other built-in schemas are platform-managed.

The genuine image's `postgres` cannot grant access to the Auth-owned schema. The original P01 access migration emits privilege warnings. [The lab's platform-owner bootstrap](../../../supabase/p02/auth-grants.sql) supplies narrow USAGE and EXECUTE for the two roles with a local `supabase_admin` invocation. A hosted deployment requires a separately approved and verified mechanism for those grants. [PostgreSQL grants](https://www.postgresql.org/docs/17/ddl-priv.html) · [Role administration](https://www.postgresql.org/docs/17/role-attributes.html) · [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api)
