"""Q02 BR085/117/118: synthetic observations, real authorized-original prompt fixtures."""
import unittest
from copy import deepcopy
from uuid import UUID

from file_learning.analytics import aggregate, partition, current
from file_learning.q02_progress import relevance, rank_with_relevance, skill_progress, trends
from file_learning.routing import document
from file_learning.test_indexes import item
from file_learning.indexes import priority_inputs
from file_learning.test_storage import Memory, INSTALLATION, OPENED, NOW, SESSION, SAVE, request
from file_learning.test_records import observation
from file_learning.storage import process, record, OVERVIEW

PIN="a"*40
REPO="example/fixture"
BANK="knowledge/vocabulary/topics/education_and_learning.json"
TASK="knowledge/writing/tasks/WR-AUTH-T2-001.json"


def ref(path,identifier):
    return {"repository":REPO,"commit":PIN,"path":path,"source_id":identifier,"locator":identifier}


def practice(skill,day,identifier,score=None,modality="text"):
    return {"kind":"practice_attempt","date":day,"session_id":"synthetic",
            "skill":skill,"score":score,"task_id":"synthetic-task","modality":modality,
            "limitations":["text_only"] if skill=="speaking" and modality=="text" else [],
            "sources":[ref(TASK,"WR-AUTH-T2-001")],"observation_id":identifier,"rubric_ref":None}


