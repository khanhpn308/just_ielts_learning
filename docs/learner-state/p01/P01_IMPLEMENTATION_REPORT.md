# P01 implementation report

## Baseline and decisions

P01 used `185a986e9e32a0f418fba2cec89d9c809d511f5a` on `feat/v2-learner-state-p01`, branched from local `main`. The tracked source matched the pinned P00 commit. The original P00 files and archive remained present. [Exact baseline and inspected files](P01_BASELINE_VERIFICATION.md)

The design defines 19 PostgreSQL tables and 55 foreign keys. An owner-scoped append-only ledger is canonical for observed learner state. Relational projections hold sessions, item identity and sources, SRS, independent curriculum tracks, attempts, and errors. The event contract covers all 16 P00 types, with owner-scoped receipt, version, provenance and revision constraints. Draft security separates the administrative connector from a private, forced-RLS learning schema. Data API and client grants remain disabled in this draft. [Design](DATABASE_DESIGN.md) · [Dictionary](DATA_DICTIONARY.md) · [ERD](ENTITY_RELATIONSHIP_DIAGRAM.md) · [Event contract](EVENT_CONTRACT.md) · [Security](SECURITY_DESIGN.md)

## Validation executed

```bash
bash supabase/tests/run-p01.sh
npx --yes supabase@3.4.0 config validate --agent no
```

Both migrations applied to disposable PostgreSQL 17.12 with a test Auth stub. All 45 database assertions passed. Draft 2020-12 validation passed for 16 event types, 28 negative cases, the committed envelope and the receipt. CLI config validation passed. Mermaid CLI 11.12.0 rendered the ERD, and all local Markdown links resolved. Prepared all representative queries and executed due and one-month summary plans. In one tiny-fixture run, due used `vocabulary_due_idx` and reported 0.179 ms execution, while the monthly query reported 0.451 ms. These observations describe one local run. Scale, hosted identity, complete reducers, real cross-device behavior, legacy import of personal data and restore drills remain future work.

P00 coverage is mapped to the physical artifacts, fixtures and remaining work packages. Owner decisions remain for same-day SRS, counters, pattern and legacy handling, consent, evidence gates, error retests and closure, settings and timezone workflow, correction limits, retention and recovery targets. No source, learner record, active Tutor adapter or remote project changed. [Traceability](REQUIREMENTS_TRACEABILITY.md) · [Test plan](TEST_PLAN.md) · [Decision log](DECISION_LOG.md)

## Artifact inventory

```text
docs/learner-state/p01/P01_BASELINE_VERIFICATION.md
docs/learner-state/p01/DATABASE_DESIGN.md
docs/learner-state/p01/ENTITY_RELATIONSHIP_DIAGRAM.md
docs/learner-state/p01/DATA_DICTIONARY.md
docs/learner-state/p01/EVENT_CONTRACT.md
docs/learner-state/p01/INDEX_AND_QUERY_PLAN.md
docs/learner-state/p01/TRANSACTION_DESIGN.md
docs/learner-state/p01/SECURITY_DESIGN.md
docs/learner-state/p01/SRS_STORAGE_AND_FIXTURES.md
docs/learner-state/p01/MIGRATION_PLAN.md
docs/learner-state/p01/TEST_PLAN.md
docs/learner-state/p01/REQUIREMENTS_TRACEABILITY.md
docs/learner-state/p01/DECISION_LOG.md
docs/learner-state/p01/P01_IMPLEMENTATION_REPORT.md
docs/learner-state/p01/schemas/v1/common.schema.json
docs/learner-state/p01/schemas/v1/event.schema.json
docs/learner-state/p01/schemas/v1/payloads.schema.json
docs/learner-state/p01/schemas/v1/submit.schema.json
docs/learner-state/p01/schemas/v1/committed-event.schema.json
docs/learner-state/p01/schemas/v1/receipt.schema.json
docs/learner-state/p01/fixtures/event-examples.json
docs/learner-state/p01/fixtures/srs-cases.json
supabase/.gitignore
supabase/config.jsonc
supabase/migrations/20261129023954_p01_learner_state.sql
supabase/migrations/20261129023956_p01_learner_access.sql
supabase/tests/p01_auth_stub.sql
supabase/tests/p01_constraints.sql
supabase/tests/p01_queries.sql
supabase/tests/run-p01.sh
supabase/tests/validate_p01_schemas.py
```

After owner review of P01, proceed to P02 with genuine Supabase Auth in an isolated environment, effective grant inspection and restricted runtime tests. Keep production approval separate.

`P01_READY_FOR_REVIEW`
