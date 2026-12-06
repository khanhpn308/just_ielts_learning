# PRODUCTION_TEMPLATE_CLEANLINESS_REPORT — `khanhpn308/just-ielts-template` Candidate

- **Date:** 2026-12-07 ICT
- **Planned Canonical Production Template:** `khanhpn308/just-ielts-template` (confirmed **available** via `GET /repos/khanhpn308/just-ielts-template` -> HTTP 404; **not yet created** pending explicit owner GO)
- **Frozen Source Development Commit:** `fad5b658c53a165c3af3b8326d0d6c3b77490729` (`khanhpn308/just_ielts_learning` @ `feat/file-based-persistence`)
- **Release Tag Candidate:** `v1.0.0-public-fork-rc1`
- **Release Manifest:** [PRODUCTION_RELEASE_MANIFEST.json](PRODUCTION_RELEASE_MANIFEST.json)

---

## 1. Release Tree & History Audit

Assembled deterministically via `python -m file_learning.release_template --assemble-to <dir> --template-repo khanhpn308/just-ielts-template --source-commit fad5b658c53a165c3af3b8326d0d6c3b77490729 --release-tag v1.0.0-public-fork-rc1`:

| Audit Dimension | Result | Evidence |
|---|---|---|
| **Assembled File Count & Size** | `156` files (`155` allowlisted + `PRODUCTION_RELEASE_MANIFEST.json`), `799,732` B | Tree digest `9efacce1faf0034d41ede2505cd30f5f8c1d7b9aebf5d22f6fc8302c86f32ee4` |
| **Exposed Branches / Refs / History** | **Single branch `main`, single clean root commit (`05fd2103...`)** | Built from scratch (`git init -b main`); zero development/synthetic commit history imported; zero `learning-state` or `learning-content` branches |
| **Automated Tree Auditor (`--audit-dir`)** | **`clean: true`, `violations: []`** | Zero forbidden prefixes, zero forbidden files, zero secrets, zero personal markers |
| **Isolated Regression Inside Candidate** | **113 discovered: 112 PASS, 1 expected skip (`F10SnapshotTests`), 0 FAIL** | Executed inside isolated temp assembly directory |
| **Hosted Cleanliness CI Verification** | **`SUCCESS`** (3/3 pushes on disposable synthetic template) | Runs `47683591356`, `47683948631`, `47685345352` (`Template cleanliness and contract verification`) |

---

## 2. Mandatory Exclusions Verification

| Excluded Category | Status in Candidate | Verification |
|---|---|---|
| `learning-state` branch / `learning-content` branch | **ABSENT** | Only `main` branch exists |
| `progress/**` (manifests, profiles, observations, receipts, checkpoints, locks, SRS) | **ABSENT** | `FORBIDDEN_PREFIX:progress/` auditor check = 0 hits |
| `learner-config/source.json` & personal `installation_id` | **ABSENT** | `FORBIDDEN_PREFIX:learner-config/` = 0 hits; personal UUID marker scan = 0 hits |
| Unapproved third-party copyrighted materials (`library/private/**`, 4,672 files / 175 MB) | **EXCLUDED** | `FORBIDDEN_PREFIX:library/private/` = 0 hits; `curriculum/units/*.jsonl` and private `indexes/` excluded |
| Private processing manifests (`deployment-paths.txt`, `manifest.json`) | **EXCLUDED** | `FORBIDDEN_PATH` auditor check = 0 hits |
| Legacy / dev directories (`supabase/`, `cloud-runtime/`, `pilot/`, `docs/`, `sources/`, `tutor/`, `release/`, `scripts/`) | **EXCLUDED** | `FORBIDDEN_PREFIX` auditor check = 0 hits |
| Credentials / tokens / private keys | **ZERO FOUND** | Regex scan (`ghp_`, `gho_`, `ghs_`, `github_pat_`, `BEGIN PRIVATE KEY`, `AKIA`, `sk-`) = 0 hits |
| Unsafe workflow triggers or legacy variables | **ZERO FOUND** | Zero `pull_request_target`, zero `__REPOSITORY_ID__`, zero `IELTS_FILE_INSTALLATION_ID` |
| Privileged learning worker on template | **INERT** | Workflow skips all 4 jobs on template (proven live on synthetic template run `47684325108`); worker independently enforces `TEMPLATE_WRITE_DENIED` |

---

## 3. Public Redistribution & Licensing Review (FT-17)

1. **Excluded Uncleared Materials:** Inspection of `sources/README.md` and `sources/library-integration.md` confirmed that `library/private/**` (Cambridge textbook extractions IVU/EVU/AVU/ECI, NgocBach, S04 Reading `PASS_FOR_PRIVATE_PROVISIONAL_USE`, Listening Vol 01–09) lacks public redistribution clearance. **100% of `library/private/**` and its indexes have been excluded** from the production template allowlist.
2. **Included Approved Original Content:**
   - `knowledge/` (47 files, 344 KB): Project-authored original materials (`authorization: "authorized_original"` / `origin_type: "tutor_created"` / `AUTH` IDs) covering Vocabulary, Collocations, Paraphrases, Grammar, Reading (`PASSAGE-AUTH-RD01` / `QSET-AUTH-RD01`), Writing (`WR-AUTH-T1-001`, `WR-AUTH-T2-001` + checklists), Speaking (`SP-AUTH-001` + checklists), and Listening strategy guide (`LS-AUTH-001`).
   - `principles/` (37 files, 236 KB) and `rules/` (6 files, 36 KB): Project-authored pedagogical principles and evidence-first feedback rules (original user transcript `SRC-LEARN-20261125-01` is already excluded; only tutor-authored summaries remain).
   - `curriculum/topics.json`, `curriculum/language_functions.json`, `curriculum/tracks.json`, `ROADMAP.md`: Static catalog metadata only (zero extracted textbook passages or copyrighted exercises).
   - `agent-runtime/` (10 files) and `file_learning/` (runtime engine, schemas, policies, deterministic synthetic tests).
3. **Zero Learner-State Guarantee:** Verified across both working tree and Git object history (`git branch -a` = `main` only, single root commit, zero learner records).
