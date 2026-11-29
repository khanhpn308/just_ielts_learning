# Entity relationship diagram

Every entity except the global `POLICY_VERSIONS` and Supabase-managed `AUTH_USERS` is in the learner ownership boundary. Every personal FK contains `learner_id` and every personal table has a direct ownership anchor to `LEARNER_PROFILES`. The diagram includes direct owner links, event-to-projection FKs and optional imported references. Dotted lines identify relationships whose FK is outside the child PK. A logical projection can also depend on events through reducer rules without a direct FK. See the event mapping below.

```mermaid
erDiagram
    AUTH_USERS {
        uuid id PK
    }
    ATTEMPT_ITEMS {
        uuid learner_id PK, FK
        uuid attempt_id PK, FK
        identifier item_id PK
    }
    ERROR_GROUPS {
        uuid learner_id PK, FK
        uuid group_id PK
        identifier error_signature
        text status
    }
    ERROR_OCCURRENCES {
        uuid learner_id PK, FK
        uuid error_id PK
        uuid event_id FK
        uuid group_id FK
        uuid session_id FK
        uuid attempt_id FK
        identifier attempt_item_id FK
        uuid import_id FK
    }
    ERROR_RETESTS {
        uuid learner_id PK, FK
        uuid event_id PK, FK
        uuid group_id FK
        uuid session_id FK
    }
    IMPORT_BATCHES {
        uuid learner_id PK, FK
        uuid import_id PK
    }
    ITEM_SOURCES {
        uuid learner_id PK, FK
        entry_key entry_key PK, FK
        uuid source_ref_id PK, FK
        uuid event_id FK
    }
    LEARNER_PROFILES {
        uuid learner_id PK, FK
        identifier active_track FK
    }
    LEARNING_EVENTS {
        uuid learner_id PK, FK
        uuid event_id PK
        uuid batch_id FK
        event_kind event_type
        smallint contract_version FK
        identifier policy_version FK
        date local_date
        uuid session_id FK
        uuid source_ref_id FK
        bigint commit_sequence
        entry_key entry_key FK
        uuid import_id FK
        uuid correction_of_event_id FK
    }
    LEARNING_ITEMS {
        uuid learner_id PK, FK
        entry_key entry_key PK
        identifier normalization_version
        item_kind kind
        uuid first_session_id FK
        uuid import_id FK
    }
    POLICY_VERSIONS {
        identifier policy_version PK
        smallint contract_version
        text policy_status
    }
    PRACTICE_ATTEMPTS {
        uuid learner_id PK, FK
        uuid attempt_id PK
        uuid event_id FK
        uuid session_id FK
        uuid source_ref_id FK
        skill skill
        assessment_status assessment_status
    }
    REVIEW_HISTORY {
        uuid learner_id PK, FK
        uuid event_id PK, FK
        entry_key entry_key FK
        outcome outcome
    }
    SOURCE_REFS {
        uuid learner_id PK, FK
        uuid source_ref_id PK
    }
    STUDY_SESSIONS {
        uuid learner_id PK, FK
        uuid session_id PK
        uuid import_id FK
        date local_date
        uuid source_ref_id FK
        identifier track_id FK
        text status
        identifier current_item
    }
    SUBMISSION_BATCHES {
        uuid learner_id PK, FK
        uuid batch_id PK
    }
    TOPIC_PROGRESS {
        uuid learner_id PK, FK
        identifier topic_id PK
        uuid event_id FK
    }
    TRACK_STATE {
        uuid learner_id PK, FK
        identifier track_id PK
    }
    UNIT_PROGRESS {
        uuid learner_id PK, FK
        identifier track_id PK, FK
        identifier unit_key PK
        uuid event_id FK
    }
    VOCABULARY_STATE {
        uuid learner_id PK, FK
        entry_key entry_key PK, FK
        mastery level
        stage review_stage
        date next_review_date
        identifier policy_version FK
    }
    PRACTICE_ATTEMPTS ||--o{ ATTEMPT_ITEMS : "attempt_id"
    LEARNER_PROFILES ||--o{ ATTEMPT_ITEMS : "learner_id"
    LEARNER_PROFILES ||--o{ ERROR_GROUPS : "learner_id"
    ATTEMPT_ITEMS o|..o{ ERROR_OCCURRENCES : "attempt_id attempt_item_id"
    PRACTICE_ATTEMPTS o|..o{ ERROR_OCCURRENCES : "attempt_id"
    PRACTICE_ATTEMPTS o|..o{ ERROR_OCCURRENCES : "attempt_id session_id"
    LEARNING_EVENTS ||..|o ERROR_OCCURRENCES : "event_id"
    LEARNER_PROFILES ||--o{ ERROR_OCCURRENCES : "learner_id"
    ERROR_GROUPS ||..o{ ERROR_OCCURRENCES : "group_id"
    IMPORT_BATCHES o|..o{ ERROR_OCCURRENCES : "import_id"
    STUDY_SESSIONS o|..o{ ERROR_OCCURRENCES : "session_id"
    LEARNING_EVENTS ||--|o ERROR_RETESTS : "event_id"
    LEARNER_PROFILES ||--o{ ERROR_RETESTS : "learner_id"
    ERROR_GROUPS ||..o{ ERROR_RETESTS : "group_id"
    STUDY_SESSIONS o|..o{ ERROR_RETESTS : "session_id"
    LEARNER_PROFILES ||--o{ IMPORT_BATCHES : "learner_id"
    LEARNING_ITEMS ||--o{ ITEM_SOURCES : "entry_key"
    LEARNING_EVENTS ||..o{ ITEM_SOURCES : "event_id"
    LEARNER_PROFILES ||--o{ ITEM_SOURCES : "learner_id"
    SOURCE_REFS ||--o{ ITEM_SOURCES : "source_ref_id"
    TRACK_STATE o|..|o LEARNER_PROFILES : "active_track"
    AUTH_USERS ||--|o LEARNER_PROFILES : "learner_id"
    SUBMISSION_BATCHES ||..o{ LEARNING_EVENTS : "batch_id"
    LEARNING_EVENTS o|..o{ LEARNING_EVENTS : "correction_of_event_id"
    LEARNING_ITEMS o|..o{ LEARNING_EVENTS : "entry_key"
    LEARNER_PROFILES ||--o{ LEARNING_EVENTS : "learner_id"
    IMPORT_BATCHES o|..o{ LEARNING_EVENTS : "import_id"
    STUDY_SESSIONS o|..o{ LEARNING_EVENTS : "session_id"
    SOURCE_REFS o|..o{ LEARNING_EVENTS : "source_ref_id"
    POLICY_VERSIONS ||..o{ LEARNING_EVENTS : "policy_version contract_version"
    STUDY_SESSIONS o|..o{ LEARNING_ITEMS : "first_session_id"
    LEARNER_PROFILES ||--o{ LEARNING_ITEMS : "learner_id"
    IMPORT_BATCHES o|..o{ LEARNING_ITEMS : "import_id"
    LEARNING_EVENTS ||..|o PRACTICE_ATTEMPTS : "event_id"
    LEARNER_PROFILES ||--o{ PRACTICE_ATTEMPTS : "learner_id"
    STUDY_SESSIONS o|..o{ PRACTICE_ATTEMPTS : "session_id"
    SOURCE_REFS o|..o{ PRACTICE_ATTEMPTS : "source_ref_id"
    LEARNING_ITEMS ||..o{ REVIEW_HISTORY : "entry_key"
    LEARNING_EVENTS ||--|o REVIEW_HISTORY : "event_id"
    LEARNER_PROFILES ||--o{ REVIEW_HISTORY : "learner_id"
    LEARNER_PROFILES ||--o{ SOURCE_REFS : "learner_id"
    LEARNER_PROFILES ||--o{ STUDY_SESSIONS : "learner_id"
    IMPORT_BATCHES o|..o{ STUDY_SESSIONS : "import_id"
    SOURCE_REFS o|..o{ STUDY_SESSIONS : "source_ref_id"
    TRACK_STATE o|..o{ STUDY_SESSIONS : "track_id"
    LEARNER_PROFILES ||--o{ SUBMISSION_BATCHES : "learner_id"
    LEARNING_EVENTS ||..o{ TOPIC_PROGRESS : "event_id"
    LEARNER_PROFILES ||--o{ TOPIC_PROGRESS : "learner_id"
    LEARNER_PROFILES ||--o{ TRACK_STATE : "learner_id"
    LEARNING_EVENTS ||..o{ UNIT_PROGRESS : "event_id"
    LEARNER_PROFILES ||--o{ UNIT_PROGRESS : "learner_id"
    TRACK_STATE ||--o{ UNIT_PROGRESS : "track_id"
    LEARNING_ITEMS ||--|o VOCABULARY_STATE : "entry_key"
    LEARNER_PROFILES ||--o{ VOCABULARY_STATE : "learner_id"
    POLICY_VERSIONS ||..o{ VOCABULARY_STATE : "policy_version"
```

## Event and projection mapping

| Ledger event family | Projection inputs or output relationships |
| --- | --- |
| Session lifecycle | Owner, session UUID and sequential checkpoint updates. Ledger points to the session and the session revision records the latest accepted transition. |
| Item introduction or re-encounter | Ledger points to the item, session and source. Item sources join that item to each distinct reference. |
| Item assessment | Ledger points to item and session. Review history points to the evidence event and updates the vocabulary state for that item. |
| Practice attempt | Attempt points to one event and usually one session. Submitted items point to the attempt. An error occurrence may reference the attempt and question. |
| Error or retest | Occurrence or retest points to its evidence event and to its error group. Group summary and status derive from these observations. |
| Unit, topic and track changes | Unit and topic reference their latest evidence event. Track and profile use independent track keys and replayed revisions. |
| Import or correction | Import event points to its batch. A correction event points to another owner-scoped event. Typed snapshots or compensations shape effective projections. |

[Data dictionary](DATA_DICTIONARY.md)
