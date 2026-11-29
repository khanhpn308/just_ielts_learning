# P02 baseline verification

| Check | Observed |
| --- | --- |
| Repository | `just_ielts_learning`, origin `https://github.com/khanhpn308/just_ielts_learning.git` |
| Parent and target | Local `feat/v2-learner-state-p01` and pre-existing checked-out `feat/v2-learner-state-p02` both resolve to `ab68a6ab82483fb244f0334083457c15b2baf890` |
| Worktree on entry | No tracked diff. The untracked `IELTS_v2_P00_Architecture.zip` was preserved. |
| Runtime | Docker client and daemon 29.8.0, Compose 5.5.1, Python 3.12.3 on host, Node 24.22.3, cached CLI 3.4.0, Codex CLI 0.172.0. Host PostgreSQL tools were absent. |
| Network and authentication | Official docs and container registries reachable. Docker usable. Codex reported a ChatGPT login on the existing workstation, which says nothing about custom MCP entitlement in a ChatGPT Project. The isolated Codex probe uses separate local configuration. |
| P01 inputs | Reviewed the [P00 documents](..) and [P01 design](../p01), historical migrations, tests, CLI config, and the repository's Tutor and setup instructions. The historical migrations and existing Tutor workflow are byte-for-byte at P01. |

```bash
git remote -v
git rev-parse feat/v2-learner-state-p01 HEAD
git status --short --branch --untracked-files=all
bash supabase/tests/run-p01.sh
npx --offline --yes supabase@3.4.0 config validate --agent no
```

Both P01 commands exited 0. The PostgreSQL 17.12 stub suite passed all 45 database assertions and ran due and monthly summary query plans. JSON Schema validation passed for 16 event types, 28 negative cases, the committed envelope and the receipt. The CLI validated the checked-in `supabase/config.jsonc`. Use the same pinned CLI without `--offline` when it is absent from the npm cache. CLI command discovery covered config validation, migration creation, local stack start, and advisors. Codex CLI help and generated app-server schemas established the discovery and tool-call entry points.
