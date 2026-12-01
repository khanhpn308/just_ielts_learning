# R04 — Hosted trusted save: qualification stages

Status: R04.1 inert database deployed; R04.2A native identity candidate; write NOT ACCEPTED.

## Evidence
Managed migration 20261130173104 / r04_p063_p065_inert_baseline installed the five exact canonical P06 migrations from checkpoint 899b372fae6f6f16356260e4bbf5f75ccda3114b (P06.3, P06.4, P06.5, R3 activity, U1 provenance). Independent catalog: 15/15 private tables forced RLS, six NOLOGIN/NOBYPASSRLS roles, zero contexts/enrollments/lab owners/events, revision 0, two P05 permits, authenticated read true and write false. Security advisor includes intentionally exposed P05 definer RPC, default rls_auto_enable warnings, and leaked password protection disabled. No private schema exposure. R03 tool regression blocked by expired OAuth; do not reconnect just to run development checks.

## R04.2A
native_auth.py: private terminal only, exact pilot owner/project, publishable key, online Auth verification, stable password-session binding, genuine read-only P05 call, and explicit negative readback after logout using the still-unexpired bearer. No refresh, no secrets in files, no service role, no plugin calls, no write. Offline contract tests use fake transport only. Live execution is a separate operator action after source validation; not required now. The module is a candidate dependency for trusted native ingress, not yet connected to it. No app API change.

## Remaining gates in order
1. Native hosted auth adapter qualification and live session revocation. Keep original lab verifier unchanged until explicit native-only dependency injection is tested.
2. Managed Auth lookup: P063/P064/P065 authorities cannot access auth.sessions on Cloud. Design private owner/installation/login-bound session predicate, independently test privilege boundaries, preserve RLS and existing enrollment checks. No generic SQL or admin bypass. Do not grant Auth schema access broadly.
3. Separate restricted native ingress and save database connections. TLS verify-full, exact dashboard endpoint and distinct DB roles; verify session_user and role privileges. No shared postgres credential at runtime. Session pooler only if direct unavailable, validate custom role support. No registration until gates pass.
4. Trusted native UI captures actual learner action/presentation/response and exact save review, not model-asserted events. Existing P063 catalog, observation client and assessment evidence are fixed local fixture. First hosted test limited to supported authored item with clear synthetic provenance; expansion to five items needs reviewed generalized catalog and evidence contract. No independent assessment based on ordinary chat text or injected claims. The private console reference can support operator-mediated synthetic proof, not proof of native ChatGPT input.
5. Separate approval -> registration -> execution -> readback using exact manifest digest and receipts; decline/no-write, idempotent retry, restart, cross-owner denial. Then qualify actual ChatGPT R04 surface and New Chat readback with nonempty synthetic progress. Manual save default, no automatic save activation.
6. Do not merge main, enable real learner writes, or claim AC-15 until these gates and long-lived identity/connectivity requirements pass.

All hosted migration history must be reconciled before CLI db push. Production untouched.


## R04.2A validation (2026-12-01 ICT)

PASS_R04_INERT_GATE returned by executing exact r04-inert-check.sql on the hosted pilot. CI #25 (46477381042), exact tested commit b5acc4586a62f4edd4c8ec817532a62a640483ee, job 142055082114, bounded summary r04-native-auth-unit exit 0 / 9 unittest cases / profile_result PASS; artifact metadata 15406890811. These are mocked transport tests, not a hosted native JWT test. No R03 plugin reconnection, no write activation.

## R04.2B candidate managed Auth session overlay

Live catalog confirmed all three original authority function bodies exactly equal canonical migration source (not merely matching names); respective MD5 615b47c7b7db5ba58aa647edc0609061, 4a5fe21b12cdbcb5837e0461c1dcb5b3, 19cadf3234b28066ccbb422fb62eb93c. Original authority roles cannot access managed auth schema. r04-hosted-native-auth-boundary.sql replaces exactly one session predicate in each authority with a private boolean lookup; it additionally requires exact pilot owner, trusted physical login and existing owner-installation context/enrollment. This hosted-specific candidate has no login or enrollment creation and no client execute grants. Auth lookup owner postgres is intentionally privileged only for the narrow boolean check; existing learner-data authority ownership, RLS, resource/client checks, expiry, and consent/manifest logic remain unchanged. Native login names are fixed and reserved for this isolated pilot. No service key. SQL guards require canonical bodies and inert state, deny unknown session and public access, and remove temporary role grants. Positive real native login and hosted JWT save still pending; do not enroll until those boundaries are qualified.

Initial hosted application rejected the postcondition and rolled back completely: no new schema, zero learning events, write RPC still disabled. Managed Supabase creates a preexisting supabase_admin grant to postgres for each custom authority (admin=true, inherit=false, set=false). The earlier assertion that postgres had no membership was incorrect. The revised SQL requires and preserves exactly that preexisting row for each authority before and after; temporary SET membership must be absent after patch. Do not revoke provider-managed grants.

### R04.2B deployment evidence
Managed migration 20261130175323 / r04_hosted_native_auth_boundary_inert applied the exact revised overlay at 43a4070738726828c722d7c0d1d1f40e6df72fb1. All embedded pre/post assertions passed. Independent catalog: one private overlay schema, three patched authority functions, zero R04 runtime logins, zero enrollments, zero events, revision 0; P05 read execute true, P03 write execute false, authenticated helper execute false, unknown session lookup false. Existing provider-managed role memberships preserved; no new advisor warnings beyond R03. No live native identity/role authorization or write proof; R03 read regression still pending because OAuth expired. No plugin reconnect attempted. Next stage: implement and qualify restricted native role transports and explicit native session verifier integration, then trusted capture/approval and synthetic save. All five managed migrations require history reconciliation before CLI push.

## R04.3A candidate (offline; no hosted activation)

Trusted bootstrap can explicitly inject the native verifier into Ingress, SaveIngress and Submission. Default lab verifier remains unchanged, and Settings remains lab-only. native_transport.py implements separate fixed direct pilot DB logins, verify-full CA configuration, parameterized allowlisted calls, physical role checks and per-call identity/scope binding. The driver is injected by trusted bootstrap; no installed driver, real login or CA is assumed. No pooler fallback, provisioning, enrollment, generic SQL endpoint or model exposure. Tests are fake-driver contract tests, not evidence of live TLS, role isolation or JWT qualification. Remaining R04.3 gates: select/pin and qualify the actual driver, verify all role ACLs and inherited privileges, real restricted login with exact dashboard CA, actual JWT and live context/negative checks, trusted composition with the existing P06 engine, and full local regression. Keep writes disabled; no main merge or automatic settings.

## R04.3B — qualification-only engine composition (candidate)

Native bootstrap composes the actual DurableIngress, Submission, Reader and NativeBridge with one fixed hosted verifier, resource, client and learning session. The local gateway import is deferred until the default local verifier is actually used. P05 reads use the original request/result validators with the same verified bearer. All three private engine transports independently deny writes at this stage; no settings or native write UI is activated. CPython 3.12 psycopg[binary] 3.3.9 is pinned; the exact driver and binary implementation are checked. No ambient PG* environment is accepted. Direct endpoint only; IPv6 support and dashboard CA are required before real qualification; no unverified pooler fallback. Existing group ACLs were inspected: ingress has exactly three P06 authority functions, save has exactly two P06 request functions. No claim about actual physical login ACLs until those logins exist. CI must verify integration and existing regression; live TLS, JWT, runtime credentials, enrollment and R03 reconnect remain pending. The qualification bridge is not the ChatGPT write surface, and the fixed authored catalog is not generalized.

