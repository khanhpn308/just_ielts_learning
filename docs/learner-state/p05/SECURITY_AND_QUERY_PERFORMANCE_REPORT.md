# Security and query performance

## Restricted read proof

The P05 listener exposes only `ielts_p05_api`. The inherited P02/P03 test listener is a separate loopback service. The retrieval migration leaves its callable endpoint disabled until isolated provisioning installs Auth grants, the private installation key, explicit per-operation permissions, and the RPC execute grant.

The `retrieve_v1` definer owns no data tables and runs as `ielts_p05_reader`, a NOLOGIN, NOINHERIT and NOBYPASSRLS role. Its grants exclude writes, schema creation, raw event and batch documents, private attestations and answer fields. It derives owner from the validated claims and live Auth session, and checks current permissions under the same statement snapshot. Its path is `pg_catalog, pg_temp` with qualified application relations. Private helper functions have no public execute grants. Its receipt branch delegates to the existing gated P03 receipt function. No operator connection or credential is available to the retrieval caller.

The runtime tests exercised direct RPC and separate PostgreSQL grants, revoked credentials, cross-owner references, operation permissions, older-schema denial on the P05 listener, and omission of raw evidence canaries. A real P04 transaction was held open on a separate authorized connection. Concurrent retrieval matched the full pre-commit response. After commit, the previous cursor required refresh, and the new revision and total appeared together. Hashes of 18 learning relations, including the profile, ledger and projections, matched before and after the retrieval checks.

