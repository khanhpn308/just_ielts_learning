---
id: RD-MI-001
title: Question Decomposition
type: strategy
skill: reading
question_types:
  - matching-information
triggers:
  - searching_with_full_prompt
  - misidentifying_information_target
dependencies:
  - RD-CORE-001
status: draft
source_refs:
  - "user-provided transcript: FBDownloader.to-2142684726628322-(320kbps)_transcript.md"
---

# Question Decomposition

- APPLY: long prompt or correct topic/wrong requested relationship.
- EXECUTE: read full statement → extract subject + target/action + relation/scope → rewrite short equivalent question (e.g. “How does sleep help infants retain experiences?”) → locate candidates → verify evidence.
- AVOID: deleting semantic force of “a description of”, “a comparison of”; mechanism ≠ benefit.
- LIMIT: introductory wording may be low-value for scan, but retain requested information type (description/comparison/explanation/reason/example).
- SOURCE EXAMPLE (unverified): Q14 asks how sleep helps infants retain experiences; lecturer's paragraph C not independently checked.
- TRANSFER: rewrite “a comparison of how younger and older adults consolidate memories”; identify subject/action/relation.
- FEEDBACK: learner restates exact target before answer; check against passage and eligible source key.