## R04.3C.4 — Explicit IPv4 session pooler candidate

R04.3B CI on e4ef0e1bc6dd6c13fae0016571f7e8072f7188ce: runs 46485454820, 46485460846 and 46485468160 all passed. Operator screenshots (2026-12-01 ICT) establish that direct IPv6 is unreachable from the current Windows/WSL network; the exact Singapore session pooler works using psql 16.15 and the dashboard root CA with verify-full. Before SSL Enforcement, backend pg_stat_ssl was false; after operator enabled it, both observed legs use TLS 1.3. Admin current_user/session_user were postgres; restricted roles and native JWT are NOT yet qualified.

The candidate accepts only trusted explicit direct (default) or session_pooler mode for this fixed pilot. No arbitrary endpoints, automatic fallback, transaction pooler, changed project ref, or admin credentials. Both roles must use the same mode. The pooler wire username appends the exact project ref; the backend role checks still demand the original physical names. Each transaction checks client SSL via pinned psycopg/libpq, applies transaction-local settings, requires backend TLS 1.2/1.3 and correct database, and checks role separation before executing the selected request. Failure is closed, with no downgrade. The R04.3B qualification-only read guards remain unchanged; this patch provisions no roles or enrollments and does not enable writes. Fake-driver tests are not live custom role/TLS evidence; real role checks and JWT remain pending. This fixed pilot implementation does not yet generalize endpoint configuration to other learners.

## R04.3C.4 acceptance and native identity preflight (2026-12-01 ICT)

Exact tested commit 577c79db4a68d06662a6be7c4963c8cd3ded04d9: native auth/transport/bootstrap CI 46546824483 (34 unittest cases), P06.2–P06.4 regression 46546827669, P06.5 replay 46546831781 all success. Operator terminal screenshot at this commit shows genuine hosted native identity, P05 profile at revision 0, and original unexpired JWT denied by P05 following local logout, with final R04_NATIVE_IDENTITY_PREFLIGHT_PASS. This is operator-supplied execution evidence, not a live runtime-role test or proof of enrolled P06 authorization. Independent hosted query afterward confirmed zero runtime roles, contexts, enrollments, and learning events, revision 0, P05 read enabled, P03 authenticated write disabled.

## R04.3C.5 catalog-only qualification

r04-runtime-catalog-audit.sql is a SELECT-only diagnostic, not a provisioning script or an approval to enable writes. Live catalog returned PASS_CATALOG_ONLY for ielts_p063_ingress and ielts_p064_save (exact function signatures, role flags, membership and no table/column/sequence privilege within inspected schemas), and BLOCKED_MISSING_ROLE for ielts_r04_ingress and ielts_r04_save. Catalog scope is limited to the named schemas and cannot substitute for actual login, TLS, effective ACL, or enrolled authority tests. Runtime provisioning remains blocked; no migration, grants, credentials, enrollment or main merge performed. Recheck this catalog after authorized provisioning, then verify actual runtime role identity and TLS using the existing RestrictedConnection in the private operator process. Do not claim R04.3C completion until live checks pass.

## R04.4A — isolated private capture reference (candidate)

R04.3C.5 hosted runtime provisioning and actual restricted login remain BLOCKED. User authorized parallel offline development; no hosted qualification is implied. R04.4A adds a private reference re-encounter flow in tutor/p06-6/native_capture.py for the single existing pinned authored item. The trusted host supplies an existing introduction reference and private streams; it displays the engine's item, requires exact SEEN input, then binds the encounter to the engine presentation. No assessment, grading, consent, auto-save, or learning event execution in capture. Decline, EOF, malformed bindings, short display and uncertain capture fail closed; pending presentation needs existing qualified reconciliation. No model tool or public endpoint. The synthetic integration uses the existing DurableIngress and validator, then separately tests exact review decline, registration, execution, receipt and retry. Scripted inputs are synthetic test evidence only; not an actual ChatGPT or human session. No new catalog item, role, cloud write or main merge. CI profile p066-native-review must pass before local acceptance; hosted gate remains independent.

### R04.4A acceptance
CI 46550761735, exact commit 37d4876f64ba84a23059ae336c739e086fad884d, job 142313192555 completed success: 8 capture unit cases, 6 review unit cases, 11 runtime PASS markers, exit 0 for all. Synthetic local only.

## R04.4B — private exact-form recall reference (candidate)

Adds native_recall.py: uses existing begin_recall/hinted_recall, bounded private response, exact exercise and source binding, catalog objective_outcome only after durable capture, existing validator independently attests ITEM_ASSESSED, and no write authorization. A correct hinted response is assisted, not recalled; explicit non-recall is failed; unknown forms remain pending. Exact proposal binds the supplied trusted revision and observation clock. Host must supply trusted catalog, private streams and qualify prior exposure; synthetic separate sessions do not establish real human independence. Failed/declined/uncertain work is left for explicit reconciliation. Integration uses the existing local lab, checks the three qualified outcomes and unsupported answer, confirms no event before consent and exact assessment in the declined review. No hosted activation, no new catalog, no free-text grading, no automatic save. R04.3C.5 stays blocked. CI profile p066-native-review pending.

### R04.4B acceptance
CI 46552140616 exact commit 7955fc1e7be0af8f07a7c42ed3c2bedecb4c4e25, job 142317930937: exit 0, 8 capture, 10 recall, 6 review unit cases, 24 runtime PASS markers. Synthetic local only.

## R04.5 — private manual confirmation candidate

Reuse P06.4/P06.5 engine and existing Vietnamese SAVE_PROGRESS matcher. Native review checks SHA-256 of canonical manifest against supplied proposal_digest before displaying; a declined or failed review clears matching local bridge preview without authorization. Private host must serialize review interactions; this does not revoke an already issued grant or prove a transport failure committed nothing. Integration tests exact manual save (Lưu kết quả buổi học), no closure, refusal, changed digest, registration-only and repeated approval. Existing session-end review and execution regression preserved. No manual execution in this new gate. No new hosted permissions, model-callable confirmation, cloud writes, or main merge. R04.3C.5 remains blocked. CI p066-native-review pending.

### R04.5 acceptance
CI 46553760614 exact commit 7e45ba6dde93dd2bb245ef97af6d929c7592e285, job 142323522929: all exit 0, 8 capture, 10 recall, 15 bridge, 7 review unit cases, 31 runtime PASS markers. Synthetic local only.

## R04.6 — manual persistence and readback candidate

Reuse existing P06.5 Submission and NativeBridge, and P05/P06.2 Reader and routing; no additional production write mechanism. Extend the disposable native review lab with the existing P05 retrieval compose service and lab-only enablement. Test qualified exact-form recall -> manual Vietnamese approval -> registration (no learning event) -> explicit execution with injected loss of response after the committed transaction -> authoritative receipt recovery -> retry and exact restart selection -> P05 receipt/review/SRS consistency -> fresh authenticated read -> Vietnamese resume for trusted selected session -> foreign read denial. Canonical history hashes distinguish writes from reads. Scope remains one pinned item and synthetic identities. A fresh local authenticated client is not a ChatGPT New Chat, and synthetic response loss is not live network qualification. General errors and other skills remain outside this gate. No Cloud changes, no new runtime grants on hosted project, no main merge. CI p066-native-review pending.

