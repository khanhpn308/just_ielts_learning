# Owner policy decision checkpoint

Treat the policies in this table as distinct from P03's disposable fixture settings. Existing Tutor rules continue to govern actual learning.

| P01 decision | Classification | P03 scope or exact owner decision |
| --- | --- | --- |
| D01 source and authority | APPROVED | Use pinned source references and the installation-local PostgreSQL ledger. Resolve authoritative source scope before issuing consent. |
| D02 revisions and batches | IMPLEMENTABLE_WITH_EXISTING_POLICY | Serialize on the owner's profile, preserve exact retries, and reject stale revisions. |
| D03 same-day assessments | DEFERRED_TO_P04 | Decide eligibility after assistance and whether it uses the pre-assistance due date. |
| D04 SRS accounting | DEFERRED_TO_P04 | Decide the initial review count, late first-assessment behavior, same-day failure/success counting and rescheduling, and stage-5 last advancement behavior. |
| D05 identity | REQUIRES_OWNER_DECISION | Pin the Unicode casefold version. Define POS and sense for keyless, paired and pattern records. Approve identity/collision rules across sources and decide when patterns schedule and how unknown imported state is represented. Synthetic fixtures use a labeled ASCII normalizer and authored POS/sense. |
| D06 consent | REQUIRES_OWNER_DECISION | Keep standing save off by default. Approve trusted save evidence, one-shot batch scope and lifetime, revocation semantics across clients, the standing-save command, and retention of its authorization evidence. Every P03 write requires a synthetic exact batch intent. |
| D07 timezone | IMPLEMENTABLE_WITH_EXISTING_POLICY | Provision an explicit IANA zone per learner. Preserve frozen offsets and dates. The owner must approve a future timezone-change workflow and its audit history before exposing settings edits. |
| D08 errors | REQUIRES_OWNER_DECISION | Approve a durable signature/category taxonomy and criteria for cause verification, retest due dates, independent transfer, and closure. Synthetic observations use a labeled grouping rule and leave groups open. |
| D09 compensation | REQUIRES_OWNER_DECISION | Approve eligible target classes, allowed replacement identity, dependency review, downstream state effects and separate privacy/backup erasure policy. Compensation execution stays disabled. |
| D10 export and erasure | DEFERRED_TO_P07 | Design separately authorized owner/operator workflows for export and erasure. |
| D11 review timing | DEFERRED_TO_P04 | Confirm due/calendar semantics with P04. |
| D11 limits, metrics and retention | REQUIRES_OWNER_DECISION | Confirm query ranges, calendar and weekday cutoffs, historical accuracy and retention denominators, and backup targets before downstream acceptance. |
| D12 practice and progress | REQUIRES_OWNER_DECISION | Approve scope identity across source commits, permitted skill/rubric criteria and audio evidence, scoring eligibility, and completion evidence for topic/unit rollups. The lab supports text-only qualitative observations against a fixed fixture scope. |
| D13 additive synthetic DDL | APPROVED | Apply locally to the synthetic lab. Keep previous migrations and the P00 archive. |
| D14 sessions | REQUIRES_OWNER_DECISION | Decide a future default when several sessions qualify and whether closed work can resume in the same session. P03 requires an explicit session and shows a bounded candidate list. |
| D15 frozen civil time | IMPLEMENTABLE_WITH_EXISTING_POLICY | Validate the named zone and offset for the observation. Use the frozen date and offset to replay. |
| D16 privacy separation | DEFERRED_TO_P07 | Preserve append-only ordinary learning and require approval for separately controlled operator erasure. |

## Trusted adapter handoff

After D06 approval, the trusted adapter must receive explicit learner save intent outside the model's event JSON. Verify the adapter and learner identity, exact immutable request and order, independently observed evidence, pinned source scope, operation authorization, consent version, expiry and revocation. Store a bounded owner-and-batch grant in a private authority, then validate it inside the transaction. The adapter must never treat a model-provided boolean or evidence string as authorization. Decide whether to additionally bind one-shot intent to a specific Auth session, client or resource. Retain lookup rights separately from write consent so authorized clients can resolve uncertain commits.

The synthetic operator fixture tests this shape using a disposable grant for the exact v1 document. It does not approve a production issuer, TTL, standing consent, or lexical and grading behavior.
