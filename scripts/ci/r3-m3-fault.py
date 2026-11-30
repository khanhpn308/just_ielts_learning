"""Isolate the final close identity predicate under privileged synthetic corruption."""
import os

import p03_http as lab
from p06_3_evidence import uid
from p06_5_challenge import ChallengeContext
from p06_5_submission import chunk, execute

MODE = os.environ["R3_MUTATION_MODE"]


def main():
    assert MODE in ("baseline", "m3")
    c = ChallengeContext()
    session = c.sessions[7]
    ref, chunks = c.plan(c.interaction(session))
    assert chunks is not None and len(chunks) == 1
    event = chunks[0]["document"]["events"][-1]
    assert event["event_type"] == "SESSION_CLOSED"
    target = f"learner_id='{c.owner}' and grant_id='{ref['manifest_id']}'"
    progress_target = f"learner_id='{c.owner}' and manifest_id='{ref['manifest_id']}'"
    session_target = f"learner_id='{c.owner}' and session_id='{session}'"
    before = execute(c.scope, "read", ref)
    assert before["code"] == "NEXT_CHUNK_REQUIRED" and before["committed_chunks"] == 0
    assert before["checkpoint"]["status"] == "active"
    assert before["pending_activities"] == [] and before["pending_observations"] == []
    old_id = lab.sql(f"select manifest->>'close_event_id' from ielts_p064_private.grants where {target}")
    assert old_id == event["event_id"]
    bad_id = uid()
    assert old_id != bad_id
    # Privileged disposable fixture, not a learner-accessible operation.
    change = f"jsonb_set(manifest, '{{close_event_id}}', to_jsonb('{bad_id}'::text))"
    new_digest = lab.sql(f"update ielts_p064_private.grants set manifest={change}, "
                         f"manifest_digest=ielts_p064_private.digest_v1({change}) "
                         f"where {target} returning manifest_digest;")
    assert len(new_digest) == 64 and new_digest != ref["manifest_digest"]
    fault_ref = ref | {"manifest_digest": new_digest}
    assert lab.sql(f"select (manifest->>'close_event_id'='{bad_id}' "
                   f"and confirmation->>'proposal_digest'='{ref['manifest_digest']}' "
                   f"and manifest->'batches'->0->>'digest'='{chunks[0]['digest']}') "
                   f"from ielts_p064_private.grants where {target}") == "t"
    ready = execute(c.scope, "read", fault_ref)
    assert ready["code"] == "NEXT_CHUNK_REQUIRED" and ready["committed_chunks"] == 0
    assert ready["checkpoint"] == before["checkpoint"]
    assert ready["pending_activities"] == [] and ready["pending_observations"] == []
    lab.check("M3 injected close identity mismatch reached executable next chunk", True)

    result = execute(c.scope, "execute", chunk(fault_ref, chunks, 0))
    status = lab.sql(f"select status from learner_private.study_sessions where {session_target}")
    progress = lab.sql(f"select count(*) from ielts_p065_private.progress where {progress_target}")
    close_count = lab.sql(f"select count(*) from learner_private.learning_events where {session_target} "
                          f"and event_id='{old_id}' and event_type='SESSION_CLOSED'")
    if MODE == "baseline":
        lab.check("M3 intact final guard rejected corrupted closure identity before commit",
                  result["status"] == "PENDING" and result["code"] == "FINAL_CLOSURE_INCOMPLETE"
                  and status == "active" and progress == close_count == "0")
    else:
        lab.check("M3 omitted final guard allowed incorrect closure identity to commit under injected fault",
                  result["status"] == "COMMITTED" and status == "closed" and progress == close_count == "1")

    clean_ref, clean_chunks = c.plan(c.interaction(c.sessions[8]))
    assert clean_chunks is not None and len(clean_chunks) == 1
    clean = execute(c.scope, "execute", chunk(clean_ref, clean_chunks, 0))
    lab.check("M3 clean closure remains executable", clean["status"] == "COMMITTED"
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{c.sessions[8]}'") == "closed")


if __name__ == "__main__":
    main()
