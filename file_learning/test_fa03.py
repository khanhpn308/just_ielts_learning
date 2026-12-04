"""FA03 regression: fabricated inputs only; no actual answer material."""
import unittest
import json
from unittest.mock import patch
from copy import deepcopy
from uuid import UUID

from file_learning.assessment import ASSESSMENT_CATALOG, binding, validate_new_practice
from file_learning.routing import plan
from file_learning.records import validate_observation
from file_learning.storage import ACTIVE, MANIFEST, OVERVIEW, process, record, _ledger, _replay
from file_learning.analytics import aggregate, partition
from file_learning.test_storage import Memory, INSTALLATION, OPENED, NOW, SESSION, SAVE, request
from file_learning.test_records import observation

RID="QSET-AUTH-RD01"
SYNTH_RID="QSET-SYNTHETIC-01"
LID="TEST-IELTS-VOL01-01-LIS"
REPO="example/fixture"
COMMIT="a"*40
SYNTH_CATALOG={**ASSESSMENT_CATALOG,SYNTH_RID:{
    "prompt_path":"knowledge/reading/questions/QSET-SYNTHETIC-01.json",
    "path":"knowledge/reading/answer_keys/ANS-QSET-SYNTHETIC-01.json",
    "grading_scope":"OBJECTIVE_PRACTICE_ALLOWED","objective_score_allowed":True,
}}

def src(path, task, commit=COMMIT):
    return dict(repository=REPO, commit=commit, path=path, source_id=task, locator=task)

def fixture(skill="reading", task=None):
    task=task or (RID if skill=="reading" else LID)
    pp,kp=binding(skill,task)
    ids=[f"fictional-{n}" for n in range(1,9 if skill=="reading" else 41)]
    questions=[{"question_id":q} for q in ids]
    if skill=="reading":
        prompt={"skill":"reading","question_set_id":task,"passage_id":"fixture",
                "groups":[{"questions":questions}]}
        key={"question_set_id":task,"passage_id":"fixture","verification_status":"verified",
             "official_answer_authority":True,"answers":{q:{"target_value":"fixture"} for q in ids}}
    else:
        prompt={"test_id":task,"material_role":"learner_test_only","sections":[{"questions":questions}]}
        key={"test_id":task,"material_role":"answer_key_and_evidence",
             "items":[{"question_id":q,"target_value":"fixture","acceptable_alternates":[],
                       "answer_provenance_status":"verified","source_key_ref":"synthetic",
                       "validation_flags":[]} for q in ids]}
    row={**observation(),"kind":"practice_attempt","observation_id":str(UUID(int=3300)),
         "source_refs":[src(pp,task)],"payload":dict(skill=skill,task_id=task,
            evidence=json.dumps({q:"fixture" for q in ids}),submitted_scope=ids,limitations=[],
            modality="text" if skill=="reading" else "audio",rubric_ref=src(kp,task),
            score=dict(type="objective_practice",value=len(ids),maximum=len(ids),provenance="synthetic_verified_key_fixture"),
            topics=["fa03"])}
    return row,{pp:prompt,kp:key}


class SourceMemory(Memory):
    def __init__(self, sources):
        super().__init__()
        self.assessment_sources=sources
        self.source_reads=[]
    def read_assessment_source(self, ref):
        if ref["repository"]!=REPO or ref["commit"]!=COMMIT:
            raise ValueError("ASSESSMENT_CONTENT_SCOPE")
        self.source_reads.append(ref["path"])
        return self.assessment_sources[ref["path"]]
    def verify_source(self, ref):
        super().verify_source(ref) if ref["path"].startswith(("knowledge/","rules/")) else None
    def pinned_state(self, commit):
        if commit not in self.snapshots:
            raise ValueError("STATE_REF_SCOPE")
        return commit


