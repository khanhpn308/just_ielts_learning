# Update learning materials

- SY-01 Check upstream only on an explicit update request. Resolve and pin the upstream commit. Present the reviewed changes and obtain additional authorization for code, schema, policy or workflow changes. Keep personal state and private configuration outside synchronization.
- SY-02 Verify the installed ref and protected data after publication. On failure report the actual status. Keep downloaded executable changes inactive until reviewed and approved.

- SY-03 Fast read-only preview: only after an explicit update request, pin learning-content HEAD and read `learner-config/source.json` there. Verify installation_id, upstream repository (approved upstream: khanhpn308/just_ielts_learning), installed commit (full SHA), then resolve upstream main HEAD. If equal, report UP_TO_DATE with both immutable refs; do not create an Issue. If different, report UPDATE_AVAILABLE (scope unknown) and use sync_preview worker to compute reviewed allowlisted changes. Do not infer complete changes from a truncated comparison. No automatic check on learning, resume or maintenance.
- SY-04 A preview never authorizes code/policy/schema/workflow activation. For changed material present scope and pin candidate/content_head; obtain the applicable approval before sync. Pending preview checks read the same Issue only; no implicit retry or synchronization.