### R04.6 CI runner correction
Run 46556240218 on 77b8270fdc516fdd1e63d3391fd9c110e5a44806 failed before lab_start (mount_permissions_ok was the last marker); all 40 unit cases passed. Root cause identified by inspecting the exact runner inputs: the unqualified Compose suffix occurs twice, in compose and upgrade_compose, violating the unique marker assertion. Anchor the replacement to the full main compose declaration; preserve the upgrade Compose declaration. All three integration markers verified unique against the exact P06.5 runner source. No runtime result from the failed run; rerun the complete profile. No Cloud changes.

### R04.6 acceptance (2026-12-01 ICT)
CI 46556892486, exact commit 1fe6cdd5e8df8833a33721187f45c92012de5283, job 142334124843: all five suites exit 0; 8 capture, 10 recall, 15 bridge, 7 review unit cases and 43 runtime PASS markers (83 checks), profile_result PASS. Local synthetic only. R04.3C.5 remains BLOCKED independently.

## R04.7 — hosted E2E readiness and stop conditions (2026-12-01 ICT)

| Gate | Evidence required | Current status |
| --- | --- | --- |
| H1 restricted runtime | Authorized provisioning, effective catalog ACL, actual distinct login and dual TLS, negative access tests | BLOCKED_MISSING_ROLE at last live catalog audit; no new provisioning attempted |
| H2 enrolled hosted engine | Exact synthetic owner and installation/session context, scoped native JWT, positive/negative authority tests, separately reviewed hosted write activation | BLOCKED; native_bootstrap remains explicitly read-only |
| H3 actual learner interaction | Actual trusted response capture and exact private manifest approval, no model-only consent, stale/replay denial | NOT QUALIFIED; console reference only |
| H4 real ChatGPT data plane | Actual authenticated Project plugin discovery and invocations, nonempty synthetic progress, exact receipt and New Chat resume, scoped denial | NOT QUALIFIED; R03 V2 read-only two-tool pilot and expired OAuth |
| H5 release | Long-lived authorized identity, revocation/refresh, migration history reconciliation, independent acceptance, portable installation | NOT QUALIFIED |

OpenAI's current plugin reference documents MCP Apps UI resources, app-only tool visibility and UI-only result metadata (https://developers.openai.com/plugins/reference). These are candidate presentation and routing capabilities, not a server-verifiable human-presence guarantee. Tool annotations do not replace server-side authorization (https://developers.openai.com/plugins/plan/tools). Before selecting a ChatGPT-native channel, qualify these capabilities with an isolated synthetic UI and verify model access denial and server-side authorization independently. If native channel cannot be qualified, a separately authenticated operator-mediated UI can demonstrate hosted persistence but must not be labeled native ChatGPT capture or approval. No new privilege or write tool based solely on model-provided answers, metadata, or consent flags.

R03 V2 reconnect is not needed for development. Do not reconnect until an actual client gate requires it. Runtime login provisioning requires an authorized database administration process; do not use privileged credentials as a runtime substitute or bypass the missing gate. A prior automated provisioning attempt was blocked by the execution environment, not by a demonstrated Supabase rejection. No change to Cloud, permission, credential, plugin, or main branch in this checkpoint. This is a readiness record, not a live R04.7 PASS.

## R04.7A — isolated MCP Apps UI candidate

Opt-in IELTS_UI_PILOT=1, existing temporary HTTPS issuer and exact ChatGPT callback only, mutually exclusive with IELTS_HOSTED_READ. No database access. Two synthetic tools: show_synthetic_review (fixed fictional summary) and record_synthetic_decision (app-only, ephemeral decision, no learning authority). Resource text/html;profile=mcp-app, standard UI linkage and postMessage handshake 2026-01-26. One bounded pending review per process, exact grant, random nonce in UI-only result metadata, digest, two-minute expiry, consume once; no token/decision logged or stored. Existing OAuth validation precedes both calls. Visibility and browser isTrusted are not server-verifiable human presence; a caller holding the nonce and grant can invoke the probe directly. Never promote this to learning authorization. CI r04-ui-pilot checks syntax and protocol-state unit cases; actual browser handshake, metadata delivery, UI call, model visibility and OAuth runtime still require operator qualification. No R03 reconnect, hosted write, role provisioning or main merge.

### R04.7A CI and R04.7B actual ChatGPT UI observation (2026-12-01 ICT)
CI run 46563413891, exact SHA e51fb811197a5e16a2168671ef55d6e04687d056, job 142356332566: issuer syntax exit 0, 14 UI unit PASS markers, profile_result PASS. Operator WSL screenshot shows matching short SHA and 14 PASS markers. Operator screenshots from intended ChatGPT Project show actual embedded IELTS Learning Session, fixed synthetic 5/3/2 counts, REVIEW_READY and enabled controls, separate approval and decline instances with both controls disabled after decision and respective server-result messages confirming no data saved. Terminal evidence shows consent_response_generated, authorization_response_generated and token_grant_success. Scope: actual synthetic UI rendering, handshake, metadata delivery and decision roundtrip PASS by operator evidence. No independent raw server trace of decisions or actual model-access-denial test; app-only metadata and browser isTrusted do not establish human authorization. No real learning data, no Supabase integration or write qualification. Stop temporary issuer and Quick Tunnel after test; discard exposed synthetic pilot passwords and ephemeral grants. No reconnect of R03 needed. H1/H2 remain blocked, H3 partial UI-only evidence, H4 nonempty hosted data path still unqualified. Next gate: authorized hosted runtime qualification and independently reviewed consent authority design; do not promote synthetic decision handler into live write authorization. No main merge.

### R04.3C.5 / R04.7C.1 hosted restricted transport acceptance (2026-12-01 ICT)
Operator created the two dedicated runtime login roles in the pilot Dashboard, configured separate passwords privately and granted only the intended group membership with INHERIT TRUE, ADMIN FALSE, SET FALSE. Independent read-only execution of r04-runtime-catalog-audit.sql returned PASS_CATALOG_ONLY for both group and both runtime roles (flags, exact membership, private function allowlist, no direct relation/column/sequence privileges within the audited schemas). Operator screenshots confirm actual psql 16.15 connections to hosted PostgreSQL 17.12 via the exact Session Pooler with sslmode=verify-full and pinned CA, session_user=current_user=each physical role, client TLS 1.3 and backend TLS 1.3. Both denied direct learner_private.learning_events access; each showed own schema USAGE true and opposite schema USAGE false. Separate operator Python screenshot confirms psycopg 3.3.9 RestrictedConnection._run read-only SELECT current_user for each role, distinct passwords checked, actual role guard and dual TLS guard passed, RESULT R04_PYTHON_TRANSPORT_PASS. This is operator-observed driver evidence, not an independent replay of credentials. Independent Cloud count query after testing: 2 runtime roles, 0 contexts, 0 enrollments, 0 learning events, revision 0, P05 read enabled, authenticated P03 write disabled. H1 restricted runtime PASS within tested catalog and transport scope; prior missing-role blocker resolved. H2 remains unqualified: hosted engine enrollment and authority calls not exercised. H3 remains partial: actual synthetic UI decision roundtrip does not by itself establish server-verifiable learner consent. H4 nonempty hosted save/readback not qualified. Next: review and qualify synthetic owner/installation/session enrollment and server-side consent boundary, then restricted execution and receipt/readback. Do not use admin as runtime, broaden privileges, expose private schemas or treat the UI probe as production authorization. No database mutation by this checkpoint, no main merge.

## R04.7C.2 — first-save candidate and hosted lifecycle blocker (2026-12-01 ICT)

