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
