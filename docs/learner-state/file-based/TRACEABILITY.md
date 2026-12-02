# File-based requirements traceability

Development reference. The frozen [BR register](srs/SRS_POLICY.md) is normative. These phase assignments identify planned validation. Coverage starts untested.

| Requirement | Validation phase | Frozen behavior |
| --- | --- | --- |
| BR-001 | F02 | Schedule eight knowledge categories: vocabulary, collocations, paraphrases, phrasal verbs, idioms, grammar patterns, word families and personal errors. |
| BR-002 | F02 | Separate lexical state by meaning and part of speech. |
| BR-003 | F02 | Collocation has independent ID; activate only on targeted learning or assessment. |
| BR-004 | F02 | Word-family members have independent IDs and a common family ID. |
| BR-005 | F02 | Same knowledge identity across sources/topics; separate distinct senses. |
| BR-006 | F02 | Targeted new vocabulary introduction activates SRS at L0 even without exercise. |
| BR-007 | F02 | Supplementary collocations/paraphrases are linked but unscheduled until targeted or assessed. |
| BR-008 | F02 | Reading/Listening incidental words activate only when actually learned with explanation. |
| BR-009 | F02 | Reencounter without assessment records exposure, never changes SRS. |
| BR-010 | F02 | Previously known self-declared item excluded from SRS unless learner wants review. |
| BR-011 | F02 | Valid grammar/collocation error automatically activates error review. |
| BR-012 | F02 | End-of-session short summary form; save only after learner accepts. Overrides automatic-save answer. |
| BR-013 | F02 | Correct multiple choice is assisted (L1 evidence). |
| BR-014 | F02 | Independent meaning recall is L2 evidence. |
| BR-015 | F02 | Independent Vietnamese-to-English recall is L2 evidence. |
| BR-016 | F02 | Independent accurate novel-context production is L3 evidence. |
| BR-017 | F02 | Immediate corrected-answer repetition is guided practice; no Level/Stage increase. |
| BR-018 | F02 | Spelling errors judged against task objective; meaning recall may pass with separate spelling error. |
| BR-019 | F02 | Independent correct use in Writing/Speaking may be productive. |
| BR-020 | F02 | Skipping because answer is unknown is failed; BR-023 narrows unanswered case. |
| BR-021 | F02 | Self-claimed recall requires short approximately five-question verification test; no self-certification. |
| BR-022 | F02 | Assess target separately from unrelated grammar error; no productive credit if target use invalid. |
| BR-023 | F02 | Interrupted/unanswered is not_assessed; intentional skip because unknown is failed. |
| BR-024 | F02 | Self-verification test threshold at least 4/5 correct. |
| BR-025 | F02 | Flexible test scope; evidence per item. |
| BR-026 | F02 | Direct L0 to L3 allowed with valid productive evidence. |
| BR-027 | F02 | Valid failure resets lexical Level to 0. |
| BR-028 | F02 | Lower-demand assisted evidence does not lower previously demonstrated L3; require deeper verification. |
| BR-029 | F02 | Separate grammar and error evaluation systems, not lexical L0–3. |
| BR-030 | F02 | Stable L3 may become Mastered with longer periodic checks. |
| BR-031 | F02 | Ordinary lexical intervals 1,2,3,7,16,30 days. |
| BR-032 | F02 | Introduction or first successful assessment stage 0, tomorrow. |
| BR-033 | F02 | Independent valid on-time/late success advances one stage. |
| BR-034 | F02 | Independent early success also advances one stage and reschedules. |
| BR-035 | F02 | Assisted: keep stage, due no later than tomorrow. |
| BR-036 | F02 | Valid failure resets stage 0, tomorrow. |
| BR-037 | F02 | At most one stage increase per local day; failure can still reset. |
| BR-038 | F02 | Enter Mastered after L3 at stage 5 plus two additional independent productive checks on different due dates. |
| BR-039 | F02 | Mastered intervals 60,90,180; cap at 180 days. |
| BR-040 | F02 | Mastered valid failure exits, L0/stage0/tomorrow. |
| BR-041 | F02 | Overdue knowledge automatically loses Level under decay policy. |
| BR-042 | F02 | L3 multiple choice preserves Level and Stage; no extension; independent verification required. |
| BR-043 | F02 | Decay one Level per overdue interval. |
| BR-044 | F02 | Decay reduces Level and Stage. |
| BR-045 | F02 | Every actual decay Level decrement counts as a policy lapse. |
| BR-046 | F02 | Independent productive after decay restores L3; normal stage rules. |
| BR-047 | F02 | Assisted first assessment of day bars stage advance that day, but valid independent evidence may raise Level. |
| BR-048 | F02 | Two additional Mastered-entry productive checks consecutive on distinct due dates; assisted or failed interrupts. |
| BR-049 | F02 | Mastered recalled only: retain Mastered, no interval extension, require productive check. |
| BR-050 | F02 | Mastered decay uses current 60/90/180 interval; original due retained, verification flagged. |
| BR-051 | F02 | Freeze decay interval at due-cycle start, not recomputed after stage loss. |
| BR-052 | F02 | When Level reaches zero, reset stage zero. |
| BR-053 | F02 | Daily scheduled program updates repository state automatically. |
| BR-054 | F02 | Separate assessment_lapse and decay_lapse; total includes both. |
| BR-055 | F02 | First Mastered decay exits Mastered, returns ordinary stage5 and decrements Level. |
| BR-056 | F02 | Decay preserves original due date until actual assessment. |
| BR-057 | F02 | L2/L3 multiple-choice success preserves Level/Stage, due no later than tomorrow, verify independently. |
| BR-058 | F02 | Mastered recalled does not extend; recalled breaks Mastered-entry productive streak. |
| BR-059 | F02 | Grammar G0–G4: unassessed, understanding, application, independent use, stable use. |
| BR-060 | F02 | New taught grammar activates G0 and review. |
| BR-061 | F02 | Guided successful rule application with evidence yields G2, not independent. |
| BR-062 | F02 | Independent grammar use in Writing/Speaking yields G3. |
| BR-063 | F02 | G4 needs three independent correct uses across three different sessions. |
| BR-064 | F02 | New valid error: original, correction, explanation, review tomorrow. |
| BR-065 | F02 | Immediate correct repair -> Corrected, not Resolved. |
| BR-066 | F02 | Resolved requires two independent correct novel-context uses on different days. |
| BR-067 | F02 | Recurrence after resolution reopens existing group, increments recurrence_count and schedules review. |
| BR-068 | F02 | Group same underlying errors; preserve each occurrence. |
| BR-069 | F02 | Grammar intervals 1,3,7,14,30,60 days. |
| BR-070 | F02 | Error intervals 1,3,7,14,30 days; periodic checks after Resolved. |
| BR-071 | F02 | Grammar decays; overdue errors only gain priority/verification, never invented recurrence. |
| BR-072 | F02 | G1 requires correct independent explanation or recognition. |
| BR-073 | F02 | Actual failure of G3/G4 reduces one G-level, stage0, tomorrow. |
| BR-074 | F02 | Grammar decay loses one G-level and stage per frozen cycle interval; G0 resets stage0. |
| BR-075 | F02 | Simple multiple choice at G4 preserves G4, no extension, require application. |
| BR-076 | F02 | G4 three independent successful distinct sessions consecutive without intervening failure. |
| BR-077 | F02 | Grammar long-term intervals 90,180; cap 180. |
| BR-078 | F02 | Corrected first independent success -> Practising. |
| BR-079 | F02 | Resolved two correct independent days consecutive; recurrence resets streak. |
| BR-080 | F02 | Resolved periodic intervals 30,60,90,180; cap 180. |
| BR-081 | F02 | Overdue Resolved stays Resolved, verify and prioritize. |
| BR-082 | F02 | One evidence may link Error Group and Grammar ID; update both if qualified, no duplicate evidence. |
| BR-083 | F04 / F07 | Priority P1 recurrent/unresolved error, P2 forgotten, P3 verification, P4 overdue, P5 due today, P6 long-term Mastered/Resolved, P7 early. |
| BR-084 | F04 / F07 | Within priority rank by overdue-days / current interval. |
| BR-085 | F04 / F07 | Use evidence-backed IELTS relevance/frequency/usefulness. |
| BR-086 | F04 / F07 | Repeated lapse/recurrence increases priority and changes exercise method. |
| BR-087 | F04 / F07 | Requested topic takes precedence; report overdue count outside topic. |
| BR-088 | F04 / F07 | Mix lexical, grammar and error review flexibly. |
| BR-089 | F04 / F07 | Combine word and related collocation exercises only with independent per-item evidence. |
| BR-090 | F04 / F07 | Avoid answer leakage by reordering or different context. |
| BR-091 | F04 / F07 | Split backlog into sessions; no automatic due postponement. |
| BR-092 | F04 / F07 | Explicit defer_until separate from original due; no fabricated failed. |
| BR-093 | F04 / F07 | Deterministic tie-break by due date then ID. |
| BR-094 | F04 / F07 | Requested early review allowed with normal early-review policy. |
| BR-095 | F04 / F07 | Daily new vocabulary quantity adaptive, no fixed quota. |
| BR-096 | F04 / F07 | New collocation quantity adaptive, no fixed quota. |
| BR-097 | F04 / F07 | No pedagogical cap on number of review items per round/session; technical pagination allowed. |
| BR-098 | F04 / F07 | Recommend reduced new learning when backlog high; learner decides. |
| BR-099 | F04 / F07 | Follow curriculum; retrieve detailed SRS only for review/personalization; mandatory initial overview BR-123 supersedes earlier no-initial-read wording. |
| BR-100 | F04 / F07 | Low recent independent recall: recommend reducing new learning and focusing weaknesses. |
| BR-101 | F04 / F07 | After due work, learner chooses new study or early review. |
| BR-102 | F04 / F07 | Short 10–15 min sessions prioritize high-value work. |
| BR-103 | F04 / F07 | Repeated forgetting: change exercise form/context, contrast and diagnose. |
| BR-104 | F04 / F07 | Record unmet goal without carrying new-item quota forward. |
| BR-105 | F04 / F07 | Session workload adjustable; do not alter default without request. |
| BR-106 | F02 / F07 | Theory-only permitted; authorized introductions saved without fabricated assessment. |
| BR-107 | F03 | Retain full learning/assessment/error/transition/decay history; no automatic deletion. |
| BR-108 | F03 | Save actual original answer, correction, explanation and evidence, not whole chat. |
| BR-109 | F03 | Count unique knowledge IDs; distinguish introduced, assessed, mastered. |
| BR-110 | F03 | Retain all valid assessments; distinguish raw attempts from unique reviewed IDs/day. |
| BR-111 | F03 | Independent recall rate=(recalled+productive)/valid SRS assessments including assisted/failed; exclude guided/not_assessed. |
| BR-112 | F03 | Separate assessment lapse, decay lapse, combined total and unique affected IDs. |
| BR-113 | F03 | Day/week/month/year/all-time/custom analytics. |
| BR-114 | F03 | Weakness analysis by skill, topic, type, error, lapse and recurrence. |
| BR-115 | F03 | Only reliably measured or learner-supplied study duration. |
| BR-116 | F03 | Separate four-skill practice scores, estimates and actual official exam scores with provenance. |
| BR-117 | F03 | IELTS 7.5 progress by skill evidence; no vocabulary-count band inference. |
| BR-118 | F03 | Trends in learning rate, recall, recurrence, backlog and skill practice. |
| BR-119 | F03 | Concise overview; drill down by skill/topic/time. |
| BR-120 | F03 | Correction event with evidence/reason; retain original, replay affected projections. |
| BR-121 | F05 | Each learner independently owns repository; BR-137 specifies private independent copy instead of public fork. |
| BR-122 | F01 | JSON/JSONL machine records, Markdown human reports; no dual authoritative representation. |
| BR-123 | F05 / F07 | Mandatory one logical personal overview read at actual session start. |
| BR-124 | F05 / F07 | One summary form and confirmed atomic session commit. |
| BR-125 | F05 / F07 | Learner may remove items or request corrections before approval. |
| BR-126 | F05 / F07 | Failed save remains pending/NOT_SAVED; retry without duplicates. |
| BR-127 | F05 / F07 | Cross-chat resume only from verified saved checkpoint; no claim of unsaved recovery. |
| BR-128 | F05 / F07 | One active learning session per installation. |
| BR-129 | F05 | Daily maintenance at 00:15 learner local time; catch up missed runs. |
| BR-130 | F05 | One-time approval of maintenance policy, no daily user confirmation. |
| BR-131 | F05 | Index corruption blocks affected operation; rebuild from canonical history. |
| BR-132 | F05 | Stable Knowledge ID if semantic identity unchanged, preserve source versions. |
| BR-133 | F05 | Version policy; retain old history; explicit approval before migration. |
| BR-134 | F05 | Export, backup and portable transfer. |
| BR-135 | F05 | Explicit scoped deletion including current records/indexes/analytics/Git history where feasible. |
| BR-136 | F05 | On GitHub outage continue nonpersistent study with available material, report unavailable state/unsaved. |
| BR-137 | F05 | Independent private copy contains both learning materials and progress, with upstream synchronization. |
| BR-138 | F05 / F07 | Initial read manifest/profile/active session/checkpoint/overview only; detail on demand. |
| BR-139 | F05 / F07 | Automatic metadata-only session lock at start; no learning outcome write before approval. |
| BR-140 | F05 / F07 | Do not open new tracked session until old session saved. |
| BR-141 | F02 / F05 | If maintenance has not applied decay, fresh valid assessment takes precedence; do not retroactively add skipped decay for superseded cycle. |
| BR-142 | F02 / F05 | Stop decay when Level 0 reached; no further decay lapse until assessment. |
| BR-143 | F02 / F05 | Grammar G1/G2 failure also drops one G-level, minimum G0, stage0/tomorrow. |
| BR-144 | F02 / F05 | Grammar/error use common schedule mechanics with own intervals: initial tomorrow, at most one advance/day, independent evidence, assisted no advance, failure reset. |
| BR-145 | F02 / F05 | 4/5 verification gate does not credit wrong or untested item; per-item evidence required. |
| BR-146 | F04 | Ranking P1–P7, normalized overdue, lapse/recurrence, IELTS importance, due, ID; only unresolved error/forgetting priority boosts. |
| BR-147 | F05 / F07 | Check and synchronize upstream ONLY upon learner request; no scheduled upstream check or sync. |
