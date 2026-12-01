# Session recovery (Workstream C)

The private host constructs Recovery(Reader(authorized_call), allowed_operations).
On a new conversation call restore(message, now=trusted_aware_datetime).
Optional candidate_keys are pinned corpus entry keys; receipt_ids are exact
trusted save-result references. No session identifier is inferred from text.
The returned snapshot is bounded, includes coverage and limitations, and has
no write methods. The caller must respect D14, verify curriculum/source scope,
and use the existing authorized lifecycle path for a paused/closed continuation.

P05 supports full logical reads, but the current hosted JS pilot advertises only
profile and progress. PrivateReadback is deliberately exact-scope. Neither is
widened here. Workstream D must compose the authorized transport, route recovery
intents at conversation startup, and resolve exact item keys before teaching.
A NOT_FOUND lookup means no persisted record at that revision, not proof the
learner has never seen the word. UNKNOWN must never be presented as new.

Workstream A must return exact verified event IDs, session ID and revision from
its save result; receipt presence alone does not establish manifest completion.
Pending manifests require the existing session-bound private manifest reader;
no automatic resume, write, or receipt discovery is introduced. The caller can
pass an exact session selected from owned candidates. Closed unfinished work
requires a continuation link which P05 has not established.

The fixture is synthetic; it does not qualify nonempty hosted state. CI profile
r04-native-auth includes recovery and native recall unit tests.
