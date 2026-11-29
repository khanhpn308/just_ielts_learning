# P06 integration dependencies

| Work | Prerequisite from P06.1 or later review |
| --- | --- |
| P06.2 Tutor retrieval | Use the versioned tool contract, preserve exact session UUIDs, offer same-day candidates, refresh snapshots explicitly and keep model-visible assessment targets out of learner-facing exercises. |
| P06.3 trusted evidence | Establish independent source, observation, evidence and identity provenance. Require a trusted issuer and verified assessment evidence before any write approval. |
| P06.4 save and recovery | Require scoped consent, exact stable event and batch IDs, revisions, ordered proofs, verifiable receipts and recovery of uncertain commits. Review mixed-policy submission before enabling session-end persistence. |
| P06.5 client and authorization | Verify installation and resource binding, live revocation, actual approved grant flows and per-client behavior under the final deployment model. |
| P06.6 release | Verify visible tool traces and feedback release, assess exact session lifecycle and recoverability end to end, and prove applicable acceptance gates before assessment or persistence activation. |

The P06.3 through P06.5 rows group prerequisites for follow-on review. The current roadmap defines P06 as a whole.

P03 lifecycle and non-SRS operations use `p03-synthetic-v1`. P04 vocabulary operations use `learning-policy-v1`. Each existing batch identifies one policy. A session-end plan may require opening or closing a session, appending vocabulary assessments and committing attempt, curriculum or error evidence. Its required events can span both policies. Current one-policy dispatch cannot express the complete plan as a single approved batch.

Later review can consider a versioned unified transaction policy or a durable, ordered multi-batch submission manifest. A manifest would need revision chaining, receipt verification between batches, idempotent recovery and a guard against closure before required receipt verification. Another explicitly reviewed compatible approach can be evaluated against the same atomicity, replay and recovery requirements. Transaction architecture remains a follow-on review decision. [P03 transaction and idempotency](../../p03/TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md) · [P04 dispatch](../../p04/SRS_REDUCER_DESIGN.md) · [Session-end save contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md)

Production evidence issuance and save consent remain unavailable. Defer error retests, corrections and legacy import. Preserve disabled `ERROR_RETESTED`, `CONSENT_CHANGED`, `LEGACY_BASELINE_IMPORTED` and `CORRECTION_APPLIED`. Hosted authorization and client grant compatibility retain `P02_1B_BLOCKED`, `S1_BLOCKED` and `WAIT_FOR_UPSTREAM`. AC-11 and AC-15 remain open. P07 owns the Long-term Storage Capacity and Retention Strategy. [Acceptance criteria](../../ACCEPTANCE_CRITERIA.md) · [Roadmap](../../IMPLEMENTATION_ROADMAP.md)
