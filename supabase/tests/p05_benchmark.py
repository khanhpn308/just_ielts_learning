"""Benchmark the authorized P05 RPC over HTTP and through PostgreSQL EXPLAIN."""
import base64
import json
import math
import re
import statistics
import subprocess
import time
from urllib.request import Request

import p03_http as lab
from p05_http import API, RETRIEVAL_URL, document, query

SAMPLES = 40
WARMUP = 5
COLD_SAMPLES = 20


def http(token, doc):
    request = Request(RETRIEVAL_URL + "/rpc/retrieve_v1", json.dumps({"request": doc}).encode(), {
        "Authorization": "Bearer " + token, "Content-Type": "application/json", "Content-Profile": API,
    })
    start = time.perf_counter()
    with lab.opener.open(request, timeout=8) as response:
        payload = response.read(65537)
    elapsed = 1000 * (time.perf_counter() - start)
    result = json.loads(payload)
    assert result["status"] == "OK" and 0 < len(payload) <= result["byte_budget"]
    return elapsed, len(payload), result


def metrics(values):
    return [round(statistics.median(values), 3),
            round(sorted(values)[math.ceil(len(values) * .95) - 1], 3), round(max(values), 3)]


def claims_of(token):
    payload = token.split(".")[1]
    return base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)).decode()


def run_explain(token, doc, repeat, nested=False, warmup=0):
    command = lab.psql.copy()
    prefix = ""
    if nested:
        command[command.index("-U") + 1] = "supabase_admin"
        prefix = """
          load 'auto_explain';
          set auto_explain.log_min_duration = '0ms';
          set auto_explain.log_analyze = on;
          set auto_explain.log_buffers = on;
          set auto_explain.log_timing = off;
          set auto_explain.log_nested_statements = on;
          set auto_explain.log_level = 'notice';
          set auto_explain.log_parameter_max_length = 0;
        """
    sql = f"""{prefix}
      begin read only;
      set local role authenticated;
      set local request.jwt.claims = {lab.sql_value(claims_of(token))};
    """
    statement = ("explain (analyze,buffers,timing off) select "
                 f"{API}.retrieve_v1({lab.sql_value(json.dumps(doc))}::json);\n")
    measured = subprocess.run(command, input=sql + statement * (repeat + warmup) + "rollback;", text=True,
                              capture_output=True, check=True, timeout=100)
    runs = [float(t) for t in re.findall(r"^Execution Time: ([0-9.]+) ms", measured.stdout, re.MULTILINE)]
    assert len(runs) == repeat + warmup
    return runs[warmup:], measured.stderr if nested else ""


def print_plan(label, plan, owner):
    # Emit the nested plan nodes and actual rows/buffers without SQL parameter or claim text.
    print("PLAN", label, flush=True)
    for line in plan.splitlines():
        if re.match(r"^(Seq Scan|Index|Bitmap|Nested Loop|Gather|Sort|Limit|Aggregate|Group|Hash|Merge|Function Scan|Subquery Scan|Result|WindowAgg)\b", line) or re.match(
            r"^\s+(->\s|Buffers:|Index Cond:|Recheck Cond:|Rows Removed by Filter:|Heap Fetches:|Sort Method:|Filter:)", line
        ):
            safe = line.replace(owner, "<owner>")
            print(safe)
    print("END PLAN", flush=True)


def cold_sample(token, doc):
    # Evict only the learner relations and indexes in the disposable instance.
    # The data directory remains on tmpfs, so this measures shared buffers only.
    command = lab.psql.copy()
    command[command.index("-U") + 1] = "supabase_admin"
    relations = """select b.bufferid from extensions.pg_buffercache b
      where b.reldatabase = (select oid from pg_database where datname=current_database())
      and b.relfilenode in (select pg_relation_filenode(c.oid) from pg_class c
        join pg_namespace n on n.oid=c.relnamespace where n.nspname='learner_private')"""
    statement = f"""
      select count(*) filter (where evicted), count(*) from (
        select extensions.pg_buffercache_evict(bufferid) evicted from ({relations}) cached
      ) removed;
      select count(*) from ({relations}) remaining;
      begin read only;
      set local role authenticated;
      set local request.jwt.claims={lab.sql_value(claims_of(token))};
      explain (analyze,buffers,timing off) select {API}.retrieve_v1({lab.sql_value(json.dumps(doc))}::json);
      rollback;
    """
    result = subprocess.run(command, input=statement, text=True,
                            capture_output=True, check=True, timeout=30).stdout
    eviction, remaining, *_ = result.splitlines()
    successful, resident = map(int, eviction.split("|"))
    # Access from this connection can reload system catalogs, so measure only learner relations.
    shared_reads = [int(n) for n in re.findall(r"^  Buffers: shared [^\n]*?read=(\d+)", result, re.MULTILINE)]
    elapsed = float(re.search(r"^Execution Time: ([0-9.]+) ms", result, re.MULTILINE).group(1))
    assert successful == resident and remaining == "0" and shared_reads
    return elapsed, successful, shared_reads[0]


