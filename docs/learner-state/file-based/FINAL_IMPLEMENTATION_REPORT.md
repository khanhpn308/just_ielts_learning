# FINAL_IMPLEMENTATION_REPORT — JUST IELTS (File-Based Persistence)

- **Generated:** 2026-12-06T17:18+07:00
- **Development Repository:** `khanhpn308/just_ielts_learning`
- **Branch:** `feat/file-based-persistence`
- **Baseline Pre-Phase-B Commit:** `ca8cde8719125d3694b76fed71e34d29de4bba5c`
- **Phase B+C Implementation Commit:** `dbaa1636f0061aa6f95296fbe7e9c2f5c987d086` (CI run `47635894182`, `SUCCESS`)
- **Phase F Optimized Runtime Candidate Commit:** `89307c8dfef88e3dce23ae503a6a754212ca3a6a` (CI run `47637601619`, `SUCCESS`)
- **Synced Synthetic Runtime (`khanhpn308/ielts-file-final-qualification`, `main`):** `a45d2c4db1b5f7e4b70d416adbef4266aec3e534` (byte-identical `agent-runtime/` and `file_learning/`)
- **Protected `main` (`just_ielts_learning`):** `185a986e9e32a0f418fba2cec89d9c809d511f5a` (untouched)

---

## 1. Defects Remediated (Phase B02)

| Defect ID | File(s) | Root Cause | Minimal Fix Applied | Verification Evidence |
|---|---|---|---|---|
| **DEF-01** (BR-038/048) | `file_learning/srs.py` | `assess_lexical()` evaluated `state["stage"] == 5` *after* raising `state["level"] = max(old_level, strength)`, allowing an `L2@stage5 → L3@stage5` productive assessment to count as Mastered-entry check #1, violating BR-038 & `SRS_ALGORITHM.md` rule 6 ("reaching stage5/L3 is not one of two additional checks"). | Added `old_level == 3` guard to Mastered-entry streak check (`file_learning/srs.py:137`). | `test_final_srs_and_analytics.py::test_BR028_..._lexical_full_lifecycle` + all 23 frozen vectors in `test_srs.py`. |
| **DEF-02** (SRS safety) | `file_learning/srs.py`, `file_learning/test_f11_adaptive.py` | `assess_error()` used an unguarded `else:` branch that silently treated any unknown outcome string (including typo `"independent_repair"` in `test_f11_adaptive.py`) as `"independent_correct"`. | Added explicit allowlist check raising `ValueError("INVALID_ERROR_OUTCOME")` for invalid outcomes; corrected typo in `test_f11_adaptive.py` to schema-canonical `"independent_correct"`. | `test_final_srs_and_analytics.py::test_BR059_to_BR082_...` + `test_f11_adaptive.py`. |
| **DEF-03** (Benchmark tooling) | `file_learning/benchmark.py` | `MutationStore` lacked `publication_parent()` and `read_assessment_source()` after FA05-D01 receipt verification update, crashing `python3 -m file_learning.benchmark` with `AttributeError`. | Tracked `self.parents` in `MutationStore.publish()` and added `publication_parent()` and `read_assessment_source()`. | `python3 -m file_learning.benchmark --workload small --page 500` + full BEFORE/AFTER benchmark runs. |

---

## 2. Requirements Completed (Phase B01)

### 2.1. BR-105 — Minimal Authorized Workload Default Persistence
- **Schema (`file_learning/schemas/v1/state-metadata.schema.json`):** Added optional backward-compatible property `"default_session_minutes": {"type": ["integer", "null"], "minimum": 1, "maximum": 480}` to `$defs/profile`. Existing installations without this key (including F10/F11 snapshots) remain 100% schema-valid with zero migration.
- **Engine (`file_learning/storage.py`, `file_learning/transport.py`):**
  - Added authorized operation `set_workload_default` requiring `installation_id`, `base_revision`, `default_session_minutes` (int `1..480` or `null`), and exact canonical SHA-256 `approved_digest`.
  - Implemented `_set_workload_default()`: enforces `base_revision == manifest["revision"]` (`STALE_REVISION`), updates `progress/profile.json`, increments `manifest["revision"]`, preserves `sequence`, `ledger`, `active-session`, `checkpoint`, `indexes`, and `overview`, publishes atomically via GraphQL CAS, verifies exact readback (`PUBLICATION_UNCERTAIN` on mismatch), and returns `{"status": "PROFILE_UPDATED", "commit", "revision", "default_session_minutes"}`.
  - Added `set_workload_default` to `transport.RECOVERABLE` and `PROFILE_UPDATED` to `transport.SUCCESS`.