Independent live read-only inspection: contexts/enrollments/lab_owners/source_refs/study_sessions/events all zero, revision zero, two restricted login roles present, settings role absent. Hosted policy rows: approved learning-policy-v1 and draft srs-v1-draft; **p03-synthetic-v1 is absent**. Canonical P06.4 planning.lifecycle and request_v1 opening/transition checks hardcode p03-synthetic-v1. Do not install the local p03_fixtures.sql on Cloud: it includes synthetic issuer, permissions, and direct authenticated P03 grants, contrary to the accepted boundary. The missing lifecycle contract needs a separately reviewed canonical hosted solution before enrollment/write activation.

Added read-only r04-hosted-enrollment-preflight.sql and private native_first_save.py. First-save candidate uses one fresh owner/session, actual pinned introduction, server-attested event revision 1 after opening revision 0, exact two-event manifest check before the existing private review, separate digest approval, durable execution and P05 receipt/session/item readback at revision 2. Added optional manifest predicate to native_console.review_save without changing default behavior. Local integration starts from empty synthetic history before existing regression cases; uses scripted streams for CI only. No public UI tool can approve or invoke this workflow. Existing native_bootstrap remains read-only; UI remains synthetic and non-authorizing. No Cloud enrollment, policy change or learning event performed. CI p066-native-review pending. Next: canonical lifecycle compatibility and independent authorization review, then authorized enrollment and hosted write qualification; no claim of actual MCP-to-save integration yet.

## R04.7C.3 — lifecycle policy candidate (2026-12-01 ICT)
Previous first-save CI 46576806536, SHA e74eca0ff1ef7e8c2c84c3ec7cd59cd82ffae55b, 40 unit checks and 46 runtime PASS markers. Candidate separates session-lifecycle-v1 (open/pause/close only, isolated session with no source/track/unit) from learning-policy-v1 (lexical/SRS). Python private bootstrap selects hosted lifecycle; default local behavior and legacy event identity remain unchanged. SQL candidate preserves function metadata/ACL and other body lines, uses exact counted anchors, restricts new writes to the existing P065 executor. No new permission changes. Replay guard accepts only the three new event kinds and requires durable manifest provenance. Cloud preflight now requires the new policy and reducer, not the lab policy. Local tests cover opening, pause, close, and denial of direct P03 use. Hosted activation requires exact live definition review and authorized deployment; no Cloud mutation or main merge. SESSION_RESUMED is not part of this change. Active checkpoint readback is distinct from changing paused state.

### R04.7C.3 CI correction 1
Run 46579489400 at 5ee4f9a: 40 unit checks passed, runtime exited 1 after 2 PASS markers; bounded summary reported CalledProcessError at readback_retrieval_start. Exact SQL stderr was not available. The candidate replaces functions owned by several principals; the prior CI invoked it through the fixture postgres operator, which is not necessarily authorized to replace the P064-owned function. Use the existing disposable lab DDL administrator (supabase_admin) solely to apply candidate SQL, with no change to runtime permissions or hosted state. Add fixed diagnostic labels and stage markers so subsequent failure is attributable without publishing raw SQL errors or credentials. Root cause is a hypothesis pending rerun; no test acceptance criteria removed.

## R04.7C.4 — hosted deployment review (2026-12-01 ICT)
R04.7C.3 CI run 46579877564, commit f16fd03261fe3594af79445be109904aabd391e5, passed all 40 unit checks and 51 runtime PASS markers. Live read-only comparison of all four complete function bodies against canonical Git SQL plus the exact existing native Auth overlay returned 4/4 exact baseline equality. Anchors 1/1/1/3. Recorded baseline/candidate fingerprints in r04-lifecycle-deployment-audit.sql, with existing owners, security mode and Auth predicate; ACL/config shown for comparison. Live runtime catalog audit 4/4 PASS_CATALOG_ONLY. Existing Cloud preflight remains BLOCKED_LIFECYCLE_POLICY; no contexts, enrollments, pilot owners, sources, sessions or events; revision zero, P03 direct write disabled. The managed postgres membership in P064 authority is admin=true, inherit=false, set=false. No assumption that the CI superuser is available in hosted environment; do not execute the lab-admin deployment path on Cloud. No role/ACL changes by this checkpoint.
Added native review runner mixed-history gate and two isolated clone replays, reusing the established projection/operational hash comparisons. Both legacy P03 and lexical P04 history must coexist with the three new lifecycle events; no empty replay qualifies. Dispatch native-review, regression, and P065 profiles on the new SHA. Results pending. Deployment is gated on those checks and an authorized hosted DDL ownership procedure with exact pre/post body and ACL checks; no Cloud migration applied. Enrollment readiness reveals only get_my_profile and get_progress_summary permits on the synthetic learner; first-save private P05 verification requires get_session_summary, get_item_state and get_event_receipt as well. Added a read-only readiness query. Do not silently widen model/MCP retrieval capabilities or install lab fixture grants. Settings login absent; auto-save remains out of scope. No enrollment, learning write, or main merge.

## R04.7C.5 — deployment owner gate (2026-12-01 ICT)
CI on ecc9ef0918ce8bfdbfcb51cb65278898eb8c0702: native review 46581048384 (40 unit, 53 PASS markers), regression 46581052265 (21 unit, 215 PASS markers), P065 46581055800 (98 PASS markers), all success. Repeat Cloud audit 4/4 baseline match; empty baseline intact and migration history remains five hosted migrations. Actual connector principal postgres is not superuser, has no inherited usage or SET option for P064 authority; that authority has no schema CREATE. CI administrator is not available via this verified connection. Added exact hosted deployment candidate with pre/post fingerprints, owner gate, unchanged function metadata checks, approved reducer check, empty baseline and direct P03 write denial. It does not grant roles, change ownership or activate enrollment. The new hosted wrapper is not yet executed or independently tested. Deployment must use an already authorized migration principal; do not widen runtime roles or substitute a managed-superuser identity. Private readback permits and actual first-save approval remain pending. No Cloud change or main merge by this checkpoint.

### R04.7C.5 owner rehearsal evidence
Operator SQL Editor screenshot: postgres / permanent_set=false / permanent_create=false after the full rollback-only owner rehearsal (2026-12-01 ICT). Independent read-only inspection afterward: one managed P064 membership, original P064 body md5 f4c1ca5993b1a123193195f7588a4590, events=0, revision=0, new policy absent, no persistent SET or CREATE. The operator-observed rehearsal is not a live policy deployment. Prepared r04-hosted-lifecycle-owner-deployment.sql for owner-controlled SQL Editor execution only: same four previously CI-qualified body substitutions, exact baseline and post fingerprints, original ACL/config checks, temporary P064 role ownership workflow as rehearsed, transaction rollback on gate failure and restoration of the original managed membership. No runtime privilege changes, enrollment or readback expansion. This hosted wrapper is not yet executed; CI qualified underlying candidate, not the exact hosted wrapper. Operator should execute only in the verified isolated pilot, entire file as one transaction, and return final result for independent verification. No main merge.

