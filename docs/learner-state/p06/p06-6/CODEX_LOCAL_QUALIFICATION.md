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


## Stage 3A — verified reference native review evidence

Run [46429247879](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46429247879), job 141884265818, profile p066-native-review, tested SHA `48f40053f53c46d140ac8103499f2a7ba26fc306`: completed successfully. Bounded log summary: p066-native-review-unit exit 0 / 6 unittest cases / 0 seconds; p066-native-review-runtime exit 0 / 9 PASS markers / 60 seconds; profile_result=PASS. Artifact metadata verified: 15384616551, validation-46429247879-1, not expired; contents not independently downloaded. The tested private reference function requires an explicit exact review response; refusal and display failure tests do not authorize a save, and the real synthetic runtime verifies registration, selection, execution and exact receipt recovery without duplicate events. Main and the accepted P06.5 reference were verified unchanged. Disposition: P06_6C_STAGE3A_REFERENCE_PASS. Scripted learner streams are not a genuine Codex native UI or identity boundary. Actual Codex interaction, cross-client receipt read-back and cache/trace evidence remain open. No real learner data, production change or live write qualification. Next: combine actual pinned Codex read-back and the independent private native save path in a single synthetic installation; retain the actual client UI qualification limitation.


## Stage 3B — integrated Codex read-back (pending CI)

The `p066-codex-readback` profile combines the previously verified private reference review and actual pinned Codex CLI 0.172.0 in one disposable synthetic P06.5/P05 installation. A new validated vocabulary encounter and session closure are prepared; the actual Codex app-server reads profile, session, both exact event receipts and item state before approval, after registration and after explicit execution. Each new client process compares structured read results with direct MCP; verifies active/closed checkpoint, absent/present exact receipts, revision, canonical history stability across reads and retry, and another synthetic learner's empty scoped reads. The independent scripted native channel performs the save, not Codex tools. This is not a real human confirmation, an actual Codex UI, a live write client, or hosted OAuth qualification. No production connection. Pending evidence.


### Stage 3B first execution (not accepted)

Run [46430242635](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46430242635), tested SHA `1a13d6c9284915ae43b055b2b701078bb4329ca3`, job 141887749329, artifact metadata 15382713974: exit 1, five PASS markers, 69 seconds, last phase lab_start, diagnostic UNCLASSIFIED. This does not establish a backend defect or an adapter regression. Add bounded phase and test-source-line diagnostics without emitting raw fixture values, tokens, exception messages or learner data. Re-run the same substantive assertions; no backend/schema changes.


### Stage 3B fixture correction (pending verification)

Run [46430770063](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46430770063), SHA `7d9dc9df0801a9b97a0d29906582d9887da256e8`, job 141889618531, exit 1 / five PASS markers / 69 seconds, reached readback_decline and failed at _ci_p066_readback.py:43. Source inspection found that the new encounter fixture used owner_revision + 1 even though ChallengeContext has already opened the session. The accepted planning contract requires current revision for the first new event of an existing active session (see planning.py:134 and the established active-session fixture in p06_5_challenge.py). Correct only this test input; no acceptance assertions or backend controls changed. Runtime confirmation of this diagnosis is pending.


## Stage 3B — verified integrated read-back (2026-11-30)

Run [46431231605](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46431231605), exact SHA `d30360e370919434942d23add43d80fcde41fec9`, job 141891248412, profile p066-codex-readback: completed successfully. Bounded job log: `p066-codex-readback\t0\t32\t0\t140`; `profile_result\tPASS`. Artifact metadata verified: 15384414262, validation-46431231605-1, not expired at verification; artifact bytes not independently downloaded. The corrected active-session revision fixture passes without changes to the accepted backend or acceptance assertions. Exact actual CLI discovery and fresh-process reads match direct MCP before approval, after registration, and after explicit execution; committed learning and closure receipts match P03 wire semantics, and retry/recovery and cross-owner isolation assertions pass. 32 is the count of PASS markers, not a count of actual Codex calls. Disposition: P06_6C_STAGE3B_SYNTHETIC_PASS. Actual learner-facing Codex confirmation, model turns, desktop/hosted qualification, and cache/trace evidence remain open.


## Stage 4A — actual client continuity probe (pending CI)

Extend the verified synthetic read-back profile with a persistent actual Codex app-server and ephemeral thread held open across approval, registration and explicit execution. Compare its profile, session, learning receipt, closure receipt and item state with the fresh-process reads at each checkpoint. Keep all Stage 3B assertions and the other-owner probe. No model turns, human UI, authentication changes or production use. This is a client continuity probe, not proof that real conversation/model caches are refreshed, nor qualification of a native Codex approval UI. Stage 4B requires an eligible actual learner-facing client and separately established native authority/visibility evidence; no simulated approval is credited as human approval. AC-15 and AC-17 remain open. Continue independent ChatGPT capability work when actual client qualification is blocked.


## Stage 4A — verified actual CLI thread continuity (2026-11-30)

Run [46432242794](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46432242794), exact SHA `d4fd8ad09dcf2c951ae85e9efd96797b47bf55fe`, job 141894756952, profile p066-codex-readback: workflow and job completed successfully. Bounded summary: `p066-codex-readback\t0\t51\t0\t101`; `profile_result\tPASS`. Artifact metadata: 15385178841, validation-46432242794-1, not expired; artifact bytes not independently downloaded. All Stage 3B assertions remain present. The same actual pinned Codex app-server and ephemeral thread sees the exact five scoped reads before approval, after registration and after execution, matching independent fresh-process reads each time. The test additionally retains retry/recovery, canonical history checks and separate synthetic learner isolation. 51 counts PASS markers, not actual Codex requests. Disposition: P06_6C_STAGE4A_SYNTHETIC_PASS. Explicit MCP calls in an app-server thread are not model turns, proof of conversation cache behavior, or evidence of a human-facing Codex UI. The scripted native reference review is not actual client-native authority. No live write, personal data, hosted OAuth, production deployment or AC-15/17 acceptance. Main and P06.5 baseline refs verified unchanged before this documentation update.
