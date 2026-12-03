# FA-01 — Runtime integration acceptance
Date: 2026-12-03 ICT. Scope: synthetic only, owner authorized narrow F11 defect integration, no production cutover. Preserve F09 as immutable historical freeze.

## Baseline and reviewed changes
- F09 main/freeze: 0dc6275e4621e56d798356e7d0d4244967efe875.
- F11 reviewed fix source: 307d4c2a58d6dd0b503898c24c6ee1cd7db5eb9c.
- Candidate branch release/fa01-runtime-20261203, commit c2e4ee10fb8d523b3272d9cf902769df0d46caa7.
- Three exact F11 functional blobs: storage.py e860e7bcb2355f883508ef93add3835d7b04fab3, session.md c0b5d2c9c248d4dbaea48600a03a24669c26b5e4, requests.md 894164574ef8fa2ae6bdf0814f2cf228c5bc0ac9. Added test_f11_adaptive.py. Diff contains only these four files. No live worker, fixture payload, new workflows, schema/policy change or study data in main.
- Correctness rationale: materialization date is not the current civil date. On rollover recompute current counters from pinned prior state plus updated records, use copied index directories, avoid historical ledger reads on incremental rollover save; report exposes unfiltered snapshot current as of requested date separately from filtered history. Same-day zero overdue and coverage consistent with full projection. Read-only refresh not historical state reconstruction. Rollover may read all state records; target-scale transport qualification remains FA-06, not an efficiency claim.

## Executed evidence
- Isolated read-only workflow qualification/fa01-regression-20261203 at d6e1486e420a1ffc640d1cb993edd42db37b2a73 checked out exact candidate, archived pinned F10 synthetic state for memory tests, checked all five protected refs before/after. Run 47028899714 job 143988584707 SUCCESS: 48 tests, 0.445s, OK; F11_F10_BASELINE_READ_ONLY_PASS (due 6 Dec3, total 22 Dec4 incl 6 overdue), F11_F10_ADAPTIVE_SAVE_RECOVERY_PASS (isolated rev10 seq42), FA01_CANDIDATE_REGRESSION_PASS. No skips reported by the summary. This is synthetic replay, not a new real learner save.
- PR 18 merged after candidate checks. Synthetic main ecb25962c1d2f93d308e9d0c79725eaef3de22a1; git tree 17f411b8e99043bd69fbc354d4653e659faad33b identical to tested candidate tree. Verified main diff only four files.
- Post-merge refs verified: original freeze unchanged 0dc6275e4621e56d798356e7d0d4244967efe875; F10 learning-state 947c9a56c639c5da48e16307fb453afd9c23132e revision 6 sequence 40 closed, last save e5c2cf29-8e24-4ffc-a4a1-cb30d8658c34; F11 state 781fa2527763c67fa575ba1a13dee0c6fc34a6ff revision 8 sequence 48 closed, last save 10a6c5eb-639a-409a-910d-b9c231cb5762; content dd063a444871fd3c67b253fbd9f543a77672e76e unchanged.
- Post-merge ordinary validation run 47029006059 job 143988938942 SUCCESS, ran 48 tests in 0.216s, OK (skipped=1); the F10 snapshot test is skipped without F11_BASELINE_DIR and passed in the separate 48/48 candidate workflow. FA01_RUNTIME_INTEGRATION_PASS for synthetic runtime. No new learning-state events or requests.
- New synthetic runtime baseline ecb25962c1d2f93d308e9d0c79725eaef3de22a1; retain original freeze branch. Development repository executable source has not been synchronized in this step; release packaging must use verified synthetic runtime or reconcile the reviewed patch before bootstrap. No production deployment. No Supabase.

## Remaining gates
FA-02 actual scheduled maintenance/catchup; FA-03 skills and assessment boundaries; FA-04 actual material-changing sync; FA-05 security and restore; FA-06 traceability/release and target-size scope. Prior R05 Issue 16 overlap and terminal replay suppression verified by runs 46940001914 and 46940014785, distinct from branch-primary successful save. No waiver of mandatory requirements. FILE_BASED_LEARNER_STATE_QUALIFIED not yet achieved.
