# Architecture change impact

The owner approved distributed self-hosting for v2.0. Hosted provisioning and release acceptance require their own approvals. Preserve P01, P02 and initial P02.1 historical reports at their original evidence boundaries.

| Previous requirement or assumption | Revised requirement and reason | Work packages | Migration and test impact |
|---|---|---|---|
| ADR-06 proposed one learner initially with owner-scoped rows | NFR-11 adds independent project and credential ownership. ADR-08 retains owner-scoped rows within each copy. | P02.1B, P07–P09 | No P01 learner-table change. Install twice and test both credential-denial directions. |
| ADR-03 let P06 choose a bounded MCP or HTTPS gateway | NFR-12 adds resource-bound OAuth plus application permission at every database operation reachable through the API. | P02.1B, P02.1C, P06, P08–P09 | Keep legacy P02 as a local regression. Review new runtime-only policy metadata and RPC guard before hosted migrations. Test revoked and wrongly scoped direct requests. |
| FR-01 and AC-15 covered cross-device progress, initially ChatGPT and Codex | FR-17 and AC-17 add equivalent use across supported clients, accounts and Projects. Accounts resolve through verified project Auth. | P02.1C, P03, P06, P08–P09 | Preserve event and receipt contracts. Test client switching and same-owner reconciliation. AC-15 still needs write and receipt read-back. |
| Tutor had local and Project state adapters | FR-18 adds common capability discovery and per-client installation, material access and confirmation behavior. | P02.1B, P05–P06, P08–P09 | Preserve active Tutor and fallback behavior until cutover. Test pinning, no premature key access and missing-source handling. |
| ADR-06 and NFR-05 proposed no always-on VPS and modest capacity | NFR-13 and AC-18 require eligible computer-off hosted service within measured Free-tier constraints. | P02.1B, P02.1C, P07–P09 | No new historical evidence claim. Measure HTTPS lifecycle, cold start, limits and pause recovery on the actual isolated host. |
| P07 focused on import and recovery | NFR-14 and AC-19 add independent install, versioned upgrade, backup, restore and credential rotation. | P07–P09 | Keep legacy import review. Test fresh and upgraded synthetic installs with state and receipt comparisons. |

The changes are recorded in the seven P00 documents. Historical IDs remain valid at their original scope. [Requirements](../../REQUIREMENTS.md) · [Acceptance criteria](../../ACCEPTANCE_CRITERIA.md) · [Roadmap](../../IMPLEMENTATION_ROADMAP.md)