The Supabase changelog records the move to explicit Data API grants. This migration sets explicit schema and function grants and keeps internal tables outside the exposed schema. [Supabase changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically) · [Data API grants](https://supabase.com/docs/guides/api/securing-your-api) · [PostgreSQL RLS](https://www.postgresql.org/docs/17/ddl-rowsecurity.html) · [Function security](https://www.postgresql.org/docs/17/sql-createfunction.html)

## Scale fixture and method

Run `bash supabase/tests/run-p05.sh --scale`. The pinned stack uses Supabase PostgreSQL 17.6, GoTrue 2.199.0 and PostgREST 14.18 on x86-64 WSL2, Intel i7-10750H with 12 logical CPUs and 7.8 GiB RAM. The disposable database directory is on tmpfs. CPython 3.12.3 drives the HTTP and SQL measurements.

| Learner | Items | Actual synthetic reviews | Error occurrences | Sessions | Practice attempts | Ledger events |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 20,000 | 100,000 | 10,000 | 2,000 | 4,000 | 138,666 |
| B | 40 | 200 | 20 | 4 | 8 | 277 |

The bulk loader uses deterministic local IDs and the P04 reducer for SRS state and review flags. It checks storage constraints, owner/event/date linkage, sequence, join integrity, counter conservation, every stage and same-day failure diversity. It retains ledger, batch request and attestation-sized documents. Bulk fixture insertion skips P03/P04 ingress and is deliberately excluded from the canonical replay proof. Separate runtime tests send canonical events through GoTrue and PostgREST before the complete runner loads scale data.

Warm measurements use five discarded calls per operation and 40 serial samples each for SQL and HTTP. SQL measures PostgreSQL Execution Time with `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)` under the authenticated role and then captures one nested plan. The HTTP measure includes loopback and response reading, and bytes count the uncompressed JSON body. Report the median, nearest-rank p95, and maximum.

| Operation | Records / matches | PostgreSQL ms | HTTP ms | Bytes |
| --- | ---: | ---: | ---: | ---: |
| Due first page | 10 / 14,582 | 8.407 / 13.857 / 18.706 | 10.113 / 12.252 / 17.588 | 5,516 |
| Due next page | 10 / 14,582 | 7.027 / 9.343 / 19.134 | 11.487 / 17.354 / 22.138 | 5,522 |
| Recent vocabulary | 25 / 1,730 | 9.765 / 12.001 / 22.279 | 13.949 / 19.428 / 28.126 | 11,552 |
| Exact session recap | 10 / 10 | 2.579 / 3.873 / 4.470 | 6.493 / 7.926 / 18.830 | 4,765 |
| Frequently forgotten | 25 / 366 | 23.303 / 30.374 / 40.453 | 27.058 / 40.630 / 49.955 | 7,368 |
| Recurring errors | 25 / 112 | 14.280 / 22.207 / 25.183 | 19.511 / 29.227 / 34.167 | 15,676 |
| Monthly summary | 1 / 1 | 31.413 / 42.617 / 46.977 | 40.028 / 51.316 / 57.393 | 1,557 |
| Practice next page | 10 / 346 | 6.264 / 8.363 / 21.534 | 9.615 / 13.222 / 20.978 | 7,743 |

For 20 independent shared-buffer-cold samples per target, evict blocks for relations and indexes in `learner_private` using the operator-only `pg_buffercache_evict` function, verify zero matching resident blocks, and run the same authenticated SQL once. Other schemas, TOAST relations outside `learner_private`, and the OS and tmpfs cache are outside this eviction scope. [EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html) · [Shared buffer eviction](https://www.postgresql.org/docs/17/pgbuffercache.html)

| Operation | PostgreSQL median / p95 / max ms | Shared blocks read during execution |
| --- | ---: | ---: |
| Due first page | 18.526 / 25.957 / 27.442 | 343 |
| Monthly summary | 79.487 / 102.955 / 113.514 | 5,165 |

The complete run repeated the benchmark with canonical fixtures retained. Its warm database p95s were 8.301 ms for the first due page and 73.030 ms for the monthly summary. Its shared-buffer-cold p95s were 19.589 ms and 81.786 ms, respectively. The combined database measured 378,711,187 bytes. The same 41-record error page measured 61,936 bytes.

The first due and monthly summary p95s meet the proposed local database targets of 500 ms and 2,000 ms under both measured cache conditions. The general acceptance criterion AC-11 stays open.

## Checkpoint benchmark

The fresh combined run reproduced the two scale cohorts and kept the canonical fixture data. The same pinned runner collected the following warm medians, p95s and maxima from 40 samples per operation, after five warm-up calls. HTTP measures the complete loopback response. The records and counts matched the scale-only run except that due had one additional matching canonical item.

| Operation | PostgreSQL ms | HTTP ms | Response bytes |
| --- | ---: | ---: | ---: |
| Due first page | 5.049 / 6.080 / 7.263 | 8.491 / 10.807 / 12.113 | 5,520 |
| Due next page | 5.085 / 5.520 / 6.212 | 8.674 / 10.155 / 14.588 | 5,522 |
| Recent vocabulary | 7.734 / 8.770 / 10.673 | 10.815 / 13.131 / 14.450 | 11,552 |
| Exact session recap | 2.157 / 2.277 / 2.653 | 4.904 / 5.544 / 6.027 | 4,765 |
| Frequently forgotten | 17.520 / 20.321 / 20.500 | 23.005 / 26.046 / 26.314 | 7,368 |
| Recurring errors | 10.126 / 11.864 / 12.407 | 14.855 / 18.048 / 19.919 | 15,676 |
| Monthly summary | 26.115 / 29.620 / 30.524 | 30.436 / 33.637 / 43.293 | 1,557 |
| Practice next page | 4.716 / 6.679 / 7.065 | 8.133 / 9.079 / 9.333 | 7,743 |

The 20 shared-buffer-cold SQL samples per target returned 13.722 / 14.800 / 20.556 ms for the first due page and 60.931 / 67.909 / 76.753 ms for the monthly summary, with 344 and 5,161 shared blocks read respectively. The due index read 11 rows for 10 returned on each page. The exact count had 14,583 matches. The later page used the `(next_review_date, entry_key)` index range. The clipped error page again returned 41 rows at 61,936 bytes, with 41 distinct rows on the following page.

## Plans and response bounds

- First and later due page queries use `vocabulary_due_idx` and the item primary key. PostgreSQL reads 11 ordered rows for 10 returned. The independent exact count scans the owner state and finds 14,582 matches at the selected date. The due-date and entry-key comparison appears in the later-page index condition.
- Recent and session vocabulary use the existing first-date and first-session indexes. The recent page reads 26 ordered rows. The exact session path reads 10 rows in each of its count and result queries.
- The two forgotten aggregates read 627 index entries with `review_failures_idx`. The recurring-error plan reads 865 date-window occurrences for 112 qualifying groups. The summary reads 8,661 review rows using `reviews_daily_idx`, 865 error rows, 173 sessions, and 346 attempts. The summary current-state distribution separately scans 20,000 approved state rows.
- Practice pagination uses the existing date index and a bounded top-N sort under the nullable mixed-order key. It matches 346 attempts and selects 11 rows for 10 returned. The measurements supported retaining the existing indexes.
- A requested 100-row error-history page stopped at 41 records and 61,936 response bytes. The authenticated cursor returned another 41 records with no duplicated identifiers. JSONB byte checks run inside the RPC.

[Measured plan nodes, actual rows, buffers and index sizes](QUERY_PLAN_EVIDENCE.txt) · [Multicolumn indexes](https://www.postgresql.org/docs/17/indexes-multicolumn.html) · [Partial indexes](https://www.postgresql.org/docs/17/indexes-partial.html)

## Storage and Free plan

The independent scale-only database measured **377,400,467 bytes** with `pg_database_size`. The checkpoint measured **13,872,275 bytes** in the disposable source database after canonical testing (458 ledger events, 81 reviews, 30 items) and before the scale load. An empty migrated database and a per-relation baseline were not measured. The learner and P05-related private relations listed below use PostgreSQL table and index size functions. Table bytes include TOAST. Individual index sizes are in the plan evidence.

| Relation | Table bytes | Index bytes | Total bytes |
| --- | ---: | ---: | ---: |
| `learning_events` | 78,323,712 | 64,077,824 | 142,401,536 |
| `p04_observations` | 103,915,520 | 16,023,552 | 119,939,072 |
| `review_history` | 12,976,128 | 33,824,768 | 46,800,896 |
| `submission_batches` | 15,605,760 | 90,112 | 15,695,872 |
| `learning_items` | 3,530,752 | 6,225,920 | 9,756,672 |
| `error_occurrences` | 11,771,904 | 2,768,896 | 14,540,800 |
| `vocabulary_state` | 2,572,288 | 3,579,904 | 6,152,192 |
| `practice_attempts` | 843,776 | 1,589,248 | 2,433,024 |
| `study_sessions` | 704,512 | 663,552 | 1,368,064 |

The complete private-relation inventory in the plan evidence totals 365,363,200 bytes (233,635,840 table and TOAST bytes and 131,727,360 index bytes). The learner projections other than the ledger, batches and review history total 40,083,456 bytes (22,511,616 table and TOAST bytes and 17,571,840 index bytes). This projection subtotal excludes policy versions and import batches. It includes session, practice, error, curriculum, item, source and profile relations. The 12,037,267 bytes outside the listed relations are the difference from `pg_database_size` and were not broken down by relation.

After the fresh combined run, `pg_database_size` was 378,850,451 bytes. The measured private relations totaled 366,665,728 bytes (234,528,768 table and TOAST bytes and 132,136,960 index bytes). Their leading components were the ledger (142,475,264 bytes), retained attestations (120,250,368 bytes), review history (46,997,504 bytes), and submission batches (15,949,824 bytes). The same decimal quota comparison gives 75.8% usage and 121,149,549 bytes of nominal headroom.

The published Supabase Free database allowance is 500 MB. Using 500,000,000 bytes for the comparison, the local scale-only measurement is 377.40 MB (359.92 MiB), 75.5% of the allowance. That leaves 122,599,533 bytes of nominal headroom. Supabase documents organization-wide usage averaged over the billing period and a separate fixed Free disk limit. This single local measurement excludes hosted disk usage, WAL, backup size, steady-state bloat and other projects. The scale data uses synthetic bulk batch packing and retained attestation documents. It cannot establish years of operation or a safe hosted retention period. [Supabase pricing](https://supabase.com/pricing) · [Supabase database size](https://supabase.com/docs/guides/platform/database-size)

## P07 dependency — Long-term Storage Capacity and Retention Strategy

Model realistic one-learner event rates, payload sizes and write-batch patterns. Measure long-term heap, TOAST, index, WAL and backup growth. Check backup completeness with restore and replay against counts and hashes. Account for canonical events and batches, policy lineage, projections, and the evidence and metadata needed to verify recovery. Evaluate storage optimizations only against replay, receipt, audit and recovery requirements. Obtain an owner decision on retention before any implementation.
