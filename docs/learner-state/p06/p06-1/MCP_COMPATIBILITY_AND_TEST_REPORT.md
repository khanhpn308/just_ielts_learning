# MCP compatibility and test report

Executed locally on 2026-11-30. Docker Engine reported 29.8.0.

## Reproduce the local run

Use Python 3.12 and local Docker Compose with the pinned P05 images. Test data, signing material and tokens are generated for each run. The P06.1 mode provisions two disposable databases and Auth installations, applies the historical migrations, and loads canonical synthetic events through the historical write fixture lane. The gateway itself has no write path. The runner tears down both projects on exit.

```sh
python3.12 -m venv /tmp/ielts-p061-venv
. /tmp/ielts-p061-venv/bin/activate
python3.12 -m pip install -r supabase/p06-1/requirements.txt
bash supabase/tests/run-p05.sh --mcp
P06_CODEX=1 bash supabase/tests/run-p05.sh --mcp
```

The final command requires an installed, authenticated Codex CLI. It uses an ephemeral read-only invocation from a temporary working directory and ignores inherited Codex configuration. The MCP bearer enters through the child process environment. The probe verifies actual completed MCP events and checks each returned P05 operation and status. A blocked Codex invocation is recorded separately from protocol evidence. The installed help accepted Streamable HTTP `--url` and `--bearer-token-env-var`. The runner uses the corresponding URL and bearer environment setting via `-c`. [Codex MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## Client evidence

| Client | P06.1 verification |
| --- | --- |
| Local Python protocol client | Actual Streamable HTTP lifecycle, closed and self-contained discovery schemas, all 16 reads and negative cases against local GoTrue and PostgreSQL-backed PostgREST |
| Local Codex CLI 0.172.0 | Actual authenticated `get_due_reviews`, `get_my_profile`, `get_session_summary` and `get_event_receipt` completions on `/mcp/retrieval-v1` |
| P02 historical HTTP client | Actual legacy profile and receipt on `/mcp`. Both preserved the historical text format and legacy field sets |
| ChatGPT web Project custom MCP | Hosted learner authorization blocked. The historical tunnel proof covered demo connectivity |
| Antigravity App or IDE | P06.1 runtime unverified. Documentation evidence only |
| Gemini Apps Chat and Gemini CLI | P06.1 runtime unverified on either client. Documentation evidence only |

Current vendor documentation describes configuration and eligibility separately for each client. [ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) · [Antigravity](https://antigravity.google/docs/mcp/) · [Gemini Apps](https://support.google.com/gemini/answer/17209137) · [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/)

Hosted client and grant status is tracked separately in the [P02.1B matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md). P06.1 advertises only `2025-06-18`. The local protocol tests explicitly offer another revision, adopt the server revision and reject an unsupported version header.

## Evidence coverage

The protocol client compares every versioned tool result with the authoritative direct P05 result. It checks distinct exact same-day sessions, foreign owner item/session/receipt behavior, missing operation permissions and separate large-page permission. It checks credentials across two independent installations with separate databases, Auth signers, owners, and cursor keys. Both use the same test issuer label required by the historical lab fixture. The database enforces each operation permit and invalidates incompatible cursors. Tests exercise altered cursor bytes, owner, operation, filters and limit, plus stale revision and continuation. The stale fixture uses a separate committed P03 operator transaction after the first page.

The authentication checks use real GoTrue and the P05 session predicate. Signed local negative fixtures isolate wrong issuer, audience, expiry, anonymous status and forbidden claims. A native session is actually revoked in Auth and its already initialized MCP session loses discovery. Outage coverage stops the actual retrieval listener. A separate local HTTP fixture covers malformed or oversized responses, a PostgREST cancellation code and redirect behavior. These fault injections supplement the real backend tests.

The runtime checks compare owner revisions and 18 projection and ledger SHA-256 hashes before and after the ordinary protocol, Codex and denial reads. Intentional fixture mutations are bracketed separately. The test inspects disposable service logs for generated credentials and private canaries. No raw client transcript belongs in this report.

## Initial local regressions

Counts below are runner-reported pass markers or the explicit schema-case counts. The pass markers include fixture and replay assertions when the runner reports them.

| Suite | Command | Exit | Evidence |
| --- | --- | ---: | --- |
| P01 | `bash supabase/tests/run-p01.sh` | 0 | 45 SQL assertions, 16 event types, 28 negative schema cases, receipt and committed envelope checks |
| P02 | `bash supabase/tests/run-p02.sh` | 0 | 90 pass markers |
| P02.1 | `bash supabase/p02-1/pilot.sh` with `start`, `diagnose`, `test-upstream-outage`, and `down` | 0 each | 42 pass markers |
| P02.1B | `bash supabase/p02-1/p02-1b/run.sh` | 0 | 111 pass markers, including separate OAuth lab installations |
| P03 | `bash supabase/tests/run-p03.sh` | 0 | 80 pass markers |
| P04 | `bash supabase/tests/run-p04.sh` | 0 | 179 pass markers, including matching replay manifests |
| P05 retrieval | `bash supabase/tests/run-p05.sh --smoke` | 0 | 56 pass markers, including independent authorization, read integrity and concurrent snapshot checks |
| P05 scale | `bash supabase/tests/run-p05.sh --scale` | 0 | 7 pass markers, eight warm benchmark cases and two shared-buffer-cold cases |
| P03–P05 combined retry | `PATH="/tmp/ielts-p061/venv/bin:$PATH" bash /tmp/ielts-p061/run-p05-long.sh` | 0 | 230 pass markers, two matching replay manifests, eight warm and two cold benchmark cases |
| P06.1 | `PATH="/tmp/ielts-p061/venv/bin:$PATH" P06_CODEX=1 bash supabase/tests/run-p05.sh --mcp` | 0 | 70 pass markers, including four actual Codex reads and two fully provisioned P05 installations |

The P06.1 run captured owner revisions 16 and 0 both before and after the ordinary protocol and Codex reads. The aggregate SHA-256 of the 18 named relation hashes was `669ef54bc2e969af2b76b7fcce62ce0ddc95d57c0e10f330e1c455ae6f9a9b4b` at both checkpoints. It retrieved 39 error occurrences across byte-limited pages containing maximum-length multibyte notes. Every page carried the same revision and preserved the continuation. The test also preserved an injected P05 byte-budget rejection as a tool error.

The standalone P05 scale run measured warm database p95s of 19.889 ms for due-first and 52.681 ms for monthly summary. The shared-buffer-cold p95s were 24.080 ms and 98.970 ms. The byte-capped error page was 61,936 bytes, with 41 rows per measured page. These are isolated local measurements. AC-11 remains open.

The first complete P05 command, `bash supabase/tests/run-p05.sh`, exited 1 after 134 pass markers. The inherited P04 stage received HTTP 403 with SQLSTATE `42501` during an evidence-denial fixture near the 300-second lab credential lifetime. The standalone P04 run completed successfully. A separate combined retry used an isolated compose overlay with `GOTRUE_JWT_EXP: 1800`. It used a temporary copy of the same runner, with its repository root set explicitly and the overlay added after the existing Compose files. Both mixed-policy recovery passes produced the same 16-relation manifest with 458 canonical events and 175 batches. The combined retry measured warm database p95s of 7.865 ms and 32.020 ms for due-first and monthly summary. The corresponding shared-buffer-cold p95s were 18.331 ms and 80.158 ms. Both modes met the prior P05 local database targets. The tracked Auth configuration and migrations were preserved.

## HTTP 403 investigation

The P04 vector loop renewed its working bearer internally. The next phase received the original bearer and could reuse it with only slightly more than 60 seconds left. Several rounds of fixture setup and evidence checks could then exhaust the remaining lifetime. The test runner now carries the current bearer across that handoff and uses its existing GoTrue reauthentication helper before longer groups and within the evidence loop. The helper checks that the fresh sign-in belongs to the same synthetic owner.

The original trace captured the HTTP status and SQLSTATE. The targeted comparison reproduced both using the same approved assessment fixture and the native session claims of a synthetic learner. It sets only the synthetic JWT expiry to one second in the past to exercise the window in which PostgREST's clock-skew allowance can admit a request to PostgreSQL. The RPC returned HTTP 403 with SQLSTATE `42501`. The fixture then signed in again through GoTrue and submitted the same batch. The evidence gate returned `ASSESSMENT_EVIDENCE_REQUIRED`. The owner revision and vocabulary projection matched before and after both attempts, and the receipt remained absent. Both the standalone P04 and combined P05 runner reproduced this result. [PostgREST JWT validation](https://docs.postgrest.org/en/v14/references/auth.html) · [Supabase Auth sessions](https://supabase.com/docs/guides/auth/sessions)

The fix is confined to `supabase/tests/p04_http.py`. The publication runs used the existing 300-second Auth lifetime. The runtime gateway and historical authorization SQL retain their original checks. A runtime request is never automatically retried after an authorization denial.

## Publication revalidation

The publication runs used the pinned dependencies from `supabase/p06-1/requirements.txt`.

| Suite | Command | Exit | Evidence |
| --- | --- | ---: | --- |
| P04 | `bash supabase/tests/run-p04.sh` | 0 | 181 pass markers, confirmed JWT expiry comparison and matching replay manifests |
| P03–P05 combined | `bash supabase/tests/run-p05.sh` | 0 | 234 pass markers, confirmed expiry comparison, two matching replay manifests, eight warm and two cold benchmark cases |
| P06.1 | `P06_CODEX=1 bash supabase/tests/run-p05.sh --mcp` | 0 | 70 pass markers, all four requested Codex CLI 0.172.0 calls, 16 direct P05 comparisons and two independent local installations |

The combined run used the default 300-second JWT lifetime and the tracked Compose files. Warm database p95s were 6.260 ms for the first due page and 39.496 ms for the monthly summary. The shared-buffer-cold p95s were 21.039 ms and 83.343 ms.

The P06.1 run matched owner revisions 16 and 0 and the aggregate SHA-256 `94306970f4cc62ba43cce8a9bfcea408a395e0a085786bd35211497ffea37fef` for the 18 relation hashes before and after protocol and Codex reads.

## Scoped scans

Ruff on the gateway, P04 harness and P06.1 tests, Bash syntax validation of the runner, and `git diff --check` exited 0. Gitleaks 8.30.1 ran with redaction over the 13 staged artifacts and reported zero leaks. Automated runtime checks looked for actual synthetic credentials and private evidence canaries in tool results and lab service logs. They found none. The six reports and their local links were checked.
