# P06.6B — Shared reference bridge (initial implementation)

TRIGGER: Local synthetic development only. The operator constructs the existing private DurableIngress and passes it to NativeBridge. Only the separate route callback may be registered for model proposals. Do not expose native methods, bearer, raw Reader, corpus or private confirmation previews through model tools.

APPLY: Native action and evidence selection delegate to accepted ingress. Save uses the exact private preview, single-use displayed digest and existing confirmation authority. Resume uses the registered reference only. A fresh bridge can recover a verified closure; an unfinished manifest requires later native selection/recovery UI. Native output is bounded to 1 MiB, model proposals to 4 KiB, and model results to fixed status codes. Oversized or failed results remain unavailable/pending, not silently truncated or committed by the bridge. The bridge does not implement a native authentication channel, cache eviction in actual clients, model rendering of full teaching content, or hosted transport.

EXECUTE: Run p066-bridge in CI: offline unit tests and a disposable real P06.5 lab with protected exercise, exact confirmation, authoritative close and fresh bridge receipt recovery. No new migrations, no live client registration. The runtime runner reuses the exact accepted lab setup in an isolated checkout, replacing only the scenario entry point.

LIMIT: P06.6B is an initial local reference slice, not complete platform integration. The private native UI, qualified settings and reconciliation UI, recovery of pending manifests, actual client cache/trace boundaries and native provenance require subsequent work. Python callback/object separation alone is not a security boundary. No model receives a native object. All real client operations stay blocked per P06.6A. Test results pending until hosted CI verification.

OUTPUT: Record exact tested SHA and bounded summary, then complete remaining bridge requirements before P06.6C qualification.


## Initial CI result — verified

Run [46413161845](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46413161845), SHA `4ef14a981abd72f0acbcbeb9481b8d4e2f5269c0`, job 141829020920, artifact metadata 15376206595, passed: p066-bridge-unit exit 0 / 9 unittest cases; p066-bridge-runtime exit 0 / 10 PASS markers / 84 seconds. profile_result=PASS. Artifact contents not independently downloaded. Initial slice only.

## Extended reference bridge (pending CI)

Add native-only settings delegation, exact manifest selection from authoritative list with separate read and resume, qualified manifest and activity reconciliation, and an inert complete JSON preview renderer. The native caller owns explicit approval, actual display and trusted ingress; no model tool exposes these operations. A new native action or settings operation invalidates outstanding bridge preview; cross-kind confirmation is refused. Recovery uses exact current list membership, never guessed IDs or silently selected latest plans. An incomplete list remains explicitly marked; no completeness claim. The preview renderer is bounded, preserves all fields and escapes control characters; it is not a tested actual platform UI. Current tests include read-only selection after restart, explicit resume, qualified reconciliation and settings. The backend, previous migrations and corpus remain unchanged. Actual client UI and provenance, protected cache/trace boundaries and cross-client evidence remain open. Do not mark P06.6B fully accepted solely on these tests.
