# FINAL_FORK_PERFORMANCE_REPORT — Public Template / Fork Architecture Verification

- **Date:** 2026-12-07 ICT
- **Runtime Candidate:** `fad5b658c53a165c3af3b8326d0d6c3b77490729`
- **Prior Baseline Reference:** [PERFORMANCE_BENCHMARK_REPORT.md](PERFORMANCE_BENCHMARK_REPORT.md) (private candidate `89307c8dfef88e3dce23ae503a6a754212ca3a6a` / hosted `a45d2c4d...`)
- **Methodology:** Reused prior unaffected 30k-item/100k-row engine benchmarks; measured all fork-affected local and live hosted GitHub Actions operations with nearest-rank `p50`/`p95` (`p99` omitted when `n < 20`). Proposed latency thresholds remain `PROPOSED_NOT_APPROVED`.

---

## 1. Local Fork-Affected Microbenchmarks (CPython 3.12, Linux x86_64)

| Operation | Samples | Cold (ms) | Mean (ms) | p50 (ms) | p95 (ms) | Max (ms) | Error Rate | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `validate_repository_metadata` (fork & parent ID check) | 500 | 0.0056 | 0.0012 | **0.0012** | **0.0014** | 0.0157 | 0% | `PASS` |
| `authorize_initialize` (schema + ZoneInfo + SHA-256) | 500 | 0.2313 | 0.0155 | **0.0138** | **0.0237** | 0.1005 | 0% | `PASS` |
| `initialize_fork` (fresh state build + manifest check) | 50 | 1.0027 | 0.6696 | **0.6518** | **0.8173** | 0.9263 | 0% | `PASS` |
| `routing.plan` (tracked, uninitialized -> `INITIALIZE_FORK`) | 500 | 0.1792 | 0.0051 | **0.0044** | **0.0053** | 0.0389 | 0% | `PASS` |
| `routing.plan` (tracked, initialized) | 500 | 0.0113 | 0.0050 | **0.0042** | **0.0050** | 0.0786 | 0% | `PASS` |

Local overhead introduced by public-fork validation and initialization logic is **< 1 ms** (`0.0012 ms` per repo check, `0.65 ms` per fresh state build).

---

## 2. Live Hosted Public GitHub Actions Latency Decomposition vs Prior Private Baseline

Measured directly on live public synthetic installations (`khanhpn308/ielts-public-syn-a` and `khanhpn308/ielts-public-syn-b`, Ubuntu 24.04 runners, `--require-hashes`):

| Operation | Environment | Samples | Trigger p50 (s) | Worker p50 / p95 (s) | E2E p50 / p95 (s) | Max E2E (s) | Error Rate | Delta vs Prior Private Baseline |
|---|---|---:|---:|---|---|---:|---:|---|
| **Repo metadata + parent verification** | Direct GitHub REST API | 5 | — | — | **1.698 / 2.980** | 2.980 | 0% | New fork check (1 REST call) |
| **Pre-init `due` (`NOT_INITIALIZED`)** | Hosted Actions (Inst A `#1`) | 1 | 3.0 | **0.505** / 0.505 | **14.0** / 14.0 | 14.0 | 0% | New pre-init fast fail-closed |
| **First-use `initialize` (atomic 2-branch)** | Hosted Actions (Inst A `#2`, B `#1`) | 2 | 2.0–3.0 | **5.021 / 8.167** | **16.0 / 23.0** | 23.0 | 0% | New one-time auto-bootstrap (zero CLI) |
| **Repeated `initialize` (`ALREADY_INITIALIZED`)** | Hosted Actions (Inst A `#3`) | 1 | 3.0 | **1.637** / 1.637 | **15.0** / 15.0 | 15.0 | 0% | New idempotent check |
| **Hosted Reads (`report`, `due`, `errors`)** | Hosted Actions (Inst A `#4,#8,#9`) | 3 | 3.0 | **1.471 / 1.741** | **13.0 / 13.0** | 13.0 | 0% | **-39% worker p50** (`2.41s->1.47s`), **-28% E2E p50** (`18s->13s`) |
| **Hosted Writes (`start`, `save`, `set_workload_default`)** | Hosted Actions (Inst A `#5,#7,#10`, B `#3,#4`) | 5 | 2.0–3.0 | **4.220 / 7.246** | **17.0 / 19.0** | 19.0 | 0% | **-25% worker p50** (`5.65s->4.22s`), **-23% E2E p50** (`22s->17s`) |
| **Comment Retry Replay Suppression** | Hosted Actions (Inst A `#7` comment) | 1 | — | — | **11.0** (wall) | 11.0 | 0% | Fast no-write skip |
| **Request-Branch Fallback (`branch_gate`+`branch_request`)** | Hosted Actions (Inst A `#10` push) | 1 | — | — | **28.0** (wall, 2 jobs) | 28.0 | 0% | Matches 2-job gate architecture |
| **Content Sync Preview (`sync_preview`)** | Hosted Actions (Inst A `#11`) | 1 | 2.0 | **3.041** / 3.041 | **15.0** / 15.0 | 15.0 | 0% | **3.4× faster worker** (`10.48s->3.04s`), **-44% E2E** (`27s->15s`) |
| **Content Sync Apply (`sync`)** | Hosted Actions (Inst A `#12`) | 1 | 3.0 | **5.576** / 5.576 | **17.0** / 17.0 | 17.0 | 0% | First full hosted content-write sync |
| **SE-07 Receipt Verification** | Direct GitHub REST API (Inst A `#7`, B `#4`) | 2 | — | — | **11.20 / 13.04** | 13.04 | 0% | Comparable (~10 REST calls, live network jitter) |
| **Fresh-Process Cross-Chat Recovery** | Direct GitHub REST API (Inst A) | 3 | — | — | **3.062 / 3.338** | 3.338 | 0% | Matches prior `3.36 s` |

---

## 3. Bottleneck Analysis & Optimizations Applied

1. **Zero Regression — Net Latency Improvement:** Excluding 175 MB of unapproved `library/private/**` from the clean public template reduced the repository checkout and `git/trees?recursive=1` payload from ~5,700 files to **155 files (~799 KB)**, speeding up hosted reads by **28–39%**, hosted writes by **23–25%**, and `sync_preview` by **3.4×** (`10.48 s -> 3.04 s`) with zero weakening of authorization, CAS, or receipt verification.
2. **Avoided Redundant Metadata Calls:** During ordinary `start`/`save`/`due`/`report` operations, `resolve_installation_id` reads `progress/manifest.json` from the already-fetched `learning-state` commit (zero extra `learning-content` fetch). Only `initialize` and `sync`/`sync_preview` cross-check `learning-content` and the template repository.
3. **Dominant Hosted Component (~75–85%):** GitHub Actions trigger delivery (`2–4 s`) and runner startup + `pip install --require-hashes` (`~9–11 s`) remain the primary E2E cost; Python worker execution is `0.5–7.2 s`.
4. **Remaining Limitations:** Target-size (30k items / 100k rows) performance relies on the reused local engine benchmark in `PERFORMANCE_BENCHMARK_REPORT.md`; live ChatGPT Connector/LLM latency is `UNAVAILABLE` in terminal tooling; numeric thresholds remain `PROPOSED_NOT_APPROVED`.
