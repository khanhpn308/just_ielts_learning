# Secret management

[Sanitized fixture config](../../../supabase/p02/.env.example) lists the names accepted by the runner. It generates 32-byte random values for each setting and writes them to ignored `supabase/p02/.local/lab.env` with a restrictive umask. Keep the directory private. The optional Codex probe uses an isolated temporary configuration with an environment-variable name. Its actual token exists in the child environment and never appears in command arguments or model input. Service logs and test canaries in this directory must stay local. Host and Docker administrators can inspect service environment variables.

| Input | Scope |
| --- | --- |
| `P02_DB_PASSWORD` | Isolated database operator only. |
| `P02_AUTH_DB_PASSWORD` | GoTrue database login as `supabase_auth_admin`. |
| `P02_REST_DB_PASSWORD` | PostgREST database login as `authenticator`. |
| `P02_JWT_SECRET` | GoTrue, PostgREST and the local operator's short-lived provisioning and negative cases. |
| `P02_LEARNER_A_PASSWORD`, `P02_LEARNER_B_PASSWORD` | Synthetic password fixtures. |
| `P02_AUTH_URL`, `P02_ISSUER`, `P02_REST_URL` | Non-secret gateway configuration fixed by Compose. |

To rotate the local lab credentials, stop the local Compose project and move the ignored `lab.env` out of its expected location or remove it securely. The next fresh run creates new values. Stop or sign out test clients and discard old fixture credentials and logs. An authorized operator owns database access, credential rotation, signer changes, user provisioning, migration approval and recovery. Learner sessions use access and refresh credentials. Keep operator credentials out of learner tools.

Any hosted trial requires separate approval and a synthetic environment. Use managed signing keys and a vetted verification path, protected secret storage and rotation, TLS, request limits, safe log retention, narrow Auth and RPC exposure, and documented session invalidation. Recheck API exposure and ACLs after deploy and rotation. Validate the Free plan's quotas and connector permissions before any data or workload commitment. [Supabase API keys](https://supabase.com/docs/guides/getting-started/api-keys) · [Sessions](https://supabase.com/docs/guides/auth/sessions)
