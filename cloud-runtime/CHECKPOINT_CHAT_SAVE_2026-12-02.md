# CLOUD_MCP_DURABLE_SAVE_E2E_PASS

Recorded 2026-12-02 (Asia/Ho_Chi_Minh). This checkpoint supersedes the external-browser/independent-operator acceptance workflow in DSE_ACCEPTANCE_2026-12-02.md and DSE_DEPLOYMENT.md for the current synthetic candidate. It does not claim production or full study-session acceptance.

## Accepted deployment

- Repository: khanhpn308/just_ielts_learning
- Runtime branch: feat/cloud-durable-save-e2e
- Tested and deployed commit: a9266bf52be3dfd69ca4804269b28c5172bac055
- Render service: just-ielts-dse-candidate (srv-dc7mpb15efls73dup6dg), auto-deploy disabled.
- Deployment: dep-dc7ogcp5efls7397k350, live at 2026-12-02T02:54:26.422409Z (Render API).
- MCP endpoint: https://just-ielts-dse-candidate.onrender.com/mcp
- ChatGPT plugin: IELTS Cloud DSE Candidate, refreshed successfully; five exposed tools.
- Existing live-read service was not modified.

## Verified hosted acceptance

The actual ChatGPT MCP preview returned CONFIRM_SAVE_REQUIRED, revision 2, event ITEM_REENCOUNTERED, item cram (học nhồi nhét). The learner explicitly confirmed in chat. confirm_pilot_save returned SAVE_VERIFIED with an authoritative COMMITTED receipt. No external review URL, password re-entry, operator terminal or manual manifest transfer was involved. get_pilot_save_status independently returned the same receipt; get_progress_summary returned source supabase_p05, pilot true, revision 3 and one reencountered item.

| Check | Result |
| --- | --- |
| Hosted deployment and OAuth | PASS |
| Tool discovery (five tools) | PASS |
| Native preflight and in-chat preview | PASS |
| Explicit in-chat learner confirmation | PASS |
| Hosted durable execution | PASS |
| Authoritative receipt | PASS |
| P05 progress readback | PASS |

| Metric | Before | After |
| --- | ---: | ---: |
| Learner revision | 2 | 3 |
| Learning events (revision/receipt and P05 evidence) | 2 | 3 |
| Opened study sessions (30-day summary) | 1 | 1 |
| Introduced items | 1 | 1 |
| Reencountered items | 0 | 1 |

## Receipt evidence (synthetic pilot)

- Committed at 2026-12-02T03:07:25.832220Z (10:07:25 ICT).
- Event ID: 080cca56-2976-5aa5-8655-390dedf12b89
- Batch ID: 79766364-7540-5d1b-8891-7e629e6ea6dc
- Manifest ID: 3a4a88aa-74fa-5f7e-b974-24b67a17338b
- Manifest digest: 1e3b34f2e8e7660bde028b9cc109e16498d76b9df046ce53513e8527abd30f37
- Payload hash: 86032bb128abaeff26db0c2a548110d9c53fdb44a4372ef1bec224e8b8779c59
- Session ID: c1ced769-165e-49c4-89fd-3390ef970153
- Policy: learning-policy-v1; commit sequence and committed revision: 3.

## Current interface and implementation

- Read: get_my_profile, get_progress_summary, open_pilot_save, get_pilot_save_status.
- Write: confirm_pilot_save (exact review_id from preview, only after explicit learner confirmation).
- Preview does not append learning events. Server captures the confirmed item, archives the exact proposal and executes through existing P065/P05 machinery. No browser save route remains.
- Hosted migration candidate_chat_confirmation applied successfully; insert-only approval capability for the exact revision-2 synthetic continuation, no SELECT/UPDATE/DELETE permission for the save role on the approval table. Direct P03 writes remain disabled.
- OAuth configured for 3650 days on candidate, with encrypted native refresh-token storage and automatic native JWT renewal. This is a configured target, not evidence of ten years of uninterrupted operation. Hosted expiry/renewal behavior not yet verified.
- Keep credentials and private review tokens out of source control.

## Next implementation

Prioritize real study-session save and recovery. Reuse existing learning policy, event engine, Supabase, Render and MCP. Keep the user flow: summarize results -> confirm in chat -> commit -> show authoritative receipt. Add actual session-batch preparation and confirmation, due reviews/history and new-chat restoration; test vocabulary, collocations and error records using a complete study session. Do not reset or replay the committed synthetic event. The existing pilot is restricted to the single revision-2 continuation; revision 3 is now its committed baseline.

Outstanding: hosted duplicate confirmation/retry, hosted JWT refresh after expiry, new-chat restoration, full session batch and real learner enrollment/save. No claims of completion for these checks. No further infrastructure changes or deployment are required merely to record this checkpoint.