class FA03Tests(unittest.TestCase):
    def test_D01_D02_exact_scope_routes(self):
        for skill in ("reading","listening"):
            row,docs=fixture(skill)
            p=row["payload"]; ref=row["source_refs"][0]; ids=p["submitted_scope"]
            key=p["rubric_ref"]["path"]; calls=[]
            def read(s):
                calls.append(s["path"])
                return docs[s["path"]]
            def route(**kw):
                return plan(["SUBMIT_ANSWERS"],**dict(dict(skill=skill,exercise_id=p["task_id"],
                            submitted_ids=ids,prompt_ref=ref,read_prompt=read),**kw))["answers"]
            self.assertIn(key,route())
            for change in ({"skill":"writing"},{"skill":None},{"prompt_ref":None},
                           {"prompt_ref":{**ref,"path":key}},
                           {"prompt_ref":{**ref,"source_id":"unrelated"}},
                           {"prompt_ref":{**ref,"commit":"main"}},
                           {"read_prompt":None},{"submitted_ids":ids[:4],"eligible_ids":ids[:4]},
                           {"submitted_ids":ids+[ids[0]]},{"submitted_ids":ids[:-1]+["unrelated"]}):
                with self.subTest(skill=skill,change=change):
                    self.assertNotIn(key,route(**change))
            self.assertNotIn(key,calls)
            self.assertNotIn(key,plan(["PRACTICE_"+skill.upper()],tracked=False)["answers"])

    def test_D03_D04_atomic_reject_and_positive_verified_fixture(self):
        for skill in ("reading","listening"):
            task=SYNTH_RID if skill=="reading" else LID
            catalog=SYNTH_CATALOG if skill=="reading" else ASSESSMENT_CATALOG
            with patch("file_learning.assessment.ASSESSMENT_CATALOG",catalog):
                row,docs=fixture(skill,task=task)
                for mode in ("wrong_path","unverified","partial","wrong_score","mismatched_commit","unsupported_estimate"):
                    with self.subTest(skill=skill,mode=mode):
                        bad=deepcopy(row); material=deepcopy(docs); p=bad["payload"]
                        if mode=="wrong_path": p["rubric_ref"]=bad["source_refs"][0]
                        if mode=="unverified":
                            k=material[p["rubric_ref"]["path"]]
                            if skill=="reading":
                                k.update(verification_status="tutor_authored_reference",official_answer_authority=False)
                            else: k["items"][0]["answer_provenance_status"]="unverified"
                        if mode=="partial": p["submitted_scope"]=p["submitted_scope"][:4]
                        if mode=="wrong_score": p["score"]["value"]-=1
                        if mode=="mismatched_commit": p["rubric_ref"]["commit"]="b"*40
                        if mode=="unsupported_estimate": p["score"]["type"]="model_estimated"
                        store=SourceMemory(material)
                        process(store,request("start",session_id=SESSION,base_revision=0,purpose="fixture"),INSTALLATION,OPENED)
                        h=store.head()
                        with self.assertRaises(ValueError):
                            process(store,request("save",session_id=SESSION,base_revision=1,lock_generation=1,
                                save_id=SAVE,observations=[bad],checkpoint="fixture"),INSTALLATION,NOW)
                        self.assertEqual(store.head(),h)
                        if mode in ("wrong_path","partial","mismatched_commit","unsupported_estimate"):
                            self.assertNotIn(row["payload"]["rubric_ref"]["path"],store.source_reads)
                store=SourceMemory(docs)
                process(store,request("start",session_id=SESSION,base_revision=0,purpose="fixture"),INSTALLATION,OPENED)
                req=request("save",session_id=SESSION,base_revision=1,lock_generation=1,save_id=SAVE,
                            observations=[row],checkpoint="fixture")
                result=process(store,req,INSTALLATION,NOW)
                self.assertEqual(result["status"],"SAVED")
                self.assertEqual(process(store,req,INSTALLATION,NOW),result)
                self.assertEqual(record(store,store.head(),ACTIVE),{"session":None})
                self.assertEqual(record(store,store.head(),MANIFEST)["sequence"],1)

    def test_authored_reading_reference_cannot_be_scored_even_with_a_forged_verified_fixture(self):
        row,docs=fixture("reading")
        calls=[]
        with self.assertRaisesRegex(ValueError,"UNVERIFIED_SCORE_EVIDENCE"):
            validate_new_practice(row,lambda ref: calls.append(ref["path"]) or docs[ref["path"]])
        self.assertEqual(calls,[])

    def test_modality_and_checklist_boundaries(self):
        row,docs=fixture("listening")
        row["payload"]["limitations"]=["missing_audio"]
        calls=[]
        with self.assertRaisesRegex(ValueError,"UNVERIFIED_SCORE_EVIDENCE"):
            validate_new_practice(row,lambda s: calls.append(s["path"]) or docs[s["path"]])
        self.assertNotIn(row["payload"]["rubric_ref"]["path"],calls)
        row["payload"]["modality"]="text"
        with self.assertRaises(ValueError): validate_observation(row)
        for skill in ("writing","speaking"):
            p=row["payload"]
            p.update(skill=skill,score=dict(type="model_estimated",value=6,maximum=9,provenance="checklist"))
            with self.assertRaises(ValueError): validate_new_practice(row,lambda _:None)
            p["score"]=None
            validate_observation(row)
            validate_new_practice(row,lambda _:None)

    def test_D05_bounded_pinned_scores_and_replay(self):
        with patch("file_learning.assessment.ASSESSMENT_CATALOG",SYNTH_CATALOG):
            row,docs=fixture("reading",task=SYNTH_RID)
        rows=[]
        for i in range(23):
            a=deepcopy(row)
            a["observation_id"]=str(UUID(int=3400+i))
            if i%2:
                a["payload"].update(modality="official_result",score=dict(type="official",value=7,maximum=9,
                    provenance="synthetic_supplied_result"),rubric_ref=None)
            rows.append(a)
        store=SourceMemory(docs)
        with patch("file_learning.assessment.ASSESSMENT_CATALOG",SYNTH_CATALOG):
            process(store,request("start",session_id=SESSION,base_revision=0,purpose="fixture"),INSTALLATION,OPENED)
            req=request("save",session_id=SESSION,base_revision=1,lock_generation=1,save_id=SAVE,
                        observations=rows,checkpoint="fixture")
            result=process(store,req,INSTALLATION,NOW)
        h=store.head()
        common=dict(as_of="2024-02-29",period="daily",start=None,end=None,skill="reading",
                    topic="fa03",knowledge_kind=None,commit=None)
        def report(**kwargs):
            return process(store,request("report",**dict(common,**kwargs)),INSTALLATION,NOW)
        self.assertEqual(len(report()["report"]["scores"]),10)
        cursor=None; all_scores=[]
        while True:
            page=report(commit=h,score_limit=7,score_cursor=cursor)
            self.assertEqual(page["score_page"]["total"],23)
            self.assertLessEqual(len(page["report"]["scores"]),7)
            all_scores+=page["report"]["scores"]
            cursor=page["score_page"]["cursor"]
            if not page["score_page"]["has_more"]: break
            self.assertTrue(cursor)
            with self.assertRaises(ValueError): report(commit=h,skill="writing",score_limit=7,score_cursor=cursor)
            with self.assertRaises(ValueError): report(score_limit=7,score_cursor=cursor)
        self.assertEqual([x["observation_id"] for x in all_scores],[r["observation_id"] for r in rows])
        self.assertEqual({x["score"]["type"] for x in all_scores},{"official","objective_practice"})
        self.assertTrue(all("exact_locator" in x and "sources" in x for x in all_scores))
        self.assertEqual(report(skill=None)["report"]["scores"],[])
        self.assertEqual(record(store,h,OVERVIEW)["history"]["scores"],[])
        ledger,_=_ledger(store,h); _,facts=_replay(ledger,INSTALLATION)
        self.assertEqual(record(store,h,OVERVIEW)["history"],aggregate(partition(facts),include_scores=False))
        self.assertEqual(store.head(),h)
        self.assertEqual(process(store,req,INSTALLATION,NOW),result)

    def test_correction_cannot_bypass_new_score_validation(self):
        row,docs=fixture()
        row["payload"]["score"]=None
        correction={**observation(),"kind":"correction","observation_id":str(UUID(int=3500)),
                    "source_refs":row["source_refs"],"payload":{"target_id":row["observation_id"],
                    "reason":"synthetic invalid correction","replacement":{**row["payload"],
                    "score":{"type":"objective_practice","value":8,"maximum":8,"provenance":"fixture"},
                    "rubric_ref":row["source_refs"][0]}}}
        store=SourceMemory(docs)
        process(store,request("start",session_id=SESSION,base_revision=0,purpose="fixture"),INSTALLATION,OPENED)
        h=store.head()
        with self.assertRaises(ValueError):
            process(store,request("save",session_id=SESSION,base_revision=1,lock_generation=1,save_id=SAVE,
                        observations=[row,correction],checkpoint="fixture"),INSTALLATION,NOW)
        self.assertEqual(store.head(),h)
