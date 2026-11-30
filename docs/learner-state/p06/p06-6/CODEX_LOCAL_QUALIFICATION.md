# P06.6C — Codex local qualification (stage 1)

TRIGGER: Start actual client transport proof after shared reference bridge passes synthetic CI. Do not treat it as a live learner installation.

MUST READ: [P02.1B compatibility matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md), [P06.6 plan](P06_6_IMPLEMENTATION_PLAN.md), [shared bridge evidence](SHARED_ADAPTER_BRIDGE.md).

APPLY: Previous P02 probe used Codex CLI 0.172.0 on loopback HTTP. Official [MCP documentation](https://developers.openai.com/codex/mcp) describes Streamable HTTP and environment-sourced bearer credentials; [app-server reference](https://developers.openai.com/codex/app-server) documents discovery and calls. Reviewed 2026-11-30. Documentation does not establish actual user installation eligibility.

EXECUTE: CI profile p066-codex-read installs the exact historical CLI in a fresh temporary directory on a GitHub-hosted runner, checks its version, and runs protected P02 --codex fixture in a disposable worktree. Verify three-tool discovery, authenticated synthetic profile and receipt reads, cross-owner receipt isolation, and restricted tool inventory. No account login, model turns, personal learner data or hosted issuer. Output restricted to fixed assertions.

LIMIT: Actual CLI transport requalification against historical P02 read fixture, not P06.6 write test or P06.5 production read. No current account entitlement, desktop client, OAuth, native confirmation, cache isolation or cross-client write proof. P06.6B reference CI passed; actual platform UI and provenance remain open. Binary availability and historical protocol compatibility must be demonstrated by new run. No live capability flag upgraded.

OUTPUT: Record exact SHA, CLI version and CI summary. Next qualify P06 learner-state read contract through actual local client, then native confirmation and receipt lifecycle before write qualification.
