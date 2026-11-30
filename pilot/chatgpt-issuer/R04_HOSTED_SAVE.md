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
