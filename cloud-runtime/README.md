# Cloud MCP container — implementation checkpoint

This is the common Docker build for the existing Node 24 issuer dependencies and Python 3.12 native Save Engine dependencies. Build from the repository root:

    docker build -f cloud-runtime/Dockerfile -t ielts-cloud-runtime .

The build checks actual dependency versions, Python driver implementation and existing UI tests. Default startup launches the bounded HTTP listener on 0.0.0.0:$PORT (10000 by default). GET /healthz verifies infrastructure only; /mcp and /pilot-resource fail closed with 503 until the authorized runtime is implemented. No synthetic tool is exposed. No credential files or Git metadata are copied; the current catalog still needs a reviewed immutable source-artifact delivery mechanism before the Save Engine can run. No Supabase migration or activation is performed. No local machine or tunnel is part of the intended deployed architecture.

A Docker-capable cloud host is needed; Render free is a candidate (idle spin-down and ephemeral filesystem require database-backed OAuth/session state). Render configuration: Dockerfile cloud-runtime/Dockerfile, root directory empty, health check /healthz, free compute, no secrets at this stage. The current synthetic issuer is deliberately not the production entrypoint. This checkpoint does not claim a live endpoint, persistent OAuth, real MCP save, or E2E acceptance.

Protected read transport: mcp-read.mjs implements authenticated MCP discovery, read-only tool dispatch and exact opaque OAuth token/grant validation; tests use injected synthetic authorization/reader, including revocation during read. It is not wired to the live entrypoint: persistent issuer state and owner-bound P05 delegation remain mandatory. No learner access or write authority has been activated.

Persistent OAuth storage candidate: oidc-adapter.mjs implements the oidc-provider adapter contract using a private PostgreSQL worker and schema (oidc-storage.sql; not applied to Supabase). Lookup identifiers are HMACs and payloads AES-GCM sealed with an installation key. The worker requires a dedicated role and TLS verify-full, and serializes grant revocation/upsert. Unit tests exercise reconstruction and tamper detection with an injected storage double; real PostgreSQL tests and full provider restart/refresh/replay behavior remain required. Ambiguous secondary indexes and unspecified artifact TTLs fail closed pending actual provider compatibility qualification. Do not apply the SQL or enable public OAuth until those gates pass. No learner-state tables or credentials are changed.