### R04.7C.5 owner deployment correction — Windows newline handling
Operator screenshot shows R04_DEPLOYMENT_POSTCONDITION on 5f44756 SQL, before COMMIT. Independent read-only verification: events=0, revision=0, new policy absent, original P064 md5 retained, no persistent SET/CREATE. Uploaded SQL bytes have 204 CRLF line endings. Read-only live computation against all four original function bodies shows LF and CRLF replacements produce distinct MD5 for all four, and CRLF->LF normalization restores all four previously pinned fingerprints. This identifies a reproducible probable cause, not proof of the exact failed server intermediate state (rolled back). Resolver baseline also matches and resolves existing approved lexical policy. Normalize only patch literals within both DO blocks, reject residual CR, verify exact pinned body immediately after each patch, split final postcondition into distinct fingerprint/resolver/direct-write/empty-baseline errors. No relaxed fingerprint, new privilege, or database mutation by this correction. Prior CI covers the underlying candidate, not the exact hosted owner wrapper. Operator may execute the revised whole file once in the isolated pilot; do not disable any gate. If failure persists, use the exact error label before another attempt.

### R04.7C.5 correction — explicit fingerprint field
Operator screenshot on 869d523 reports SQLSTATE 42601 at CASE WHEN in newly added PL/pgSQL IF; attached SQL confirms two identical unparenthesized CASE expressions. Independent read-only check confirms no policy, no event, revision zero, original P064 body, no persistent SET/CREATE. Replace CASE expression with expected_hash in each VALUES tuple; checks still use exact pinned stored-body MD5. No change to authorization, SQL patch payloads or final gates. Read-only rehearsal of both loops uses calculated replacement hash instead of executing DDL; outcome recorded separately. Do not claim full hosted deployment before actual transaction succeeds.

### R04.7C.5 hosted lifecycle deployment acceptance (2026-12-01 ICT)
Operator screenshot confirms deployment of d7b928f owner SQL: resolver session-lifecycle-project-v1, permanent SET/CREATE false, zero events/revision. Independent live catalog audit returned CANDIDATE_MATCH for all four pinned function bodies; owners, security modes, ACL/config and native guard preserved. All four runtime/group catalog checks PASS_CATALOG_ONLY. Enrollment preflight now REVIEW_REQUIRED_NOT_WRITE_AUTHORIZED (approved lifecycle policy present, reducer resolves, P05 read enabled, direct P03 write disabled, no contexts/enrollments/pilot owners/sources/sessions/events). First-save readiness remains BLOCKED_PRIVATE_READBACK_PERMITS (session summary, item state, event receipt not permitted). No synthetic write or enrollment performed. Operator-applied SQL Editor change requires migration history reconciliation before future migration tooling. H2/H3/H4 not qualified. Next: scoped private readback and synthetic enrollment design, trusted approval before execution; no UI-derived write authority, no main merge.

## R04.7C.6 — private readback and enrollment preparation (2026-12-01 ICT)
Added PrivateReadback with exact session/item filter allowlist and one-time binding of two approved manifest receipt IDs. Optional receipt binding hook in first_save occurs after registration, before readback/execution. Existing callers unchanged; qualification_bridge remains read-only. Five offline unit cases added to r04-native-auth CI. Node hosted MCP still exposes only get_my_profile/get_progress_summary; never expose private reader or its methods to the model. Existing P05 permits are per owner, not per channel: if the three new permits are later activated, any genuine authorized password bearer for that synthetic owner can call those operations directly, subject to RLS; private adapter scope is not a new DB security boundary. Added owner-controlled rollback-only enrollment rehearsal with generated installation/session UUIDs, pinned source, three extra read permits, disabled settings sentinel and no P065 lab_owners row. No persistent change, auto-save or learning write. SQL rehearsal not executed or qualified end-to-end; never change ROLLBACK to COMMIT. Current Cloud counts: one Auth user, two permits, one P05 installation, zero consent/grants/manifests. CI pending. Next qualify rehearsal and scoped native readback/enrollment; separately qualify durable owner activation and trusted consent. No main merge.

## R04.7C.7 — hosted enrollment/readback qualification (2026-12-01 ICT)
CI on 8833794: 39 native auth/transport/bootstrap/readback unit checks plus 40 capture/recall/bridge/review unit checks and 53 runtime PASS markers. Actual hosted SQL rollback rehearsal returned R04_ENROLLMENT_REHEARSAL_ROLLED_BACK. Independent readback afterward showed exactly two P05 permits, zero P03 permits, no contexts/enrollments/lab owners/sources/events/sessions, revision zero. Inspection found the additional receipt requirement: both P05 and delegated P03 receipt getter require synthetic_permissions.can_read_receipts. Prepared narrowly scoped synthetic-only readback SQL with can_write=false, no direct P03 RPC grants, no enrollment/lab_owners; owner-wide read scope remains explicit. Added private native empty readback probe with genuine password session, pinned Catalog key, fresh nonexistent session/receipt IDs, validated revision zero and logout negative test. Probe is not approved-manifest binding or evidence of nonempty receipt. Four offline probe tests added. Prepared updated enrollment candidate as rollback-only pending native test; persistent enrollment and durable gate require separate review. No real learner access or main merge.

### R04.7C.7 native empty readback acceptance (2026-12-01 ICT)
CI run 46595918563 at f382c0df4842fdf844acacfdfcfc287018bcecb4 completed SUCCESS: 9 auth + 15 transport + 10 bootstrap + 5 readback + 4 probe = 43 unit tests. Hosted receipt-only activation returned R04_SYNTHETIC_READBACK_PERMITS_READY. Operator screenshot after credential recovery confirms all four native P05 operations PASS revision=0, logout and original bearer denied, RESULT R04_NATIVE_EMPTY_READBACK_PASS. This is operator-observed real Auth evidence, not independent credential replay. Independent hosted read-only audit confirms required permits all present, receipt-only permission true, synthetic write false, direct P03 write false; no contexts, enrollments, pilot owners, sources, sessions, events or intents; revision zero. Empty readback qualified, nonempty receipt and durable write not qualified. Next: review enrollment candidate against active read permits, qualify exact native enrollment scope and negatives before separate trusted consent and writer activation. No additional hosted mutations or main merge in this checkpoint.

## R04.7C.8 — persistent synthetic enrollment preparation (2026-12-01 ICT)
Repeat live lifecycle audit 4/4 match, runtime catalog 4/4 PASS, readback permits active and direct/synthetic writes false. Updated enrollment candidate rollback executed successfully. Added a distinct exact-ID activation transaction, preserving no P065 lab_owners, no consent, no grants, no attestations, no session/event rows and no settings login. Added independent enrollment audit. Native enrollment probe uses genuine Auth and existing TLS-verified restricted connections; checks correct ingress context and P064 empty snapshot, ingress DB denial wrong installation/session, P064 server wrong installation SQLSTATE 42501, and native transport wrong session denial. P064 owner-level snapshot is not itself an enrolled-session boundary; do not claim server denial of wrong session at P064. No P065 calls in probe (even P065 snapshot may create metadata after activation). Snapshot-specific permission diagnostic only; generic DB/write failure remains unknown. CI includes additional transport denial test. Activation must remain gated by exact baseline and successful rollback rehearsal; no writer or main merge. Actual native probe requires operator credentials locally.

### R04.7C.8 hosted enrollment activation (2026-12-01 ICT)
Exact activation transaction rehearsal returned R04_EXACT_ENROLLMENT_ROLLBACK_PASS; actual authorized synthetic activation returned R04_PERSISTENT_ENROLLMENT_READY. Independent read-only audit: contexts=1, enrollments=1, source_refs=1, exact_binding=true, exact_source=true, durable_owners=0, consent=0, grants=0, attestations=0, manifests=0, sessions=0, events=0, revision=0, read_permits=5, synthetic_write=false, direct_write=false. Native probe still requires actual operator execution; CI 46601464308 on 54bf729 is the code acceptance gate. No P065 writer activation, no main merge. P064 wrong-session denial is at the native transport boundary, not a DB session-enrollment guarantee.

