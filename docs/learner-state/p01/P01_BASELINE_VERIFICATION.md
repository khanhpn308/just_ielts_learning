# P01 baseline verification

## Repository

- Workspace `just_ielts_learning`, origin `https://github.com/khanhpn308/just_ielts_learning.git` for fetch and push. Initial branch `main`. Local `HEAD` and cached `origin/main` both resolved to `185a986e9e32a0f418fba2cec89d9c809d511f5a`, the P00 baseline. No fetch was needed for the pinned local comparison.
- `git diff --exit-code 185a986e9e32a0f418fba2cec89d9c809d511f5a` reported no tracked differences at preflight. The router and availability declare release 1.2.0. The checkout listed no local release tag.
- Preserved the seven untracked P00 documents and `IELTS_v2_P00_Architecture.zip`. All seven P00 documents are external to the pinned Git tree. Created `feat/v2-learner-state-p01` at the same commit after verifying its absence. No changes were staged.
- No tracked SQL migrations, Supabase project directory or CodeGraph index existed at preflight. P00 reports PostgreSQL 17.12 and the administrative `postgres` identity with `BYPASSRLS`. P01 used that report as historical evidence and made no remote database calls.

## Files inspected

- All seven P00 documents in full. [Architecture](../ARCHITECTURE.md), [requirements](../REQUIREMENTS.md), [existing-state audit](../EXISTING_STATE_AUDIT.md), [logical data contract](../DATA_CONTRACT.md), [security model](../SECURITY_MODEL.md), [implementation roadmap](../IMPLEMENTATION_ROADMAP.md), [acceptance criteria](../ACCEPTANCE_CRITERIA.md).
- All 15 files listed in the P00 audit. `TUTOR.md`, `AGENTS.md`, `SETUP.md`, `ROADMAP.md`, `rules/github-progress-sync.md`, `rules/pedagogy-and-srs.md`, `rules/intent-routing.md`, `indexes/request_router.json`, `indexes/availability.json`, `curriculum/tracks.json`, `progress/curriculum.json`, `progress/vocabulary.jsonl`, `progress/templates/session.md`, `progress/templates/error.md`, `progress/templates/weekly-review.md`. The JSONL is zero bytes. The curriculum file is a tracked schema example and contains no observed completion.
- Also inspected `.gitignore`, `rules/evidence-first-feedback.md`, `rules/material-retrieval.md`, `progress/sessions/README.md`, `progress/errors/README.md`, topic keys in `curriculum/topics.json` and the expression-normalization fields in `indexes/{vocabulary_index,collocations_index,paraphrases_index,grammar_index}.json`. Private learner records and source answer keys were outside the inspection scope.

## Tooling and references

Docker client and daemon 29.8.0 were usable. No host `psql`, `postgres`, `pg_ctl` or standalone Supabase CLI appeared on PATH. Docker ran the official PostgreSQL 17.12 image, Node 24.22.3 ran Supabase CLI 3.4.0 via `npx`, and Python 3.12 with jsonschema 4.26.0 ran the contract tests. CLI `--help`, `init --help`, `migration --help`, and `migration new --help` were inspected before scaffolding. The November 2026 changelog confirms the JSONC default in CLI 3.4.0 and changed local/hosted command behavior in v3. [Changelog](https://supabase.com/changelog.md) · [CLI migration reference](https://supabase.com/docs/reference/cli/supabase-migration-new)

Physical choices use the PostgreSQL 17 references for constraints, row locks, civil time conversion and tenant-first indexes. Access choices use Supabase's documented distinction between grants and RLS, MCP management guidance and Free backup guidance. [Postgres constraints](https://www.postgresql.org/docs/17/ddl-constraints.html) · [Row locks](https://www.postgresql.org/docs/17/explicit-locking.html) · [Date and time](https://www.postgresql.org/docs/17/functions-datetime.html) · [Composite indexes](https://www.postgresql.org/docs/17/indexes-multicolumn.html) · [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api) · [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) · [MCP](https://supabase.com/docs/guides/ai-tools/mcp) · [Backups](https://supabase.com/docs/guides/platform/backups)
