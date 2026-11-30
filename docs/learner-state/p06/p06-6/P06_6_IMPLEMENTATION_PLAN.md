# P06.6 — Platform adapter implementation plan

## TRIGGER

Implement P06.6 only, on `feat/v2-learner-state-p06-6`. Baseline `fe81ec41dd90b9dce14352c42d3d8bb001bb44d1` (P06_5_LOCAL_ACCEPTED; tested code `2ec26f19f5297213c452b60c5e44f01cf763afe5`). Preserve the deployed file/checkpoint workflows and the accepted P06.5 contract. No production change.

## MUST READ

- [P00 roadmap](../../IMPLEMENTATION_ROADMAP.md), [acceptance criteria](../../ACCEPTANCE_CRITERIA.md), [security model](../../SECURITY_MODEL.md).
- [P02.1B client matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md), [universal MCP contract](../../p02-1/p02-1b/UNIVERSAL_MCP_CONTRACT.md), [implementation blockers](../../p02-1/p02-1b/P02_1B_IMPLEMENTATION_REPORT.md).
- [Shared routing](../p06-2/SHARED_TUTOR_ROUTING_CONTRACT.md), [trusted evidence](../p06-3/TRUSTED_EVIDENCE_ARCHITECTURE.md), [consent](../p06-4/CONSENT_AND_CONFIRMATION_CONTRACT.md), [P06.5 accepted release](../p06-5/R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).

## APPLY

A common Tutor policy and restricted learner data plane; platform-specific transport and native interaction only. A model proposal is not an authenticated learner action. Never infer capability from a model name, tool discovery, historical proof or documented support. Pin the client build, transport, installation, account eligibility, resource and tested operation. Verify current official platform documentation before any real client setup. Preserve current blocked issuer conditions; no broad SQL or administrative fallback.

## EXECUTE

The following subdivision is an implementation choice for P06.6, not a change to the P00 gate definitions.

| Slice | Output | Acceptance |
| --- | --- | --- |
| P06.6A | Per-target capability inventory and offline preflight | Exact baseline; explicit limitations; every unqualified live operation blocked; deterministic CI |
| P06.6B | Shared adapter reference bridge | Native ingress separated from model proposal and renderer; route, evidence, confirmation and durable submission delegated unchanged; protected exercise and bounded output tests |
| P06.6C | Codex local adapter | Actual pinned client discovery, restricted reads, native intent/confirmation, qualified synthetic writes and receipt read-back only where demonstrable; restart and consent tests |
| P06.6D | ChatGPT Project adapter | Verify actual eligible client and native capability; restricted data plane only; no write pilot without separately approved isolated installation and qualified issuer |
| P06.6E | Additional client adapters | Antigravity IDE, Gemini Chat and Gemini CLI separately; documented-only or blocked when evidence unavailable |
| P06.6F | Cross-client and privacy validation / handoff | Same authoritative session and receipts; no answer leakage; cache/trace and response bounds; revocation; explicit per-client limitations and P07/P08 dependencies |

Prioritize Codex local and ChatGPT Project because AC-15 names them. Do not claim equivalence across Codex surfaces or Gemini products. P02.1B, S1 and WAIT_FOR_UPSTREAM are not closed by an offline adapter test. P07, P08 and P09 remain separate.

## LIMIT

A capability inventory is not a security boundary or runtime grant. The first slice makes no network requests and has no learner data, no new SQL, no transport or platform registration. Existing P06.5 remains the actual durable authority. Do not expose raw corpus/Reader, answer keys, internal confirmation methods, unrestricted DB operations or private traces as model tools. Existing checkpoint fallback remains separate, never dual-write to a second canonical store.

## OUTPUT

Record exact SHA, test suite results, client build/transport when applicable, missing evidence and next executable slice. Use existing CI dispatch and verify actual job conclusion and bounded summary; no screenshot/manual WSL requirement when connector suffices. Only mark a slice complete within verified scope.


## P06.6A verified result

Run [46412325328](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46412325328), exact SHA `b4610bd0a47d11c704ecdb665a5c78049fbce8a3`, job 141826120995, artifact 15375730911, completed successfully. The bounded job log summary reports p066-capability-preflight exit 0, 2 PASS markers, 9 unittest cases, 1 second; profile_result=PASS. Verified artifact metadata, not downloaded contents. Protected baseline comparison passed. This completes P06.6A offline only; all actual live operations remain blocked until per-client qualification. No platform was connected and no learner data or backend changes occurred.