- **Advisory helper (`file_learning/workload.py`):** Added `persisted_default_minutes(profile)` and optional `installation_id` / `base_revision` parameters on `session_workload()` that produce the exact `set_workload_default` `authorized_request` ONLY when `change_default=True`, while session-only adjustments strictly preserve `profile.json` and return `authorized_request=None, persisted=False`.
- **Runtime contracts (`agent-runtime/contracts/study.md`, `agent-runtime/contracts/requests.md`):** Updated ST-09 and request contract table to bind permanent default changes to `set_workload_default` with explicit learner approval.
- **Verification:** Unit/negative tests in `test_final_integration_security_invariants.py` + Hosted native comment-retry write Issue #10 (`run 47636403428`, commit `d9eeb7cddec441d318e2f17e6048c1af71bf5a6e`, `default_session_minutes: 25`) + fresh-process cross-chat recovery (`3f7b9556...`).

### 2.2. BR-085 — Evidence-Based Vocabulary Relevance (5-Category Provenance)
- **Implementation (`file_learning/q02_progress.py`):** Extended `relevance()` to verify pinned `authorized_original` Speaking (`SP-AUTH-001.json`) and Reading (`PASSAGE-AUTH-RD01.json`) tasks alongside Writing (`WR-AUTH-T1-001.json`, `WR-AUTH-T2-001.json`), plus optional pinned `curriculum_ref` (`curriculum/tracks.json`).
- **Explicit 5-category distinction:** Returns `evidence_category` ∈ `{direct_authored_task_occurrence (ordinal 2), topic_overlap (ordinal 1), curriculum_usefulness (ordinal 1), unknown (ordinal 0)}`, while explicitly keeping `ielts_frequency: None` and `empirical_frequency_status: "UNAVAILABLE_NO_VERIFIED_CORPUS"`.
- **Limitation preserved:** Empirical real-IELTS exam frequency is NOT inferred or fabricated; BR-085 remains honestly `PASS_SCOPED`.

### 2.3. BR-118 — Longitudinal Analytics Grammar Trends & Snapshot Provenance
- **Implementation (`file_learning/q02_progress.py`):** Added `grammar_independent_use`, `error_independent_success`, their period deltas (`grammar_independent_use_rate`, `error_independent_success_rate`, preserving `null` when either denominator is zero), and explicit `snapshot_provenance` (`commit`, `as_of`, `snapshot_date`) on historical `backlog` snapshots inside `trends()`.
- **Verification:** Unit tests in `test_final_srs_and_analytics.py` + isolated real-GitHub multi-week longitudinal fixture `qualification/d04-longitudinal-20261206` (`cdd95ecd...` vs `b984d3a3...`).

### 2.4. BR-104, BR-117, BR-125 — Persisted Acceptance
- No schema changes required; verified directly on hosted `ielts-file-final-qualification` via authorized native save + SE-07 receipt verification + populated hosted `report` + fresh-process cross-chat recovery (see `FINAL_E2E_ACCEPTANCE_REPORT.md`).

---

## 3. Evidence-Driven Performance Optimizations (Phase F07)

All 7 optimizations were motivated by `cProfile` measurements on `bench_before.json` (`dbaa1636...`) and verified without compromising validation, security, CAS atomicity, or receipt verification:

