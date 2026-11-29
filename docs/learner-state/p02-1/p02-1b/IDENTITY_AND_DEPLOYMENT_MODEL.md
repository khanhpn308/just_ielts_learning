# Identity and deployment model

## Installation metadata

| Field | Authority |
|---|---|
| Installation UUID | Generate once locally. Retain with backups and upgrade journal. Use a new value for an independent installation. |
| Project ref, canonical HTTPS resource, issuer, key IDs | Operator-owned project and exact URL configuration. Bind the client to the resource and issuer. |
| Database schema version | Ordered owner-reviewed Supabase migration history and release commit. |
| Event, policy, MCP interface versions | P01 event schema v1, approved or draft policy IDs per event, published operation version. MCP protocol negotiation is independent. |
| Learner identity | Project Auth `sub` anchored to `learner_profiles.learner_id`. Keys are local to a deployment. |
| Client grants | Authorized client ID, exact callback, assigned resource, subject, permission, status and rotation history. Keep secrets in the project or client's credential store. |
| Installation and upgrades | Owner-only change journal with actor, UTC time, artifact revision, migration versions, validation and rollback reference. |

P01 row keys and projections need no deployment column. Prototype SQL stores issuer/resource and owner-client read grants in a private schema. P07 owns the production configuration schema, install manifest and journal.

## Account and project cases

| Case | Binding |
|---|---|
| A. One learner, one AI account | Sign in to the intended project Auth and authorize a named client. |
| B. Multiple ChatGPT Projects | Use the same restricted connection if the account and project permit it. Verify fresh Project conversations. Project names never drive authorization. |
| C. Different ChatGPT accounts | Connect each account separately. Authenticate the same Supabase learner. Review and revoke each client session as supported. |
| D. ChatGPT, Codex, Antigravity and Gemini | Use the same project and learner with approved client registrations. Respect eligibility and adapter classifications. |
| E. Separate learners and projects | Independent accounts or authorized organizations, keys, credentials and database state. Operators have authority only in their own installation. |
| F. Several learners in one AI account | Unsupported as a privacy boundary pending proof of distinct credential storage, tool selection, conversation visibility and revocation. Use separate authorized AI accounts. Named connections alone establish no privacy guarantee. |

Ignore model-supplied owner IDs, AI account IDs, project/chat/model names and editable metadata. Trust project Auth plus server-side permission. Never share account credentials. [Independent isolation](INDEPENDENT_DEPLOYMENT_ISOLATION.md)