## P06.6B reference status / P06.6C entry

Extended reference bridge CI #14 passed (14 unit tests, 15 runtime PASS markers). Actual platform UI and native provenance remain open; begin Codex local transport qualification without closing the full P06.6B gate. See [Codex qualification](CODEX_LOCAL_QUALIFICATION.md).


## Stage 3B — verified integrated read-back (2026-11-30)

Run [46431231605](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46431231605), exact SHA `d30360e370919434942d23add43d80fcde41fec9`, job 141891248412, profile p066-codex-readback: completed successfully. Bounded job log: `p066-codex-readback\t0\t32\t0\t140`; `profile_result\tPASS`. Artifact metadata verified: 15384414262, validation-46431231605-1, not expired at verification; artifact bytes not independently downloaded. The corrected active-session revision fixture passes without changes to the accepted backend or acceptance assertions. Exact actual CLI discovery and fresh-process reads match direct MCP before approval, after registration, and after explicit execution; committed learning and closure receipts match P03 wire semantics, and retry/recovery and cross-owner isolation assertions pass. 32 is the count of PASS markers, not a count of actual Codex calls. Disposition: P06_6C_STAGE3B_SYNTHETIC_PASS. Actual learner-facing Codex confirmation, model turns, desktop/hosted qualification, and cache/trace evidence remain open.


## Stage 4A — actual client continuity probe (pending CI)

Extend the verified synthetic read-back profile with a persistent actual Codex app-server and ephemeral thread held open across approval, registration and explicit execution. Compare its profile, session, learning receipt, closure receipt and item state with the fresh-process reads at each checkpoint. Keep all Stage 3B assertions and the other-owner probe. No model turns, human UI, authentication changes or production use. This is a client continuity probe, not proof that real conversation/model caches are refreshed, nor qualification of a native Codex approval UI. Stage 4B requires an eligible actual learner-facing client and separately established native authority/visibility evidence; no simulated approval is credited as human approval. AC-15 and AC-17 remain open. Continue independent ChatGPT capability work when actual client qualification is blocked.


## Stage 4A — verified actual CLI thread continuity (2026-11-30)

Run [46432242794](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46432242794), exact SHA `d4fd8ad09dcf2c951ae85e9efd96797b47bf55fe`, job 141894756952, profile p066-codex-readback: workflow and job completed successfully. Bounded summary: `p066-codex-readback\t0\t51\t0\t101`; `profile_result\tPASS`. Artifact metadata: 15385178841, validation-46432242794-1, not expired; artifact bytes not independently downloaded. All Stage 3B assertions remain present. The same actual pinned Codex app-server and ephemeral thread sees the exact five scoped reads before approval, after registration and after execution, matching independent fresh-process reads each time. The test additionally retains retry/recovery, canonical history checks and separate synthetic learner isolation. 51 counts PASS markers, not actual Codex requests. Disposition: P06_6C_STAGE4A_SYNTHETIC_PASS. Explicit MCP calls in an app-server thread are not model turns, proof of conversation cache behavior, or evidence of a human-facing Codex UI. The scripted native reference review is not actual client-native authority. No live write, personal data, hosted OAuth, production deployment or AC-15/17 acceptance. Main and P06.5 baseline refs verified unchanged before this documentation update.


## Actual platform qualification blockers (2026-11-30)

Codex CLI actual protocol continuity is verified in synthetic CI #21. Human-facing native confirmation/assessment, real conversation traces, live learner identity and account/workspace qualification remain open; this is not a completed actual client write adapter. The current ChatGPT demo connector returned a missing tunnel-client heartbeat error on a synthetic echo call. See [ChatGPT readiness checkpoint](CHATGPT_PROJECT_READINESS.md). Hosted issuer and client eligibility remain independent prerequisites. Keep live capability flags blocked; do not change the P06.5 acceptance or canonical corpus. Next independently executable work: additional CLI reference adapters and bounded cross-client synthetic verification, retaining blocked actual client gates.


## P06.6E initial synthetic qualification

See [Gemini CLI qualification](GEMINI_CLI_QUALIFICATION.md). Pending CI. Antigravity and Gemini Chat remain documented-only.
