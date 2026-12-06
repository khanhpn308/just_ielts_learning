"""Comprehensive final qualification tests for SRS, analytics, relevance, and BR coverage."""
import unittest
from datetime import UTC, datetime, timedelta
from uuid import UUID

from file_learning.analytics import aggregate, current, partition, period_bounds
from file_learning.identity import lexical_id, lexical_key
from file_learning.indexes import Builder, Reader, priority, priority_inputs
from file_learning.ledger import apply_event, error_group_id, replay
from file_learning.q02_progress import rank_with_relevance, relevance, skill_progress, trends
from file_learning.records import canonical, digest, validate_observation
from file_learning.routing import document
from file_learning.srs import (
    assess_error,
    assess_grammar,
    assess_lexical,
    blank,
    cycle_for,
    decay,
    introduce,
    plus,
    record_error,
)
from file_learning.storage import (
    MANIFEST,
    OVERVIEW,
    _ledger,
    _replay,
    maintain,
    process,
    record,
)
from file_learning.test_indexes import item
from file_learning.test_records import observation
from file_learning.test_srs import event, prior
from file_learning.test_storage import INSTALLATION, Memory, NOW, OPENED, SESSION, request

PIN = "a" * 40
REPO = "example/fixture"


def src(path, source_id):
    return {"repository": REPO, "commit": PIN, "path": path, "source_id": source_id, "locator": source_id}


def mk_obs(uid, kind, payload, *, sid=SESSION, day="2024-02-29", ts="2024-03-01T02:00:00Z",
           tz="America/New_York", offset=-18000, status="observed", sources=None):
    return {
        "schema_version": "file-learning-record-v1",
        "policy_version": "file-learning-policy-v1",
        "observation_id": str(UUID(int=uid)),
        "session_id": sid,
        "kind": kind,
        "observed_at": ts,
        "local_date": day,
        "timezone": tz,
        "utc_offset_seconds": offset,
        "source_refs": sources or [src("knowledge/vocabulary/topics/education_and_learning.json", "education_and_learning")],
        "evidence_status": status,
        "payload": payload,
    }


def mk_intro(uid, expr, pos, sense, *, kind="vocabulary", domain="lexical", eligibility="targeted",
             topics=None, skills=None, family_id=None, sid=SESSION, day="2024-02-29", ts="2024-03-01T01:30:00Z",
             sources=None):
    if domain == "lexical":
        ckey = lexical_key(expr, pos, sense)
        kid = lexical_id(kind, ckey)
    else:
        ckey = f"{expr}|{pos}|{sense}"
        kid = f"GRM-{uid}"
    payload = {
        "domain": domain, "knowledge_id": kid, "knowledge_kind": kind,
        "canonical_key": ckey, "expression": expr, "topics": topics or ["education_and_learning"],
        "eligibility": eligibility,
    }
    if skills is not None:
        payload["skills"] = skills
    if family_id is not None:
        payload["family_id"] = family_id
    return kid, mk_obs(uid, "introduction", payload, sid=sid, day=day, ts=ts, sources=sources)


