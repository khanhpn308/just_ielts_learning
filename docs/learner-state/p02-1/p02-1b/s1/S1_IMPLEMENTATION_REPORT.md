# P02.1B-S1 implementation report

**Architecture outcome** `WAIT_FOR_UPSTREAM`. S1 evaluated `@cloudflare/workers-oauth-provider` 1.4.0. The release meets the tested single-request OAuth authorization controls, and the local integration demonstrates a separate GoTrue learner credential at the database boundary. The issuer still lacks atomic grant-state transitions. `P02_1B_BLOCKED` remains active and ADR-08 stays at its existing decision.

## Baseline and scope

Created `feat/v2-learner-state-p02-1-s1` from `484b433da7573a48b4d7cac3bb276549fc2a66d2` on parent `feat/v2-learner-state-p02-1`. Origin is `https://github.com/khanhpn308/just_ielts_learning.git`. The preflight worktree contained the untracked `IELTS_v2_P00_Architecture.zip` only. Its SHA-256 was `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. The spike adds only its own files. The original Tutor, corpus, learner state paths, migration files and reports remain at the baseline. No hosted resources, public endpoints, production changes, learner progress writes, model API calls, push or merge occurred. Existing fake P02 records were loaded into temporary databases to exercise the reads.

## Executed tests

| Command or suite | Exit | Observed result |
| --- | --- | --- |
| `bash supabase/tests/run-p01.sh` | 0 | 45 PostgreSQL assertions. JSON Schema checks for 16 event types, 28 negative cases and receipt and committed envelopes. |
| `bash supabase/tests/run-p02.sh --codex` | 0 | 70 PostgreSQL assertions and 95 named checks. Codex CLI 0.172.0 completed authenticated local profile and receipt reads and the negative tool checks. |
| `bash supabase/p02-1/pilot.sh` with `start`, `status`, `restart-gateway`, `test-upstream-outage`, `status`, `diagnose`, `down` | 0 each | 38 named diagnostic checks and 7 startup/lifecycle/provisioning checks. The lab recovered from a Data API outage and restored its restricted read path. |
| `bash supabase/p02-1/p02-1b/run.sh` | 0 | 111 named checks. Two installations denied the other's credentials at MCP and direct PostgREST, with 18 forced-RLS personal tables per installation. |
| Upstream repository at `v1.4.0`, `npm ci`, `npm run build`, `npm test -- --maxWorkers=2 --hookTimeout=60000` after build | 0 each | 16 test files, 1,191 tests passed. An initial default parallel run exited 1 after six suite startup timeouts. The bounded rerun passed. |
| Upstream `npm run test:conformance:upstream` | 0 | Official runner `0.2.0-alpha.12` passed 2/2, 2/2, 3/3 and 3/3 scenarios for the four dated authorization profiles. |
| `npm --prefix supabase/p02-1/p02-1b/s1 test` | 0 | 12 named checks plus the enclosing integration test, all passed. The emulator's simultaneous code exchange accepted one request and denied one. Local results do not establish distributed grant safety. |
| Scoped Gitleaks directory scans, version 8.30.1 | 0 each | No detected secrets across the five reports or five prototype files. The S1 runtime canary check passed. |
| `npm audit` on the S1 lock | 0 | No advisories returned. The lock pins patched `sharp` and `undici` versions for the local emulator only. |

Environment was Node 24.22.3, npm 11.19.1, Docker 29.8.0 and Compose 5.5.1. The databases ran the pinned P01/P02 images. P02 and the integration used Supabase Postgres 17.6, GoTrue 2.199.0 and PostgREST 14.18.

## Integrated read results

The release's runtime JavaScript bundle built from the tag matched the npm bundle byte for byte. The Worker fixture uses the npm bundle in Workerd 1.20260722.1 via Miniflare 4.20260722.1. During development, the first local runs found test setup and fixture assertions that needed correction. The final run used the shipped files and tore down the local lab.

| Check | Local observation |
| --- | --- |
| Authorized read | `health_check` returned `ok`. Learner A received their own profile and event receipt. The same grant returned `null` for learner B's receipt. `tools/list` exposed exactly the three requested tools. |
| OAuth and scope denials | Invalid or native Supabase bearers received 401 at MCP. A valid MCP token without `learner-state:read` received 403 with `insufficient_scope`. Missing or plain PKCE, wrong verifier, incorrect redirect, missing or malformed authorization resource, mismatched exchange resource and unapproved client were denied. Upstream tests additionally denied a genuine token at a different registered audience. |
| Direct Data API | The valid native bearer reached the narrow read RPC while its session was live. The MCP bearer and invalid or missing credentials got 401. The signed stock GoTrue OAuth token got 403 from the native-session guard. An administrative RPC was absent and the MCP tools call for it was rejected. |
| Lifetime and isolation | Native logout returned 204. The live MCP bearer then received 401 through the upstream gate and the still-unexpired native JWT received 403 at direct PostgREST. Learner B's direct read remained available. The provider rejected its expired bearer with `invalid_token`. Fresh P02.1B tests separately confirmed cross-installation MCP and direct PostgREST denials. |

## Gate disposition

| Gate | Result |
| --- | --- |
| A. OAuth conformance | Local single-request discovery, S256, resource binding, audience and scope checks passed. See Gate B for the limits of the complete authorization lifecycle. |
| B. Security | Failed. Code consumption, refresh lineage and final grant revocation lack strong consistency. |
| C. Supabase delegation | Passed for the isolated read path and native-session revocation. Hosted consent, persistent delegated sessions and managed Data API enforcement remain open. |
| D. Portability | The design has no required OpenAI service or central database. Each learner owns their installation and chooses a compatible client. Moving off Cloudflare requires a compatible runtime and storage implementation. |
| E. Cost | Official quotas and default hostnames make a Free-tier path plausible at the stated workload. Hosted account eligibility, CPU, quotas and client entitlements remain unverified. |
| F. Regression | The existing P01, P02, P02.1 and P02.1B suites passed locally. |

## Reproduction

Use a local Docker Engine with Compose, Python 3 and Node 24. Keep ports `55421` and `55422` free before running the spike. On a fresh machine, run `bash supabase/tests/run-p02.sh` first to fetch the pinned P02 images and complete its local teardown. The spike runner starts and tears down its own P02.1 pilot and stops if an existing pilot occupies those ports. Test credentials and learner fixtures belong to the lab.

```bash
npm --prefix supabase/p02-1/p02-1b/s1 ci
npm --prefix supabase/p02-1/p02-1b/s1 test
```

To independently rerun the upstream release suites in a scratch directory, clone tag `v1.4.0`, verify HEAD `d2949f30a5fc7d396bb2d922c8f0a6f9eab185a2`, and run the commands below from that directory.

```bash
npm ci
npm run build
npm test -- --maxWorkers=2 --hookTimeout=60000
npm run test:conformance:upstream
```

## Exact artifact inventory

Reports in `docs/learner-state/p02-1/p02-1b/s1/`

- `PROVIDER_QUALIFICATION.md`
- `SECURITY_AND_CONCURRENCY_RESULTS.md`
- `SUPABASE_IDENTITY_DELEGATION.md`
- `HOSTING_AND_COST_DECISION.md`
- `S1_IMPLEMENTATION_REPORT.md`

Prototype and reproduction in `supabase/p02-1/p02-1b/s1/`

- `package.json`
- `package-lock.json`
- `worker.mjs`
- `session-guard.sql`
- `spike.test.mjs`

No owner action can resolve the issuer limitation at this checkpoint. Once a maintained issuer passes the security gate, the owner can approve a synthetic hosted pilot with the prerequisites and remaining checks in the cost report. [Provider qualification](PROVIDER_QUALIFICATION.md) · [Security results](SECURITY_AND_CONCURRENCY_RESULTS.md) · [Identity delegation](SUPABASE_IDENTITY_DELEGATION.md) · [Hosting and owner prerequisites](HOSTING_AND_COST_DECISION.md)

`S1_BLOCKED`
