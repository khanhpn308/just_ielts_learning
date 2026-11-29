# Database design

## Authority and ownership

Keep source material, curriculum membership, principles, rubrics, and evidence gates in the Git repository at a pinned commit. Store only references and bounded learner-produced evidence in PostgreSQL. The canonical evidence is the owner-scoped committed ledger, including imported snapshots and compensating events. Treat projections as rebuildable. Auth owns the identity. Initial profile settings and import manifests are operational inputs retained across replay. An untouched track, unit, item or score has no progress row.

Every personal row contains `learner_id`. Reference personal parents with composite owner keys. The profile anchors ownership to `auth.users.id`. PostgreSQL checks these references even when an administrative caller bypasses RLS. Repository membership and actual source authorization require application checks at the pinned commit. Retain source identifiers verbatim, including keys such as `NB-PARA-T1-GEN` and `AVU-U000`. A unit present in two tracks has independent progress in each.

## Grains, lifecycle, and retention

Owner data is retained for longitudinal study and replay until an authorized privacy action or an approved retention policy takes effect. Remove projections through replay or the deletion workflow. Keep published metadata versions while any retained event or backup references them. Backup expiry and selective erasure require owner decisions.

| Table | Grain and lifecycle | Authority and retention |
| --- | --- | --- |
| `policy_versions` | One global version of a policy, contract and subsequent reducer. P01 seeds the draft interval mapping. | Versioned metadata. Archive retired policies for replay. |
| `learner_profiles` | One row per Supabase Auth user. Operator provisions timezone and optional target. Project active track, revision and standing consent. | Auth and provisioning metadata plus event-derived settings. Keep until owner erasure. |
| `source_refs` | One immutable corpus or user-material reference and verification snapshot per learner. | Canonical citation metadata. Keep cited references for replay. |
| `import_batches` | One reviewed source fingerprint per learner. Preview, reject or commit. | Canonical import provenance. Keep committed manifests and IDs. Expire rejected or previewed manifests under the approved policy. |
| `submission_batches` | One ordered committed batch, identified by the owner's stable client UUID. | Canonical receipt metadata. Retain with ledger. |
| `learning_events` | One immutable typed event per owner and ID, ordered by commit sequence. | Canonical observations, consent and corrections. Retain with policy versions and receipts. |
| `study_sessions` | One UUID per session, including distinct sessions on one day. Track status, checkpoint and actual duration if known. | Replay from lifecycle events or legacy snapshot. |
| `learning_items` | One expression/POS/sense identity per owner. Preserve the original label, normalizer version and known first session/day. | Replay identity and first encounter. One item can reference several sources. |
| `item_sources` | One item-to-reference relationship, linked to the establishing event and evidence type. | Replay citations introduced, added on later encounters or imported. |
| `vocabulary_state` | At most one schedule per item. Patterns can be unscheduled. | Replay assessments, approved policy and imported values. Unknown values stay null. |
| `review_history` | One effective assessment row per evidence event for a scheduled item or tracked assessment. | Replay each outcome and before/after state. Original evidence remains in the ledger after a correction. |
| `practice_attempts` | One UUID per observed Reading, Listening, Writing or Speaking attempt. | Replay the attempt, eligible scope, timing and limits. |
| `attempt_items` | One submitted question/criterion identifier per attempt. | Replay bounded response and verified grading where allowed. Error occurrences link back to the item. |
| `error_groups` | One UUID per stable versioned signature within the learner. Repeat observations update last seen. | Replay group status and next action. Count occurrences from the occurrence projection. |
| `error_occurrences` | One UUID per effective error observed, with optional same-session attempt and item. | Replay evidence, verified correction, separately supported cause, principles and remedy. |
| `error_retests` | One event-backed result per group and retest. | Replay tested context and result. Group status transitions require approved evidence. |
| `track_state` | One row per learner and track with its own position. | Replay track activation or progress. |
| `unit_progress` | One unit per learner and track. | Replay evidence-backed changes. Completion needs evidence IDs and source-specific checks. |
| `topic_progress` | One topic per learner. | Replay observed progress. Topic activity has no implicit effect on track or unit state. |

## Reconcile repository contracts

- Apply the corpus normalization procedure of Unicode NFKC, casefold, then whitespace collapse. Keep a version and pin the Unicode implementation before P03. PostgreSQL verifies composition of the supplied normalized expression, POS, and authored sense. Escape percent before pipe within each component. A case-sensitive `C` collation preserves the resulting identity. Stage ambiguous collisions for owner review. Paired expressions, authored senses, and pattern IDs need explicit mapping when a source has no POS or sense identifier.
- Derive daily new-item membership from first introduction, preserving first session and local day. Recap re-encounters separately through ledger session events. A known legacy first date can be reported with an import label. Leave undated rows out of date buckets and report unknown coverage.
- Preserve source-specific scope and evidence. S04 is qualitative self-check after permitted submission. Listening without accessible audio has no verified performance score. Speaking text supports language observations, with acoustic and overall measures unavailable. Writing/Speaking scores require actual descriptors, evidence and an explicit unofficial estimate request. P03 must validate the source, elapsed time provenance, allowed criteria, eligible counts and audio evidence. DDL checks basic consistency and cannot verify what the learner actually submitted. [Tutor contract](../../../TUTOR.md) · [Evidence rules](../../../rules/evidence-first-feedback.md)
- Keep suspected cause separate from evidence-backed diagnosis. A wrong answer can support an occurrence while the root cause remains unknown. Derive group principle references from the underlying occurrences. Record retests and their opportunity for independent transfer. Explanations leave status open. `error_groups.status` reflects an explicit result under a later approved closure rule. Record vocabulary review, vocabulary retest, and error retest separately.
- Use bounded relational projections for retrieval. P01 adds no summary cache or partitioning. Revisit aggregation after measuring the P08 workload.

[Physical dictionary](DATA_DICTIONARY.md) · [ERD](ENTITY_RELATIONSHIP_DIAGRAM.md) · [Open decisions](DECISION_LOG.md)
