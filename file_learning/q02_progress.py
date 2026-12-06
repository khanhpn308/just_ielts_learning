"""Read-only Q02 evidence reporting; no changes to persisted schemas or SRS."""
import re
from datetime import date
from collections import Counter
from file_learning.identity import lexical_key
from file_learning.indexes import priority

SKILLS=("reading","listening","writing","speaking")


def skill_progress(facts, *, bounds, target, coverage):
    """Summarize submitted practice, not vocabulary counts. No band estimate."""
    if type(target) not in (int,float) or not 0 < target <= 9:
        raise ValueError("INVALID_TARGET")
    start,end=bounds
    result={}
    for skill in SKILLS:
        rows=[r for r in facts if r["kind"]=="practice_attempt" and r["skill"]==skill
              and (start is None or r["date"]>=start) and (end is None or r["date"]<end)]
        types=Counter()
        modalities=Counter()
        latest={}
        for r in rows:
            score=r["score"]
            category="qualitative" if score is None else score["type"]
            types[category]+=1
            modalities[r["modality"]]+=1
            if category not in latest or r["date"]>=latest[category]["date"]:
                # Keep the exact observation locator ID; no source text or answer disclosure.
                latest[category]={"date":r["date"],"observation_id":r["observation_id"],
                                  "task_id":r["task_id"],"modality":r["modality"],
                                  "score":score,"limitations_count":len(r["limitations"])}
        official=latest.get("official")
        supplied_band=(official["score"]["value"] if official and official["modality"]=="official_result"
                       and official["score"]["maximum"]==9 else None)
        result[skill]={"attempts":len(rows),"types":dict(types),"modalities":dict(modalities),
                       "latest_by_type":latest,"supplied_official_band":supplied_band,
                       "gap_to_target_from_supplied_band":None if supplied_band is None else target-supplied_band,
                       "status":"NO_EVIDENCE" if not rows and coverage=="complete" else
                                "UNKNOWN_COVERAGE" if coverage!="complete" else
                                "SUPPLIED_RESULT" if supplied_band is not None else "PRACTICE_EVIDENCE_ONLY"}
    return {"target":target,"coverage":coverage,"start":start,"end_exclusive":end,
            "skills":result,"estimated_overall_band":None,
            "official_results_independently_authenticated":False}


