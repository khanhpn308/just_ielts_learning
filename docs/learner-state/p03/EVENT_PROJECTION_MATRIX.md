# Event projection matrix

An enabled entry is available only under `p03-synthetic-v1` with separately attested evidence and explicit save intent. Every committed event writes its batch, immutable ledger row and owner revision. The owner-scoped source reference is pre-provisioned and preserved by replay.

| P01 v1 type | Mandatory projections and checks | Availability |
| --- | --- | --- |
| SESSION_OPENED | Insert explicit session and initial checkpoint, frozen date and source. Track must exist if supplied. | Synthetic |
| SESSION_PAUSED | Project paused status, exact checkpoint and measured duration when supplied. | Synthetic |
| SESSION_RESUMED | Project active status and revision. Preserve prior checkpoint fields. | Synthetic |
| SESSION_CLOSED | Finalize session lifecycle with an explicit checkpoint. Require a next action for unfinished work. | Synthetic |
| TRACK_SELECTED | Project track and active track pointer. Keep prior track position. | Synthetic |
| UNIT_PROGRESS_UPDATED | Project per-track unit, evidence IDs and date. Project explicitly supplied track position fields. Completion needs all required scoped question IDs and matching submitted evidence in that session. | Synthetic |
| TOPIC_PROGRESS_UPDATED | Project topic status and date. Apply its own evidence gate. | Synthetic |
| ATTEMPT_RECORDED | Project distinct attempt and all submitted items; retain the attested scope. Classify unseen and repeat against prior attempts of the exact owner, source, skill and scope. Text-only. No marked answers, scores, bands or verified accuracy. | Synthetic, restricted |
| ITEM_INTRODUCED | Project first identity, immutable first-session/day membership and source relationship. | Synthetic, unscheduled only |
| ITEM_REENCOUNTERED | Preserve session/date encounter in the ledger. Project new source relationship once. Keep first membership. | Synthetic |
| ERROR_OBSERVED | Project open group and occurrence, link same-session attempt/question if given, keep a suspected cause as suspected. | Synthetic, no verified cause/correction or retest schedule |
| ITEM_ASSESSED | Requires the P04 vocabulary-state and review-history reducer. | Disabled |
| ERROR_RETESTED | Requires retest policy and group transition rules. | Disabled |
| CONSENT_CHANGED | Requires separate approved standing-save workflow. | Disabled |
| LEGACY_BASELINE_IMPORTED | Requires authorized P07 import manifest and complete typed snapshot reducer. | Disabled |
| CORRECTION_APPLIED | Requires approved compensation classes and dependency handling. | Disabled |

Partial or qualitative observations do not populate verified scoring metrics. Preserve evidence by reference and bounded excerpt. Existing source access restrictions remain in force for any future adapter.