| # | Location | Optimization | Integrity Preserved | Measured Impact (Design 30k) |
|---|---|---|---|---|
| 1 | `file_learning/storage.py:_overview_deltas` | Walk each unique state bucket ref once (`O(N)`) instead of 31,001 `indexes.exact()` lookups (`O(N log N)`). | Verifies every `by_id` key, domain/ID match, and SHA-256 verified state page. | Date-rollover save p50: **9,713.5 ms → 1,192.5 ms (8.15×)**; maintenance batch p50: **9,257.1 ms → 1,231.2 ms (7.52×)**. |
| 2 | `file_learning/indexes.py:Reader._entry` | Cache verified `(leaf, rows, keys, sha, first, last, count)` once per content-addressed page; O(1) ref checks on cache hits. | Still fails closed with `INDEX_RANGE_INTEGRITY` on any tampered `sha256`/`first`/`last`/`count` (explicitly unit-tested). | Eliminated 100,370 redundant page re-validations and 20.3M pairwise generator calls. |
| 3 | `file_learning/indexes.py:Reader.walk` | Binary search (`bisect_left`) on sorted leaf/internal keys with early termination when `key > upper`. | Exact identical yielded rows; monotonicity strictly verified at page load. | Exact lookup cold: **6.26 ms → 3.35 ms (1.87×)**; warm: **5.66 ms → 2.66 ms (2.13×)**. |
| 4 | `file_learning/indexes.py:priority` | `@lru_cache` for `_day_ord()` and `_neg_overdue_ratio()` using `Fraction(-overdue, interval)` directly (no `__neg__` double-allocation, `0` when `overdue == 0`). | 100% exact rational arithmetic; zero floating-point approximation. | `priority()` cumtime: **254 ms → 32 ms (7.9×)**; warm due p50: **127.6 ms → 44.1 ms (2.90×)**. |
| 5 | `file_learning/records.py:parse_object` | Run `canonical(value)` surrogate check only when raw UTF-8 bytes contain `\\ud` or `\\uD` escape sequences. | Valid UTF-8 decode already rejects raw surrogates; escaped unpaired surrogates still rejected (unit-tested). | Eliminated ~44% redundant serialization overhead on every JSON read. |
| 6 | `file_learning/storage.py:_report` | Single `aggregate()` pass with `include_scores=bool(limit)` instead of calling `aggregate()` twice on skill-filtered reports. | Exact identical report & paginated `score_page` output. | Reduced `realistic_report` (40 sessions) p50: **401.0 ms → 371.6 ms (1.08×)**. |
| 7 | `file_learning/github_worker.py:GitHub.read` | Persistent `git cat-file --batch` subprocess (restarted cleanly on new `git fetch`, closed on `__del__`) instead of spawning `git show` per file. | `validate_path()` enforced before query; strict `blob` + exact byte-length verification; fails closed on missing/non-blob. | 49 real files microbenchmark: **98.1 ms → 11.86 ms (8.27×)**. |

---

## 4. Test Suite Expansion & Regression Summary (Phase C)

- **Commands Executed:**
  - Standard CI command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s file_learning -v`
  - Full snapshot command: `F11_BASELINE_DIR=<readonly-f10-archive> PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s file_learning`
- **New Test Files Added:**
  - `file_learning/test_final_srs_and_analytics.py` (7 comprehensive test methods covering all 8 knowledge categories, full lexical/grammar/error intervals, Mastered entry & interruption, DEF-01/DEF-02, verification gate 3/5 & 4/5, linked grammar/error incremental parity, P1–P7 ranking, BR-085 across Writing/Speaking/Reading/curriculum, 6 analytics periods, duration provenance, BR-118 grammar trends).
  - `file_learning/test_final_integration_security_invariants.py` (8 comprehensive test methods covering BR-104 persisted unmet goals, BR-105 workload default persistence & isolation, BR-124/125 pre-approval summary editing, BR-131 index corruption → canonical rebuild, BR-135 controlled scoped erasure, C04 comprehensive negative rejections, C05 12-session deterministic property/invariant simulation, F07 optimization integrity checks).
- **Results on Candidate `89307c8dfef88e3dce23ae503a6a754212ca3a6a`:**
  - **Local (without `F11_BASELINE_DIR`):** 106 discovered, 106 executed, 105 PASS, 0 FAIL, 1 expected skip (`F10SnapshotTests` requires `F11_BASELINE_DIR`).
  - **Local (with read-only F10 archive `947c9a56...`):** 106 discovered, 106 executed, **106 PASS, 0 FAIL, 0 SKIP** (`F11_F10_BASELINE_READ_ONLY_PASS` and `F11_F10_ADAPTIVE_SAVE_RECOVERY_PASS`).
  - **GitHub Actions CI (`just_ielts_learning` run `47637601619`):** `SUCCESS` (105 PASS, 1 expected skip, 0 FAIL).

---

## 5. Remaining Scope & Limitations

- No general user-preference management subsystem was added; only minimal authorized `default_session_minutes` per BR-105.
- Listening audio remains `DEFERRED_OUT_OF_SCOPE` per owner scope decision (`FINAL_QUALIFICATION_SCOPE.md`).
- Live conversational ChatGPT Web model orchestration across all adaptive branches was not re-invoked in this terminal environment (only the previously recorded independent read-only ChatGPT smoke in `FINAL_QUALIFICATION_Q02.md` §13 plus deterministic route/adapter and hosted worker E2E exist).
- No production cutover (F12), no merge to `main`, no Supabase/Render/legacy MCP dependency introduced.
