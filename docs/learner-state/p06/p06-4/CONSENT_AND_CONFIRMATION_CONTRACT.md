# Consent and confirmation

| Native learner action | Effect |
| --- | --- |
| Manual Save | Prepare verified observations for the exact current session. Leave it open. |
| Session-end Save | “Kết thúc buổi học hôm nay”, “Finish today's lesson” and other supported direct requests to end the current session initiate preparation and include its permitted lifecycle transition. No separate save wording is required. |
| Pause and Save | Require both an explicit pause and save. Prepare actual observations and a final pause, subject to its lifecycle checks. A plain pause carries no save authority. |
| End without saving | Stop the local interaction and invalidate its current confirmation and outstanding grants for the scoped session. Return the stored checkpoint and state. Reconcile an in-flight request before claiming its disposition. |
| Enable or disable Auto-save | Use the separate authenticated settings command. Append a private versioned setting change under the owner revision lock. A repeat action reports the current state without reapplying the old change. |
| Query consent | Return current Auto-save, version and policy availability to the settings client. |

Default Auto-save is off at version zero. Each standing preparation must involve a genuine captured observation, use the current setting and satisfy the same scope and evidence rules as Manual Save. It carries no pause or close. A setting change advances the consent version and invalidates earlier grants for new operations. Historical receipts stay accessible under their own read permission. The lab uses a separate consent journal because the ordinary `CONSENT_CHANGED` learning event has no approved projector or authorization.

The supported direct actions use the P06.2 bilingual matcher and an explicit pause-and-save pattern. A learner can select an exact session through the private client; a candidate list alone supplies no authority. Quoted commands, examples, hypothetical requests, exercise-only requests and model assertions produce no action. An unresolved phrase needs a native clarification or an independently authenticated explicit action. Client UI selection and any required final confirmation must come from the learner outside model-callable tools. The lab always requires final confirmation and checks the digest shown by its private UI. Missing, denied, mismatched or unavailable confirmation issues no grant. During independent practice, preparation and no-save read-back wait for the learner to leave the exact exercise. Both defer without a protected read, and the pending no-save action suppresses new learning actions until the learner leaves.

Without trusted ingress, a qualified external confirmation must establish the actual learner's intent and exact selection, display the exact final proposal and return a bound decision. Hosted ChatGPT and Codex availability remains unverified. No production fallback treats a model argument or conversation transcript as a signed decision.

[Approved D06](../../p03-1/APPROVED_LEARNING_POLICY_V1.md#d06-learning-progress-consent) · [Approved session-end contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md) · [P06.2 routing](../p06-2/SHARED_TUTOR_ROUTING_CONTRACT.md)
