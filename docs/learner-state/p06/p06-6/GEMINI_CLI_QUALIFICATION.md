# P06.6E — Gemini CLI and core synthetic qualification

TRIGGER: Independent synthetic client work; no live learner or Google account.

MUST READ: [Gemini MCP guide](https://geminicli.com/docs/tools/mcp-server/), [CLI release 0.71.1](https://github.com/google-gemini/gemini-cli/releases/tag/v0.71.1), [MCP list implementation](https://github.com/google-gemini/gemini-cli/blob/main/packages/cli/src/commands/mcp/list.ts), [P06.6 plan](P06_6_IMPLEMENTATION_PLAN.md).

APPLY: CLI mcp list establishes connection status, not tool calls. A separate explicit probe uses Gemini CLI core's transport and MCP SDK read calls. This is core-library evidence, not actual Gemini model tool selection or native UI. Pin CLI and core 0.71.1, use isolated temporary configuration and synthetic bearer only. No account sign-in, model requests, live credentials or writes through model tools. No production modification.

EXECUTE: p066-gemini-readback reuses the verified Codex/native synthetic fixture, adding actual Gemini CLI connection and core transport checks at before approval, registered, committed, and foreign-owner read checkpoints. Compare exact responses to Codex and direct MCP and retain the original history and receipt assertions. Do not mark success until CI returns evidence. Antigravity IDE and Gemini Chat remain separately documented-only; no equivalent claim from Gemini CLI.

OUTPUT: record exact commit, test result and limitations. AC-15/17 and actual platform UI remain open.


## Probe correction before second CI

Source inspection confirmed the accepted retrieval endpoint is `/mcp/retrieval-v1`, not `/mcp`. Correct the loopback path guard to exactly match the accepted endpoint. Keep all comparison assertions. Add bounded phase labels and source-line diagnostics for the Gemini probe. This is a test harness correction, not a backend modification. The first run remains separate evidence and must not be credited as PASS if unsuccessful.
