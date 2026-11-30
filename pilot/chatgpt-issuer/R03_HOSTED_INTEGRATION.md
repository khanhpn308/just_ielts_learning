# R03 — hosted learner-state integration

## R03.1: inert baseline installed (owner-approved pilot only)

Source checkpoint: 7c4a35f83c5f5035e5a58827b5bdb6a538d307c3. On 2026-11-30 the connected Supabase management tool verified the isolated Free Singapore project just-ielts-pilot (PostgreSQL 17.12), no Auth users, application schemas or roles, and no migration history. The operator applied the six canonical migrations, unmodified and in repository order, with empty-pilot and inert-state guard assertions in a single managed migration:

- 20261129023954_p01_learner_state.sql
- 20261129023956_p01_learner_access.sql
- 20261129032900_p02_restricted_runtime.sql
- 20261129092921_p03_progress_engine.sql
- 20261129111842_p04_srs.sql
- 20261129131702_p05_retrieval.sql

Hosted management migration version 20261130160342 / r03_p01_p05_inert_baseline. The canonical repository migration files were not edited. Do not run supabase db push or repair migration history blindly: the hosted aggregate migration history must be reconciled with the individual source versions before later CLI deployment. No P06 migrations applied.

Verified via separate SQL queries: 19 canonical tables, 18/18 owner tables have enabled and forced RLS (policy_versions is global policy metadata); 0 Auth users, profiles, events, P05 installations and read permits; authenticated cannot execute retrieve_v1 or submit_learning_events. All four IELTS roles are NOLOGIN and NOBYPASSRLS. No actual learner data, privileged app key or remote learner operation enabled. The other Supabase project was not changed.

## R03.2: hosted identity and authorization gate BLOCKED

The existing P05 contract requires a real Supabase password session (issuer, audience, role, sub, expiry, session_id, active auth.sessions row, and no OAuth client_id), as well as operator read permission and owner RLS. The independent issuer's ChatGPT opaque access token is not a Supabase JWT. Do not forward it to Supabase, mint an impersonation token or use service_role/admin credentials in the tutor.

Managed hosted Auth differs from the local test stack: schema auth is owned by supabase_admin; postgres lacks auth schema USAGE WITH GRANT OPTION and auth.uid EXECUTE WITH GRANT OPTION, is not a supabase_auth_admin member, and auth.sessions has RLS. All four application roles currently lack auth schema USAGE and session-id SELECT, despite auth.uid EXECUTE being available. P01's original grant did not create effective auth schema usage. Do not apply the local-only auth-grants, enable-lab or auth-lab scripts on hosted Supabase, relax RLS, elevate the runtime role, or replace authorized_owner with a privileged shortcut. Do not expose API schemas or set installation/permit rows yet.