def main():
    token, owner = lab.token_for("A")
    other_token, _ = lab.token_for("B")
    due = {"as_of": "2024-10-15"}
    summary = {"from": "2024-03-01", "to": "2024-04-01", "grain": "month"}
    recurring = {"from": "2024-03-01", "to": "2024-04-01", "skill": "reading"}
    scope = {"from": "2024-03-01", "to": "2024-04-01"}
    later = query(token, "get_due_reviews", due)["next_cursor"]
    attempts = query(token, "get_attempt_history", {"skill": "reading", **scope}, limit=10)["next_cursor"]
    session = lab.sql("select md5('p05/scale/session/400')::uuid")
    cases = {
        "due_first": document("get_due_reviews", due),
        "due_later": document("get_due_reviews", due, cursor=later),
        "recent_vocabulary": document("get_recent_vocabulary", scope, limit=25),
        "exact_session": document("get_recent_vocabulary", {"session_id": session}, limit=25),
        "frequently_forgotten": document("get_frequently_forgotten_items", scope, limit=25),
        "recurring_errors": document("get_recurring_errors", recurring, limit=25),
        "monthly_summary": document("get_progress_summary", summary),
        "practice_later": document("get_attempt_history", {"skill": "reading", **scope}, limit=10, cursor=attempts),
    }

    assert later and attempts
    for label, doc in cases.items():
        for _ in range(WARMUP):
            http(token, doc)
        samples = [http(token, doc) for _ in range(SAMPLES)]
        sample_result = samples[0][2]
        assert sample_result["returned_count"] > 0 and all(r == sample_result for _, _, r in samples)
        db, _ = run_explain(token, doc, SAMPLES, warmup=WARMUP)
        _, plan = run_explain(token, doc, 1, nested=True)
        assert plan
        print("BENCH", label, json.dumps({
            "samples": SAMPLES, "warmup": WARMUP, "db_ms": metrics(db),
            "http_ms": metrics([x[0] for x in samples]), "response_bytes": sorted({x[1] for x in samples}),
            "records": sample_result["returned_count"], "matching": sample_result["total_matching"],
        }), flush=True)
        print_plan(label, plan, owner)

    for label in ("due_first", "monthly_summary"):
        samples = [cold_sample(token, cases[label]) for _ in range(COLD_SAMPLES)]
        print("COLD", label, json.dumps({"samples": COLD_SAMPLES, "db_ms": metrics([x[0] for x in samples]),
              "evicted_blocks": [min(x[1] for x in samples), max(x[1] for x in samples)],
              "shared_read_blocks": [min(x[2] for x in samples), max(x[2] for x in samples)]}), flush=True)

    shared = {"entry_keys": ["scale word 0|verb|s0"]}
    first_owner = query(token, "get_item_state", shared)
    second_owner = query(other_token, "get_item_state", shared)
    lab.check("P05 representative learners share local IDs without crossing rows",
              first_owner["records"][0]["found"] and second_owner["records"][0]["found"]
              and first_owner["records"][0]["srs"]["level"] != second_owner["records"][0]["srs"]["level"]
              and first_owner["revision"] != second_owner["revision"]
              and query(other_token, "get_recent_vocabulary", {"session_id": session})["total_matching"] == 0)
    long_page = document("get_error_history", scope, limit=100, large_page=True)
    _, size, clipped = http(token, long_page)
    _, _, next_page = http(token, long_page | {"cursor": clipped["next_cursor"]})
    lab.check("P05 clips a real large page at the byte budget and resumes without discarding rows",
              0 < len(clipped["records"]) < 100 and size <= clipped["byte_budget"] and clipped["has_more"]
              and not ({r["error_id"] for r in clipped["records"]} & {r["error_id"] for r in next_page["records"]}))
    print("BYTE CAP", size, clipped["returned_count"], next_page["returned_count"])

    print("STORAGE database_bytes", lab.sql("select pg_database_size(current_database())"))
    print("STORAGE relations (schema, relation, heap_and_toast_bytes, index_bytes, total_bytes)")
    print(lab.sql("""
      select n.nspname,c.relname,pg_table_size(c.oid),pg_indexes_size(c.oid),pg_total_relation_size(c.oid)
      from pg_class c join pg_namespace n on n.oid=c.relnamespace
      where c.relkind='r' and n.nspname in ('learner_private','ielts_p03_private','ielts_p04_private','ielts_p05_private')
      order by pg_total_relation_size(c.oid) desc,c.relname;
    """))
    print("STORAGE individual indexes (schema, index, bytes)")
    print(lab.sql("""
      select schemaname,indexrelname,pg_relation_size(indexrelid) from pg_stat_user_indexes
      where schemaname in ('learner_private','ielts_p03_private','ielts_p04_private','ielts_p05_private')
      order by pg_relation_size(indexrelid) desc,indexrelname;
    """))


if __name__ == "__main__":
    main()
