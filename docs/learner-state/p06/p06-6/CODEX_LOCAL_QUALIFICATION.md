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


## Stage 2 — verified Codex retrieval CI evidence (2026-11-30)

Run [46420080992](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46420080992), job `141852678477`, tested SHA `e423cd5c857355d3d4b246d0813647e459674149`, profile `p066-codex-retrieval`: workflow and job completed successfully, including summary publication and artifact upload. Exact bounded summary:

```text
p066-codex-retrieval	0	75	0	80
profile_result	PASS
```

Exit 0, 75 PASS markers, zero unittest cases, 80 seconds; profile PASS at 2026-11-30T12:36:58.1705593Z. The pinned Codex CLI 0.172.0 runner gates on exact discovery of 17 P06.1 read tools and four representative actual app-server reads (profile, session summary, event receipt, due reviews), matching the direct protocol client, with surrounding synthetic fixture integrity assertions. This is not 75 Codex calls or 17 actual Codex tool calls.

Artifact metadata verified: ID `15377974587`, name `validation-46420080992-1`, 298 bytes, digest `sha256:99772f82e974a5d94418482e8756f0f88cd47bae43c3eca98484bf4f70bdd9d1`, created 2026-11-30T12:36:59Z, expires 2026-12-03T12:36:58Z, not expired at verification; associated run and SHA match. Artifact bytes were not independently downloaded.

Disposition: `P06_6C_RETRIEVAL_PASS` for synthetic local read qualification only. Native UI and confirmation, write and receipt lifecycle qualification, live learner/account qualification, hosted OAuth and cross-client validation remain open. No production or main merge authorized.


## Stage 3A — private native review and receipt lifecycle (pending CI)

The separate reference review function displays the full bounded inert save preview to private caller-owned streams, flushes it, and requires an exact explicit approval line bound to the displayed digest. Decline, EOF, wrong digest and display failures cannot register through this function. A successful approval only registers a plan; native selection and execution are separate. The real P06.5 synthetic lab tests refusal without writes, registration, restart, explicit execution and exact receipt retry/recovery. The scripted CI learner is not a human or a Codex UI; the reference function cannot authenticate its streams. Do not register it as a model tool or connect untrusted input. The actual Codex native interaction channel, user identity and model/client trace boundary are still unqualified. No live write capability or production connection is enabled. Profile `p066-native-review` runs unit and synthetic runtime tests. Pending CI evidence.