def trends(before, after):
    """Compare equal-length explicit report windows and dated backlog snapshots.
    Never backdate the current state; each backlog must have its own pinned report.
    """
    if any(not re.fullmatch("[0-9a-f]{40}", r["commit"]) for r in (before,after)):
        raise ValueError("PIN_REQUIRED")
    if before.get("filters")!=after.get("filters") or before.get("installation_id")!=after.get("installation_id"):
        raise ValueError("INCOMPARABLE_REPORT_SCOPE")
    def point(response):
        r=response["report"]; c=response["current"]; s=response["skill_progress"]
        start,end=map(date.fromisoformat,(r["start"],r["end_exclusive"]))
        if end<=start:
            raise ValueError("INVALID_TREND_PERIOD")
        if r["coverage"]!="complete" or s["coverage"]!="complete":
            return start,end,None
        grammar_rate=r.get("grammar_independent_use",{"numerator":0,"denominator":0,"rate":None})
        error_rate=r.get("error_independent_success",{"numerator":0,"denominator":0,"rate":None})
        out={"learned_vocabulary":r["learned_vocabulary_unique"],
             "learning_per_calendar_day":r["learned_vocabulary_unique"]/(end-start).days,
             "recall":r["lexical_rates"]["independent_recall"],
             "grammar_independent_use":grammar_rate,
             "error_independent_success":error_rate,
             "recurrence":r["counts"].get("recurrence",0),
             "skill_practice":{k:s["skills"][k]["attempts"] for k in SKILLS},
             "backlog":None}
        if (c and c["coverage"]=="complete" and c["as_of"]==(end-date.resolution).isoformat()
                and response.get("snapshot_date")==c["as_of"]):
            out["backlog"]={"as_of":c["as_of"],"commit":response["commit"],
                            "due":sum(v.get("due",0) for v in c["domains"].values()),
                            "overdue":sum(v.get("overdue",0) for v in c["domains"].values()),
                            "snapshot_provenance":{"commit":response["commit"],
                                                   "as_of":c["as_of"],
                                                   "snapshot_date":response.get("snapshot_date")}}
        return start,end,out
    a,b,x=point(before); c,d,y=point(after)
    if b>c or b-a!=d-c:
        raise ValueError("INCOMPARABLE_PERIODS")
    if x is None or y is None:
        return {"coverage":"partial","before":x,"after":y,"delta":None}
    delta={k:y[k]-x[k] for k in ("learned_vocabulary","learning_per_calendar_day","recurrence")}
    delta["recall_rate"]=None if x["recall"]["rate"] is None or y["recall"]["rate"] is None else y["recall"]["rate"]-x["recall"]["rate"]
    delta["grammar_independent_use_rate"]=(None if x["grammar_independent_use"]["rate"] is None
                                           or y["grammar_independent_use"]["rate"] is None
                                           else y["grammar_independent_use"]["rate"]-x["grammar_independent_use"]["rate"])
    delta["error_independent_success_rate"]=(None if x["error_independent_success"]["rate"] is None
                                             or y["error_independent_success"]["rate"] is None
                                             else y["error_independent_success"]["rate"]-x["error_independent_success"]["rate"])
    delta["skill_practice"]={k:y["skill_practice"][k]-x["skill_practice"][k] for k in SKILLS}
    # A current projection evaluated at an earlier clock is NOT a historical snapshot.
    # Require distinct commits and explicit capture dates attested by the caller.
    historical=(before.get("snapshot_date")== (b-date.resolution).isoformat()
                and after.get("snapshot_date")== (d-date.resolution).isoformat()
                and before["commit"]!=after["commit"])
    delta["backlog_due"]=y["backlog"]["due"]-x["backlog"]["due"] if historical and x["backlog"] and y["backlog"] else None
    return {"coverage":"complete","before":x,"after":y,"delta":delta}


AUTHORIZED_TASKS = {
    "knowledge/writing/tasks/WR-AUTH-T1-001.json": "writing",
    "knowledge/writing/tasks/WR-AUTH-T2-001.json": "writing",
    "knowledge/speaking/tasks/SP-AUTH-001.json": "speaking",
    "knowledge/reading/passages/PASSAGE-AUTH-RD01.json": "reading",
}


