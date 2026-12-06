# PERFORMANCE_BENCHMARK_REPORT — JUST IELTS (Local & Hosted Qualification)

- **Generated:** 2026-12-06T17:23+07:00
- **Development Repository:** `khanhpn308/just_ielts_learning` (`feat/file-based-persistence`)
  - **BEFORE Optimization Commit:** `dbaa1636f0061aa6f95296fbe7e9c2f5c987d086`
  - **AFTER Optimization Commit:** `89307c8dfef88e3dce23ae503a6a754212ca3a6a`
- **Hosted Synthetic Installation:** `khanhpn308/ielts-file-final-qualification` (`0ffbe7f4-31d3-43f2-949d-864ee072c5d4`)
  - **Hosted Runtime BEFORE:** `5f73f597de4fa163ebd630da2338f4b193660f25` (Issues #7–#20)
  - **Hosted Runtime AFTER:** `a45d2c4db1b5f7e4b70d416adbef4266aec3e534` (Issues #21–#23)
  - **Pinned `learning-state`:** `3f7b9556d2e03ea8e7226e0e753ed63351cf5bec` (Revision 7, Sequence 24, 49 state/index files)
- **Machine-Readable Outputs:** [benchmark_results.json](benchmark_results.json), [benchmark_results.csv](benchmark_results.csv)

---

## 1. Methodology, Environment & Threshold Governance (F01–F05)

- **Normative Performance Requirements (`QUALIFICATION.md` / `SPECIFICATION.md`):**
  - Design target dataset: **5,000 unique vocabulary + 25,000 unique collocations (30,000 lexical), 100,000 historical review rows, 10,000 errors, 1,500 sessions**.
  - Diagnostic stress reference (prior `SCALE.md`): 10k vocab / 50k collocations / 500k reviews.
  - **Approved Numeric Thresholds:** `QUALIFICATION.md` explicitly states *"Numeric latency budgets set after measured baseline, not guessed."* No numeric latency thresholds are pre-approved in frozen BR-001–147. All thresholds listed below are explicitly labeled **`PROPOSED_NOT_APPROVED`** pending owner sign-off.
- **Percentile Method:** Nearest-rank (`sorted[ceil(p/100 * n) - 1]`). `p99` is reported ONLY when `n >= 20` (marked `N/A` for smaller samples — never extrapolated from small `n`).
- **Execution Environments:**
  - **Local Engine Benchmark:** CPython `3.12.3` (`Unicode 15.0.0`), Linux x86_64 (WSL2), in-memory store, `page_size=500`, `byte_cap=131,072` (128 KiB), 1–2 warm-up iterations, single-threaded deterministic concurrency=1.
  - **Hosted Worker Benchmark:** GitHub Actions `ubuntu-24.04` (Python 3.12, `--require-hashes`), real GitHub REST/GraphQL API + Actions trigger/queue/worker execution on `khanhpn308/ielts-file-final-qualification`.
  - **Tutor Model Latency:** Actual ChatGPT Web LLM inference/tool-loop latency is **`UNAVAILABLE`** in this terminal environment and is NEVER conflated with Python worker or local timings.

---

## 2. Dataset Footprint & Storage Growth (F02 / F05)

| Dataset Profile | Lexical IDs | History + Errors | Sessions | Derived Files | Derived Bytes | Largest Page | Est. Ledger Bytes | Index Rebuild (After) | Peak Build RAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Small** | 600 (100v / 500c) | 2,200 | 30 | 560 | 1.96 MB | 130,970 B | 2.48 MB | 1.62 s | 7.1 MB |
| **Medium** | 6,000 (1k v / 5k c) | 27,500 | 300 | 1,142 | 20.69 MB | 130,982 B | 31.01 MB | 14.3 s | 76.5 MB |
| **Design (Target)** | 30,000 (5k v / 25k c) | 110,000 | 1,500 | 2,450 | 94.93 MB | 131,063 B | 124.07 MB | 62.1 s | 343.4 MB |

Every generated index and state page strictly respects the `131,072` B (128 KiB) page byte cap (`max = 131,063 B`).

---

## 3. Local Engine Benchmark — BEFORE vs AFTER Optimization (F03–F07)

| Dataset | Operation | Samples | Before p50 (ms) | After p50 (ms) | Speedup | Before p95 (ms) | After p95 (ms) | Max (After, ms) | Error Rate | Read Calls / Bytes | Proposed Threshold (`PROPOSED_NOT_APPROVED`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Small | `exact_lookup_cold` | 30 | 3.80 | **1.48** | **2.57×** | 6.68 | **1.75** | 2.02 | 0% | 3 / 41.9 KB | p95 ≤ 25 ms |
| Small | `exact_lookup_warm` | 30 | 0.28 | **0.06** | **4.49×** | 0.42 | **0.10** | 0.12 | 0% | 0 / 0 B | p95 ≤ 5 ms |
| Small | `due_ranked_cold` | 15 | 7.85 | **4.23** | **1.85×** | 8.49 | **4.56** | 4.56 | 0% | 3 / 146.1 KB | p95 ≤ 50 ms |
| Small | `incremental_save_same_day` | 5 | 62.27 | **41.03** | **1.52×** | 81.74 | **51.43** | 51.43 | 0% | write 411.5 KB | p95 ≤ 250 ms |
| Small | `incremental_save_date_rollover` | 5 | 182.33 | **52.04** | **3.50×** | 253.26 | **53.87** | 53.87 | 0% | write 277.3 KB | p95 ≤ 300 ms |
| Small | `maintenance_batch_12` | 5 | 187.41 | **46.30** | **4.05×** | 218.35 | **47.38** | 47.38 | 0% | write 443.3 KB | p95 ≤ 300 ms |
| Medium | `exact_lookup_cold` | 30 | 4.05 | **1.73** | **2.34×** | 4.76 | **1.91** | 2.18 | 0% | 3 / 156.6 KB | p95 ≤ 25 ms |
| Medium | `due_ranked_cold` | 15 | 66.64 | **32.80** | **2.03×** | 109.57 | **69.90** | 69.90 | 0% | 12 / 1.29 MB | p95 ≤ 150 ms |
| Medium | `incremental_save_same_day` | 5 | 88.45 | **65.93** | **1.34×** | 120.34 | **68.75** | 68.75 | 0% | write 737.8 KB | p95 ≤ 250 ms |
| Medium | `incremental_save_date_rollover` | 5 | 1,638.12 | **232.54** | **7.04×** | 1,643.49 | **261.25** | 261.25 | 0% | write 604.2 KB | p95 ≤ 500 ms |
| Medium | `maintenance_batch_12` | 5 | 1,659.28 | **243.88** | **6.80×** | 1,754.24 | **283.90** | 283.90 | 0% | write 1.54 MB | p95 ≤ 500 ms |
| **Design (30k)** | `exact_lookup_cold` | 30 | 6.26 | **3.35** | **1.87×** | 7.38 | **3.56** | 3.74 | 0% | 4 / 279.4 KB | p95 ≤ 25 ms |
| **Design (30k)** | `exact_lookup_warm` | 30 | 5.66 | **2.66** | **2.13×** | 6.31 | **3.59** | 3.63 | 0% | 0 / 0 B | p95 ≤ 10 ms |
| **Design (30k)** | `expression_lookup` | 30 | 1.85 | **1.13** | **1.63×** | 2.56 | **1.20** | 1.38 | 0% | bounded | p95 ≤ 15 ms |
| **Design (30k)** | `compound_filter` | 20 | 42.70 | **29.71** | **1.44×** | 163.97 | **138.57** | 145.6 | 0% | bounded | p95 ≤ 250 ms |
| **Design (30k)** | `due_ranked_cold` | 8 | 405.57 | **273.14** | **1.48×** | 531.73 | **393.40** | 393.40 | 0% | 54 / 6.24 MB | p95 ≤ 500 ms |
| **Design (30k)** | `due_ranked_warm` | 8 | 127.58 | **44.06** | **2.90×** | 221.41 | **145.01** | 145.01 | 0% | 0 / 0 B | p95 ≤ 200 ms |
| **Design (30k)** | `due_topic_cold` | 8 | 311.46 | **235.69** | **1.32×** | 469.26 | **364.03** | 364.03 | 0% | 54 / 6.24 MB | p95 ≤ 500 ms |
| **Design (30k)** | `error_groups_list` | 20 | 1.01 | **0.52** | **1.93×** | 1.32 | **0.57** | 0.62 | 0% | 2 / 47.1 KB | p95 ≤ 10 ms |
| **Design (30k)** | `incremental_save_same_day` | 3 | 102.31 | **88.79** | **1.15×** | 201.99 | **89.04** | 89.04 | 0% | write 1.09 MB | p95 ≤ 300 ms |
| **Design (30k)** | `incremental_save_date_rollover` | 3 | 9,713.53 | **1,192.53** | **8.15×** | 20,962.92 | **1,432.62** | 1,432.62 | 0% | write 1.09 MB | p95 ≤ 2,000 ms |
| **Design (30k)** | `maintenance_batch_12` | 3 | 9,257.09 | **1,231.15** | **7.52×** | 9,382.92 | **1,352.59** | 1,352.59 | 0% | write 3.53 MB | p95 ≤ 2,000 ms |
| **40-Session Ledger** | `report_all_with_scores` (440 rows) | 10 | 401.02 | **371.55** | **1.08×** | 412.35 | **388.57** | 388.57 | 0% | full ledger | p95 ≤ 1,000 ms |

### Real Git Object Read Microbenchmark (49 Files in `ielts-file-final-qualification@3f7b9556...`)
- `git show` per-file subprocess (`BEFORE`): **98.10 ms**
- `git cat-file --batch` persistent subprocess (`AFTER`): **11.86 ms** (**8.27× speedup**)

---

## 4. Hosted GitHub Actions Latency Decomposition (F04 — Real Native Execution)

Measured directly on private `khanhpn308/ielts-file-final-qualification` (populated state `rev 0→7, seq 0→24`):

| Operation Group | Phase | Samples | Trigger p50 / p95 (s) | Queue (s) | Worker Elapsed p50 / p95 (s) | End-to-End p50 / p95 (s) | Max E2E (s) | Error Rate | Proposed E2E Budget (`PROPOSED_NOT_APPROVED`) |
|---|---|---:|---|---|---|---|---:|---:|---|
| **5-File Startup Read (REST Raw)** | Live | 1 | — | — | — | **4.07 s** (5 calls, 1,461 B) | 4.07 | 0% | ≤ 8 s |
| **Fresh-Process Recovery (Git + API)** | Live | 1 | — | — | — | **3.36 s** | 3.36 | 0% | ≤ 8 s |
| **SE-07 Authoritative Receipt Verify** | Live | 3 | — | — | — | **6.62 s** / 6.70 s | 6.70 | 0% | ≤ 12 s |
| **Hosted Writes (`start`, `save`, `close_empty`, `set_workload_default`)** | BEFORE (`5f73f597`) | 8 | 3.0 / 3.0 | 3.0–4.0 | 5.65 / 12.27 | **22.0 / 31.25** | 31.25 | 0% | p50 ≤ 30 s, p95 ≤ 60 s |
| **Hosted Reads (`due`, `errors`, `report`)** | BEFORE (`5f73f597`) | 5 | 3.0 / 4.0 | 3.0 | 3.30 / 3.95 | **26.0 / 27.0** | 27.0 | 0% | p50 ≤ 25 s, p95 ≤ 45 s |
| **Hosted Reads (`due`, `errors`, `report`)** | **AFTER (`a45d2c4d`)** | 3 | 2.0 / 3.0 | 2.0–3.0 | **2.41 / 2.48** (**-27% p50, -31% mean**) | **18.0 / 20.0** (**-31% p50**) | 20.0 | 0% | p50 ≤ 25 s, p95 ≤ 45 s |
| **Hosted `sync_preview`** | BEFORE (`5f73f597`) | 1 | 2.0 | 3.0 | 10.48 | **27.0** | 27.0 | 0% | ≤ 45 s |

### Latency Breakdown Insights (F06)
1. **Dominant Hosted E2E Cost (~85%):** GitHub Actions trigger delivery (~2–4 s) + runner VM allocation/checkout/`pip install` (~12–16 s) dominates total E2E latency (~17–31 s), whereas Python worker execution is only **2.17–2.48 s** for reads and **4.1–12.3 s** for writes (and duplicate publication count = **0**).
2. **Resolved Engine Bottlenecks:**
   - `_overview_deltas()` date-rollover bottleneck cut from **9.71 s → 1.19 s (8.15×)** and profiled call count cut **66.6×** (76.9M → 1.15M calls).
   - `priority()` exact rational caching cut sort key computation **7.9×** (254 ms → 32 ms).
   - `parse_object()` conditional surrogate check + `Reader._entry` cached metadata + `bisect_left` walk improved cold/warm index lookups **1.5–4.5×**.
   - `git cat-file --batch` reduced local Git object reads **8.27×** and lowered live hosted read worker runtime **20–45%**.
3. **Remaining Residual Bottlenecks & Limitations:**
   - **JSON `unique_keys` hook in `records.py`:** Now accounts for ~60% of cold 6.24 MB page-parse CPU (`json.loads(..., object_pairs_hook=unique_keys)`). Retained intentionally to enforce duplicate-JSON-key rejection security invariant (never traded off).
   - **`_report()` full-ledger scan:** `_report()` reads and replays all ledger rows for historical period aggregation (`372 ms` at 440 rows). Comfortable for personal pilot volumes (hundreds–low thousands of rows), but will grow linearly toward multi-second latency near 100k historical rows; incremental daily analytics snapshots would be needed before multi-year 100k-row target scale.
   - **Hosted Target-Size (30k/100k) Real-API Benchmark:** Target-size measurements remain local in-memory (plus prior FA06 F08 runner benchmark `46933173521`); live hosted GitHub API measurements were executed on small populated state (`rev 7, seq 24`).
   - **ChatGPT Web Connector & Model Latency:** Not measurable in this terminal environment (`UNAVAILABLE`).
