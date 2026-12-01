# Independent Cloud installations and upgrades

## E02/E06 — one project per learner
Each learner creates their own project in their own Supabase account or separate authorized project in a shared account; a project is not a ChatGPT conversation. Choose a region and plan after checking current quotas. Free-tier is preferred but availability and pausing/limits vary; do not create paid services automatically. Use private operator terminal/dashboard for credentials. Never copy pilot UUIDs, passwords, URLs, role bindings, consent, enrollment, grants or tokens across installations. Configure the exact owner, project and client separately when the portable provisioning contract is qualified.

### Staged initialization
1. Record approved source SHA, project ref and client identity locally; create an empty project via Dashboard (no automatic signup required). Inspect actual PostgreSQL version, exposed schemas, migration history, and existing data. The checked-in supabase/config.jsonc is the inert P01 baseline, not a hosted configuration to push wholesale. It disables Data API and seed, uses PostgreSQL major 17 and disables public/anonymous sign-up.
2. Run the disposable local lab described in [README](README.md). Canonical migrations at baseline, in order:
- 20261129023954_p01_learner_state.sql
- 20261129023956_p01_learner_access.sql
- 20261129032900_p02_restricted_runtime.sql
- 20261129092921_p03_progress_engine.sql
- 20261129111842_p04_srs.sql
- 20261129131702_p05_retrieval.sql
- 20261130020501_p06_3_evidence.sql
- 20261130025051_p06_4_save_authorization.sql
- 20261130034706_p06_5_durable_submission.sql
- 20261130060000_p06_5_r3_session_activity.sql
- 20261130105056_p06_5_u1_legacy_provenance.sql
3. STOP before hosted application: the original R03/R04 managed migrations aggregate canonical versions and use hosted-only overlays tied to a fixed synthetic pilot. Local grants/fixtures/runners are not hosted provisioning. The final portable migration manifest, reconciliation procedure, supported owner installation enrollment and exact hosted authorization must be qualified before applying anything. For a newly created blank project, review a dry-run migration plan using the installed CLI's help and official docs; do not execute db push from this candidate. See [R03](../../pilot/chatgpt-issuer/R03_HOSTED_INTEGRATION.md), [R04](../../pilot/chatgpt-issuer/R04_HOSTED_SAVE.md), [infrastructure](../../docs/learner-state/p02/INFRASTRUCTURE_SETUP.md).
4. After integration acceptance, the operator will initialize only the approved canonical migrations and hosted overlays for their own installation, create their own Auth user via supported Auth UI, configure approved read-only data plane and exact resource-bound client authentication, then test own-data reads. Configure writer/UI only after A/B acceptance and separate owner consent. No management connector or service-role key in Tutor. No automatic database deployment or generic SQL tools in learner chat.
5. Keep private config and state outside Git; use .learner/ and the existing ignored env mechanisms. Existing supabase/p02/.env.example is for disposable lab only. pilot/chatgpt-issuer/start.sh prompts locally; native-requirements.txt pins native driver. Do not copy synthetic demo credentials into real installs. Never paste a token, secret or connection string into chat.
6. After the integrated package passes two-project tests, independently authenticate client, read exact expected owner profile/revision, verify empty vs nonempty state, explicit save and receipt readback, new chat recovery; do not claim success without observed results.

## E09 — upgrade preserving learner progress
- Record current Git ref, schema versions, installation ID, owner identity, policy version, revision and a verified receipt; stop new saves during upgrade. Keep pending/unsaved checkpoints separately, never auto-import as committed data.
- Take an authorized private database backup/export (including required application and auth identity/relationships through supported operator methods; determine coverage and restore feasibility for the plan), plus encrypted/private copies of local .learner/ and pending checkpoints. Test restore to a disposable isolated environment before proceeding. Do not commit backup.
- Compare canonical migration versions/checksums and actual applied history. Existing R03/R04 aggregate managed history needs explicit reconciliation; no blind repair or push. The local Compose lab records filename-derived version/name/digest in its own history; do not treat it as CLI history.
- Rehearse the approved forward-only migration sequence on a synthetic or authorized restored staging copy. Check ownership, revision, counts, canonical event history/replay, receipt equality, due reviews, policy versions, client reads and rollback/recovery plan. Do not reset, seed, overwrite or reinitialize an existing learner database.
- Require a separately reviewed operator-approved cutover plan. Pause on discrepancies and preserve old state; prefer restore or reviewed forward fix rather than improvised destructive downgrade. Reauthorize clients if required. Resume writes only after same-owner readback and verified receipt, and reconcile pending data by stable event IDs/revisions under existing rules.
- Cloud remains canonical after cutover; if unavailable, label checkpoints PENDING/NOT_SAVED, do not substitute local defaults or overwrite existing progress.

References: https://supabase.com/docs/guides/local-development/cli-workflows ; https://supabase.com/docs/guides/local-development/local-and-hosted-projects ; [architecture](../../docs/learner-state/ARCHITECTURE.md).
