# Portable installation — release candidate, not production
Baseline: 8a9fc332cea4fc2826b56ee553ecd949ce1b63b8. Existing SETUP.md and AGENTS.md remain authoritative for learning by file/checkpoint. This package adds a read-only installation preflight and a staged Cloud qualification runbook; it does not implement or activate learner writes, migrations, authentication or MCP.

## Quick start (available now)
1. Obtain authorized read access to the existing repository and its learning materials. Do not republish textbook content without permission.
2. Clone an approved ref (for review of this candidate: feat/portable-installation). Keep a separate clone/worktree for each learner and do not share .learner/ or its backups. Open the repo root.
3. Run `python3 release/portable/preflight.py --mode local` (Python 3.9+ for this optional checker). Git and the Tutor files are required; Docker, Node, Supabase and paid APIs are not required for file learning.
4. Follow [SETUP.md](../../SETUP.md): private ChatGPT Project/checkpoint or local agent using AGENTS.md and TUTOR.md. Try Xem lộ trình; learn one item; explicitly save a private checkpoint or local record. Verify the stored record before opening a new chat. Cloud persistence is NOT implied.
5. For a separate synthetic installation smoke run, use the prerequisites and procedure below, never the actual learner workspace.

## Prerequisites by mode
| Mode | Required | Evidence / limits |
|---|---|---|
| File/checkpoint | Git, authorized corpus access, capable client; Python 3.9+ for checker | existing setup, no backend needed |
| Disposable local lab | Bash, Docker Engine + Compose v2, Python 3.12 / Unicode 15.0.0, pinned requirements | existing P02/P06 CI; WSL/Linux recommended |
| Loopback issuer demo | Node 22+ LTS, npm, Python 3.12 recommended, committed package-lock | R02 synthetic only, no real learner |
| Hosted planning | own Supabase project, exact project ref/HTTPS URL, approved OAuth/MCP and migration history, eligible client, operator-controlled host | fixed synthetic pilot only, portability gate BLOCKED |
| Native pilot qualification | CPython 3.12, pinned psycopg[binary] 3.3.9, CA, exact verified endpoints, owner-authorized role setup | existing R04 runbook, not portable |

## Local synthetic validation
In a disposable clone only, ensure no existing ielts-p02 lab owns ports 55421/55422; do not stop another learner's services. Run `python3.12 release/portable/preflight.py --mode lab`, install pinned test requirements in a fresh venv with `python3.12 -m pip install -r supabase/p06-1/requirements.txt`, then run `bash supabase/tests/run-p02.sh`. It generates ignored synthetic credentials, initializes P01/P02 and removes only the dedicated temporary lab. It is not a persistent learning store. For newer integrated paths use documented CI profiles: [CI harness](../../docs/learner-state/CI_VALIDATION_HARNESS.md).

For the isolated issuer only: `python3.12 release/portable/preflight.py --mode issuer`; follow [issuer README](../../pilot/chatgpt-issuer/README.md), install via npm ci from the committed lockfile, run npm run check, start.sh, then smoke.py in a separate terminal. Do not set hosted-read or HTTPS variables for this loopback demo. Stop after testing. No tunnel required.

## Own Supabase project (planning only; no automatic deployment)
See [Cloud and upgrades](cloud.md). Copy [installation.example.json](installation.example.json) into the ignored .learner directory, fill non-secret identifiers, then run `python3 release/portable/preflight.py --mode hosted-plan --config .learner/installation.json`. Optional --connectivity makes one credential-free HTTPS GET to the exact project's Auth health endpoint; HTTP response only establishes network reachability, not authentication/read/write. Exit 3 means prerequisites inspected but Cloud activation still gated; 2 means fix errors. No secrets or network by default.

## Clients and release
[Client setup](clients.md) · [Cloud and upgrades](cloud.md) · [Release checklist and availability](release-checklist.md).
