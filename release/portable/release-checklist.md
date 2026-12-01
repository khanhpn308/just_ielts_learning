# E08/E10 — release candidate status and integration checklist
Baseline 8a9fc332cea4fc2826b56ee553ecd949ce1b63b8. No final tag, merge, migration or hosted deployment authorized by this package.

| Feature | Availability / evidence |
|---|---|
| ChatGPT / generic chat learning and manual checkpoint | Existing SETUP.md workflow; access dependent |
| Local file learning and .learner/ persistence | Existing AGENTS.md workflow |
| Local Supabase test stack | Synthetic disposable only |
| Loopback OAuth issuer | Historical synthetic smoke PASS, not real Auth |
| Hosted ChatGPT profile/summary | R03.2B single synthetic, empty state PASS; fixed pilot only |
| Native hosted readback | R04 historical synthetic empty-state qualification only |
| Codex local MCP | Historical synthetic read qualification; not live portable install |
| Gemini / Antigravity MCP | Web/IDE platform documented, actual hosted learner-state not qualified; Gemini CLI separate |
| Hosted durable save | Pending A; no activation implied |
| Native MCP learning UI | Pending B; existing synthetic pilot only |
| Cross-chat recovery | Pending C; private checkpoint fallback available |
| Generalized Tutor workflow | Pending D |
| Independent hosted provisioning | BLOCKED: fixed pilot config, migration history and portable owner/auth enrollment unresolved |

Historical CI 46618116015 (eea7e1b): 48 unit tests, 106 runtime PASS markers, disposable only. Do not substitute that run for a new release acceptance.

## Final release gates (all required, check after integration)
- [ ] A: actual authorized hosted save, verified ledger receipt, retry/no-write negative cases.
- [ ] B: actual client review/UI confirmation, decline and supported tool discovery.
- [ ] C: new chat restores correct nonempty owner state and handles outage explicitly.
- [ ] D: authoritative learning workflow and SRS integration with manual save and no answer leakage.
- [ ] Two independently provisioned blank projects: exact supported migrations/history; no copied fixed pilot identifiers; own owner/read/write/receipt and cross-install denial.
- [ ] Upgrade rehearsal from supported previous version with preserved revision/event history/receipt and private backup/restore test.
- [ ] Platform-specific smoke tests in actual supported accounts; publish exact verified combinations and limitations. No assumption that provider docs imply working integration.
- [ ] Packaging preflight unit tests and static smoke PASS at exact integrated SHA; existing backend CI relevant profiles pass without changed acceptance conditions.
- [ ] Review source distribution rights, dependencies and pinned versions, no tracked learner data/credentials; verify plan quota/cost before enabling services.
- [ ] Operator approval, immutable release ref, release notes, manifest, rollback and support documentation; only then publish.

This package intentionally does not provision hosted infrastructure, run a real learner test, add a new backend or claim production readiness.
