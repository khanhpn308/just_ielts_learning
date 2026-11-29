# P05 implementation report

## Baseline

Created `feat/v2-learner-state-p05` from exact P04 parent `1296f415d42fef821743425977e5e082ad7ddb7b`. Verified local and origin P04, P03.1 `b4ee7c3ba406b56a2decb3ec690a8baedd211155`, stable main `185a986e9e32a0f418fba2cec89d9c809d511f5a`, and S1 `6bd75ca0be0f398f164dc611db8d19880ce507e4`. P03 `b043d2614e4cb5f6beccc5a58e93ff3cd163cd5a` is an ancestor. All 16 historical P03 files match the P03.1 manifest. Archive SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. The archive stays outside P05 artifacts.

The change is additive. Historical migrations, policies, receipts, projections, write operations, existing client code, Tutor and corpus retain their checked-in versions. The checkpoint includes the original 19-file inventory and handoff updates to the existing reports.

## Implementation

- `selective-retrieval-v1` under `ielts_p05_api.retrieve_v1(json)` implements 16 logical operations. `p05-cursor-v1` authenticates revision-bound keysets. [Wire contract](RETRIEVAL_API_CONTRACT.md)
- A separate non-login reader uses column grants and forced owner RLS. Local Auth session, explicit operation permission, matching installation and current authorization are required. Unprovisioned migrations leave the API disabled. A dedicated PostgREST listener exposes only P05.
- Authoritative P04 schedules, review flags and frozen dates feed the read model. The engine returns exact session scope, annotation provenance, stored curriculum evidence and raw analytics. Retention and verified practice rates remain withheld under current policy.
- No event or learning projection changes are required for reads. Existing P01 indexes serve the representative workload. [Performance evidence](SECURITY_AND_QUERY_PERFORMANCE_REPORT.md)

## Reproduce

Use local Docker Compose and CPython 3.12 with the pinned test requirements. The runner creates disposable loopback services and tears them down on exit. Its operator account is used for fixtures and query inspection. The measured queries use GoTrue bearer tokens or the same authorized database role for EXPLAIN.

```sh
python3.12 -m pip install -r supabase/p05/test-requirements.txt
bash supabase/tests/run-p05.sh
```

`--smoke` runs the focused correctness proof with real P03/P04 commits. `--scale` loads and measures the independent synthetic benchmark. The complete runner also runs the inherited transaction suites and the P04 clone replay before loading scale-only batches.

## Standalone regression runs from P05 implementation

| Command | Exit | Evidence |
| --- | ---: | --- |
| `bash supabase/tests/run-p01.sh` | 0 | 45 SQL checks plus schema validation for 16 types, 28 rejected inputs, receipts and committed envelope |
| `bash supabase/tests/run-p02.sh --codex` | 0 | 95 checks including the restricted Codex read |
| `bash supabase/p02-1/pilot.sh start`, `status`, `diagnose`, `test-upstream-outage`, `restart-gateway`, `down` | 0 | 44 emitted PASS records, plus successful teardown |
| `bash supabase/p02-1/p02-1b/run.sh` | 0 | 111 independent installation and OAuth isolation checks |
| `bash supabase/tests/run-p03.sh` | 0 | 80 transaction, security, concurrency and clone replay checks |
| `bash supabase/tests/run-p04.sh` | 0 | 179 checks. R01–R27 passed and two mixed-policy clone manifests matched |

The table records standalone runs from P05 implementation, separate from historical P03 and P04 reports and from the fresh checkpoint run. No pre-existing failures appeared in these suites. During P05 development the focused runners caught an RPC grant-owner mismatch, a prepared record-type change, an overlong PostgreSQL regex quantifier, invalid scale checkpoint payloads, and a practice-source collision with inherited fixture chronology. These were corrected before the repeated runs. The P02.1B upstream interoperability blocker persists despite successful local checks. Supabase CLI 3.4.0 help was checked for `migration new` and `db advisors`. The migration was generated locally with `npx --yes supabase@3.4.0 migration new p05_retrieval`. Docker Compose and the pinned image's psql help were checked. No hosted CLI command ran.

The focused `bash supabase/tests/run-p05.sh --smoke` run exited 0 with 50 named P05 checks. The independent `bash supabase/tests/run-p05.sh --scale` run exited 0 after warming eight operations and measuring shared-buffer-cold due and summary queries. `ruff check supabase/tests/p05_http.py supabase/tests/p05_benchmark.py`, shell syntax, both JSON Schemas and relative report links passed.

