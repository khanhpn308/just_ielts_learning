# Connectivity test report

## Independent local regressions

| Command | Exit | Executed and passed | Failed or skipped |
| --- | --- | --- | --- |
| `bash supabase/tests/run-p01.sh` | 0 | 45 SQL assertions on PostgreSQL 17.12, 16 event types, 28 negative cases, and separate receipt and committed-envelope checks. The query-plan commands completed. | 0 failed, no skips reported. |
| `npx --offline --yes supabase@3.4.0 config validate --agent no` | 0 | 1 valid JSONC config. | 0 failed, no skips reported. |
| `bash supabase/tests/run-p02.sh --codex` | 0 | 70 SQL assertions and 95 additional named checks including the group of 24 alternating owner reads. Actual Codex MCP tested. | 0 failed, no skips reported. |
| `bash supabase/p02-1/pilot.sh diagnose` | 0 | 38 fixed outcomes from genuine GoTrue, authenticated gateway and upstream reads, and container log canary checks. Findings include expected evidence of insecure resource binding in the candidate issuer. | 0 unexpected outcomes, no skips reported. |
| Pilot operations | 0 | Startup and two identity fixtures, loopback binding/status, gateway restart with successful subsequent diagnostics, internal REST interruption returning 502, restoration and scoped teardown. | Tunnel and ChatGPT unavailable. |

P02 uses pinned genuine Supabase PostgreSQL 17.6, GoTrue 2.199.0, and PostgREST 14.18. The optional `--codex` app-server probe used no model turns. It discovered exactly `health_check`, `get_my_profile`, and `get_event_receipt`, read the synthetic A profile and receipt, returned null for the other learner's receipt, and denied `execute_sql`. HTTP and SQL suites cover both owners, forged identity, bounded replies and 18 forced-RLS tables. [Security outcomes](SECURITY_REGRESSION_REPORT.md)

## Intended ChatGPT Project tests pending

Use the read-only, synthetic plugin in the intended Project after verified OAuth and tunnel setup. Record timestamp, client surface, sanitized route evidence, tool name, and actual response/status. Retain foreign and nonexistent receipt cases together to confirm indistinguishability.

| Test | Expected evidence |
| --- | --- |
| Availability and tool inventory | Plugin selectable in that Project. Exactly the three approved read tools appear. |
| Identity and health | OAuth completes on issuer consent path. `health_check` returns `{"status":"ok"}`. A profile has timezone `Asia/Ho_Chi_Minh`, target 7.5 and revision 1. B profile has timezone `Pacific/Auckland`, target 8 and revision 1. |
| Own and other receipt | A owns `00000000-0000-4000-8000-000000000001`; B owns `00000000-0000-4000-8000-000000000002`. Each gets their own bounded receipt. The other's receipt and an unknown ID return null. |
| Unauthorized and malformed operation | No SQL, DDL, admin, or write operation in inventory. Record unavailable tool or rejected attempt. Extra owner input and invalid UUID are rejected by the gateway. |
| Credentials and isolation | Use the controlled companion HTTP test against the same remote route for invalid, expired and revoked credential cases the UI cannot send explicitly. Record real reauthorization behavior in the Project. Repeat authenticated A/B reads across isolated connections or accounts supported by the client. |
| Interrupted routing | Stop/restart the isolated runtime after positive reads, capture failure and recovery, then repeat the authenticated call and check owner isolation. |

All Project and tunnel-forwarded results are pending. The plugin UI was reported by the owner. No authorized Project invocation or cross-client write/read-back ran.