def relevance(item_ref, task_ref, *, repository, commit, read, curriculum_ref=None):
    """Exact installed vocabulary and authored task/curriculum evidence, not exam frequency.

    Distinguishes:
    1. direct_authored_task_occurrence (ordinal 2)
    2. topic_overlap (ordinal 1)
    3. curriculum_usefulness (ordinal 1, when pinned curriculum_ref matches)
    4. verified_empirical_frequency (unavailable on current corpus; ielts_frequency=None)
    5. unknown (ordinal 0)
    """
    refs = (item_ref, task_ref) if curriculum_ref is None else (item_ref, task_ref, curriculum_ref)
    for ref in refs:
        if ref.get("repository")!=repository or ref.get("commit")!=commit or not re.fullmatch("[0-9a-f]{40}",commit):
            raise ValueError("IMPORTANCE_REF_MISMATCH")
    if not re.fullmatch(r"knowledge/vocabulary/topics/[a-z]+(?:_[a-z]+)*\.json",item_ref["path"]):
        raise ValueError("IMPORTANCE_SOURCE_SCOPE")
    expected_skill=AUTHORIZED_TASKS.get(task_ref["path"])
    if expected_skill is None:
        raise ValueError("IMPORTANCE_SOURCE_SCOPE")
    bank=read(item_ref)
    matches=[x for x in bank["items"] if x["item_id"]==item_ref["source_id"]]
    if len(matches)!=1:
        raise ValueError("IMPORTANCE_ITEM_MISMATCH")
    item=matches[0]
    task=read(task_ref)
    if (task.get("publication_permission")!="authorized_original"
            or bank.get("authorization")!="authorized_original"
            or task.get("skill")!=expected_skill
            or task_ref["path"].rsplit("/",1)[-1]!=task_ref["source_id"]+".json"):
        raise ValueError("IMPORTANCE_TASK_MISMATCH")
    if expected_skill=="writing":
        if task.get("task_id")!=task_ref["source_id"]:
            raise ValueError("IMPORTANCE_TASK_MISMATCH")
        fields=(("prompt",task["prompt"]),("evaluation_criteria"," ".join(task.get("evaluation_criteria",[]))))
        task_topics=task.get("target_vocabulary_topics",[])
    elif expected_skill=="speaking":
        if task.get("speaking_set_id")!=task_ref["source_id"]:
            raise ValueError("IMPORTANCE_TASK_MISMATCH")
        p1=" ".join(task.get("part_1",{}).get("questions",[]))
        p2=" ".join([task.get("part_2",{}).get("cue_card_title",""), *task.get("part_2",{}).get("prompts",[])])
        p3=" ".join(task.get("part_3",{}).get("questions",[]))
        fields=(("part_1",p1),("part_2",p2),("part_3",p3))
        task_topics=task.get("target_vocabulary_topics",[])
    else:
        if task.get("passage_id")!=task_ref["source_id"]:
            raise ValueError("IMPORTANCE_TASK_MISMATCH")
        body=" ".join(p.get("text","") for p in task.get("paragraphs",[]))
        fields=(("title",task.get("title","")),("paragraphs",body))
        task_topics=task.get("topics",[])
    expr=item["expression"]
    key=lexical_key(expr,item["pos"],item["sense_key"])
    pattern=r"(?<!\w)"+re.escape(expr)+r"(?!\w)"
    hits=[field for field,content in fields if re.search(pattern,content,re.IGNORECASE)]
    related=bool(set(item.get("topics",[])) & set(task_topics))
    curriculum_useful=False
    if curriculum_ref is not None:
        if curriculum_ref.get("path")!="curriculum/tracks.json":
            raise ValueError("IMPORTANCE_SOURCE_SCOPE")
        tracks_doc=read(curriculum_ref)
        track=tracks_doc.get("tracks",{}).get(curriculum_ref.get("source_id"))
        if not isinstance(track,dict):
            raise ValueError("IMPORTANCE_TASK_MISMATCH")
        curriculum_useful=bool(item.get("topics")) and bool(track.get("units"))
    # Ordinals are advisory: explicit task occurrence > topic/curriculum usefulness > unknown.
    if hits:
        ordinal, category = 2, "direct_authored_task_occurrence"
    elif related:
        ordinal, category = 1, "topic_overlap"
    elif curriculum_useful:
        ordinal, category = 1, "curriculum_usefulness"
    else:
        ordinal, category = 0, "unknown"
    return {"canonical_key":key,"ordinal":ordinal,"evidence_category":category,
            "matched_fields":hits,"topic_overlap":related,"curriculum_usefulness":curriculum_useful,
            "basis":"authorized_authored_task_relevance","ielts_frequency":None,
            "empirical_frequency_status":"UNAVAILABLE_NO_VERIFIED_CORPUS",
            "item_ref":dict(item_ref),"task_ref":dict(task_ref)}


def rank_with_relevance(rows, sources, as_of, *, repository, commit, read, complete):
    """Recompute from source refs, never trust a caller-supplied ordinal."""
    if complete is not True:
        raise ValueError("INCOMPLETE_RANKING_SCOPE")
    output=[]
    for row in rows:
        key=row.get("canonical_key")
        refs=sources.get(key)
        ordinal=0
        if refs:
            evidence=relevance(*refs,repository=repository,commit=commit,read=read)
            if evidence["canonical_key"]!=key:
                raise ValueError("IMPORTANCE_ITEM_MISMATCH")
            ordinal=evidence["ordinal"]
        output.append({**row,"importance":ordinal})
    return sorted(output,key=lambda r:priority(r,as_of))
