# Routing and integration test report

## Reproduce

Use Python 3.12 and the pinned P06.1 requirements. The live test uses the existing local Docker runner and synthetic owners in two disposable installations. It tears down both installations on exit.

```sh
python3.12 -m venv /tmp/ielts-p062-venv
. /tmp/ielts-p062-venv/bin/activate
python3.12 -m pip install -r supabase/p06-1/requirements.txt
bash tutor/p06-2/run.sh
bash tutor/p06-2/run.sh --mcp
ruff check tutor/p06-2 supabase/tests/p06_1_mcp.py
bash -n tutor/p06-2/run.sh
git diff --cached --check
gitleaks git --staged --redact
```

## Deterministic tests

The runner executes eight tests, including 47 Vietnamese and English routing examples. These cover explicit task precedence, semantic proposals, source and audio availability, actual and partial submissions, paired release, copying and echo, target disclosure, unsupported grades, continuation refresh, byte limits, rejected reads, and save-related negative cases. A deterministic proposal fixture exercises the classifier boundary. The fixture set measures only its listed examples.

## Live Streamable HTTP

The opt-in run layers P06.2 assertions on the actual P06.1 gateway and a PostgreSQL-backed P05 endpoint. It uses the existing P06.1 protocol client. The independent P05 read verifies each dedicated paused checkpoint field and its committed revision before the Tutor route is checked.

The first P06.2 live run exited 1 at the paused-checkpoint assertion. The P06.1 byte-budget case had already issued `SESSION_RESUMED` for P05's canonical session. The remediation gives synthetic learner B a dedicated paused session and a second unfinished Writing session. They have unique UUIDs, independent session revisions and their own MCP client. The same-day vocabulary assertions continue to use learner A's canonical history. A separate operator close on learner B creates the stale cursor and closed-checkpoint scenarios. The Tutor runtime has read access only.

Keep fixture writes outside the read-integrity snapshots. Compare both owner revisions and 18 ledger and projection hashes around ordinary reads and save proposals. Repeat the comparison after the deliberate close. Use the owning and non-owning clients for exact lookup. Service logs and MCP responses are checked for generated credentials and unreleased synthetic evidence markers by the inherited test harness.

## Results

| Command | Exit | Evidence |
| --- | ---: | --- |
| `bash tutor/p06-2/run.sh --mcp` | 0 | 8 deterministic tests and 85 lab pass markers, including 14 P06.2 markers. Dedicated pause, explicit skill and topic, bounded choices, exact recent UUID, separate same-day activity, scoped errors and receipts, save previews, cursor replacement and terminal checkpoint passed. |
| `bash supabase/tests/run-p05.sh --mcp` | 0 | 69 predecessor regression markers from the initial P06.2 checkpoint. The fresh combined run exercised the same P06.1 Python protocol and denial paths. |
| `bash supabase/tests/run-p05.sh` | 0 | 234 pass markers from the initial P06.2 checkpoint, including P03–P05 replay and scale. P06.2 remediation changes no P05 code. |
| `ruff check tutor/p06-2 supabase/tests/p06_1_mcp.py`, `bash -n tutor/p06-2/run.sh`, `git diff --cached --check` | 0 each | Python lint, shell syntax and staged diff passed. |
| `gitleaks git --staged --redact --no-banner` | 0 | Gitleaks 8.30.1 reported zero leaks. The staged privacy inventory and credential-shaped literal checks passed, as did JSON parsing and local report links. |

The synthetic read window preserved both owner revisions and all 18 relation hashes. The aggregate before and after ordinary reads and proposals was `18b041034037e95b75cbbaa3cc53f26f2f90a0bc6c68652b8c1ee9bc33250a00`. Only learner B's revision changed in the deliberate close fixture. Subsequent cursor recovery and closed-checkpoint retrieval preserved its post-close state. The Tutor outage mapping used a synthetic structured rejection. The inherited P06.1 test separately stopped the real PostgREST listener and verified fail-closed discovery.

## Model behavior

No model was called to classify or compose feedback in this run. The deterministic matcher, structured proposals, private projections and Python protocol client were exercised. The committed predecessor separately reports four actual Codex MCP reads. Client trace visibility, generalization to untested utterances, and any use of a trusted evidence issuer remain outside the P06.2 proof. [Predecessor test report](../p06-1/MCP_COMPATIBILITY_AND_TEST_REPORT.md)