### R04.7C.8 negative enrollment qualification — BLOCKED (2026-12-01 ICT)
Operator screenshot at adab95d shows actual positive ingress context/empty P064 snapshot PASS and ingress wrong installation/session PASS, followed by R04_EXPECTED_DENIAL_MISSING on P064 wrong-installation snapshot. A normal return is not proof of successful unauthorized data access: response status/code were not recorded. Live inspection of P064 body shows expected explicit enrollment predicate and live-password-session check; fingerprint remains 21b485951b70d23f9afaf28337cdf033. PostgreSQL log aggregate in 07:45–07:54 UTC shows no explicit permission error in available log messages; not conclusive. Live audit enrollment=1, events/revision/grants/attestations/lab_owners=0, direct write false. Added fixed-status/code diagnostic to the probe without weakening its SQLSTATE acceptance gate and four offline negative-test cases. Do not activate writer or change server authorization until real response is classified. No hosted mutation or main merge. Native credentials must remain local.

### R04.7C.8 correction — exact P064 denial envelope (2026-12-01 ICT)
Operator at d24b539 reports OTHER NONE after valid positive/ingress checks. Independent live P064 body inspection found the exception handler `when insufficient_privilege then return '{"status":"DENIED"}';` (not propagated SQLSTATE 42501). Prior probe incorrectly expected a propagated exception and diagnostic allowlist omitted DENIED. The new probe requires exact data-free {"status":"DENIED"} from the fixed server snapshot; rejects OK, other rejection/conflict, extra payloads, missing response and transport exceptions. Native wrong-session still requires exact local NATIVE_SCOPE_DENIED. Four offline cases updated. Actual previous returned status was masked, so final hosted negative acceptance awaits corrected run. Live enrollment audit unchanged: contexts/enrollments/source_refs=1 each; no durable owners, consent, grants, attestations, manifests, study sessions or learning events; revision 0, read permits 5, direct and synthetic write false. No server authorization change or writer activation.

### R04.7C.8 hosted native enrollment acceptance (2026-12-01 ICT)
CI 46602840119 on ac5fcc2dc402d96f63339c7867224ce735b8c631 SUCCESS, 48 unit tests (9 Auth + 16 transport + 10 bootstrap + 5 readback + 4 readback probe + 4 enrollment probe). Operator screenshot at exact ac5fcc2 confirms valid ingress context/empty P064 snapshot, ingress database denial of wrong installation/session, exact data-free P064 DENIED response for wrong installation, native transport denial for wrong session, logout and original bearer denied, RESULT R04_NATIVE_ENROLLMENT_PASS. Operator-observed actual credentials, not independent credential replay. Independent hosted read-only audit: context/enrollment/source_refs each 1 and exact bindings true; read permits 5; durable owners, consent, grants, attestations, manifests, sessions, events and revision all 0; synthetic and direct write disabled. H2 read-only enrollment qualification PASS within tested boundaries. P064 wrong-session rejection is application-side, not a database session enrollment boundary; this is a remaining limitation to resolve before write activation. H3 trusted consent and H4 actual durable save/readback remain unqualified. No Cloud changes in this checkpoint, no main merge.

## R04.7C.9 — controlled activation prerequisites (2026-12-01 ICT)
H2 native enrollment accepted at d2997b8. Live inspection: P064 cannot directly select contexts; P065 can. Both have exact owner/install/resource/client/auth checks, but P064 does not itself deny an arbitrary learning session, and P065 previously allowed some operations without a matching context. Added hosted-only exact tuple guard candidate for both request_v1 functions, before their existing processing; preserves metadata and denies all hosted operations except snapshot pending trusted consent. Uses fixed single-pilot IDs rather than adding grants/roles; existing local resource unchanged. CI substitutes only fixture IDs and tests P064/P065 positive/negative paths and deny writer operations even with disposable lab owner gate enabled; legacy first-save/replay follows. Added R04_TRUSTED_CONSENT_GATE.md documenting that terminal digest and model-visible confirmation alone are not independent server proof. No Cloud DDL or lab_owners change, no approval authority yet, no writer activation. CI pending.

## R04.7C.10 — trusted approval authority candidate (2026-12-01 ICT)
R04.7C.9 CI 46604330493 at 2902878: 40 unit tests + 72 runtime PASS markers. Live exact baseline P064 21b485951b70d23f9afaf28337cdf033 and P065 9d5e2c4f26056e2a5b3e5ad0d30ad83b; computed proposed session-boundary hashes db25ee8fd8d401f4130038241f76820f and ae071a611967d9247f54715b660606a5, original managed role membership and ACL/config intact. Prepared owner-controlled transaction wrapper with exact pre/post fingerprints, original managed membership gates, no durable writer; hosted wrapper itself not executed. Added local-only approval authority candidate and dormant integration into P064/P065. Independent operator approval is the bounded trust assumption; actual human review/portable channel not yet qualified. CI tests helper ACL and exact claim semantics with snapshot-only guard retained, plus previous local regression/replay. No Cloud approval rows or writer activation, no main merge.

## R04.7C.11 — trusted consent end-to-end candidate (2026-12-01 ICT)
CI 46606456599 on e815db4 SUCCESS: 40 unit +90 runtime markers. Added exact full-request operator review and a disposable-lab-only operation release for manual first-save. Real manifest exercise includes forged valid confirmation without independent row, decline, direct P064 issue denied, substituted manifest, fault injection during registration with rollback of approval/grant/manifest, exact registration retry and verified P05 ledger receipt. The operator fixture is scripted in CI, not independent human-authentication evidence. Hosted session owner wrapper from e815db4 passed read-only rehearsal, not deployed by this checkpoint. Cloud still snapshot-only deployment pending and writer disabled. No main merge.

R04.7C.11 fixture correction before acceptance: use actual newline escapes in the scripted operator review reader, matching private review output. No authorization or acceptance gate changed. Supersede the initial CI dispatch with the corrected SHA.


### R04.7C.11 acceptance and R04.7C.12A hold (2026-12-01 ICT)
CI 46610018460 on f5692b5cbc720c1d39e647fb08757c452c22322c SUCCESS: 40 unit tests, 99 runtime PASS markers, runtime exit 0. Accept synthetic CI only; actual human approval and hosted durable save remain unqualified.

Read-only hosted audit: exact synthetic binding and source, one context/enrollment/source, five read permits, zero consent/grants/attestations/manifests/durable owners/sessions/events/revision, direct and synthetic write false. Both original function fingerprints match; approval schema absent; no permanent SET or CREATE privileges added. Combined patch anchor compatibility verified by read-only calculation. No combined transaction has run. The tooling rejected the proposed combined rehearsal artifact; no executable rehearsal was committed. Hold the security deployment pending independent review and authorized qualification of the exact combined transaction. Do not use disposable lab SQL on Cloud, weaken approval boundaries, or activate the writer.

Acceptance gates: A01 baseline PASS; A02 session boundary compatibility PASS; A03 approval integration compatibility PASS; A04 combined transaction BLOCKED; A05 ACL/RLS, A06 snapshot-only enforcement, A07 rollback, A08 independent post-rollback audit PENDING. No Cloud mutation or main merge. This entry is documentation only.


