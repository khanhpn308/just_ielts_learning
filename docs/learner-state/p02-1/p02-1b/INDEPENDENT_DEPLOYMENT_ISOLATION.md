# Independent deployment isolation

Run `bash supabase/p02-1/p02-1b/run.sh` from the repo root with local Docker and the pinned P02 images. Compose creates two unique projects, each with its own network, PostgreSQL tmpfs, GoTrue, PostgREST and gateway. A binds Auth/MCP to loopback ports 25421/25422. B uses 25423/25424. Each project gets fresh passwords, signer, Auth records and OAuth clients. Use a temporary owner-only environment and run scoped teardown after verification.

The test uses the same receipt event UUID in both installations and distinguishes the installations by their profile timezones. Within each project, the second learner's event is hidden. The test asserts matching data for two authorized registrations for the same Auth learner in A. The test also asserts that each MCP endpoint and direct RPC reject the foreign project's bearer, and that the authorization server refuses a foreign client registration. The project Auth subjects are distinct. Identical Auth UUIDs across issuers are a further test case for P08.

The operator fixture code sets the DB policy and provisions synthetic rows. Runtime clients can call only the approved read operations. No shared maintainership service is configured. Repository distribution provides common code and synthetic definitions. The test configuration uses no central hosted authentication, ledger or telemetry service. See [actual run results](OAUTH_SECURITY_TEST_REPORT.md).

## Observed result

Both genuine local installations passed their own authenticated profile, receipt and health reads. The receipt UUID matched across the fixtures, while profiles returned their respective installation values. Both foreign bearer directions returned HTTP 401 at MCP and direct PostgREST. Both authorization servers rejected the other project's client ID without a callback. Each installation hid its other owner's receipt and returned no administrative RPC. Two approved registrations in A returned the same profile. Teardown removed both synthetic projects and their networks. [Security report](OAUTH_SECURITY_TEST_REPORT.md)
