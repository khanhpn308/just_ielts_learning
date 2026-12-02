# Personal session

- SE-01 At tracked start, read the five overview files at one pinned state ref. Use the lock request only if the learner has no active session. Continue the same active session or stop until it can be recovered and closed. The lock changes metadata only.
- SE-02 For resume use current conversation first. For cross-chat read the active metadata and verified checkpoint, with the matching receipt when there is a prior save. Never infer missing unsaved conversation content. On unavailable state, offer untracked learning with accurate save status.
- SE-03 For progress read the overview and only the requested drill-down. Keep dates and coverage visible. For save, summarize actual introductions, encounters, assessments, errors, unfinished work and next action. Let the learner edit it. Explicit approval binds the final payload. Preserve request IDs for exact retry.
- SE-04 A verified receipt matches the installation, session, save, payload digest, counts and revision. Resolve the publication commit separately. Confirm its checkpoint and closed active lock. A request issue or successful workflow alone does not establish receipt verification.
