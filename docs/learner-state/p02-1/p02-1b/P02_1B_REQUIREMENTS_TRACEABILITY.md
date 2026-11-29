# P02.1B requirements traceability

| Package steps | Requirement or outcome | Evidence |
|---|---|---|
| 1–2 | Preserve baseline, approve and trace architecture | [Implementation report](P02_1B_IMPLEMENTATION_REPORT.md), [change impact](ARCHITECTURE_CHANGE_IMPACT.md), [ADR-08](ARCHITECTURE_DECISION_RECORD.md) |
| 3–4 | FR-17, NFR-11, deployment and owner identity | [Identity model](IDENTITY_AND_DEPLOYMENT_MODEL.md), [deployment architecture](UNIVERSAL_DEPLOYMENT_ARCHITECTURE.md) |
| 5 | FR-18, per-client classification | [Client matrix](CLIENT_COMPATIBILITY_MATRIX.md) |
| 6–7 | NFR-12, issuer, registration, signatures and application permission | [Resource analysis](OAUTH_RESOURCE_BINDING_ANALYSIS.md), [Supabase compatibility](SUPABASE_OAUTH_COMPATIBILITY.md) |
| 8–9 | NFR-13/14, hosted comparison, package and install workflow | [Hosting matrix](HOSTING_FEASIBILITY_MATRIX.md), [portable design](PORTABLE_DEPLOYMENT_DESIGN.md) |
| 10–11 | FR-18, source and tool contracts | [Material contract](LEARNING_MATERIAL_ACCESS_CONTRACT.md), [common MCP](UNIVERSAL_MCP_CONTRACT.md) |
| 12–13 | NFR-11/12, actual local OAuth, RPC and installation boundaries | [Security report](OAUTH_SECURITY_TEST_REPORT.md), [independent isolation](INDEPENDENT_DEPLOYMENT_ISOLATION.md) |
| 14 | NFR-05/09/13, no-cost evaluation and owner gate | [Free limits](ZERO_COST_FEASIBILITY.md), [owner checklist](OWNER_SETUP_REQUIREMENTS.md), [historical demo evidence](P02_1A_VERIFIED_EVIDENCE.md) |
| 15–16 | AC-08/13/15–19, regression, roadmap and independent audit | [Security report](OAUTH_SECURITY_TEST_REPORT.md), [roadmap](../../IMPLEMENTATION_ROADMAP.md), [acceptance](../../ACCEPTANCE_CRITERIA.md) |

AC-15 remains open. AC-16 and AC-17 have only local proof within the scope documented in the two reports. AC-18 and AC-19 require hosted and lifecycle tests in later packages. P09 remains responsible for independent acceptance.
