# Workstream B — MCP learning UI

## Modes
- Existing IELTS_UI_PILOT=1 retains both R04 synthetic tools; additionally exposes show_mock_learning (scenario success or retry) and app-only complete_mock_learning. No DB writes. Mock fixture is presentation-shaped, not a valid production manifest or learning event source.
- Existing IELTS_HOSTED_READ=1 retains get_my_profile and get_progress_summary; the summary now links the dashboard UI. Supabase is real hosted infrastructure but the authorized learner is synthetic. Read-only. No new grants or queries.
- Progress shows P05 scheduled item counts, due/overdue, recorded daily activity and stored unit/topic counts. Counts of introduced items are not a vocabulary-only total. Daily assessments are raw assessment events, not unique words. Missing detail lists or skill bands are explicitly unavailable. From inclusive, to exclusive.

## A integration boundary (not wired)
Use a trusted host adapter; never accept a model assertion of consent or verified persistence. Private review rendering and manual approval must use the approved backend channel. The UI mock tool is not such a channel. Keep existing native prepare_save, confirm_save and durable execution/recovery separate. The adapter must supply the exact immutable proposal/manifest and digest from prepare_save; complete display before confirmation; on cancel do not submit, discard the local review via the existing contract. Registration (REGISTERED) is not persistence. For a real terminal result normalize to {status:"VERIFIED_SAVE",synthetic:false,persisted:true,digest,receipt:{verified:true,manifest_digest:digest,events:[...]}} only after authoritative readback verifies every expected event/receipt and applicable session checkpoint. The wrapper is a presentation contract, not an existing backend status. Unknown outcome must reconcile through the existing exact reference; no blind retry. An actual save action remains disabled/unwired pending A and approved trusted interaction. No backend policy, auth, migration, recovery, or save engine changes.

## Validation
Existing r04-ui-pilot profile executes test_ui_pilot.mjs (includes new UI/contract cases). Browser script syntax tested; real ChatGPT rendering and hosted save are separate qualification gates.

## F04 verified save presentation
The dashboard now accepts a private host's server-originated VERIFIED_SAVE presentation with the exact reviewed digest in tool-result _meta.manifestDigest. Render only matching persisted, non-mock, unique-event receipts and positive revision. This is not a write tool or user consent source; no public tool in this pilot emits the envelope until authorized host integration is available. Do not connect untrusted/model-provided envelopes or treat UI rendering tests as Cloud persistence. Existing read and mock modes remain unchanged.
