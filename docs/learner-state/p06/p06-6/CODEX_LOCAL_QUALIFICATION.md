# P06.6C — Codex local qualification (stage 1)

TRIGGER: Start actual client transport proof after shared reference bridge passes synthetic CI. Do not treat it as a live learner installation.

MUST READ: [P02.1B compatibility matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md), [P06.6 plan](P06_6_IMPLEMENTATION_PLAN.md), [shared bridge evidence](SHARED_ADAPTER_BRIDGE.md).

APPLY: Previous P02 probe used Codex CLI 0.172.0 on loopback HTTP. Official [MCP documentation](https://developers.openai.com/codex/mcp) describes Streamable HTTP and environment-sourced bearer credentials; [app-server reference](https://developers.openai.com/codex/app-server) documents discovery and calls. Reviewed 2026-11-30. Documentation does not establish actual user installation eligibility.

EXECUTE: CI profile p066-codex-read installs the exact historical CLI in a fresh temporary directory on a GitHub-hosted runner, checks its version, and runs protected P02 --codex fixture in a disposable worktree. Verify three-tool discovery, authenticated synthetic profile and receipt reads, cross-owner receipt isolation, and restricted tool inventory. No account login, model turns, personal learner data or hosted issuer. Output restricted to fixed assertions.

LIMIT: Actual CLI transport requalification against historical P02 read fixture, not P06.6 write test or P06.5 production read. No current account entitlement, desktop client, OAuth, native confirmation, cache isolation or cross-client write proof. P06.6B reference CI passed; actual platform UI and provenance remain open. Binary availability and historical protocol compatibility must be demonstrated by new run. No live capability flag upgraded.

OUTPUT: Record exact SHA, CLI version and CI summary. Next qualify P06 learner-state read contract through actual local client, then native confirmation and receipt lifecycle before write qualification.


## P06.6C initial Codex read — verified CI evidence (2026-11-30)

Run [46419272604](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46419272604), profile `p066-codex-read`, tested SHA `bb20013e2a6d7519b43b6a8dd7cec1729153297d`, job `141849902857`: completed successfully. Bounded summary (exact tab-separated fields):

```text
p066-codex-read	0	7	0	46
profile_result	PASS
```

Exit 0, seven PASS markers, zero unittest cases, 46 seconds; profile PASS at 2026-11-30T12:31:25.2064702Z. The tested runner gates on Codex CLI 0.172.0 and successful historical P02 synthetic read fixture, including exact three-tool discovery, own profile and receipt, cross-owner receipt denial and administrative denial. Artifact metadata verified: ID `15377439375`, name `validation-46419272604-1`, 294 bytes, digest `sha256:2680973165b8ced84876e40022c75063d3f1a1b2a9ada91ca2a07e1e4af52fbb`, created 2026-11-30T12:31:26Z, expires 2026-12-03T12:31:25Z, not expired at verification; associated run and SHA match. Artifact contents not independently downloaded.

Disposition: `P06_6C_HISTORICAL_READ_PASS`. Actual CLI transport against historical P02 synthetic fixture only. P06 learner-state read contract, P06.6 writes, native UI/confirmation, cache/trace isolation, hosted OAuth and cross-client qualification remain open. No production or main merge authorized.


## Stage 2 — P06.1 retrieval through actual Codex (pending CI)

Profile `p066-codex-retrieval` installs the same pinned Codex CLI 0.172.0 and uses the actual app-server on a disposable GitHub runner, with no model turns. It exercises exact discovery of the 17 read tools and four representative reads (profile, session, receipt and due reviews) against the existing P06.1 synthetic MCP service; responses must match the authoritative protocol client. The historical P06.1 scenario also checks the complete read contract and unchanged owner revisions and history hashes. The accepted U1 migration sequence is installed, but no new backend changes are introduced. No user account, hosted OAuth, native confirmation or write capability is qualified. No claim that all 17 tools were called via Codex. Results pending.
