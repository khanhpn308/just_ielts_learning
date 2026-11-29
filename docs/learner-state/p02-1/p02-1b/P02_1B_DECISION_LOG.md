# P02.1B decision log

| ID | Decision | State |
|---|---|---|
| ADR-08 | Give each learner independent ownership and retain shared versioned code and contracts. | Owner approved architecture. |
| P021B-01 | Prefer stateless Supabase Edge Functions and owner-controlled Auth. | Conditional on HTTPS, issuer, database and client proof. |
| P021B-02 | Pin the genuine P02 stack and use operator-configured OAuth client rules in a local hook proof. Keep generic PostgREST audience and verify the signed application resource, permission and live session in guarded RPCs. | Prototype. RFC 8707 authorization-request binding is a separate requirement. |
| P021B-03 | Keep P01 schemas, event semantics and P02 operations. Put OAuth controls in a local overlay. | Implemented for the isolated proof. |
| P021B-04 | Qualify each client and account separately. Use distinct AI accounts for different learners until isolation is demonstrated. | Required for next pilot. |
| P021B-05 | Retain authorized versioned corpus access separated from personal state. | Distribution design. License approval remains independent. |
| P021B-06 | Defer full installation automation, production migrations, active Tutor cutover, progress/SRS implementation and writes to their authorized packages. | P02.1B scope. |

Unrelated SRS transitions, consent, retention, error closure, import and recovery policy decisions remain governed by the earlier approval process. [Architecture decision](ARCHITECTURE_DECISION_RECORD.md) · [Owner checkpoint](OWNER_SETUP_REQUIREMENTS.md)
