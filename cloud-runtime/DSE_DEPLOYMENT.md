# Deploy and qualify the synthetic continuation

Use the isolated `just-ielts-dse-candidate` Render service, which is already on `feat/cloud-durable-save-e2e` with auto-deploy off. The initial deployment is live with learner routes disabled. [Candidate service dashboard](https://dashboard.render.com/web/srv-dc7mpb15efls73dup6dg)

The accepted read service stays on `feat/cloud-mcp-runtime`. The candidate qualifies one re-encounter of `VOC-AUTH-EDU-001` for the existing pilot, starting at learner revision 2. The expected commit is one `ITEM_REENCOUNTERED` at revision 3. It leaves the study session active.

## Prepare the candidate

1. Rotate the exposed synthetic Auth password privately. Revoke affected Supabase sessions and OAuth grants, then sign in again. Verify the old login or bearer fails. The project owner should check the exact enrolled synthetic owner, installation and learning session against [the enrollment audit](../pilot/chatgpt-issuer/r04-hosted-enrollment-audit.sql). Require one active session, exactly the opening and introduction events, learner revision 2, and no unresolved activity. Keep direct P03 writes and real learner writes disabled.
2. Keep the existing candidate Docker build configuration. Set `/healthz` as the Render health check path. Configure `IELTS_CLOUD_ORIGIN=https://just-ielts-dse-candidate.onrender.com` and the candidate Project’s exact ChatGPT callback. Follow the [Cloud issuer configuration](README.md) using the restricted OAuth storage connection and publishable key. Keep the candidate's OAuth storage encryption key distinct. Set `IELTS_ENABLE_DSE_PREFLIGHT=1` and `IELTS_ENABLE_DSE_SAVE=1` only on the candidate. Supply `IELTS_DSE_CA_FILE` as the dashboard-verified CA, `IELTS_DSE_INGRESS_PASSWORD` for `ielts_r04_ingress`, and `IELTS_DSE_SAVE_PASSWORD` for `ielts_r04_save` through Render secrets. The worker uses the fixed Supabase session pooler, `verify-full`, backend TLS checks and exact role checks. The independent operator password belongs only in the operator terminal.
3. Connect the candidate to the isolated ChatGPT Project via its own OAuth flow. Call `open_pilot_save` with empty arguments. Require the candidate application log marker `CLOUD_DSE_NATIVE_PREFLIGHT_OK` and returned revision 2. It verifies the exact access token and grant, the stored native password-session binding before and after the worker, P05 revision, ingress context, P064 snapshot and data-free rejection of incorrect enrollment tuples. Repeat the denial checks with an expired or revoked bearer and the wrong client or audience in a controlled synthetic test. Require the existing profile and progress-summary reads to work through the candidate.
4. The project owner runs the exact [continuation policy rehearsal](../pilot/chatgpt-issuer/r04-hosted-continuation-policy.sql) as one rollback transaction. Require `DSE_CONTINUATION_POLICY_REHEARSED` and verify afterward the policy is absent with revision and event count still at 2. Once the candidate transport and independent operator are ready, apply the reviewed copy that changes the final `ROLLBACK;` to `COMMIT;`. The baseline gate checks hosted P064 and P065 fingerprints, existing RLS and direct-write denial. The additional policy permits the independent operator to insert the exact one-event revision-2 approval. The existing table constraint, helpers and grant checks remain in force.

## Run the ChatGPT Project save

1. Ask ChatGPT to open the synthetic pilot save and follow its private review link. For the decline test, close the review before acknowledging the item and verify P05 revision stays at 2. Reopen the link, review the pinned item, acknowledge it and reauthenticate with the synthetic password. Save the complete JSON shown in the private review as a mode-`0600` file and transfer it through the private operator channel. Retain that exact file until the receipt is verified.
2. In the independently controlled terminal run these commands from the reviewed repository checkout. Put the verified CA at the indicated path, and keep the approved catalog pin available in the checkout's Git objects.

   ```bash
   umask 077
   dse_operator_venv=$(mktemp -d)
   python3.12 -m venv "$dse_operator_venv"
   "$dse_operator_venv/bin/python" -m pip install \
     -r pilot/chatgpt-issuer/native-requirements.txt -r supabase/p06-1/requirements.txt
   PYTHONPATH=tutor/p06-6:tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1 \
     "$dse_operator_venv/bin/python" pilot/chatgpt-issuer/native_first_save_cli.py \
     operator /private/path/request.json --continuation \
     --rootcert "$HOME/.config/just-ielts/certs/supabase-root.crt"
   ```

   Type `PILOT`, provide the separate operator password, verify the displayed scope, Auth session, full manifest, action, digest, activity binding, revision and expiry, then type `APPROVE <request digest>`. `DECLINE` stores no approval. Test a decline and check revision 2 before any approval. Review and execute within five minutes of proposal creation and while the original native session remains valid.

3. In the private browser choose **Check approval and save**. The server registers the exact request only when P065 can claim the separately stored approval. It verifies execution through P065 and corroborates the event ID, batch ID, revision, commit sequence, policy and payload hash via P05. Require `SAVE_VERIFIED` and revision 3. Repeat the same browser action and confirm it returns the original receipt. In ChatGPT call `get_pilot_save_status` and `get_progress_summary`. In a new Project chat repeat the reads, then verify the one new event in the authoritative hosted audit.
4. Before treating the candidate as qualified, capture evidence of denied access after token revocation and expiry, including a fresh authorized read of the committed receipt, and a restart or interrupted execution followed by exact readback. Record the candidate commit, deployment ID, test times, event and manifest IDs, and revision. Use disposable data for stale-revision or substitution cases that would otherwise disturb the live pilot.

## Recovery and shutdown

- If the browser reports `VERIFY_BEFORE_RETRY`, use the existing link or ChatGPT `get_pilot_save_status`. The first action after restart or lost response is P065 lookup of the exact registered plan. A fully committed plan is checked with P05. Only the original live Auth scope can continue an eligible uncommitted plan. A renewed MCP bearer on the same grant can reopen its browser link while its native session remains valid. A fresh authorized grant can check committed status without reviving prior execution authority.
- If capture was interrupted before the frozen request was stored, or Auth expired before registration or completion, preserve the existing activity, approval and manifest rows. The single capture reservation intentionally blocks another capture. Use the archived request and owner-scoped activity or ledger evidence to reconcile. This candidate has no cross-Auth reauthorization for continuation or automatic cleanup of incomplete capture.
- To disable the candidate, turn off both DSE flags or stop the candidate service. The project owner can remove the additive `exact_pilot_continuation_insert` policy with a reviewed `DROP POLICY` transaction. It stops new continuation approvals. For immediate revocation of pending execution authority, revoke the candidate grant and native Auth session and verify denial. Keep processed approval, manifest, and event receipts for reconciliation. Never reset the pilot or delete committed history.

The candidate keeps one encrypted exact continuation proposal and capture reservation with a 30-day expiry in the existing private OAuth artifact store. An operator archive supports later investigation. The MCP tools receive no learner evidence, operator credentials, raw manifest or consent input. Production enrollment, open-ended sessions and real learner saves remain outside this qualification.
