# P06.1 implementation report

Branch `feat/v2-learner-state-p06-1` starts at exact P05 parent `59fa5948920dac855f25ff163de3a337e524074b`. `origin` is `https://github.com/khanhpn308/just_ielts_learning.git`. The live remote P05, main and S1 refs matched the requested commits. Stable main `185a986e9e32a0f418fba2cec89d9c809d511f5a` is an ancestor of P05. S1 `6bd75ca0be0f398f164dc611db8d19880ce507e4` is a preserved side branch sharing P02.1 ancestor `484b433da7573a48b4d7cac3bb276549fc2a66d2`. The historical P03 checkpoint remains an ancestor and all 16 P03.1 manifest entries matched.

The P00 archive SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. The archive remains outside the change. Git comparisons showed zero changes to historical migrations against P05 and zero tracked differences outside the learner-state documentation and Supabase trees against main. The active Tutor, rules, local progress contract and canonical corpus retain their historical versions.

## Artifact inventory

| Path | Purpose |
| --- | --- |
| `supabase/p06-1/contract.py` | Authoritative derived registry, published tool schemas and P05 validation |
| `supabase/p06-1/retrieval_mcp.py` | Versioned loopback MCP gateway and bounded P05 adapter |
| `supabase/p06-1/auth-lab.sql` | Lab-only live session and installation check |
| `supabase/p06-1/requirements.txt` | Pinned runtime validation dependencies on top of the P05 test requirements |
| `supabase/tests/p04_http.py` | Renew synthetic credentials before long test phases and reproduce expiry denial on the exact evidence fixture |
| `supabase/tests/run-p05.sh` | Existing runner with isolated `--mcp` mode and two installations |
| `supabase/tests/p06_1_mcp.py` | Protocol, regression, denial, integrity, byte budget and optional actual Codex checks |
| `docs/learner-state/p06/p06-1/UNIVERSAL_MCP_INTERFACE_DESIGN.md` | Version boundaries, P02 interoperability and cursor recovery |
| `docs/learner-state/p06/p06-1/MCP_TOOL_CONTRACT.md` | All sixteen operations, health, validation and byte limits |
| `docs/learner-state/p06/p06-1/AUTHORIZATION_AND_TRANSPORT_BOUNDARY.md` | Verified session, permit and transport boundaries, errors and privacy |
| `docs/learner-state/p06/p06-1/MCP_COMPATIBILITY_AND_TEST_REPORT.md` | Reproduction and observed runtime, client and regression evidence |
| `docs/learner-state/p06/p06-1/P06_INTEGRATION_DEPENDENCIES.md` | Remaining P06 work, trusted evidence, save recovery and policy dispatch |
| `docs/learner-state/p06/p06-1/P06_1_IMPLEMENTATION_REPORT.md` | Scope, baseline and gate disposition |

See the [compatibility and test report](MCP_COMPATIBILITY_AND_TEST_REPORT.md) for evidence and the [integration dependencies](P06_INTEGRATION_DEPENDENCIES.md) for deferred work. The development branch is a review artifact. Hosted authorization, actual assessment enablement, writes and production consent remain disabled.

## Acceptance gates

| Gate | Observed result |
| --- | --- |
| A Interface | All 16 discovered retrieval tools returned the same results as the direct P05 RPC. The separate health tool verified the local connection. |
| B Protocol | Local Streamable HTTP lifecycle, discovery, negotiated version, correlation and dual representations passed. The historical P02 endpoint returned its original profile and receipt formats. |
| C Authorization | Real GoTrue and PostgreSQL paths denied invalid, revoked and foreign credentials, absent permits and foreign data. Two isolated installations enforced their own credentials and cursor bindings. |
| D Bounded retrieval | Request bounds, UTF-8, actual multibyte pages, response fault handling, cursor continuation and explicit stale revision passed. |
| E Learning integrity | Both owner revisions and 18 relation hashes matched across the protocol and Codex reads. Runtime canary checks passed. |
| F Client proof | Codex CLI 0.172.0 produced completed MCP results for all four requested reads. Other client classifications are recorded separately. |
| G Regression | Standalone P01–P05 suites, P02.1 diagnostics and P02.1B tests passed locally. The default combined replay and scale run passed after the test harness fix, with the original 300-second Auth lifetime. |