### R04.7C.12A — supplemental security qualification (2026-12-01 ICT)
CI 46616387175 on 873120031eb0c06a0166b6b0618148d28643e347 SUCCESS: 48 unit tests, 99 runtime PASS markers. CI 46618116015 on eea7e1b13e7c2e56596e4d4b2d3557105de6656a SUCCESS: 48 unit tests, 106 runtime PASS markers, runtime exit 0. Eight operator review negative controls and seven additional catalog/writer-isolation assertions qualified in disposable CI. These include exact reviewed-document binding, display failure, operator ownership and policy, absence of PUBLIC ACLs, helper security configuration, runtime/client privilege denial, and unconsumed approval not opening the snapshot-only gate. No combined hosted transaction artifact qualified; A04 and actual Cloud rehearsal/post-rollback evidence remain blocked. A05/A06 local evidence accepted, hosted acceptance pending. Prior Cloud audit remains historical evidence, not a fresh Cloud observation. No Cloud changes, writer activation, or main merge. Do not repeat equivalent CI as a substitute for the missing authorized deployment rehearsal. Documentation-only checkpoint.


## Workstream A — hosted first-save connection

The private native_bootstrap.hosted_first_save entry point connects the existing fixed pilot Auth, restricted TLS transport, independent exact-request approval channel, durable save engine and scoped authenticated P05 first-save readback. The existing qualification_bridge remains read-only. This is not a writer release, enrollment or approval-storage implementation. It requires the independently authenticated operator capability; the server remains authoritative for claiming the exact persisted approval. Runtime cannot issue a direct P064 grant or register a manifest independently. The initial scoped P065 snapshot fails closed when durable enrollment is absent. No admin SQL fallback, no synthetic direct write, no model tool, no auto-save.

Live database inspection on 2026-12-01: one context and enrollment, two restricted logins, zero durable owners, manifests and events, revision 0, five read permits, approval schema absent, authenticated direct writer disabled. No hosted save executed. The remaining deployment dependency is the authorized combined independent approval and session-bound writer release and the operator-owned approval storage/credentials. Existing disposable SQL is not a hosted migration. Do not create approvals from a model or invoke learning DML using the management connector. No new workstream or acceptance stage.

### A07 project-owner procedure

Use `feat/cloud-save` with the reviewed A07 changes on top of `77edac766810bc7ca6b6ff25401345a653991bb7`. The owner must authorize the exact artifacts for the isolated Supabase project `lltwknjrtxqmsosmjuwv`. The established hosted DDL interface is the project owner's SQL Editor. Use private owner `psql` for DDL only if the deployment review explicitly approves it. The owner needs a verified dashboard CA and TLS enforcement for private database connections. The native terminals require Python 3.12, the pinned dependencies, access to the pinned corpus Git objects, and three separately held database passwords. The learner holds the two existing runtime passwords and the synthetic Auth password. The independent operator holds the new operator password. Keep shell tracing and terminal recording off.

Run these read-only files in the verified project before rehearsal. Require `BASELINE_MATCH`, `exact_binding=true`, `exact_source=true`, revision `0`, zero events and durable owners, four `PASS_CATALOG_ONLY` results, and `READBACK_PERMITS_PRESENT_NOT_WRITE_AUTHORIZED` with all four required reads true.

```text
pilot/chatgpt-issuer/r04-hosted-security-post-rollback-audit.sql
pilot/chatgpt-issuer/r04-hosted-enrollment-audit.sql
pilot/chatgpt-issuer/r04-runtime-catalog-audit.sql
pilot/chatgpt-issuer/r04-first-save-readiness.sql
```

Generate the exact SQL files for deployment review in WSL or Linux, from the repository root.

```bash
set -euo pipefail
umask 077
a07_review=$(mktemp -d)
a07_sql=pilot/chatgpt-issuer
a07_security=$a07_sql/r04-hosted-cloud-security-rehearsal.sql
a07_writer=$a07_sql/r04-hosted-writer-release.sql
test "$(tail -n 1 "$a07_security")" = 'ROLLBACK;'
test "$(tail -n 1 "$a07_writer")" = 'ROLLBACK;'
{ sed '$d' "$a07_security"; sed '0,/^BEGIN;$/d' "$a07_writer"; } > "$a07_review/rehearsal.sql"
sed '$cCOMMIT;' "$a07_security" > "$a07_review/security-deploy.sql"
sed '$cCOMMIT;' "$a07_writer" > "$a07_review/writer-deploy.sql"
sha256sum "$a07_review"/*.sql
```

1. Have the deployment reviewer authorize the checksummed files. In the pilot SQL Editor, execute `rehearsal.sql` as one transaction ending in `ROLLBACK;`. Require no errors and the final in-transaction result `R04_HOSTED_WRITER_CHECKED_REVISION_0`. The preceding phase also emits `R04_HOSTED_SECURITY_CHECKED_WRITER_CLOSED`. Confirm the rollback. Independently rerun the four read-only files in a fresh connection and require the same baseline. A missing final marker, SQL error, metadata drift or baseline mismatch stops deployment.
2. Execute the reviewed `security-deploy.sql` as one transaction. Require `R04_HOSTED_SECURITY_CHECKED_WRITER_CLOSED` and successful commit. Rerun the enrollment, runtime and readback audits. Require the same empty ledger, zero durable owners, and exact runtime ACLs. The two guarded body hashes must be `771cd7d5bb9587c48f2dab95fc29d85d` and `2076cd9d08400e0563b94a55978ef718`. The new `ielts_r04_operator` role must still be `NOLOGIN`.
3. Provision the independent operator password privately before releasing the writer. Use the dashboard CA and the exact pilot Session Pooler if the owner has verified access to it. At the owner `psql` prompt, `\conninfo` must show TLS and the exact pooler. Require `postgres` in all three identity columns. Enter a unique password when `\password ielts_r04_operator` prompts twice. Transfer it only through the owner's private credential channel. Leave the role `NOLOGIN` until the reviewed writer transaction commits.

```bash
env -i PATH="$PATH" TERM="${TERM:-dumb}" \
  PGHOST=aws-1-ap-southeast-1.pooler.supabase.com PGPORT=5432 PGDATABASE=postgres \
  PGUSER=postgres.lltwknjrtxqmsosmjuwv PGSSLMODE=verify-full \
  PGSSLROOTCERT="$HOME/.config/just-ielts/certs/supabase-root.crt" psql -X -W
```

```text
\conninfo
SELECT session_user, current_user, current_database();
\password ielts_r04_operator
\q
```

4. Execute the separately approved `writer-deploy.sql`. Require `R04_HOSTED_WRITER_CHECKED_REVISION_0` and successful commit. Rerun the enrollment, runtime and readback audits. Require exactly one durable owner, an empty ledger at revision `0`, and both `synthetic_write` and `direct_write` false. The procedure preserves the provider-managed memberships and the original P064 and P065 function ACLs. Verify the operator and stored body versions with this read-only query before opening the native terminals.

```sql
SELECT rolname, rolcanlogin FROM pg_roles WHERE rolname='ielts_r04_operator';
SELECT p.oid::regprocedure AS function_signature, md5(prosrc) AS body_hash
FROM pg_proc p WHERE p.oid IN ('ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure,
                             'ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure)
ORDER BY p.oid::regprocedure::text;
```

Expect the operator login to be true and P064/P065 body hashes `9060b4b1b1039f1225607c88aa6d4f2e` and `1181b7aea53e5528c6d5a5b6a4d83980`. Stop if the project owner or the approved DDL interface is unavailable. The management connector and lab profiles do not substitute for the hosted rollback or the owner's review.