class FinalSRSandBRTests(unittest.TestCase):
    def test_BR001_BR002_BR003_BR004_BR005_BR007_all_eight_categories_and_identity(self):
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="All 8 categories"), INSTALLATION, OPENED)
        rows = []
        ids = {}
        # 6 lexical kinds + grammar + error = 8 knowledge categories
        specs = [
            (7001, "allocate", "verb", "assign resources", "vocabulary", "lexical", "targeted", None),
            (7002, "allocate", "verb", "distribute seats", "vocabulary", "lexical", "targeted", None),  # BR-002 distinct sense
            (7003, "vocational training", "noun_phrase", "practical job training", "collocation", "lexical", "targeted", None),
            (7004, "academic curriculum", "noun_phrase", "supplementary collocation", "collocation", "lexical", "supplementary", None),
            (7005, "public funding", "noun_phrase", "government financial support", "paraphrase", "lexical", "supplementary", None),
            (7006, "carry out", "phrasal_verb", "perform a study", "phrasal_verb", "lexical", "targeted", None),
            (7007, "a double-edged sword", "idiom", "both advantages and drawbacks", "idiom", "lexical", "targeted", None),
            (7008, "empirically", "adverb", "by observation", "word_family", "lexical", "targeted", "FAM-EMPIRICAL"),
            (7009, "empirical", "adjective", "based on observation", "word_family", "lexical", "targeted", "FAM-EMPIRICAL"),
            (7010, "subject-verb agreement", "pattern", "singular head noun takes singular verb", "grammar", "grammar", "targeted", None),
        ]
        for uid, expr, pos, sense, kind, domain, elig, fam in specs:
            kid, row = mk_intro(uid, expr, pos, sense, kind=kind, domain=domain, eligibility=elig, family_id=fam,
                                ts=f"2024-03-01T01:{uid - 7000:02d}:00Z")
            ids[(expr, sense)] = (domain, kid)
            rows.append(row)
        # BR-005: same ID introduced under a second topic merges topics without creating second ID
        _, same_id_second_topic = mk_intro(7011, "allocate", "verb", "assign resources",
                                           topics=["work_and_careers"], ts="2024-03-01T01:15:00Z")
        rows.append(same_id_second_topic)
        # BR-011 / BR-064: grammar and collocation errors auto-activate review tomorrow
        err_gram = error_group_id("writing", "subject_verb_agreement", "singular subject")
        err_coll = error_group_id("writing", "collocation", "make homework")
        rows.append(mk_obs(7012, "error_occurrence", {
            "group_id": err_gram, "skill": "writing", "classification": "subject_verb_agreement",
            "target": "singular subject", "answer": "Students learns fast.",
            "correction": "Students learn fast.", "explanation": "Plural subject takes base verb.",
            "attempt_id": None, "knowledge_ids": [ids[("subject-verb agreement", "singular head noun takes singular verb")][1]],
        }, ts="2024-03-01T01:20:00Z"))
        rows.append(mk_obs(7013, "error_occurrence", {
            "group_id": err_coll, "skill": "writing", "classification": "collocation",
            "target": "make homework", "answer": "I make homework every day.",
            "correction": "I do homework every day.", "explanation": "Use 'do' with homework.",
            "attempt_id": None, "knowledge_ids": [],
        }, ts="2024-03-01T01:21:00Z"))

        save = request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                       save_id=str(UUID(int=7090)), observations=rows, checkpoint="Review all 8 categories")
        res = process(store, save, INSTALLATION, NOW)
        self.assertEqual(res["status"], "SAVED")

        head = store.head()
        manifest = record(store, head, MANIFEST)
        reader = Reader(store.read_at_path, commit=head, directories=manifest["indexes"])
        # Distinct senses have distinct IDs
        self.assertNotEqual(ids[("allocate", "assign resources")], ids[("allocate", "distribute seats")])
        # BR-005 topic merge
        alloc = reader.exact(*ids[("allocate", "assign resources")])
        self.assertEqual(alloc["topics"], ["education_and_learning", "work_and_careers"])
        # BR-003 & BR-007: supplementary collocation & paraphrase stay unscheduled
        self.assertIsNone(reader.exact(*ids[("academic curriculum", "supplementary collocation")])["due"])
        self.assertIsNone(reader.exact(*ids[("public funding", "government financial support")])["due"])
        # Targeted collocation, phrasal verb, idiom, word family, grammar, and errors are scheduled tomorrow
        self.assertEqual(reader.exact(*ids[("vocational training", "practical job training")])["due"], "2024-03-01")
        self.assertEqual(reader.exact(*ids[("carry out", "perform a study")])["due"], "2024-03-01")
        self.assertEqual(reader.exact(*ids[("a double-edged sword", "both advantages and drawbacks")])["due"], "2024-03-01")
        self.assertEqual(reader.exact(*ids[("subject-verb agreement", "singular head noun takes singular verb")])["due"], "2024-03-01")
        self.assertEqual(reader.exact("error", err_gram)["due"], "2024-03-01")
        self.assertEqual(reader.exact("error", err_coll)["due"], "2024-03-01")
        # BR-004: family index returns both independent word-family members
        fam_members = reader.matches({"by_family": [["FAM-EMPIRICAL"]]})
        self.assertEqual(len(fam_members), 2)
        self.assertEqual(set(fam_members), {
            ids[("empirically", "by observation")],
            ids[("empirical", "based on observation")],
        })

        # BR-007 later activation of supplementary paraphrase
        s2 = str(UUID(int=7100))
        process(store, request("start", session_id=s2, base_revision=2, purpose="Activate paraphrase"), INSTALLATION, NOW)
        _, opt_in_para = mk_intro(7101, "public funding", "noun_phrase", "government financial support",
                                  kind="paraphrase", eligibility="targeted", sid=s2, ts="2024-03-01T03:05:00Z")
        process(store, request("save", session_id=s2, base_revision=3, lock_generation=3,
                               save_id=str(UUID(int=7102)), observations=[opt_in_para],
                               checkpoint="Review paraphrase"), INSTALLATION, datetime(2024, 3, 1, 3, 10, tzinfo=UTC))
        reader2 = Reader(store.read_at_path, commit=store.head(), directories=record(store, store.head(), MANIFEST)["indexes"])
        self.assertEqual(reader2.exact(*ids[("public funding", "government financial support")])["due"], "2024-03-01")

    def test_BR017_BR020_BR022_BR023_guided_unknown_skip_not_assessed_and_unrelated_error(self):
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Evidence rules"), INSTALLATION, OPENED)
        kid, intro = mk_intro(7201, "mitigate", "verb", "reduce severity", ts="2024-03-01T01:10:00Z")
        rubric = src("rules/evidence-first-feedback.md", "AS-02")
        # Guided repetition after feedback (BR-017) -> encounter(mode="guided"), must NOT change SRS
        guided = mk_obs(7202, "encounter", {"knowledge_id": kid, "domain": "lexical", "mode": "guided"},
                        ts="2024-03-01T01:12:00Z")
        # Interrupted/unanswered (BR-023) -> not_assessed, must NOT change SRS or recall denominator
        interrupted = mk_obs(7203, "encounter", {"knowledge_id": kid, "domain": "lexical", "mode": "interrupted"},
                             status="not_assessed", ts="2024-03-01T01:13:00Z")
        unanswered = mk_obs(7204, "encounter", {"knowledge_id": kid, "domain": "lexical", "mode": "unanswered"},
                            status="not_assessed", ts="2024-03-01T01:14:00Z")
        # BR-022: target used accurately in new context while unrelated grammar error recorded separately
        prod = mk_obs(7205, "lexical_assessment", {
            "knowledge_id": kid, "exercise_id": str(UUID(int=7250)), "exercise_kind": "production",
            "rubric_ref": rubric, "provenance": "tutor_semantic", "submission": "answered",
            "answer": "Policies can mitigate urban heat even if city grow quickly.",
            "outcome": "productive", "assistance": "none", "new_context": True,
            "rationale": "Target 'mitigate' used accurately in novel context; unrelated SVA error logged separately.",
        }, ts="2024-03-01T01:15:00Z")
        unrelated_err = mk_obs(7206, "error_occurrence", {
            "group_id": error_group_id("writing", "subject_verb_agreement", "singular noun verb"),
            "skill": "writing", "classification": "subject_verb_agreement", "target": "singular noun verb",
            "answer": "city grow quickly", "correction": "cities grow quickly",
            "explanation": "Unrelated subject-verb agreement error.", "attempt_id": str(UUID(int=7250)),
            "knowledge_ids": [],
        }, ts="2024-03-01T01:16:00Z")
        # BR-020: intentional skip because unknown -> failed with answer=None
        kid2, intro2 = mk_intro(7207, "exacerbate", "verb", "make worse", ts="2024-03-01T01:17:00Z")
        skip_fail = mk_obs(7208, "lexical_assessment", {
            "knowledge_id": kid2, "exercise_id": str(UUID(int=7251)), "exercise_kind": "meaning_recall",
            "rubric_ref": rubric, "provenance": "tutor_semantic", "submission": "unknown_skip",
            "answer": None, "outcome": "failed", "assistance": "none", "new_context": False,
            "rationale": "Learner intentionally skipped because answer was unknown.",
        }, ts="2024-03-01T01:18:00Z")

        process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                               save_id=str(UUID(int=7290)),
                               observations=[intro, guided, interrupted, unanswered, prod, unrelated_err, intro2, skip_fail],
                               checkpoint="Review mitigate and exacerbate"), INSTALLATION, NOW)
        head = store.head()
        reader = Reader(store.read_at_path, commit=head, directories=record(store, head, MANIFEST)["indexes"])
        self.assertEqual((reader.exact("lexical", kid)["level"], reader.exact("lexical", kid)["stage"]), (3, 0))
        self.assertEqual((reader.exact("lexical", kid2)["level"], reader.exact("lexical", kid2)["lapse_count"]), (0, 1))
        ov = record(store, head, OVERVIEW)["history"]
        # Denominator includes ONLY prod + skip_fail = 2 (guided/interrupted/unanswered excluded!)
        self.assertEqual(ov["lexical_rates"]["independent_recall"], {"numerator": 1, "denominator": 2, "rate": 0.5})

    def test_BR021_BR024_BR025_BR145_verification_gate_save_and_replay(self):
        # Test 3/5 (fails gate: none of the 3 correct raise level) and 4/5 (passes gate: only 4 correct credited, wrong item not credited)
        rubric = src("rules/evidence-first-feedback.md", "AS-02")
        for passed_count in (3, 4):
            store = Memory()
            sid = str(UUID(int=7300 + passed_count))
            process(store, request("start", session_id=sid, base_revision=0, purpose="Verification test"), INSTALLATION, OPENED)
            rows, questions, kids = [], [], []
            for i in range(5):
                kid, intro = mk_intro(7310 + passed_count * 20 + i * 2, f"term{i}", "noun", f"meaning {i}",
                                      sid=sid, ts=f"2024-03-01T01:0{i}:00Z")
                kids.append(kid)
                rows.append(intro)
                ok = i < passed_count
                aid = str(UUID(int=7311 + passed_count * 20 + i * 2))
                rows.append(mk_obs(7311 + passed_count * 20 + i * 2, "lexical_assessment", {
                    "knowledge_id": kid, "exercise_id": str(UUID(int=7390)), "exercise_kind": "meaning_recall",
                    "rubric_ref": rubric, "provenance": "tutor_semantic", "submission": "answered",
                    "answer": f"correct {i}" if ok else "wrong", "outcome": "recalled" if ok else "failed",
                    "assistance": "none", "new_context": False, "rationale": "Verification item.",
                }, sid=sid, ts=f"2024-03-01T01:1{i}:00Z"))
                questions.append({"knowledge_id": kid, "assessment_id": aid, "correct": ok})
            rows.append(mk_obs(7399 + passed_count, "verification", {"questions": questions},
                               sid=sid, ts="2024-03-01T01:25:00Z"))
            res = process(store, request("save", session_id=sid, base_revision=1, lock_generation=1,
                                         save_id=str(UUID(int=7400 + passed_count)), observations=rows,
                                         checkpoint="Verification completed"), INSTALLATION, NOW)
            self.assertEqual(res["status"], "SAVED")
            reader = Reader(store.read_at_path, commit=store.head(), directories=record(store, store.head(), MANIFEST)["indexes"])
            for i, kid in enumerate(kids):
                st = reader.exact("lexical", kid)
                if passed_count == 3:
                    self.assertEqual(st["level"], 0)  # Gate failed: none credited
                else:
                    self.assertEqual(st["level"], 2 if i < 4 else 0)  # Only 4 correct credited; wrong item stays L0

    def test_BR028_BR030_BR031_BR033_BR035_BR038_BR039_BR042_BR046_BR048_BR050_BR057_BR058_lexical_full_lifecycle(self):
        # Ordinary intervals [1, 2, 3, 7, 16, 30]
        state = introduce(None, event(day="2026-01-01", domain="lexical", knowledge_id="k",
                                      eligibility="targeted", topics=["t"]))
        self.assertEqual((state["level"], state["stage"], state["due"]), (0, 0, "2026-01-02"))
        # First valid assessment on 2026-01-02 -> L2, stage 0, due +1d (2026-01-03)
        state = assess_lexical(state, event("recalled", "2026-01-02", identifier="a0"))
        self.assertEqual((state["level"], state["stage"], state["due"]), (2, 0, "2026-01-03"))
        # Advance through stages 1..5 with intervals [2, 3, 7, 16, 30], including late overdue at stage 2
        expected_intervals = [2, 3, 7, 16, 30]
        for idx, days in enumerate(expected_intervals, start=1):
            review_day = plus(state["due"], 2) if idx == 2 else state["due"]  # BR-033 late & on-time
            state = assess_lexical(state, event("recalled", review_day, identifier=f"a{idx}"))
            self.assertEqual((state["level"], state["stage"], state["due"]), (2, idx, plus(review_day, days)))

        # DEF-01 / BR-038: At L2 stage 5, first productive raises to L3 stage 5, MUST NOT count as entry check #1!
        d_l3 = state["due"]
        state = assess_lexical(state, event("productive", d_l3, identifier="to_l3"))
        self.assertEqual((state["level"], state["stage"], state["phase"], state["streak"]), (3, 5, None, []))
        self.assertEqual(state["due"], plus(d_l3, 30))

        # BR-028 / BR-035 / BR-042 / BR-057: assisted at L3 preserves L3/stage5, shortens due to tomorrow, flags productive verification
        d_asst = plus(d_l3, 5)
        asst = assess_lexical(state, event("assisted", d_asst, identifier="asst_l3"))
        self.assertEqual((asst["level"], asst["stage"], asst["due"], asst["verification"]), (3, 5, plus(d_asst, 1), "productive"))
        # Assisted at L2 flags "independent" verification and preserves earlier due if already tomorrow/today
        l2_state = prior("lexical", level=2, stage=3, due="2026-05-01")
        asst_l2 = assess_lexical(l2_state, event("assisted", "2026-05-01", identifier="asst_l2"))
        self.assertEqual((asst_l2["level"], asst_l2["stage"], asst_l2["due"], asst_l2["verification"]),
                         (2, 3, "2026-05-01", "independent"))

        # BR-038 / BR-048 / BR-058: Mastered entry 2 consecutive due productive checks + interruptions
        d1 = state["due"]
        c1 = assess_lexical(state, event("productive", d1, identifier="m_check1"))
        self.assertEqual((c1["phase"], c1["streak"], c1["due"]), (None, [d1], plus(d1, 30)))
        # Early productive does NOT count toward streak and does NOT break streak
        early = assess_lexical(c1, event("productive", plus(d1, 10), identifier="m_early"))
        self.assertEqual((early["phase"], early["streak"]), (None, [d1]))
        # Recalled breaks entry streak (BR-058)
        broken_recall = assess_lexical(c1, event("recalled", c1["due"], identifier="m_break_recall"))
        self.assertEqual(broken_recall["streak"], [])
        # Assisted breaks entry streak (BR-048)
        broken_asst = assess_lexical(c1, event("assisted", c1["due"], identifier="m_break_asst"))
        self.assertEqual(broken_asst["streak"], [])
        # Second due productive enters Mastered phase 1 (60d), then 90d, 180d, 180d cap (BR-039)
        d2 = c1["due"]
        m1 = assess_lexical(c1, event("productive", d2, identifier="m_enter"))
        self.assertEqual((m1["phase"], m1["due"], m1["streak"]), (1, plus(d2, 60), []))
        m2 = assess_lexical(m1, event("productive", m1["due"], identifier="m_p2"))
        self.assertEqual((m2["phase"], m2["due"]), (2, plus(m1["due"], 90)))
        m3 = assess_lexical(m2, event("productive", m2["due"], identifier="m_p3"))
        self.assertEqual((m3["phase"], m3["due"]), (3, plus(m2["due"], 180)))
        m4 = assess_lexical(m3, event("productive", m3["due"], identifier="m_cap"))
        self.assertEqual((m4["phase"], m4["due"]), (3, plus(m3["due"], 180)))

        # BR-050: Mastered 90d and 180d frozen-cycle decay
        dec90, ev90 = decay(m2, as_of=plus(m2["due"], 90), installation_id="i")
        self.assertEqual((len(ev90), dec90["phase"], dec90["level"], dec90["stage"], dec90["due"], dec90["verification"]),
                         (1, None, 2, 5, m2["due"], "independent"))
        dec180, ev180 = decay(m3, as_of=plus(m3["due"], 360), installation_id="i")
        self.assertEqual((len(ev180), dec180["phase"], dec180["level"], dec180["stage"], dec180["decay_lapse_count"]),
                         (2, None, 1, 4, 2))
        # BR-046: independent productive after decay restores L3 with normal stage advancement
        restored = assess_lexical(dec180, event("productive", plus(m3["due"], 361), identifier="post_decay"))
        self.assertEqual((restored["level"], restored["stage"], restored["verification"], restored["unresolved_lapse"]),
                         (3, 5, None, False))

    def test_BR059_to_BR082_BR143_BR144_grammar_error_and_linked_evidence(self):
        # DEF-02: invalid error outcome raises explicitly
        err0 = record_error(None, event(day="2026-01-01", group_id="g1", skill="writing",
                                        classification="tense", target="past simple", knowledge_ids=[]))
        with self.assertRaisesRegex(ValueError, "INVALID_ERROR_OUTCOME"):
            assess_error(err0, event("independent_repair", "2026-01-02"))

        # Grammar G0 -> G1 (understood) -> G2 (guided_application) -> G3 (independent_use) -> G4 (3 distinct sessions)
        g = introduce(None, event(day="2026-01-01", domain="grammar", knowledge_id="g-id",
                                  eligibility="targeted", topics=["academic_language"]))
        self.assertEqual((g["level"], g["stage"], g["due"]), (0, 0, "2026-01-02"))
        g1 = assess_grammar(g, event("understood", "2026-01-02", session="s1", identifier="g1"))
        self.assertEqual((g1["level"], g1["stage"], g1["due"]), (1, 0, "2026-01-03"))
        g2 = assess_grammar(g1, event("guided_application", "2026-01-03", session="s2", identifier="g2"))
        self.assertEqual((g2["level"], g2["stage"], g2["due"]), (2, 0, "2026-01-03"))
        # BR-076: 2 independent sessions, then intervening failure resets streak & drops G3->G2 (BR-073)
        g3a = assess_grammar(g2, event("independent_use", "2026-01-04", session="s3", identifier="g3a"))
        self.assertEqual((g3a["level"], g3a["stage"], g3a["due"], g3a["streak"]), (3, 1, "2026-01-07", ["s3"]))
        g3b = assess_grammar(g3a, event("independent_use", "2026-01-07", session="s4", identifier="g3b"))
        self.assertEqual((g3b["level"], g3b["stage"], g3b["due"], g3b["streak"]), (3, 2, "2026-01-14", ["s3", "s4"]))
        # Same session repeat must NOT advance streak to 3
        g3_same = assess_grammar(g3b, event("independent_use", "2026-01-07", session="s4", identifier="g3b_dup"))
        self.assertEqual((g3_same["level"], g3_same["streak"]), (3, ["s3", "s4"]))
        # Failure at G3 drops to G2, stage 0, tomorrow, clears streak
        g_fail = assess_grammar(g3b, event("failed", "2026-01-14", session="s5", identifier="g_fail"))
        self.assertEqual((g_fail["level"], g_fail["stage"], g_fail["due"], g_fail["streak"]), (2, 0, "2026-01-15", []))
        # BR-143: G1->G0 and G0->G0 failure boundaries
        g1_fail = assess_grammar(g1, event("failed", "2026-01-03", session="sx", identifier="g1f"))
        self.assertEqual((g1_fail["level"], g1_fail["stage"]), (0, 0))
        g0_fail = assess_grammar(g1_fail, event("failed", "2026-01-04", session="sy", identifier="g0f"))
        self.assertEqual((g0_fail["level"], g0_fail["stage"]), (0, 0))
        # Re-earn G4 through 3 consecutive distinct sessions and verify grammar intervals [1,3,7,14,30,60] + [90,180,180]
        cur = g_fail
        expected_gram = [3, 7, 14, 30, 60]
        for idx, days in enumerate(expected_gram, start=1):
            d = cur["due"]
            cur = assess_grammar(cur, event("independent_use", d, session=f"sess_{idx}", identifier=f"gi_{idx}"))
            self.assertEqual((cur["stage"], cur["due"]), (idx, plus(d, days)))
        self.assertEqual(cur["level"], 4)
        # G4 failure drops G4 -> G3 (BR-073)
        g4_fail = assess_grammar(cur, event("failed", cur["due"], session="sf4", identifier="g4f"))
        self.assertEqual((g4_fail["level"], g4_fail["stage"]), (3, 0))
        # G4 stage 5 -> long-term 90 -> 180 -> 180 cap (BR-077)
        lt1 = assess_grammar(cur, event("independent_use", cur["due"], session="lt1", identifier="lt1"))
        self.assertEqual((lt1["phase"], lt1["due"]), (1, plus(cur["due"], 90)))
        lt2 = assess_grammar(lt1, event("independent_use", lt1["due"], session="lt2", identifier="lt2"))
        self.assertEqual((lt2["phase"], lt2["due"]), (2, plus(lt1["due"], 180)))
        lt3 = assess_grammar(lt2, event("independent_use", lt2["due"], session="lt3", identifier="lt3"))
        self.assertEqual((lt3["phase"], lt3["due"]), (2, plus(lt2["due"], 180)))
        # BR-074: multi-step ordinary grammar decay to G0 resets stage 0
        g_dec_in = prior("grammar", level=2, stage=4, due="2026-01-01")
        g_dec_in["cycle"] = cycle_for(g_dec_in, "2026-01-01", "gc")
        g_dec_out, g_evs = decay(g_dec_in, as_of=plus("2026-01-01", 60), installation_id="i")
        self.assertEqual((len(g_evs), g_dec_out["level"], g_dec_out["stage"]), (2, 0, 0))

        # Error streak reset on recurrence/failure (BR-079) & Resolved periodic intervals [30,60,90,180,180] (BR-070/080)
        e1 = assess_error(err0, event("independent_correct", "2026-01-02", identifier="e1"))
        self.assertEqual((e1["status"], e1["streak"]), ("practising", ["2026-01-02"]))
        e_reset = assess_error(e1, event("failed", "2026-01-03", identifier="ef"))
        self.assertEqual((e_reset["status"], e_reset["streak"], e_reset["stage"]), ("detected", [], 0))
        e2 = assess_error(e_reset, event("independent_correct", "2026-01-04", identifier="e2"))
        e3 = assess_error(e2, event("independent_correct", "2026-01-05", identifier="e3"))
        self.assertEqual((e3["status"], e3["phase"], e3["due"]), ("resolved", 1, plus("2026-01-05", 30)))
        for expected_phase, days in ((2, 60), (3, 90), (4, 180), (4, 180)):
            d = e3["due"]
            e3 = assess_error(e3, event("independent_correct", d, identifier=f"ep_{days}_{expected_phase}"))
            self.assertEqual((e3["phase"], e3["due"]), (expected_phase, plus(d, days)))

        # BR-082: linked_grammar_id in persisted incremental save matches full replay without duplicate evidence
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Linked grammar/error"), INSTALLATION, OPENED)
        gid, g_intro = mk_intro(7501, "passive voice", "pattern", "be + past participle",
                                kind="grammar", domain="grammar", ts="2024-03-01T01:10:00Z")
        egid = error_group_id("writing", "passive_voice", "be + pp")
        e_occ = mk_obs(7502, "error_occurrence", {
            "group_id": egid, "skill": "writing", "classification": "passive_voice", "target": "be + pp",
            "answer": "The bridge was build in 2020.", "correction": "The bridge was built in 2020.",
            "explanation": "Use past participle 'built'.", "attempt_id": None, "knowledge_ids": [gid],
        }, ts="2024-03-01T01:12:00Z")
        process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                               save_id=str(UUID(int=7510)), observations=[g_intro, e_occ],
                               checkpoint="Retest passive voice"), INSTALLATION, NOW)
        s2 = str(UUID(int=7520))
        opened2 = datetime(2024, 3, 2, 12, tzinfo=UTC)
        now2 = datetime(2024, 3, 2, 13, tzinfo=UTC)
        process(store, request("start", session_id=s2, base_revision=2, purpose="Linked repair"), INSTALLATION, opened2)
        e_ass = mk_obs(7521, "error_assessment", {
            "group_id": egid, "exercise_id": str(UUID(int=7522)), "outcome": "independent_correct",
            "new_context": True, "answer": "The policy was adopted unanimously.",
            "rationale": "Correct independent passive voice in novel context.",
            "rubric_ref": src("rules/evidence-first-feedback.md", "AS-02"), "assistance": "none",
            "linked_grammar_id": gid,
        }, sid=s2, day="2024-03-02", ts="2024-03-02T12:30:00Z")
        process(store, request("save", session_id=s2, base_revision=3, lock_generation=3,
                               save_id=str(UUID(int=7523)), observations=[e_ass],
                               checkpoint="Linked update saved"), INSTALLATION, now2)
        head = store.head()
        rows, _ = _ledger(store, head)
        states, facts = _replay(rows, INSTALLATION)
        reader = Reader(store.read_at_path, commit=head, directories=record(store, head, MANIFEST)["indexes"])
        self.assertEqual(reader.exact("grammar", gid)["level"], 3)
        self.assertEqual(reader.exact("error", egid)["status"], "practising")
        self.assertEqual(record(store, head, OVERVIEW)["history"], aggregate(partition(facts), include_scores=False))
        # No duplicate evidence: only 1 error_assessment row in ledger, grammar metric_assessed untouched
        self.assertEqual(len(rows), 3)

    def test_BR083_BR084_BR085_BR086_BR089_BR092_BR093_BR094_BR146_ranking_and_relevance(self):
        as_of = "2026-12-06"
        # All 7 priority tiers P1..P7 simultaneously
        p1 = {**blank("error", "p1"), "status": "reopened", "due": "2026-12-06", "recurrence_count": 2, "occurrence_count": 3,
              "skill": "writing", "classification": "spelling", "target": "t"}
        p2 = {**blank("lexical", "p2"), "due": "2026-12-06", "unresolved_lapse": True, "lapse_count": 2}
        p3 = {**blank("lexical", "p3"), "due": "2026-12-06", "verification": "productive"}
        p4_high = {**blank("lexical", "p4_high"), "due": "2026-12-04", "stage": 1}  # overdue 2 / interval 2 = 1.0
        p4_mid = {**blank("lexical", "p4_mid"), "due": "2026-12-04", "stage": 2}    # overdue 2 / interval 3 = 0.666...
        p4_low = {**blank("lexical", "p4_low"), "due": "2026-12-03", "stage": 3}    # overdue 3 / interval 7 = 0.428...
        p5_a = {**blank("lexical", "p5_a"), "due": "2026-12-06"}
        p5_b = {**blank("lexical", "p5_b"), "due": "2026-12-06"}
        p6 = {**blank("lexical", "p6"), "due": "2026-12-06", "phase": 1}
        p7 = {**blank("lexical", "p7"), "due": "2026-12-10"}
        p_deferred = {**blank("lexical", "p_def"), "due": "2026-12-01", "defer_until": "2026-12-12"}
        all_states = {(r["domain"], r["knowledge_id"]): r for r in
                      (p7, p6, p5_b, p5_a, p4_low, p4_mid, p4_high, p3, p2, p1, p_deferred)}
        builder = Builder()
        dirs = builder.build(all_states)
        reader = Reader(lambda path, _: builder.files[path], commit=PIN, directories=dirs)
        due_only = reader.ranked(as_of, limit=50)
        self.assertEqual([r["id"] for r in due_only["items"]],
                         ["p1", "p2", "p3", "p4_high", "p4_mid", "p4_low", "p5_a", "p5_b", "p6"])
        # Early review + override_defer (BR-092, BR-094)
        with_all = reader.ranked(as_of, include_early=True, override_defer=True, limit=50)
        self.assertIn("p7", [r["id"] for r in with_all["items"]])
        self.assertIn("p_def", [r["id"] for r in with_all["items"]])
        self.assertEqual(with_all["items"][-1]["id"], "p7")

        # BR-085 across Writing, Speaking, Reading, curriculum usefulness, and unknown (all ielts_frequency=None)
        def read_local(r):
            self.assertEqual((r["repository"], r["commit"]), (REPO, PIN))
            return document(r["path"])
        bank = "knowledge/vocabulary/topics/education_and_learning.json"
        sp_ref = src("knowledge/speaking/tasks/SP-AUTH-001.json", "SP-AUTH-001")
        rd_ref = src("knowledge/reading/passages/PASSAGE-AUTH-RD01.json", "PASSAGE-AUTH-RD01")
        curr_ref = src("curriculum/tracks.json", "PRIMARY_CORE")
        sp_direct = relevance(src(bank, "VOC-AUTH-EDU-007"), sp_ref, repository=REPO, commit=PIN, read=read_local)
        self.assertEqual((sp_direct["ordinal"], sp_direct["evidence_category"], sp_direct["ielts_frequency"]),
                         (2, "direct_authored_task_occurrence", None))
        self.assertEqual(sp_direct["empirical_frequency_status"], "UNAVAILABLE_NO_VERIFIED_CORPUS")
        rd_unknown = relevance(src(bank, "VOC-AUTH-EDU-001"), rd_ref, repository=REPO, commit=PIN, read=read_local)
        self.assertEqual((rd_unknown["ordinal"], rd_unknown["evidence_category"]), (0, "unknown"))
        rd_curr = relevance(src(bank, "VOC-AUTH-EDU-001"), rd_ref, repository=REPO, commit=PIN,
                            read=read_local, curriculum_ref=curr_ref)
        self.assertEqual((rd_curr["ordinal"], rd_curr["evidence_category"], rd_curr["curriculum_usefulness"]),
                         (1, "curriculum_usefulness", True))

    def test_BR113_BR114_BR115_BR118_periods_duration_weakness_and_grammar_trends(self):
        # All 6 periods + invalid bounds (BR-113)
        self.assertEqual(period_bounds("2026-12-06", "daily"), ("2026-12-06", "2026-12-07"))
        self.assertEqual(period_bounds("2026-12-06", "weekly"), ("2026-11-30", "2026-12-07"))
        self.assertEqual(period_bounds("2026-12-06", "monthly"), ("2026-12-01", "2027-01-01"))
        self.assertEqual(period_bounds("2026-12-06", "yearly"), ("2026-01-01", "2027-01-01"))
        self.assertEqual(period_bounds("2026-12-06", "all"), (None, None))
        self.assertEqual(period_bounds("2026-12-06", "custom", start="2026-11-01", end="2026-12-01"),
                         ("2026-11-01", "2026-12-01"))
        for bad in ({"period": "custom", "start": "2026-12-01", "end": "2026-12-01"},
                    {"period": "custom", "start": None, "end": "2026-12-01"},
                    {"period": "quarter"}):
            with self.assertRaises(ValueError):
                period_bounds("2026-12-06", **bad)

        # BR-115 duration provenance validation
        for dur, prov, valid in ((20, "measured", True), (15, "learner_supplied", True),
                                 (None, None, True), (20, None, False), (None, "measured", False)):
            row = mk_obs(7601, "session", {
                "action": "study", "topics": ["education_and_learning"], "skills": ["writing"],
                "duration_minutes": dur, "duration_provenance": prov, "next_action": "Continue",
            })
            if valid:
                validate_observation(row)
            else:
                with self.assertRaises(ValueError):
                    validate_observation(row)

        # BR-118 trends with grammar_independent_use, error_independent_success, and snapshot_provenance
        def make_win(day, end_day, commit, gram_ok, gram_fail, err_ok):
            facts = [
                {"date": day, "session_id": "s1", "kind": "grammar_assessment", "domain": "grammar",
                 "knowledge_id": "g1", "outcome": "independent_use"} for _ in range(gram_ok)
            ] + [
                {"date": day, "session_id": "s1", "kind": "grammar_assessment", "domain": "grammar",
                 "knowledge_id": "g1", "outcome": "failed"} for _ in range(gram_fail)
            ] + [
                {"date": day, "session_id": "s1", "kind": "error_assessment", "domain": "error",
                 "knowledge_id": "e1", "outcome": "independent_correct"} for _ in range(err_ok)
            ]
            states = {("lexical", "k1"): item("k1", due=day)}
            return {
                "commit": commit, "installation_id": INSTALLATION,
                "filters": {"skill": None, "topic": None, "knowledge_kind": None},
                "snapshot_date": day,
                "report": aggregate(partition(facts), bounds=(day, end_day)),
                "current": current(states, as_of=day),
                "skill_progress": skill_progress(facts, bounds=(day, end_day), target=7.5, coverage="complete"),
            }
        w1 = make_win("2026-12-01", "2026-12-02", "a" * 40, 1, 1, 0)
        w2 = make_win("2026-12-02", "2026-12-03", "b" * 40, 2, 0, 1)
        tr = trends(w1, w2)
        self.assertEqual(tr["before"]["grammar_independent_use"]["rate"], 0.5)
        self.assertEqual(tr["after"]["grammar_independent_use"]["rate"], 1.0)
        self.assertEqual(tr["delta"]["grammar_independent_use_rate"], 0.5)
        self.assertIsNone(tr["delta"]["error_independent_success_rate"])  # denominator 0 in w1 stays None!
        self.assertEqual(tr["before"]["backlog"]["snapshot_provenance"]["commit"], "a" * 40)
        self.assertEqual(tr["after"]["backlog"]["snapshot_provenance"]["commit"], "b" * 40)


if __name__ == "__main__":
    unittest.main()
