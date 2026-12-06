"""Local synthetic size and retrieval benchmark for the file-based candidate."""

import argparse
import json
from datetime import UTC, datetime
from itertools import islice
from statistics import median, quantiles
from time import perf_counter
from uuid import UUID

from file_learning.analytics import current
from file_learning.indexes import Builder, Reader
from file_learning.records import canonical, digest
from file_learning.srs import blank, cycle_for, plus
from file_learning.storage import (
    MANIFEST,
    OVERVIEW,
    PROJECTIONS,
    init_files,
    maintain,
    process,
    record,
)

WORKLOADS = {
    "small": (100, 500, 2_000, 200, 30),
    "design": (5_000, 25_000, 100_000, 10_000, 1_500),
    "stress": (10_000, 50_000, 500_000, 50_000, 5_000),
}
DAY = "2026-12-02"
PHRASES = (
    "allocate resources", "balance competing priorities", "improve public transport",
    "develop practical skills", "consider the wider implications", "reduce household waste",
    "respond to growing demand", "acknowledge the limitations",
)


def fixture(vocabulary, collocations, history, errors, sessions):
    for i in range(vocabulary + collocations):
        kid = f"lex-{i:07d}"
        expression = PHRASES[i % len(PHRASES)]
        due = plus(DAY, i % 90 - 75)
        state = {
            **blank("lexical", kid), "level": 1 + i % 3, "stage": i % 6, "due": due,
            "expression": expression, "canonical_key": f"{expression}|phrase|study context {i}",
            "knowledge_kind": "vocabulary" if i < vocabulary else "collocation",
            "family_id": f"family-{i % 103}", "topics": [f"topic-{i % 43}"],
            "skills": ["writing"] if i % 7 == 0 else ["general"],
            "introduced_date": "2026-02-17", "review_count": 5 + i % 12,
            "verification": "productive" if i % 77 == 0 else None,
            "source_refs": [{"repository": "example/ielts-synthetic", "commit": "a" * 40,
                             "path": "knowledge/vocabulary/topics/academic_language.json",
                             "source_id": kid, "locator": expression}],
        }
        state["cycle"] = cycle_for(state, due, f"cycle-{i}")
        yield ("lexical", kid), state
    for i in range(max(1, errors // 10)):
        kid = f"err-{i:07d}"
        yield ("error", kid), {
            **blank("error", kid), "status": "practising" if i % 3 else "resolved",
            "classification": "subject-verb-agreement", "target": "agreement with a singular subject",
            "skill": "writing", "occurrence_count": 1 + i % 5, "recurrence_count": i % 3,
            "due": plus(DAY, i % 15 - 10),
        }


def historical_rows(rows, errors, sessions, identities):
    for i in range(rows + errors):
        error = i >= rows
        day = plus("2019-02-01", (i * 13) % 2800)
        question = PHRASES[i % len(PHRASES)]
        source = {"repository": "example/ielts-synthetic", "commit": "a" * 40,
                  "path": "knowledge/vocabulary/topics/academic_language.json",
                  "source_id": f"SYN-{i % 1000}", "locator": "independent practice"}
        evidence = {
            "answer": f"The local council should {question} during the next budget cycle.",
            "provenance": "tutor_semantic", "assistance": "none", "new_context": True,
            "rationale": "The response used the target in its intended context and completed the independent task.",
        }
        if error:
            evidence |= {
                "group_id": f"err-{i % max(1, errors // 10):07d}", "skill": "writing",
                "answer": "The quality of these materials depend on where they were prepared.",
                "correction": "The quality of these materials depends on where they were prepared.",
                "explanation": "The singular head noun quality takes a singular verb.",
                "classification": "subject-verb-agreement", "target": "singular subject agreement",
            }
        else:
            evidence |= {"knowledge_id": f"lex-{i % identities:07d}", "outcome": "productive",
                         "rubric_ref": source, "exercise_id": f"exercise-{i}", "exercise_kind": "production"}
        yield {
            "observation_id": f"observation-{i:09d}", "session_id": f"session-{i % sessions:05d}",
            "local_date": day, "observed_at": day + "T10:00:00Z", "utc_offset_seconds": 25200,
            "timezone": "Asia/Bangkok", "source_refs": [source], "payload": evidence,
            "policy_version": "file-learning-policy-v1", "schema_version": "file-learning-record-v1",
            "kind": "error_occurrence" if error else "lexical_assessment",
        }, {"path": f"progress/observations/{i // 100:012d}.jsonl", "line": i % 100}


def time_query(work, repeats=15):
    values = []
    for index in range(repeats):
        before = perf_counter()
        work(index)
        values.append((perf_counter() - before) * 1000)
    return {"p50_ms": round(median(values), 3), "p95_ms": round(quantiles(values, n=20, method="inclusive")[18], 3)}


class MutationStore:
    """Measure engine work against a populated synthetic snapshot in memory."""

    def __init__(self, files):
        self.files = files
        self.sha = "a" * 40
        self.last_write = {}
        self.receipts = {}
        self.parents = {}
        self.snapshots = {self.sha: files}

    def head(self):
        return self.sha

    def read(self, ref, path, *, optional=False):
        content = self.snapshots[ref]
        return content.get(path) if optional else content[path]

    def read_at_path(self, path, ref):
        return self.read(ref, path)

    def paths(self, ref, prefix):
        return sorted(path for path in self.snapshots[ref] if path.startswith(prefix))

    def publish(self, expected, files, title, *, rebuild=False, remove=()):
        if expected != self.sha or rebuild:
            raise ValueError("BENCHMARK_REQUIRES_INCREMENTAL_PUBLICATION")
        old = self.files
        self.sha = str(len(self.snapshots)).zfill(40)
        additions = {path: body for path, body in files.items() if old.get(path) != body}
        self.last_write = {
            "files_changed": len(additions) + len(remove),
            "added_or_replaced_bytes": sum(map(len, additions.values())),
        }
        self.files = {path: body for path, body in old.items() if path not in remove} | additions
        self.parents[self.sha] = expected
        self.snapshots[self.sha] = self.files
        self.receipts.update({path: self.sha for path in files if path.startswith("progress/receipts/")})
        return self.sha

    def receipt_commit(self, head, path):
        return self.receipts[path]

    def publication_parent(self, commit):
        return self.parents[commit]

    def read_assessment_source(self, source):
        raise ValueError("UNVERIFIED_SCORE_EVIDENCE")

    def verify_source(self, source):
        if source["repository"] != "example/ielts-synthetic":
            raise ValueError("INVALID_BENCHMARK_SOURCE")


def measure_mutations(builder, directories, states, history_length):
    iid, session, save, obs, exercise = (str(UUID(int=index)) for index in range(1, 6))
    files = builder.files | init_files(iid, "Asia/Bangkok", maintenance=True)
    manifest = json.loads(files[MANIFEST])
    manifest.update(indexes=directories, sequence=history_length, coverage="partial")
    overview = json.loads(files[OVERVIEW])
    overview["current"] = current(states, as_of=DAY, coverage="partial")
    overview["history"]["coverage"] = "partial"
    files |= {MANIFEST: canonical(manifest), OVERVIEW: canonical(overview), PROJECTIONS: b'{"version":2}'}
    store = MutationStore(files)

    def approved(operation, payload):
        payload = {"installation_id": iid, **payload}
        return {"operation": operation, "payload": payload, "approved_digest": digest(payload)}

    opened = datetime.fromisoformat(DAY + "T02:00:00+00:00")
    process(store, approved("start", {"session_id": session, "base_revision": 0, "purpose": "Synthetic practice"}),
            iid, opened)
    evidence = {
        "schema_version": "file-learning-record-v1", "policy_version": "file-learning-policy-v1",
        "observation_id": obs, "session_id": session, "kind": "lexical_assessment",
        "observed_at": DAY + "T02:00:03Z", "local_date": DAY, "timezone": "Asia/Bangkok",
        "utc_offset_seconds": 25200, "source_refs": states["lexical", "lex-0000000"]["source_refs"],
        "evidence_status": "observed",
        "payload": {"knowledge_id": "lex-0000000", "exercise_id": exercise, "exercise_kind": "production",
                    "provenance": "tutor_semantic", "submission": "answered", "assistance": "none",
                    "new_context": True, "outcome": "productive",
                    "rubric_ref": states["lexical", "lex-0000000"]["source_refs"][0],
                    "answer": "The council must allocate resources to bridge repairs this quarter.",
                    "rationale": "Accurate independent use in a transport funding example."},
    }
    request = approved("save", {"session_id": session, "base_revision": 1, "lock_generation": 1,
                                "save_id": save, "observations": [evidence], "checkpoint": "Review allocation"})
    now = datetime.fromisoformat(DAY + "T02:00:04+00:00")
    started = perf_counter()
    result = process(store, request, iid, now)
    measured = {"incremental_save": {"ms": round((perf_counter() - started) * 1000, 3), **store.last_write}}
    if result["status"] != "SAVED" or record(store, store.head(), MANIFEST)["sequence"] != history_length + 1:
        raise ValueError("MUTATION_BENCHMARK_SAVE_FAILED")
    started = perf_counter()
    result = maintain(store, iid, datetime(2026, 12, 4, 8, tzinfo=UTC))
    measured["maintenance"] = {"ms": round((perf_counter() - started) * 1000, 3),
                               "transitions": result.get("count", 0), **store.last_write}
    return measured


def run(workload, size, *, history_override=None, lexical_override=None):
    vocabulary, collocations, history, errors, sessions = WORKLOADS[workload]
    if history_override is not None:
        history = history_override
    if lexical_override is not None:
        vocabulary, collocations = lexical_override, 5 * lexical_override
    parameters = vocabulary, collocations, history, errors, sessions
    states = dict(fixture(*parameters))
    tally = {"history_bytes": 0}
    receipts = [
        {"save_id": f"save-{i:05d}", "path": f"progress/receipts/synthetic/save-{i:05d}.json",
         "approved_digest": "b" * 64, "observations": [
             f"observation-{j:09d}" for j in range(i, history + errors, sessions)
         ]}
        for i in range(sessions)
    ]

    def account():
        for row, position in historical_rows(history, errors, sessions, vocabulary + collocations):
            tally["history_bytes"] += len(canonical(row)) + 1
            yield row, position

    builder = Builder(size)
    start = perf_counter()
    directories = builder.build(states, account(), receipts)
    rebuild = (perf_counter() - start) * 1000
    reads = []
    commit = "a" * 40

    def fetch(path, pinned):
        if pinned != commit:
            raise ValueError("UNPINNED_BENCHMARK")
        data = builder.files[path]
        reads.append((path, len(data)))
        return data

    def reader():
        return Reader(fetch, commit=commit, directories=directories)

    def exact(i):
        return reader().exact("lexical", f"lex-{i * (vocabulary + collocations) // 15:07d}")

    def expression(i):
        expr = PHRASES[i % len(PHRASES)]
        return list(islice(reader().select("by_expression", [expr], [expr, chr(0x10FFFF)]), 10))

    def read_metrics(work):
        reads.clear()
        work()
        return {"calls": len(reads), "bytes": sum(size for _, size in reads)}

    cold_exact = time_query(exact)
    cold_expression = time_query(expression)
    warm = reader()
    warm.ranked(DAY, limit=10)
    exact_stats = read_metrics(lambda: exact(0))
    due_stats = read_metrics(lambda: reader().ranked(DAY, limit=10))
    sizes = [len(value) for value in builder.files.values()]
    return {
        "workload": workload, "vocabulary": vocabulary, "collocations": collocations,
        "review_history": history, "errors": errors, "sessions": sessions,
        "rows_per_page": size, "byte_cap": builder.bytes_per_page, "file_count": len(sizes),
        "derived_bytes": sum(sizes), "largest_page_bytes": max(sizes),
        "historical_ledger_bytes": tally["history_bytes"],
        "estimated_history_files": (history + errors + 99) // 100,
        "receipt_bytes": sum(len(canonical(row)) for row in receipts),
        "index_rebuild_ms": round(rebuild, 3),
        "exact_lookup": cold_exact, "expression_lookup": cold_expression,
        "compound_filter": time_query(lambda i: reader().matches(
            {"by_family": [[f"family-{i}"]], "by_level": [["lexical", "1"], ["lexical", "2"]]})),
        "due_cold": time_query(lambda _: reader().ranked(DAY, limit=10), repeats=5),
        "due_warm": time_query(lambda _: warm.ranked(DAY, limit=10), repeats=5),
        "exact_transfer": exact_stats, "due_transfer": due_stats,
        "mutations": measure_mutations(builder, directories, states, history + errors),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", choices=WORKLOADS, required=True)
    parser.add_argument("--page", type=int, required=True)
    parser.add_argument("--history", type=int)
    parser.add_argument("--vocabulary", type=int)
    args = parser.parse_args()
    print(json.dumps(run(args.workload, args.page, history_override=args.history,
                         lexical_override=args.vocabulary), indent=2))