5. In each private terminal, prepare the environment. Clear any exported `PG*` settings before invoking the terminal script. The default connection is the exact previously qualified Session Pooler on port 5432. Both PostgreSQL connections enforce `verify-full` with the dashboard CA and TLS on the backend. The operator terminal uses the same checks with its own restricted role. If a reviewed direct connection is available, pass `--mode direct`.

```bash
umask 077
a07_venv=$(mktemp -d)
python3.12 -m venv "$a07_venv"
"$a07_venv/bin/python" -m pip install --disable-pip-version-check \
  -r supabase/p06-1/requirements.txt -r pilot/chatgpt-issuer/native-requirements.txt
while IFS= read -r a07_pg_env; do
  if [[ $a07_pg_env == PG* ]]; then unset "$a07_pg_env"; fi
done < <(compgen -e)
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tutor/p06-6:tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02
```

Learner terminal. Use a fresh path outside the repository. Type `PILOT`, enter credentials at the hidden prompts, acknowledge the presented item with `SEEN`, and review the complete manifest before typing `APPROVE <manifest digest>`. The learner program will write the exact authorization request to a new mode `0600` file and display its request digest.

```bash
a07_learner_dir=$(mktemp -d)
"$a07_venv/bin/python" pilot/chatgpt-issuer/native_first_save_cli.py learner "$a07_learner_dir/request.json"
```

Independent operator terminal. Receive the handoff through a private channel. Compare the request digest to the learner's displayed digest. Review the complete request before typing `APPROVE <request digest>`. Only after `RESULT R04_OPERATOR_APPROVAL_STORED` should the operator tell the learner to enter `STORED`. The approval expires after four minutes and the native Auth session must still be live. For a decline, each terminal can enter `DECLINE` at its confirmation prompt.

```bash
a07_operator_dir=$(mktemp -d)
read -r -p 'Path to the privately received request file: ' a07_received_request
install -m 600 -- "$a07_received_request" "$a07_operator_dir/request.json"
"$a07_venv/bin/python" pilot/chatgpt-issuer/native_first_save_cli.py operator "$a07_operator_dir/request.json"
```

The learner terminal must report the two authenticated P05 receipt lines, `SESSION_OPENED` at revision 1 and `ITEM_INTRODUCED` at revision 2, followed by `RESULT R04_HOSTED_FIRST_SAVE_VERIFIED revision=2`. Record only the minimal acceptance evidence. A decline, missing approval, digest mismatch, expired or failed authentication, receipt mismatch, or `STOP` leaves the run unaccepted. On an uncertain result, preserve the private request and have the owner inspect current revision, manifests and P05 receipts before any retry. The first-save command requires a fresh ledger and cannot be used to replay an uncertain run. Keep the evidence private and reconcile the owner-applied SQL entries before any future migration push.

If the owner needs to close the writer after activation, stop both native terminals and have the owner use the approved incident procedure to drain in-flight restricted save connections. Remove only the exact durable enrollment in an authorized owner transaction. Existing approvals, manifests and ledger receipts remain available for reconciliation.

```sql
BEGIN;
DELETE FROM ielts_p065_private.lab_owners
 WHERE (learner_id,installation_id)=('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae');
ALTER ROLE ielts_r04_operator NOLOGIN;
COMMIT;
```

Run the enrollment audit again and require zero durable owners. If an in-flight save may have completed, use authenticated P05 readback to establish the ledger state.

### Recover an A07 interruption before registration

Use this procedure when the exact hosted writer is already enabled, revision is zero, there are no learning events, grants or manifests, and the original unconsumed approval has expired. The recovery reuses the original event IDs, observation, attestation, and activity revision and digest. The newly authenticated learner reviews the same two events under a new save action. The independent operator reviews a new request that identifies the original approval. PostgreSQL checks this link during the transaction that claims the new approval and registers the manifest. The original approval remains expired and unconsumed.

From the repository root on the reviewed `feat/cloud-save` commit, prepare the two owner artifacts.

```bash
umask 077
a07_review=$(mktemp -d)
a07_patch=pilot/chatgpt-issuer/r04-hosted-first-save-recovery.sql
test "$(tail -n 1 "$a07_patch")" = 'ROLLBACK;' &&
  sed '$cCOMMIT;' "$a07_patch" > "$a07_review/recovery-deploy.sql" &&
  sha256sum "$a07_patch" "$a07_review/recovery-deploy.sql"
```

In the verified pilot project's SQL Editor, the project owner runs the reviewed `$a07_patch` as a single rollback rehearsal. Require `R04_HOSTED_FIRST_SAVE_RECOVERY_CHECKED` and a successful rollback. Then run the separately authorized `$a07_review/recovery-deploy.sql` as a single transaction and require the same marker and a successful commit. Use the read-only enrollment audit to confirm revision zero with zero events, grants and manifests. This is the only deployment artifact for this recovery.

Use the original private request file. If both copies are unavailable, the owner can export it with a read-only connection using the verified dashboard CA and the original approval UUID from the audit. Transfer that private file to the learner.

```bash
umask 077
a07_archive=$(mktemp -d)
read -r -p 'Original approval UUID: ' a07_original_id
env -i PATH="$PATH" TERM="${TERM:-dumb}" \
  PGHOST=aws-1-ap-southeast-1.pooler.supabase.com PGPORT=5432 PGDATABASE=postgres \
  PGUSER=postgres.lltwknjrtxqmsosmjuwv PGSSLMODE=verify-full \
  PGSSLROOTCERT="$HOME/.config/just-ielts/certs/supabase-root.crt" \
  psql -X -W -At -v ON_ERROR_STOP=1 -v approval_id="$a07_original_id" \
    -o "$a07_archive/original.json" -f - <<'SQL'
SELECT jsonb_build_object('scope',scope,'body',request_body)
FROM ielts_r04_approval.approvals
WHERE approval_id=:'approval_id'::uuid AND approved_revision=0
  AND consumed_xid IS NULL AND expires_at<=statement_timestamp();
SQL
test -s "$a07_archive/original.json" && chmod 600 "$a07_archive/original.json"
```

In both private terminals, use the environment setup in step 5 above. In the learner terminal, supply the original mode `0600` file and use a new path for the new request.

```bash
a07_recovery=$(mktemp -d)
read -r -p 'Path to the original private request file: ' a07_original
"$a07_venv/bin/python" pilot/chatgpt-issuer/native_first_save_cli.py \
  learner "$a07_recovery/request.json" --recover-from "$a07_original"
```

Type `PILOT`, sign in, and confirm the displayed manifest with `APPROVE <manifest digest>`. Send the new request and its digest through the private handoff. In the independent operator terminal use the existing operator command on the **new** request.

```bash
a07_operator_dir=$(mktemp -d)
read -r -p 'Path to the newly received request: ' a07_received_request
install -m 600 -- "$a07_received_request" "$a07_operator_dir/request.json"
"$a07_venv/bin/python" pilot/chatgpt-issuer/native_first_save_cli.py operator "$a07_operator_dir/request.json"
```

After `R04_OPERATOR_APPROVAL_STORED`, the learner enters `STORED` while the approval and new Auth session are still live. Accept only the two original P05 receipts at revisions 1 and 2 and `R04_HOSTED_FIRST_SAVE_VERIFIED revision=2`. If registration or execution is uncertain, inspect the exact manifest and P05 receipts before another attempt. This command is scoped to recovery before registration.
