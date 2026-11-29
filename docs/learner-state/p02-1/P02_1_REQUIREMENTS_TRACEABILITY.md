# P02.1 requirements traceability

| Requirement | P02.1 evidence | Classification |
| --- | --- | --- |
| NFR-01 and P00 security, local | Implemented and locally validated. Forced RLS, owner RPCs, verified GoTrue bearer, distinct identities and denial of administration. | VERIFIED |
| NFR-01 and P01 security, ChatGPT | Intended HTTPS/tunnel/issuer path requires resource, client and read-scope binding and a verified non-bypassing downstream identity. Pinned GoTrue failed resource and scope compatibility. | BLOCKED |
| NFR-09, production safety in this package | Unlinked local stack, synthetic fixtures, ephemeral credentials, secret scan and scoped teardown. Production and tracked historical files received no changes. | VERIFIED |
| AC-08, actual local runtime | Real GoTrue tokens, internal PostgREST and Codex with revoked/expired/foreign data and admin denial. | VERIFIED |
| AC-08, tunnel and OAuth | Local server diagnostics ran. Authenticated tunnel forwarding and compliant end-to-end OAuth remain unverified. | BLOCKED |
| AC-15, actual Codex read | Exactly the three allowlisted tools, own profile/receipt, foreign null and admin denial. | VERIFIED |
| AC-15, actual intended ChatGPT Project read | Plugin association, discovery, authentication and own/foreign data invocations are pending the tunnel and OAuth gates. | BLOCKED |
| AC-15, synthetic ChatGPT write and Codex read-back | Dedicated proof design awaits successful reads and owner approval. No authoritative state write authorized in this work package. | DESIGNED_ONLY |
| AC-15, full learning workflow | Cross-device committed learning events and receipt verification are deferred to P06/P08 and independent P09 review. | BLOCKED |

Source contracts. [P00 requirements](../REQUIREMENTS.md) · [P00 security model](../SECURITY_MODEL.md) · [P00 acceptance criteria](../ACCEPTANCE_CRITERIA.md) · [P01 security design](../p01/SECURITY_DESIGN.md) · [P01 traceability](../p01/REQUIREMENTS_TRACEABILITY.md) · [P02 traceability](../p02/P02_REQUIREMENTS_TRACEABILITY.md)