Supabase documentation now describes [Custom OIDC third-party integration](https://supabase.com/docs/guides/auth/third-party/custom-oidc), requiring HTTPS discovery, asymmetric JWTs, kid and role claim. This is an alternative to assess, not a fix already deployed: current issuer emits opaque MCP tokens, uses ephemeral keys, has a temporary URL, and the existing P05 session check and auth.users foreign key still need an explicit hosted identity/delegation design. Never grant the current temporary issuer arbitrary DB trust or accept a token for the wrong resource.

Security advisor returned two warnings on public.rls_auto_enable() (anon/authenticated EXECUTE). Catalog inspection confirms its return type is event_trigger and it backs one event trigger; it was not created by the learner migrations. Do not assume an exploitable RPC or silently modify platform auto-RLS configuration. Review separately before release: https://supabase.com/docs/guides/database/database-linter?lint=0028_anon_security_definer_function_executable and https://supabase.com/docs/guides/database/database-linter?lint=0029_authenticated_security_definer_function_executable.

## Next executable step (no real data)

- In the isolated pilot project Authentication > Users, create one confirmed synthetic password user through the supported Auth UI, not a direct INSERT into auth.users. Do not reuse the previous OAuth pilot password or real email/password; use a reserved example address. Record only its non-secret UUID.
- Operator-only `auth_probe.py` may verify an actual password login and exact UUID against the online Auth user endpoint, inspect required JWT contract claims and attempt local logout. Use a publishable key only, never service-role or admin credentials. It does not prove live-session revocation or enable P05. Runtime pending. No secrets are printed or written. `hosted-preflight.sql` checks effective grants and inert baseline.
- Design and validate a supported hosted delegation boundary that retains actual identity, owner isolation, revocation and separate resource binding. Keep read/write fail-closed until that boundary passes; only then activate P05 read permits for this single synthetic owner and run actual ChatGPT get_progress_summary. P06 write activation and cross-project tests remain separate.

No additional paid services were created. Do not confuse the Supabase management connector with learner authorization. R03.1 PASS (schema deployment only); R03.2 BLOCKED (hosted role/delegation), R03 full E2E pending.


## R03.2A owner identity and hosted boundary candidate (2026-11-30)

Owner screenshot shows HOSTED_IDENTITY_PROBE_PASS with real password sign-in and exact identity verification using publishable key, then local logout. Independent hosted SQL confirms last sign-in set and zero auth.sessions for that synthetic user. A rollback-only profile RLS probe under ielts_p05_reader confirmed own row visible and foreign row hidden, with zero profiles left. No Auth sessions were fabricated. Supabase official [hosted custom-role Auth guidance](https://supabase.com/kb/troubleshooting/permission-errors-when-granting-custom-roles-access-to-the-auth-schema-9e32e7) documents a private narrow security-definer Auth lookup. The candidate overlay retains the original password-session predicate and invoker entry, isolates only the own live-session lookup in a no-argument private function, explicitly revokes client execution, does not elevate the learner data reader, and keeps runtime disabled. Source added with rollback-only negative checks; actual hosted deployment and positive JWT/RPC proof must be recorded separately. No real learner data or service role key. OAuth grant-to-Supabase session binding, cross-user real JWT tests, and trusted save remain pending.


## R03.2A deployed hosted Auth boundary, inactive (2026-11-30)

Source checkpoint f10e3f94584c4763f7e852db85c24b1656a071bb; managed migration 20261130162359 / r03_hosted_auth_boundary_inert applied exact hosted-auth-boundary.sql followed by hosted-auth-boundary-check.sql in the managed migration. Success confirms rollback assertions: own synthetic profile visible, foreign subject hidden, nonexistent session and invalid claims denied. Separate catalog and count query verified zero profiles, deployments, installations, auth sessions; narrow private lookup is definer, original authorized_owner entry is invoker; p05 reader can execute lookup and authenticated cannot; P05 retrieval and P03 write RPC execution remain false. No Auth schema modification or application role elevation. No positive live-session RPC yet. Security advisor: two preexisting public.rls_auto_enable event-trigger warnings and leaked-password protection disabled (https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection); no new warning specific to the private helper. Production unchanged. Both managed migration versions need history reconciliation before CLI push. Next stage: restricted pilot read activation with actual Supabase password-session token bound to the ChatGPT authorization grant, explicit limited API schema exposure and real JWT positive/negative validation. Do not enable write operations or deploy permanent shared identity yet.


## R03.2B — one-grant operator-mediated read pilot (source; runtime pending)
Only the isolated confirmed synthetic Auth user is supported. Local WSL startup obtains a genuine Supabase password session, checks the exact owner online and JWT contract, discards password references and keeps the access token in memory. No refresh, no service key, no browser collection of Supabase credentials. Explicit OAuth consent binds exactly one grant to that session, with no replacement or second grant per process. Every read rechecks OAuth grant, audience, scope and expiry and invokes the P05 RPC with the genuine user token; DB checks live Auth session and owner-specific permits. The existing synthetic-only mode remains default. Hosted mode is explicitly enabled with IELTS_HOSTED_READ=1 and requires HTTPS/ChatGPT callback. Only get_my_profile and get_progress_summary (fixed 30-day window, no arguments) are advertised. The configured band 7.5 is a test target, not a measured score. No learning events are invented. Ctrl+C and 30-minute shutdown attempt local logout; crash cleanup cannot be guaranteed. No permanent refresh or multi-user support. The public Quick Tunnel is for synthetic data only.
Activation SQL hosted-read-activation.sql grants only the single P05 function to authenticated and two owner permits; no table access or write grants. Expose ONLY ielts_p05_api via Dashboard Data API settings in addition to any existing schemas, never learner_private or ielts_p03_private or ielts_p03_api. No broad grants. The operator must run genuine JWT positive and negative tests, then fresh ChatGPT connection and tool call; source alone is not acceptance. Reconnect/refresh tool discovery after switching mode; previous grant cannot survive restart.


### Actual activation evidence

Managed migration 20261130163050 / r03_single_learner_read_activation succeeded. Separate SQL query confirmed one synthetic profile, revision 0, zero events, exactly get_my_profile and get_progress_summary permits, authenticated retrieval execute true, anon execute false, writer execute false, 18 forced-RLS owner tables. Rollback-only RPC probe using authenticated role and nonexistent session returned PASS_RPC_DENIES_NONEXISTENT_SESSION. This is negative database evidence, not a genuine JWT positive test. Security advisors returned the same three existing warnings. Custom schema exposure in Dashboard remains operator action; do not grant all routines/tables or expose private schemas. Runtime of hosted.mjs and actual ChatGPT tool calls pending. To stop the pilot remove ielts_p05_api from exposed schemas and revoke authenticated execution/usage through a reviewed rollback; do not drop learner records. All three managed migration versions need reconciliation before CLI db push.
