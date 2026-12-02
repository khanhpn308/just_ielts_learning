# DSE-01 / DSE-02 implementation checkpoint

The dedicated DSE continuation branch records the current implementation, actual hosted rehearsal and outstanding login and acceptance gates in the [2026-12-02 continuation checkpoint](DSE_ACCEPTANCE_2026-12-02.md).

Base: `84c5683f14bf4d276e2c432079163fe8ca101b07` (merged PR #2).
Tested code: `e43505637c4de64c6595f95d05687e0ff0336bf4`.
CI: [46702733203](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46702733203), job 142840427607, success. The Docker build executes the original dependency, HTTP and OAuth tests plus the pinned catalog and native preflight tests; all workflow steps succeeded. This qualifies the candidate container, not hosted restricted role logins or save authority.

- DSE-01: immutable catalog delivery CI PASS, exact eight blobs from evidence.PIN.
- DSE-02: private borrowed native session, issuer-side grant/native binding preflight, read-only P05/context/P064 snapshot comparison and negative tests CI PASS. The worker is deliberately not yet exposed via HTTP/MCP; actual private issuer integration and hosted qualification are pending. It accepts no operator role, arbitrary SQL, learner write, or P065 snapshot.
- DSE-03 onward: pending. Existing A07 first-save path only accepts revision zero, while the existing pilot has revision two. Do not replay first-save or reset the learner. Use a separately reviewed one-event manual continuation for the already introduced authored item, with actual trusted interaction and exact revision checks. Reuse existing DurableIngress, NativeBridge, planning and operator approval; no model-supplied trusted evidence/confirmation.
- Do not put the independent approval role credential into the save runtime. Do not expand the current OAuth scope or live write surface without security qualification. The pilot credential rotation/revocation issue remains open as recorded in CHECKPOINT_2026-12-02.md.
- Live Render branch `feat/cloud-mcp-runtime` remains untouched, no cloud migrations or learner writes performed.

Next: qualify the actual continuation boundary against the A07 hosted guards, establish a separate private trusted learner/operator capture/review channel, and run disposable lab continuation and receipt recovery checks before any controlled hosted rehearsal. CI can be dispatched by creating a `ci/cloud-runtime/<exact-sha>` branch (existing workflow). Inspect Actions run via REST GET, not the PR-only runs wrapper. Keep all unqualified routes disabled.
