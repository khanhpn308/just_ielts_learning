# P02.1 implementation report

The development branch `feat/v2-learner-state-p02-1` starts at the required P02 commit `3b48563ed94f0af42ab4fd2d6ec979838f957bd0`. The new local pilot reproduces the gateway's discovery failure and isolates a second blocker in the pinned issuer. Codex remains verified on the P02 path. The intended ChatGPT Project and authenticated Secure MCP Tunnel remain unverified. Production, the corpus, the Tutor workflow, and P00/P01/P02 tracked artifacts are intact. [Baseline and inspected files](P02_1_BASELINE_VERIFICATION.md)

## Capabilities

| Capability | Classification | Evidence |
| --- | --- | --- |
| Baseline and independent P01/P02 regression | VERIFIED | P01 45 SQL assertions, 16 event types, 28 negative cases and envelope/receipt validation. Config validation passed. P02 70 SQL assertions and 95 additional checks including actual Codex. [Test report](CONNECTIVITY_TEST_REPORT.md) |
| Installed tunnel client | VERIFIED | v0.0.21 Linux AMD64 executes. Compared installed executable to the locally supplied ZIP. [Tunnel report](TUNNEL_CONNECTIVITY_REPORT.md) |
| Sanitized tunnel diagnostic configuration | CONFIGURATION_READY | Template parsed by actual doctor. Discovery enabled. Current upstream remains diagnostic only. [Tunnel setup](TUNNEL_SETUP.md) |
| Key expiry, minimum permissions, current workspace association | OWNER_ACTION_REQUIRED | Environment presence checks found neither variable. Owner-reported historical Read and association do not establish current Use or expiry. |
| Unauthenticated control-plane network reachability | VERIFIED | TLS 1.3 and hostname verification to the documented host. |
| Authenticated control plane and poll | OWNER_ACTION_REQUIRED | No authenticated API request or poll was possible using the owner's key. |
| Tunnel runtime process, liveness, readiness and forwarding | BLOCKED | No runtime launched. Local alias absent. Remote attachments and forwarding unverified. |
| Isolated upstream and local lifecycle | VERIFIED | GoTrue 2.199.0, PostgREST 14.18, Supabase PostgreSQL 17.6, synthetic A/B, verified RPC access, restart, bounded 502 on PostgREST outage, and teardown. |
| P02 OAuth discovery diagnosis | VERIFIED | Both protected-resource GETs return 405. The 401 challenge lacks a metadata pointer. No historical remote trace ties the original message exclusively to this defect. |
| Stock GoTrue local OAuth semantics | VERIFIED | Local metadata, DCR, genuine authorization code/PKCE with consent API, wrong callback/client/verifier, replay denial, refresh and revocation exercised. Standard form accepted the wrong resource and returned an unbound token. [Compatibility](AUTHORIZATION_SERVER_COMPATIBILITY.md) |
| Compliant OAuth integration | BLOCKED | No approved reachable issuer, resource-bound and scoped credentials, or demonstrated downstream authorization path. Current MCP endpoints remain local. [Integration design](OAUTH_INTEGRATION_DESIGN.md) |
| ChatGPT plugin connection and intended Project reads | BLOCKED | OAuth endpoints, automatic discovery, registration and actual Project tool calls remain unverified. Owner will authorize and attach/select when prerequisites pass. [Setup checkpoint](CHATGPT_PLUGIN_CONFIGURATION.md) |
| Codex compatibility, owner isolation and admin denial | VERIFIED | Actual Codex inventory and calls. Own reads, foreign null and admin denial. Two identities and pooled isolation confirmed through HTTP. |
| Synthetic write pilot and cross-client write/read-back | DESIGNED_ONLY | Owner approval and successful Project reads required before implementation or execution. [Write design](SYNTHETIC_WRITE_PILOT_DESIGN.md) |
| Local security regressions and log scanning | VERIFIED | Baseline SQL/HTTP/Codex, 38 pilot checks, lifecycle checks, credential canaries and redacted Gitleaks. Remote adversarial tests pending. [Security report](SECURITY_REGRESSION_REPORT.md) |
| Zero additional spend in the executed local work | VERIFIED | Existing images and binary. No paid API calls, resources, or billing changes. |
| Live tunnel without billing changes | OWNER_ACTION_REQUIRED | Owner must inspect current organization billing and prove with authenticated runtime evidence. [Cost report](ZERO_COST_VALIDATION.md) |

