# P02 decision log

| Decision | Rationale and consequence |
| --- | --- |
| Use a local Compose lab | Genuine PostgreSQL, Auth and PostgREST with explicit host bindings and pinned images. This avoids hosted billing, linkage and production privileges. |
| Keep P01 migration files intact | The actual platform has different Auth ownership and role administration semantics from the stub. Use a P02 migration and separately reviewed local platform-owner Auth grants. |
| Use a narrow read role for two definer wrappers | Giving `authenticated` private table grants would expand its authority. The function owner is a dedicated NOLOGIN role with column-only reads and forced RLS. The existing receipt helper remains invoker. |
| Require a verified Auth subject for every operation | The gateway validates Auth on all MCP operations and the database derives owner from the signed request context. User metadata and client-supplied subject values cannot select an owner. |
| Demonstrate receipt retrieval with synthetic pre-seeded events | A read-only operation is sufficient for this infrastructure proof. Keep progress mutations and transaction policy in the planned stages. |
| Use a fixed listener on loopback for P02 | Actual Codex transport can be exercised with a short-lived Auth bearer. A remote ChatGPT connection needs an authorized endpoint and supported OAuth resource binding. The lab implementation makes no remote hosting decision. |
| Keep remaining P01 decisions open | No consent, SRS, timezone, error closure, correction, retention, backup, or recovery policy was approved or changed by P02. |
