# File-based learner state — F01 system specification

Status: owner-approved design direction, implementation and production cutover NOT qualified. 2026-12-02.
Baseline: feat/session-based-persistence@74433442f42b884c05008b4c5685f7066ab2a4b5. Preserve hosted Supabase and its existing data and receipts. Evaluate file-based replacement through isolated PoC; never dual-write ordinary learning or silently switch the canonical store.

## Product architecture
GitHub knowledge repository is authoritative for corpus, harness, schedule, learning principles, rubrics, SRS policy and analytics definitions. ChatGPT teaches and evaluates actual learner responses under those rules; maintains temporary conversation buffer. Private owner-controlled progress repository holds personal state, typed records, Markdown study reports and derived navigation indexes. No personal records in the shared learning repository. Deterministic local/portable processing layer validates and projects the observations; no always-on server is inherent to the architecture. ChatGPT Web read/write/execution capability must be demonstrated, not assumed. Do not require a running learner laptop. Support independent learners via a private progress repository per learner.

## Access policy (preserve existing intents)
- KNOWLEDGE_ONLY: ordinary lessons, topic learning, practice, grading, current-chat continuation, standard weekly schedule ("Hôm nay học gì?"), roadmap: no personal storage calls. No initial personal snapshot or durable session required.
- LEARNER_STATE_READ: only saved personal progress, due review ("Hôm nay ôn gì?"), historical mistakes or saved checkpoint when needed; reuse sufficient pinned context. Fetch only relevant indexes/records.
- LEARNER_STATE_WRITE: explicit save/end intent ("Lưu tiến độ hôm nay", "Hôm nay dừng ở đây", "Kết thúc phiên học") with actual unsaved observations. One final user-authorized publication of the complete result. No per-answer writes or widgets. Empty/no-save/quoted requests do not write.
- One logical save may need a bounded read of current state inside the save workflow. Count real GitHub requests separately; do not claim one network call or guaranteed zero storage reads during saving.
- Preserve evidence gates, source restrictions, distinction between observed and estimated results, no invented answers/errors/bands.

## Capacity and growth model (owner clarification)
The target of 5,000 newly learned vocabulary items refers to vocabulary alone, not total lexical or stored records. Retain hierarchical ID navigation, secondary indexes, bounded shards, deterministic SRS and analytics, incremental updates, full-rebuild verification, validation and atomic Git publication. These address both growth in knowledge and growth in historical observations. One private progress repository per learner remains the deployment model; no requirement for commercial-scale multi-tenant infrastructure.

| Domain | Design target | Stress-test scenario |
| --- | ---: | ---: |
| Unique vocabulary items | 5,000 | 10,000 |
| Unique collocation items | 25,000 | 50,000 |
| Combined lexical identities | 30,000 | 60,000 |
| Review-history rows (all eligible lexical kinds combined) | 100,000 | 500,000 |
| Error occurrence records | 10,000 | 50,000 |
| Study sessions | 1,500 | 5,000 |

These are synthetic engineering workloads, not study targets, observed learner counts or hard storage limits. Include actual learner-specific explanations, corrections, attempts, source references, SRS projections, logs and index overhead in byte/file/token measurements. Shared dictionary explanations, examples and collocations should reference the knowledge repository where appropriate; do not duplicate generic corpus text or treat every displayed collocation as a learned item. Keep personal evidence and enrichment as needed. Only eligible assessed items receive SRS state under the approved policy; not every lexical record is scheduled. Historical observations continue accumulating after vocabulary growth slows. Benchmark independently varying lexical count, historical depth and payload size. See [qualification](QUALIFICATION.md) for workloads and acceptance; stress tests are diagnostic, not a requirement for the learner to reach these counts.

## Storage model
Structured Markdown for human-readable reports, JSON/JSONL for deterministic processing. Canonical immutable observation records + imported baseline (if necessary) are the authoritative history; current item state, review-history projections, indexes and aggregates are deterministic derived data. Markdown reports link to observation/session IDs, not independent mutable copies of authoritative SRS values. Use stable IDs, pinned snapshot refs, hierarchical navigation, secondary indexes, and bounded sharding. Reuse existing canonical lexical identity and approved policies; no new mastery or scheduling policy.

Private repository layout (illustrative names; implement the contracts):
```
progress/
  manifest.json
  profile.json
  imports/
  observations/YYYY/MM/<save_id>.jsonl
  sessions/YYYY/MM/<session_id>.md
  state/lexical/<shard_id>.jsonl
  state/errors/<shard_id>.jsonl
  state/attempts/<shard_id>.jsonl
  state/curriculum/<shard_id>.jsonl
  history/reviews/YYYY/MM/<page>.jsonl
  directories/{lexical,errors,attempts,sessions,history}.json
  indexes/{by_id,by_expression,by_topic,by_due_date,by_level,by_stage,by_error,by_session,by_date,by_save}/
  analytics/{overview,daily,weekly,monthly}/
  receipts/<bucket>/<save_id>.json
```
Directories and indexes may themselves be paged. See [data contract](DATA_CONTRACT.md), [index specification](INDEX_RETRIEVAL.md), [SRS and analytics](SRS_ANALYTICS.md), [save and validation](PERSISTENCE_VALIDATION.md), [qualification plan](QUALIFICATION.md). Versioned schemas, example fixtures and executable validators follow F01; this prose is the design contract, not a claim of implemented schemas.

## Essential invariants
Exactly one canonical personal store is active per installation. Preserve all old history, policy versions, source IDs and receipts. No PII, tokens, secrets, full source passages, answer keys or unnecessary learner transcripts in tracked knowledge repo. Private repository permissions are repo-level, not RLS. Require explicitly scoped read/write access; no assumed public/private status. Git history may retain deleted data; deletion/export need explicit privacy workflow. No auto-save. No silent missing data or stale index substitution. No production export, migration, activation or deletion before qualification and explicit cutover decision.