## Acceptance gates

| Gate | Classification | Disposition |
| --- | --- | --- |
| A | VERIFIED | Exact baseline, independently passing P01/P02 and scoped changes. |
| B | BLOCKED | Binary and local upstream verified. Valid runtime key, control-plane polling/readiness, forwarding, and trial billing are outstanding. |
| C | BLOCKED | Proven missing protected-resource discovery and issuer incompatibility. The local OAuth test exercised the provider without establishing the compliant ChatGPT flow. |
| D | BLOCKED | Actual intended Project discovery, authorization, reads and denials remain pending. |
| E | OWNER_ACTION_REQUIRED | Explicit owner approval after Project reads. Design exists, execution and read-back pending. |
| F | BLOCKED | Local regression, scan, safety and lifecycle checks passed. Remote OAuth/tunnel security regression remains outstanding. |

## Artifact inventory

All files are new. No migration or dependency was added.

- `docs/learner-state/p02-1/P02_1_BASELINE_VERIFICATION.md`
- `docs/learner-state/p02-1/TUNNEL_SETUP.md`
- `docs/learner-state/p02-1/TUNNEL_CONNECTIVITY_REPORT.md`
- `docs/learner-state/p02-1/OAUTH_DISCOVERY_REPORT.md`
- `docs/learner-state/p02-1/AUTHORIZATION_SERVER_COMPATIBILITY.md`
- `docs/learner-state/p02-1/OAUTH_INTEGRATION_DESIGN.md`
- `docs/learner-state/p02-1/CHATGPT_PLUGIN_CONFIGURATION.md`
- `docs/learner-state/p02-1/CONNECTIVITY_TEST_REPORT.md`
- `docs/learner-state/p02-1/SYNTHETIC_WRITE_PILOT_DESIGN.md`
- `docs/learner-state/p02-1/SECURITY_REGRESSION_REPORT.md`
- `docs/learner-state/p02-1/OPERATIONAL_RUNBOOK.md`
- `docs/learner-state/p02-1/ZERO_COST_VALIDATION.md`
- `docs/learner-state/p02-1/P02_1_REQUIREMENTS_TRACEABILITY.md`
- `docs/learner-state/p02-1/P02_1_DECISION_LOG.md`
- `docs/learner-state/p02-1/P02_1_IMPLEMENTATION_REPORT.md`
- `supabase/p02-1/compose.yaml`
- `supabase/p02-1/pilot.sh`
- `supabase/p02-1/diagnose.py`
- `supabase/p02-1/tunnel-client.example.yaml`

## Review handoff

The published diagnostic exercises an ordinary form OAuth exchange and uses the existing password-grant credential for the legacy profile check. It retains the defensive rejection check and token claim inspection. The original resource mismatch observation remains historical evidence. Use the P02.1B guard tests to verify wrong-resource and direct-RPC denial. [Prior compatibility findings](AUTHORIZATION_SERVER_COMPATIBILITY.md) · [P02.1B security tests](p02-1b/OAUTH_SECURITY_TEST_REPORT.md)

## Continuation

The tested pilot was torn down. The owner can run the [diagnostic checkpoint](TUNNEL_SETUP.md) with the current restricted runtime key while keeping the existing billing settings. The technical continuation needs approval to evaluate an available no-charge HTTPS ingress or isolated Free-tier issuer, and evidence it supports S256-only, exact resource binding, an enforced learner-read scope, and restricted delegation to PostgREST. Stop if billing changes are required or a conforming path is unavailable. Retest discovery and live readiness before the owner authorizes the intended Project. [Runbook](OPERATIONAL_RUNBOOK.md) · [Traceability](P02_1_REQUIREMENTS_TRACEABILITY.md)

P02 remains blocked. Local evidence does not satisfy the full AC-15 flow. No independent acceptance or production readiness is claimed. [Traceability](P02_1_REQUIREMENTS_TRACEABILITY.md)

`P02_1_BLOCKED`
