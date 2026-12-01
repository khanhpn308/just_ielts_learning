# Cloud MCP container — implementation checkpoint

This is the common Docker build for the existing Node 24 issuer dependencies and Python 3.12 native Save Engine dependencies. Build from the repository root:

    docker build -f cloud-runtime/Dockerfile -t ielts-cloud-runtime .

The build checks actual dependency versions, Python driver implementation and existing UI tests. It does not start a synthetic service on a public URL. Default startup intentionally fails with CLOUD_MCP_ENTRYPOINT_NOT_QUALIFIED until the approved cloud HTTP entrypoint is implemented. No credential files or Git metadata are copied; the current catalog still needs a reviewed immutable source-artifact delivery mechanism before the Save Engine can run. No Supabase migration or activation is performed. No local machine or tunnel is part of the intended deployed architecture.

A Docker-capable cloud host is needed; Render free is a candidate (idle spin-down and ephemeral filesystem require database-backed OAuth/session state). The current synthetic issuer is deliberately not the production entrypoint. This checkpoint does not claim a live endpoint, persistent OAuth, real MCP save, or E2E acceptance.
