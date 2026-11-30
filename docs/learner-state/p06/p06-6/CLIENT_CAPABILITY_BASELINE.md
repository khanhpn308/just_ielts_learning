# P06.6 — Capability baseline and preflight

Source: pinned [P02.1B compatibility matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md), [P02.1B implementation report](../../p02-1/p02-1b/P02_1B_IMPLEMENTATION_REPORT.md), and [P06.5 release report](../p06-5/R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md). The vendor-document observations are historical as of the source's stated date, not newly verified current entitlements.

| Target | Evidence already present | Current P06.6 live disposition |
| --- | --- | --- |
| ChatGPT Project | Historical transport demo only; no learner-state read/write proof | BLOCKED |
| Codex local | Historical pinned CLI loopback bearer read proof | BLOCKED pending current scoped read and native write qualification |
| Codex hosted | Documented transport; hosted issuer not qualified | BLOCKED |
| Antigravity IDE | Documented only | BLOCKED |
| Gemini Chat | Documented only; actual account eligibility not verified | BLOCKED |
| Gemini CLI | Documented only, separate from Chat | BLOCKED |
| Local reference | Synthetic P06.5 implementation accepted | BLOCKED for live learner access |

Keep the current private checkpoint/file workflow on the existing ChatGPT and local Codex contexts, not as an authoritative cloud save. No client has a qualified P06.6 write path at this checkpoint.

Run `python3.12 tutor/p06-6/capabilities.py` to print a bounded offline diagnostic matrix. `bash scripts/ci/run-validation.sh p066-preflight` runs deterministic conformance and protected-path checks. This is not a discovery call, learner authentication or a live permission decision. The inventory code cannot grant learner access. No dynamic model-supplied capability flags are accepted. P06.6A completion requires CI evidence; do not infer it from a commit.

Next slice: implement the shared native adapter reference bridge using existing P06.2–P06.5 interfaces; verify protected assessment and confirmation without changing the accepted backend.


## P06.6A verified result

Run [46412325328](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46412325328), exact SHA `b4610bd0a47d11c704ecdb665a5c78049fbce8a3`, job 141826120995, artifact 15375730911, completed successfully. The bounded job log summary reports p066-capability-preflight exit 0, 2 PASS markers, 9 unittest cases, 1 second; profile_result=PASS. Verified artifact metadata, not downloaded contents. Protected baseline comparison passed. This completes P06.6A offline only; all actual live operations remain blocked until per-client qualification. No platform was connected and no learner data or backend changes occurred.


## Actual platform qualification blockers (2026-11-30)

Codex CLI actual protocol continuity is verified in synthetic CI #21. Human-facing native confirmation/assessment, real conversation traces, live learner identity and account/workspace qualification remain open; this is not a completed actual client write adapter. The current ChatGPT demo connector returned a missing tunnel-client heartbeat error on a synthetic echo call. See [ChatGPT readiness checkpoint](CHATGPT_PROJECT_READINESS.md). Hosted issuer and client eligibility remain independent prerequisites. Keep live capability flags blocked; do not change the P06.5 acceptance or canonical corpus. Next independently executable work: additional CLI reference adapters and bounded cross-client synthetic verification, retaining blocked actual client gates.