The complete `bash supabase/tests/run-p05.sh` run exited 0 with 230 PASS records, including 54 P05 checks, R01–R27, two clone replays, and the repeated scale benchmark. Gitleaks 8.30.1 exited 0 on the scoped 19 artifacts and both final runtime logs, with no detected secrets. The runtime canary checks passed.

## Fresh checkpoint validation

`bash supabase/tests/run-p05.sh` exited 0 with 232 PASS records, including 54 P05 records and all 27 SRS vectors. Its PASS labels include all 230 previously recorded results. The two additional records are repeated successful GoTrue sign-ins for learner A. The runtime verified scoped reads, cursor bounds and rejections, concurrent snapshot visibility, the 18-relation read-only comparison, two matching replays, and the two-learner scale workload. [Fresh performance and storage results](SECURITY_AND_QUERY_PERFORMANCE_REPORT.md#checkpoint-benchmark)

Reconciled the earlier P01 through P04 standalone results against their recorded output. The fresh complete runner also exercised the inherited P03 and P04 runtime paths. This checkpoint changed documentation only, so it reused the standalone evidence. Both JSON Schemas passed validation, and all 16 operation names matched the request and response contracts, SQL dispatch, lab grants, and API documentation. `bash -n supabase/tests/run-p05.sh`, `ruff check supabase/tests/p05_http.py supabase/tests/p05_benchmark.py`, and `git diff --cached --check` exited 0. Gitleaks 8.30.1 scanned the staged artifacts and the fresh log with no detected secrets. The only learner data staged was synthetic. The P00 archive and raw logs stay outside the commit.

## Acceptance gates

| Gate | Disposition |
| --- | --- |
| A Retrieval | VERIFIED_LOCAL for supported owner, lexical, session, practice and evidence scope. |
| B Pagination and consistency | VERIFIED_LOCAL. Keyset ties, nullable dates, byte ceilings, signed cursor bindings and concurrent revision refresh passed. |
| C Security | VERIFIED_LOCAL for the isolated learner path. Dedicated listener, operation permissions, live session and owner denials passed. |
| D Performance | VERIFIED_LOCAL for the representative benchmark. Both proposed database targets were met. AC-11 remains open for final E2E acceptance. |
| E Learning integrity | VERIFIED_LOCAL for supported raw evidence and scoped views. Unapproved retention, grades, legacy mappings and retest policy remain withheld. |
| F Regression | VERIFIED_LOCAL for the standalone suites and the combined P03/P04/P05 run, including version-aware clone replay. |

## Replay with P05 installed

Each complete run rebuilt its own clone twice before scale loading. All 16 normalized counts and SHA-256 values matched that run’s source snapshot and both replay passes. The fixture includes P03 and P04 plus canonical events submitted by the focused P05 tests. Separate lab runs generate fresh learner IDs and receipt times, so their manifests can differ.

| Relation | Rows in both runs | Implementation SHA-256 | Checkpoint SHA-256 |
| --- | ---: | --- | --- |
| `attempt_items` | 6 | `633dc11e8ddb096557d7640ffe8f6f6ff4a7bd8ba76854c1d3f093f656c44395` | `4604d8e1fcd7f5f83292e43cb6bcb4530c2352cb5e42a9511ef845b1bc45c952` |
| `error_groups` | 2 | `b19144c5a60bd3faf7bf309573651cada40408149d6c5ccb34320969dccdfca6` | `0b8eb8e961fd8ef8c35101b7c5167fa92565521944ff2bbc62140f41df1e8d41` |
| `error_occurrences` | 4 | `e68043adfc5cd372d4e2e5dadcdec547e16b597ad5c8066e74c701837a020256` | `0cc88bac201ec1c1dad446b35feba27cfb652ae1be869b32c3661a3cb07e11a8` |
| `item_sources` | 34 | `0b4526e01d350a04b4960f61883084fbb42801b901ca81b487db7540188e460b` | `1914391d255f46ef55fe879455c588f5e1026aa7f09ee2bf2356a2d1997dece0` |
| `learner_profiles` | 2 | `99c7a2887bf1c32c70e7a8d1b00a2d9e2dfad3192251ed79ad2a800c636ab2a7` | `0d4cbace40578f69d60f0aab66a376bc64fcd9e12c53f00614c5b05f4461e7b9` |
| `learning_events` | 458 | `0b07dbc44fd209f1a42a3b044d9cf9f0156e90d13e043bb77656bbcb56bb0ac4` | `e91ff82b6f400195fb627aea1a760ec0cfa69b47ec9623240c89980529e63d18` |
| `learning_items` | 30 | `9b097ff149499152737d949b9c4ea92fa69a312ce93cd66f7e0c9e1845dc8dbc` | `2f657801c76f902f06cf003e36f032b945d50661f68780091110caa3dacb9795` |
| `practice_attempts` | 4 | `1216cd2a3e5b1d32e2735b3b7d985e45dd585eefe461ecdf7729ff2065daa341` | `a8ef2a07add343d672bdd3c848fd51b09db3a86261e598fd09fe5a5c4cf931b8` |
| `review_history` | 81 | `861da66c23f8208bd3ce985fd4080f34ec42ebbd46b1edc9bcd5840dc4979781` | `de2648dc633ff0e1a2a2b3c45c026b1a6c5736b333d4a907cf672fb5f21fbae8` |
| `source_refs` | 4 | `ebc40788e00a198ceb13e02451b646c1fd8d3b1ec62ae56615ca329b40cd3e14` | `f59cc0664989e7085853e453755868cd83517b536b93e39e729647781fc20f90` |
| `study_sessions` | 24 | `1b69fad462064e587b48d79f0fb078ac894ad2be7d37e76aac5e3360ff0a562a` | `c3367085cc9158b1e52f30e86f2a3b41c1df1341abc261fc74f103065b71d4a0` |
| `submission_batches` | 175 | `044fc2d84b872a6f72a38f0fdf7a29eebe3463c487284073399bc7bb14dde5d1` | `bbec26720c960a9a81bd185cb086645ec129ec97ac331dfa6b59ab1dc50f4cf3` |
| `topic_progress` | 1 | `a03ad490ee5b6e13246a2aaecfebc5a13f46a83bc2a9e0f65d1c2d09565a21f2` | `a6192e0248cab90e44fcc2c21a094319fad5194e79e70244caa4960ce2753b1e` |
| `track_state` | 3 | `4075a8a81d535b5c879a686358dffafedc974cbf7089c925eafc518f351fca0c` | `97d41fe3b70f752a53d8c532cb65dafc911a5127261c48c0dcaa24794317ea17` |
| `unit_progress` | 1 | `248c8e70d8c36a4b15aaca39ae6f42f9a4f4d92b0fb82c80bfca243b59d850e5` | `cd5f3c5ee28746d517676b63b9b21577ea819b59f6f97cdb99aab180166ceaf1` |
| `vocabulary_state` | 23 | `f6d471954e4ed995ad4f9cb3f5367b637898007e2971dcd30ddd45bb4fd451a1` | `6a1cd9eac4e70ee02ad4f9ab5c91c7da2050b78cd67e0b9a6a924f68649e08cc` |

## Artifact inventory

| Directory | Files |
| --- | --- |
| `docs/learner-state/p05/` | `SELECTIVE_RETRIEVAL_DESIGN.md`, `RETRIEVAL_API_CONTRACT.md`, `PAGINATION_AND_SNAPSHOT_CONTRACT.md`, `LEARNING_ANALYTICS_DEFINITIONS.md`, `SECURITY_AND_QUERY_PERFORMANCE_REPORT.md`, `P05_REQUIREMENTS_TRACEABILITY.md`, `P05_IMPLEMENTATION_REPORT.md`, `QUERY_PLAN_EVIDENCE.txt` |
| `docs/learner-state/p05/schemas/v1/` | `request.schema.json`, `response.schema.json` |
| `supabase/migrations/` | `20261129131702_p05_retrieval.sql` |
| `supabase/p05/` | `auth-grants.sql`, `enable-lab.sql`, `compose.yaml`, `scale.sql`, `test-requirements.txt` |
| `supabase/tests/` | `p05_http.py`, `p05_benchmark.py`, `run-p05.sh` |

## Follow-on work

P06 needs tool discovery and result mapping for the versioned operations, exact-session routing, cursor refresh handling, and verified release of teaching targets and feedback. Production evidence and save consent remain unavailable. Hosted issuance, resource binding, approved client grants and actual cross-client read/write verification remain blocked. Continue to preserve `P02_1B_BLOCKED`, `S1_BLOCKED`, `WAIT_FOR_UPSTREAM`, and open AC-11/AC-15. `ERROR_RETESTED`, `CONSENT_CHANGED`, `LEGACY_BASELINE_IMPORTED`, and `CORRECTION_APPLIED` remain disabled. Pending policy decisions include retention and same-day denominators, equivalent practice scope and verified grading, curriculum proof, continuation lineage, and D08 retest and closure. [Traceability](P05_REQUIREMENTS_TRACEABILITY.md)

P07 owns the Long-term Storage Capacity and Retention Strategy, including a realistic one-learner workload, storage growth, backup and restore completeness, and replay-preserving optimization. [Capacity handoff](SECURITY_AND_QUERY_PERFORMANCE_REPORT.md#p07-dependency--long-term-storage-capacity-and-retention-strategy)
