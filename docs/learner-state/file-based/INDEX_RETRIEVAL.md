# Hierarchical index and retrieval specification v1

Frozen policy extensions: [SRS_INDEX_SPEC](srs/SRS_INDEX_SPEC.md), [SRS_RETRIEVAL_RULES](srs/SRS_RETRIEVAL_RULES.md). These define additional domains, indexes, exact priority and session startup rules.

## Navigation
Root manifest -> domain directory -> index/shard page -> exact ID record. Never scan the full personal repository during ordinary learning/review. Pin one immutable Git commit for each retrieval. Validate manifest/schema and page coverage at that ref. A single record fetch may require reading a whole shard if the connector has no range support; do not claim O(1) bytes or single-line fetch.

## Sharding
Candidate target up to 500 records AND 128 KiB UTF-8 serialized per data shard/index page (whichever limit reached first); benchmark 100/250/500/1000-record configurations subject to connector limits, do not assume 500 is optimal. Large individual evidence bodies use bounded separate records/references, never silently truncate mandatory observations. Stable ID routing via canonical ID directory/prefix bucket; ordinal ranges may be used for physical shard names, but splitting/moving does not change IDs. Directory maps prefixes/ranges to page/shard paths, count, key range and content digest. Deterministic split at size threshold; avoid global renumbering. Page large directories recursively. Prefix expression index by normalized expression with subdivisions for skew; topic/date/level lists paged as needed. No unbounded array of thousands of IDs injected into model context.

## Index families (all derived, rebuildable)
| Index | Key and ordering | Projection / locator |
| --- | --- | --- |
| by_id | stable record ID | shard path, exact record ID; optional verified line hint |
| by_expression | normalized expression + POS/sense/kind | canonical keys and item IDs, preserve ambiguity |
| by_topic | topic ID | item IDs |
| by_due_date | frozen next_review_date, then stable ID | scheduled item ID, due date; month directory with min/max date, count, pages |
| by_level | level 0–3 plus unknown | item IDs |
| by_stage | stage 0–5 plus unsupported/unknown | scheduled IDs |
| by_error | skill/category/group/status/date | occurrence/group IDs and history pages |
| by_session | session ID | session and related observation/attempt IDs |
| by_date | frozen local day/month | history/observation page paths and bounds |
| by_save | save ID and unique observation ID | receipt/committed identity lookup, digest and sequence |
| analytics | metric ID, day/week/month or defined window | aggregate values, coverage and source revision |

Index only required filtering fields and IDs, not full duplicated content. Derived counts/membership must match authoritative data. Due status is computed at request using learner-local as_of, including earlier months and overdue pages. Daily maintenance persists eligible decay transitions, not blanket due-date rewrites. Due directory allows bounded traversal; exact priority ranking per SRS_INDEX_SPEC rather than oldest-only selection; deterministic tie-break, total/has_more and pinned continuation.

## Required routes
| Intent | Source/route |
| --- | --- |
| Standard learning / "Hôm nay học gì?" | Knowledge harness/schedule; mandatory minimal overview at actual tracked session start, no detailed personal index unless needed |
| "Xem tiến độ" | analytics overview; relevant bounded period pages if requested |
| "Hôm nay ôn gì?" | due/priority directories -> eligible candidate pages -> exact ranking -> selected IDs -> group by shard -> exact records -> knowledge |
| Search expression | normalized expression index -> disambiguate POS/sense -> IDs -> shard |
| Family + Level 0–1 | intersect topic membership with union of Level 0,1 (or scan the smaller set against bounded state pages); paginate |
| Historical errors | skill/category/date/status index -> selected groups/occurrences |
| Saved resume | session directory/checkpoint -> exact session and records |
| Arbitrary analytics | bounded history partitions + deterministic aggregation; disclose unavailable/incomplete coverage; never guess |

No pedagogical review cap; finite technical pages and requested scope. Due-10 benchmark is not a user quota. Fetch pages in bounded batches, deduplicate shard paths, filter exact IDs programmatically when available. Cache/reuse immutable pages within context; never rely on stale mutable branch results. Missing locator/index mismatch/invalid record -> explicit index integrity failure; do not treat missing as empty. Rebuild is a separate maintenance action, not automatic during lesson.

## Performance target
Test actual GitHub connector file size/truncation/latency, calls, transferred bytes and model context tokens; distinguish theoretical routing from actual retrieval. Benchmark separate lexical-capacity and historical-depth axes using the workload matrix in QUALIFICATION.md: target 5k vocabulary + 25k collocations (30k combined lexical identities), 100k review rows, 10k error occurrences and 1.5k sessions; diagnostic stress 10k + 50k (60k combined), 500k review rows, 50k errors and 5k sessions. Include explanations, corrections, attempts, current SRS projections, observations and index overhead in measured bytes, files and tokens. Preserve skewed expressions/topics, overdue months and long history. Count vocabulary and collocations separately; review rows are across eligible kinds, not assumed assessments of every lexical item. Normal exact ID lookup and due-10 retrieval must avoid whole-corpus scan and scale with touched pages, not total corpus size. For compound filters count intermediate candidate sizes and use deterministic processing, not model arithmetic. See QUALIFICATION.md.
