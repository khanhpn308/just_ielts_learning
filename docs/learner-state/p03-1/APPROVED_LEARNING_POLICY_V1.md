# Approved learning policy v1

Policy ID `learning-policy-v1`. The owner's P03.1 instruction approves D05, revised D06, D07, D08, D09, D12, D14 and S01–S15 (D03/D04). This version governs future v2 implementation. The P01 wire contract stays at v1 pending any separately versioned schema changes. Assign a new policy ID for a semantic change and retain every version used by committed events. Keep `srs-v1-draft` and `p03-synthetic-v1` distinct from the new policy. [Owner decision history](../p01/DECISION_LOG.md) · [Baseline and implementation gates](P03_1_POLICY_FREEZE_REPORT.md)

## D05. Lexical identity

- Identity is owner-scoped `entry_key = normalize(expression)|pos|sense_key`. Escape `%` as `%25`, then `|` as `%7C` within each component. Preserve the original display expression and the authored POS and sense IDs. Compare the escaped keys exactly. Validate bounds after normalization and escaping. Never truncate a key.
- Pin the existing index algorithm as `lexical-nfkc-casefold-u15-v1`. Its reference semantics are CPython 3.12 with Unicode data 15.0.0. Apply NFKC, then full default Unicode casefold, then split on Unicode whitespace and join the nonempty runs with single ASCII spaces (Python `" ".join(value.split())`). This also trims both ends. Keep punctuation and accents after those transformations. No ASCII folding, second normalization pass, or locale-specific case mapping. Require a conforming implementation and fixed Unicode data. Persist the normalizer ID with new identities. A future upgrade requires collision review and explicit mapping for affected keys.
- Use the source's POS and stable sense or a reviewed mapping. Missing or ambiguous POS, sense, paired expressions, and patterns with no compatible key require reconciliation. Never infer identity from the display expression, a translation, or a similarity score alone. The wire kinds `vocabulary`, `collocation`, `paraphrase` and `pattern` stay distinct. An apparent match with conflicting kind, sense meaning or mapping withholds the merge. Do not add a fourth key component or silently move existing rows.
- Preserve one first introduction and its session/day. A verified compatible later encounter can add its pinned citation to the source set and record an encounter in its own session. Repeated citation references do not create additional items or overwrite the original source. Apply S01 only when the item is eligible for vocabulary scheduling. General scheduling eligibility for patterns and mapping unknown legacy snapshots remain open. Preserve known legacy values and unknowns without inventing review events. [Corpus vocabulary lookup](../../../indexes/vocabulary_index.json) · [P01 database design](../p01/DATABASE_DESIGN.md)

## D06. Learning progress consent

Manual Save and Session-end Save are available by policy. Opt-in Auto-save defaults off and needs a separately authorized, revocable setting. An explicit request to end the current learning session is save intent for its actual observed outcomes. An explicit request to end without saving overrides all save modes for that action. Use the trusted, session-bound authorization and receipt workflow. [Session-end save contract](SESSION_END_SAVE_CONTRACT.md)

## D07. Learner civil time

Require an explicit learner-specific IANA timezone. Validate the observation's UTC instant, zone, actual offset, and local date as one tuple at ingress. Store that tuple plus a separate server UTC receipt time. A repeated local clock hour is disambiguated by its UTC instant and offset. Replay and reports use the frozen local fields. An explicit owner-authorized settings workflow must version the zone, capture its effective UTC boundary, serialize with writes and handle pending observations across the change. No ordinary save or model claim changes the setting. Until that workflow exists, retain provisioned zones and route incompatible pending observations to reconciliation. [P01 transaction design](../p01/TRANSACTION_DESIGN.md)

## D08. Errors and retests

Keep the error group's stable identity and separate each genuine occurrence, with source, session and attempt/item lineage when available. Preserve the observed mismatch, verified correction when supported, principle, remedy, and retest history. Record a suspected cause as suspected. A verified cause must cite evidence that supports that cause, such as a learner explanation or a diagnostic attempt that distinguishes it from alternatives. A correct answer alone cannot establish cause.

