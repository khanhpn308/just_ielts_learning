# File-based data contract v1 — base contract

Normative SRS domain extensions and frozen policy: [SRS_DATA_CONTRACT](srs/SRS_DATA_CONTRACT.md) and [SRS_POLICY](srs/SRS_POLICY.md). Domain extensions override older lexical-only row examples below. Machine schemas remain unimplemented.

## Format and identity
UTF-8 JSON Lines (one JSON object per line) for typed machine records; UTF-8 JSON for manifests/directories/index pages; Markdown with restricted machine-readable frontmatter for human-facing session reports. Parse frontmatter with a safe parser; dates are explicit ISO strings, no implicit date coercion. Schema version required. Strict JSON Schema for each record family, reject unknown required semantics, duplicate keys, NaN and invalid enum values. Use canonical serialization, stable ordering and digest algorithm (SHA-256 of specified UTF-8 canonical payload; version exact canonicalization before implementation). Do not use array position, mutable file path or expression alone as identity.

Lexical identity: existing normalized entry_key = expression|pos|sense_key with existing escape/normalization rules and kind/canonical mapping where applicable. Preserve imported IDs/keys; do not collapse distinct senses, kinds, POS or unrelated collocations. Stable lexical item ID assigned once and never reused; use canonical-key-to-ID mapping and collision checks. Optional monotonic ordinal for routing/shards, not semantic identity. Session/save/observation/error/attempt IDs are stable opaque UUIDs; retry reuses IDs. Existing event IDs preserved at migration. Multiple observations for one item are distinct only with actual evidence; no fabricated review for a repeated save.

## Common envelope
All authoritative learning observations require schema_version, policy_version, observation_id (or preserved event_id), session_id, kind/type, observed_at (UTC RFC3339), local_date (YYYY-MM-DD), timezone (IANA), utc_offset_seconds, source_refs, evidence_status, payload. Assign committed_sequence once during publication; stable order within batch. Source refs include knowledge repo, pinned commit SHA, path, source/item ID and locator; learner-created practice explicitly labeled. Preserve sufficient actual evidence and limitations, minimize private excerpts. Validate UTC/local date/offset coherence. Unknown is null or explicit status, never fabricated zero. Dates frozen at observation, not recalculated on replay. System decay/lock events are explicitly typed, session_id may be null, with effective date separate from recorded date; use domain extension.

## Record families and required semantics
| Family | Required domain fields |
| --- | --- |
| profile | owner installation identity, target, timezone, schema/policy versions |
| session observation | actual lifecycle, session ID, start/end observations when available, topics, skills, unfinished checkpoint/next action; unknown duration null |
| lexical introduction/encounter | canonical entry_key, kind, source identity, actual encounter, schedule eligibility; membership decided at save |
| lexical assessment | entry_key, outcome failed/assisted/recalled/productive, assistance, independence/new context, assessment kind, evidence provenance, eligibility |
| lexical state projection | ID/key, kind, expression/POS/sense, source refs, first membership date, level, review_stage, first assessment identity/date or known baseline, last outcome, last review, next review, last advancement, review_count, lapse_count, policy, latest sequence, unknown coverage |
| review history projection | observation/event ID, entry ID, date, timing initial/same_day/early/due (unscheduled only if approved), prior/new level/stage/due, counted_review/lapse, policy, source reference |
| practice attempt | attempt ID, skill, exact task/source, actual submitted scope/answers or minimized excerpts, modality, assessment provenance, verified key/rubric reference, score or null, limitations |
| error occurrence | error ID, session/attempt reference, skill/category, learner excerpt, correction, correction status, explanation, observed date or explicit undated legacy status, group link if supported |
| error group/retest | stable group ID, supported classification, linked actual occurrences, status/retest evidence; no invented closure |
| curriculum | track/unit/topic IDs, evidence-based progress status, unfinished/next action |
| receipt | save ID, immutable payload digest, session ID, record IDs/counts, result logical revision/sequence, publication metadata, policy/schema versions |
| index page | schema version, index kind, bounded key range or prefix, sorted entries, generation/revision, record locators, completeness |

No ITEM_ASSESSED for not_assessed; distinguish encounter from assessment. Supplementary untargeted collocations remain unscheduled; targeted Grammar Patterns have their own schedule. See domain extension. Writing/Speaking estimates not official scores; no text-only pronunciation/acoustic scoring. Objective score only when verified key and supported modality; unknown accuracy/retention remains null.

## Manifest and snapshot
Root manifest includes format_version, schema_version, policy_version, store_id, logical_revision, committed_sequence, directory descriptors, source/derivation digests, receipt locator root and active baseline provenance, active-session pointer, checkpoint, overview, maintenance coverage and installed upstream ref. Manifest cannot contain its own Git commit SHA or a digest recursively including itself; resolve commit externally. All dependent files read at same immutable Git ref. Use semantic revision + Git HEAD CAS for publication. Generation metadata must describe actual inputs (unchanged shards may retain prior generation); validate references and manifest coverage, not force rewriting every unchanged file on each save.

## Migration
Export actual historical records and provenance under authorization to a private candidate store. Preserve IDs, frozen dates, sequences, counters, receipts and exact unknown coverage. If complete historical replay is unavailable, import explicit baseline with lineage and known/unknown fields; do not invent history rows. Reconcile parity per key and aggregate before cutover. One canonical store only. Historical legacy files/templates in the learning repo are not actual learner records.
