# Test plan

Run `bash supabase/tests/run-p01.sh` at repository root with Docker, Python 3.10+ and jsonschema 4.26.0 available. The runner uses a pinned PostgreSQL 17.12 image, no host ports, no network, tmpfs, and a disposable container. The authentication stub supplies only local roles, the identity table and request subject behavior. Validation tests use synthetic identifiers and evidence throughout.

| Case | Executed P01 assertions | Remaining exercise |
| --- | --- | --- |
| DB-01 Duplicate lexical identity | Repeated owner/key denied with 23505. Escaped components must match. | Verified-source merge semantics in P03. |
| DB-02 Different senses | Same expression and POS with different senses kept separate. | Import collision review in P07. |
| DB-03 Multiple sources | Two citations link to one entry. Identical reference with null options denied. | Authoritative Git source verification in P03. |
| DB-04 Same-date sessions | Two sessions remain distinct on one local date. | Device resume in P06. |
| DB-05 Introduction versus re-encounter | First introduction stays unique, re-encounter has its own event/session. | Exact first-event projection parity in P03. |
| DB-06 Invalid FK | Missing item/session and cross-owner session reference rejected. | Randomized transaction path in P03. |
| DB-07 Duplicate event ID | Identical row replay rejected by 23505. | Replay of exact batch returns original receipts in P03. |
| DB-08 Same ID and changed payload | Same ID rejected by 23505. Bad hash rejected by CHECK. | Typed mismatch response and immutable envelope comparison in P03. |
| DB-09 Owner violation | Composite FK and worker write policy reject cross-tenant operations. | Real Auth and role mapping in P02/P06. |
| DB-10 Mastery | Level 4 rejected. | Evidence transitions in P04. |
| DB-11 Stages | Stage 6 rejected. | Ordered stages and saturation in P04. |
| DB-12 Payloads | 16 wire event types with valid examples, 28 invalid cases, plus valid committed envelope and receipt. SQL rejects unknown fields, wrong root field type, bad hash and mismatched date. | Full JSON validation and evidence gates under runtime identity in P03. |
| DB-13 Repeated errors | Two occurrences share one group. Verified claim requires separate evidence. | Resolution rules, retests and analytics in P03/P05. |
| DB-14 Track independence | Changing one track leaves the other position unchanged. Unit completion without evidence rejected. | Event-level independent tracks and catalog eligibility in P03. |
| DB-15 Session / attempt integrity | Invalid attempt, incompatible session or unknown attempt item rejected. | Skill/grading eligibility and lifecycle in P03. |
| DB-16 Legacy unknown | Duplicate batch fingerprint rejected. Null review history and dates preserved. | Import preview, approval and repeat behavior in P07. |
| DB-17 Timezone | Tested both Vietnam midnight within the UTC day and UTC midnight within a Vietnam day. Wrong local day rejected. | IANA offset validation, DST and temporal handling in P03/P04. |
| DB-18 Restricted access | Actual SQL roles denied anonymous direct access, authenticated reads/DDL/functions, worker ledger edits and deletes. Worker sees its own records only and scoped receipt. | Real JWT, shared-pool and hosted ACL tests in P02/P06. |
| DB-19 Assessment limits | Qualitative/provisional output cannot store verified totals or graded item result in tested cases. | All corpus evidence gates, text-only/audio, rubrics and unseen/repeat policy in P03/P05. |
| DB-20 Query example smoke | Prepared all example queries. Executed actual plans for due and one month. | Representative queries, pagination, limits and scale in P05/P08. |

For P03/P08 also cover invalid later event rolling back a batch, parallel requests with same revision, exact receipt after simulated lost response, reversed/repeated batch ordering, stale offline events, concurrent consent revocation, correction authorization and replay differences, and injection text preserved as inert data. For P07 restore to an isolated environment and compare row counts, checksums, policy pins, due dates and receipts. For P09 have the auditor derive independent cases from P00.

[Synthetic SQL](../../../supabase/tests/p01_constraints.sql) · [Wire fixtures](fixtures/event-examples.json) · [P04 expectations](fixtures/srs-cases.json) · [Scale plan](INDEX_AND_QUERY_PLAN.md)