An independently performed retest in a new context is necessary for resolution. Immediate repetition, copying, or assisted success cannot resolve the group. Keep supported non-resolving retest outcomes in history. If a genuine recurrence matches a resolved group, append a new occurrence and reopen that group. Preserve earlier evidence and retests. A non-vocabulary retest date is optional and must come from an explicit plan. Signature derivation, category taxonomy, and sufficient closure thresholds still require a decision before automatic grouping or resolution. [P01 error fields](../p01/DATA_DICTIONARY.md)

## D09. Append-only correction

Ordinary observation and receipt history is append-only. Any future compensation needs separate authenticated authorization, an exact owned target, a reason, evidence and validated dependencies. Check target applicability, lineage and potential downstream projections, including SRS dates and counters. If replay cannot deterministically rebuild the affected state and account for dependent history, reject and preserve the pending proposal. Compensation preserves original observations and receipts and makes the effective result auditable. Automated correction stays disabled until authorization, evidence representation, permitted classes and replay are validated. Privacy deletion has a separate P07 operator workflow. [P01 correction proposal](../p01/TRANSACTION_DESIGN.md#correction)

## D12. Grading and curriculum completion

- Compare attempts by verified material identity, attempted scope and prior exposure. A different commit, path, or display label cannot by itself establish unseen material. Reconcile stable IDs and the actual scoped content against known prior attempts. Proven equivalent content is repeat. Classify demonstrably new scope as unseen only after that reconciliation supports it. When unresolved, keep the attempt out of unseen and repeat metrics until it can be classified.
- Preserve verified, unverified, estimated and not-assessed outcomes and report assessed dimensions, eligible numerator/denominator or rubric coverage, evidence medium and limitations. Keep missing outcomes unknown. Only supported verified question results enter verified accuracy. For Reading S04 follow the qualitative self-check gate. Without available audio, withhold Listening audio-based grades and Speaking acoustic dimensions. Writing and Speaking estimates require actual evidence and supported dimensions under the applicable rubric. Give an overall band estimate only on explicit request with sufficient supplied criteria and evidence for the dimensions it covers. Preserve the current skill-specific restrictions. Label AI estimates unofficial and keep them out of official IELTS scores. Never fabricate a key, score or dimension.
- Complete a unit only with the pinned curriculum's required evidence at the required scope. An introduction, session closure, or a practice attempt whose evidence does not meet the curriculum requirement cannot complete a unit. Preserve partial and no-evidence states. Topic and track updates are evidence-bound and scoped to their own identifiers. No topic or closure event advances unrelated tracks. [Tutor evidence rules](../../../TUTOR.md) · [Curriculum tracks](../../../curriculum/tracks.json)

## D14. Session lifecycle

| Logical status | P01 physical status | Behavior |
| --- | --- | --- |
| ACTIVE | `active` | Continue the exact matching session and checkpoint. No redundant resume event. Pause or close through the authorized lifecycle path. |
| PAUSED | `paused` | Resume by UUID, preserving checkpoint fields. Can close on explicit end intent subject to the save contract. |
| CLOSED | `closed` | Terminal. Preserve unfinished work. When the learner continues it, create a new session with a link to the previous session and authoritative checkpoint revision. |
| Unknown legacy status | `unknown` | Legacy-only. Reconcile before treating it as an eligible lifecycle target. |

Explicit skill/topic and selected session take precedence. Resolve a unique match against authoritative owned state and trusted conversation context. If several sessions qualify, present bounded candidates by skill/topic, checkpoint and last activity. Ask the learner to choose before writing. Never choose by recency alone or fall back to another skill. Closing a session keeps the unfinished item and next action when applicable. [Session-end save contract](SESSION_END_SAVE_CONTRACT.md) · [P03 lookup design](../p03/PROGRESS_ENGINE_DESIGN.md#preserve-exact-checkpoints)

## D03/D04. Spaced repetition

Use mastery L0–L3, stages 0–5 and the intervals `[1, 2, 3, 7, 16, 30]` in frozen learner-local calendar days. Apply S01–S15 in the specified precedence. [SRS transition specification](SRS_TRANSITION_SPECIFICATION.md) · [Deterministic fixtures](POLICY_ACCEPTANCE_FIXTURES.md)
