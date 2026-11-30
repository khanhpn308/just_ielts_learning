# P06.6E — Gemini CLI and core synthetic qualification

TRIGGER: Independent synthetic client work; no live learner or Google account.

MUST READ: [Gemini MCP guide](https://geminicli.com/docs/tools/mcp-server/), [CLI release 0.71.1](https://github.com/google-gemini/gemini-cli/releases/tag/v0.71.1), [MCP list implementation](https://github.com/google-gemini/gemini-cli/blob/main/packages/cli/src/commands/mcp/list.ts), [P06.6 plan](P06_6_IMPLEMENTATION_PLAN.md).

APPLY: CLI mcp list establishes connection status, not tool calls. A separate explicit probe uses Gemini CLI core's transport and MCP SDK read calls. This is core-library evidence, not actual Gemini model tool selection or native UI. Pin CLI and core 0.71.1, use isolated temporary configuration and synthetic bearer only. No account sign-in, model requests, live credentials or writes through model tools. No production modification.

EXECUTE: p066-gemini-readback reuses the verified Codex/native synthetic fixture, adding actual Gemini CLI connection and core transport checks at before approval, registered, committed, and foreign-owner read checkpoints. Compare exact responses to Codex and direct MCP and retain the original history and receipt assertions. Do not mark success until CI returns evidence. Antigravity IDE and Gemini Chat remain separately documented-only; no equivalent claim from Gemini CLI.

OUTPUT: record exact commit, test result and limitations. AC-15/17 and actual platform UI remain open.


## Probe correction before second CI

Source inspection confirmed the accepted retrieval endpoint is `/mcp/retrieval-v1`, not `/mcp`. Correct the loopback path guard to exactly match the accepted endpoint. Keep all comparison assertions. Add bounded phase labels and source-line diagnostics for the Gemini probe. This is a test harness correction, not a backend modification. The first run remains separate evidence and must not be credited as PASS if unsuccessful.


## CLI connection failure and isolated workspace trust correction

Run [46433612319](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46433612319) (#22), SHA `39653152b68ae945cd9fc661914d843270d4b403`: exit 1, 18 PASS markers, 112 seconds, failure before approval. Run [46433871851](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46433871851) (#23), SHA `6775dbe9e5fa12cec1fffdc5618314f57e14246a`: exit 1, 18 PASS markers, 125 seconds, control phase `gemini_cli_list`, AssertionError, artifact metadata 15385932122. Neither run reached Gemini core read-back. No backend failure inferred. Pinned [CLI source](https://github.com/google-gemini/gemini-cli/blob/v0.71.1/packages/cli/src/commands/mcp/list.ts) requires trusted workspace even for remote MCP connection. Its [trust tests](https://github.com/google-gemini/gemini-cli/blob/v0.71.1/packages/cli/src/config/trustedFolders.test.ts) define exact-path TRUST_FOLDER entries and the private trust-file override. Add an exact trust entry only for the freshly created disposable test directory, keep folder trust enabled, retain synthetic bearer and existing assertions, and emit only fixed diagnostic categories. This is a candidate correction; cause and result must be confirmed in CI. No change to personal configuration or global trust policy.