class ProgressQualificationTests(unittest.TestCase):
    def test_BR085_actual_authored_task_evidence_and_priority(self):
        task=ref(TASK,"WR-AUTH-T2-001")
        calls=[]
        def read(r):
            self.assertEqual((r["repository"],r["commit"]),(REPO,PIN))
            calls.append(r["path"])
            return document(r["path"])
        direct=relevance(ref(BANK,"VOC-AUTH-EDU-007"),task,repository=REPO,commit=PIN,read=read)
        topic=relevance(ref(BANK,"VOC-AUTH-EDU-001"),task,repository=REPO,commit=PIN,read=read)
        self.assertEqual(direct["ordinal"],2)
        self.assertIn("prompt",direct["matched_fields"])
        self.assertEqual(topic["ordinal"],1)
        self.assertIsNone(direct["ielts_frequency"])
        self.assertEqual(calls,[BANK,TASK,BANK,TASK])
        with self.assertRaises(ValueError):
            relevance(ref(BANK,"NOT-AN-ITEM"),task,repository=REPO,commit=PIN,read=read)
        with self.assertRaises(ValueError):
            relevance(ref(BANK,"VOC-AUTH-EDU-007"),{**task,"commit":"b"*40},repository=REPO,commit=PIN,read=read)
        rows=[{**priority_inputs(item(k,due="2026-12-04")), "canonical_key":e["canonical_key"]}
              for k,e in (("z",direct),("a",topic))]
        sources={e["canonical_key"]:(e["item_ref"],e["task_ref"]) for e in (direct,topic)}
        options=dict(repository=REPO,commit=PIN,read=read,complete=True)
        ranked=rank_with_relevance(rows,sources,"2026-12-04",**options)
        self.assertEqual([r["id"] for r in ranked],["z","a"])
        rows[1]["lapse"]=True
        self.assertEqual(rank_with_relevance(rows,sources,"2026-12-04",**options)[0]["id"],"a")
        with self.assertRaises(ValueError):
            rank_with_relevance(rows,sources,"2026-12-04",**{**options,"complete":False})
        with self.assertRaises(ValueError):
            rank_with_relevance(rows,{direct["canonical_key"]:sources[topic["canonical_key"]]},"2026-12-04",**options)

    def test_BR117_skill_evidence_separate_from_vocabulary_and_band(self):
        facts=[practice("writing","2026-12-01","w"),practice("speaking","2026-12-01","s"),
               practice("reading","2026-12-01","r",{"type":"objective_practice","value":8,"maximum":8,"provenance":"fixture"}),
               practice("writing","2026-12-02","o",{"type":"official","value":7,"maximum":9,"provenance":"learner_supplied_fixture"},"official_result"),
               {"kind":"introduction","date":"2026-12-01","knowledge_id":"fake"}]
        result=skill_progress(facts,bounds=("2026-12-01","2026-12-03"),target=7.5,coverage="complete")
        self.assertEqual(result["skills"]["writing"]["types"],{"qualitative":1,"official":1})
        self.assertEqual(result["skills"]["writing"]["gap_to_target_from_supplied_band"],.5)
        self.assertIsNone(result["skills"]["reading"]["supplied_official_band"])
        self.assertEqual(result["skills"]["speaking"]["latest_by_type"]["qualitative"]["limitations_count"],1)
        self.assertEqual(result["skills"]["listening"]["status"],"NO_EVIDENCE")
        self.assertIsNone(result["estimated_overall_band"])
        self.assertFalse(result["official_results_independently_authenticated"])
        empty=skill_progress([],bounds=(None,None),target=7.5,coverage="partial")
        self.assertEqual(empty["skills"]["reading"]["status"],"UNKNOWN_COVERAGE")

    def test_BR117_real_report_operation_includes_unscored_attempt(self):
        store=Memory()
        process(store,request("start",session_id=SESSION,base_revision=0,purpose="fixture"),INSTALLATION,OPENED)
        base=observation()
        row={**base,"kind":"practice_attempt","observation_id":str(UUID(int=8401)),
             "payload":{"skill":"writing","task_id":"synthetic-writing","evidence":"A synthetic response.",
                        "submitted_scope":["sentence"],"limitations":["short_response"],"modality":"text",
                        "rubric_ref":None,"score":None}}
        process(store,request("save",session_id=SESSION,base_revision=1,lock_generation=1,save_id=SAVE,
                              observations=[row],checkpoint="fixture"),INSTALLATION,NOW)
        h=store.head()
        response=process(store,request("report",as_of="2024-02-29",period="daily",start=None,end=None,
                                      skill="writing",topic=None,knowledge_kind=None,commit=None),INSTALLATION,NOW)
        self.assertEqual(response["report"]["scores"],[])
        self.assertEqual(response["skill_progress"]["skills"]["reading"]["status"],"NOT_REQUESTED")
        self.assertEqual(response["skill_progress"]["skills"]["writing"]["attempts"],1)
        self.assertEqual(response["skill_progress"]["skills"]["writing"]["latest_by_type"]["qualitative"]["observation_id"],row["observation_id"])
        self.assertIsNone(response["skill_progress"]["estimated_overall_band"])
        self.assertEqual(store.head(),h)

    def test_BR118_longitudinal_comparison_and_missing_coverage(self):
        def window(day,after,commit,n,success,recurrence,due):
            common={"date":day,"session_id":"s","domain":"lexical","knowledge_id":"k","knowledge_kind":"vocabulary"}
            facts=[{**common,"kind":"lexical_assessment","outcome":"recalled" if i<success else "failed",
                    "first_learned":i==0 and success>0} for i in range(n)]
            facts.append({"date":day,"session_id":"s","kind":"error_occurrence","domain":"error",
                          "knowledge_id":"e","skill":"writing","classification":"spelling","recurrence":recurrence})
            facts += [practice("writing",day,f"w{i}") for i in range(success)]
            states={("lexical",str(i)):item(str(i),due=day) for i in range(due)}
            return {"commit":commit,"snapshot_date":day,
                    "report":aggregate(partition(facts),bounds=(day,after)),
                    "current":current(states,as_of=day),
                    "skill_progress":skill_progress(facts,bounds=(day,after),target=7.5,coverage="complete")}
        a=window("2026-12-01","2026-12-02","a"*40,4,0,3,5)
        b=window("2026-12-02","2026-12-03","b"*40,4,3,1,2)
        r=trends(a,b)
        self.assertEqual(r["delta"]["learning_per_calendar_day"],1)
        self.assertEqual(r["delta"]["recall_rate"],.75)
        self.assertEqual(r["delta"]["recurrence"],-2)
        self.assertEqual(r["delta"]["backlog_due"],-3)
        self.assertEqual(r["delta"]["skill_practice"]["writing"],3)
        self.assertIsNone(trends(a,{**b,"snapshot_date":None})["delta"]["backlog_due"])
        partial=deepcopy(b);partial["report"]["coverage"]="partial"
        self.assertIsNone(trends(a,partial)["delta"])
        with self.assertRaises(ValueError): trends(a,a)
        with self.assertRaises(ValueError): trends(a,{**b,"filters":{"skill":"writing"}})
