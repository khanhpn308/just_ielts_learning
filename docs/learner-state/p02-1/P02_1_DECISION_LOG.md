# P02.1 decision log

| Decision | Rationale |
| --- | --- |
| Branch at the required P02 commit | Preserve the historical documentation, tracked test runner, migrations, and P00 archive. |
| Reuse the existing stack and fixtures in a separately managed Compose project | Same reviewed local RPC and RLS behavior. Dedicated tmpfs, explicit lifecycle, no new database migration. Shared loopback ports avoid changing the historical fixture runner and prevent concurrent use with P02 regression. |
| Enable GoTrue OAuth and DCR only in the loopback diagnostic overlay | Test the exact shipped issuer without introducing a custom OAuth implementation or exposing the registration endpoint. |
| Keep the existing gateway private | The P02 gateway lacks discovery and accepts generic OAuth tokens as ordinary bearer credentials. The pinned issuer also ignores a form-encoded resource mismatch. Adding only a metadata endpoint would advertise unsupported security. |
| Reuse one business-operation layer in a future ChatGPT OAuth adapter | Keep the current Codex path while giving remote token verification an independent boundary. The reviewed downstream path must remain non-bypassing. |
| Use the existing Secure MCP Tunnel after the issuer and credential checkpoints | Existing associations and historical metadata are owner evidence. Current polling and forwarding need direct observation. |
| Leave public routes, issuer hosting and synthetic writes at an owner checkpoint | No approved reachable issuer path or delegated authorization mechanism was established. The real Project read gate precedes owner authorization for the separate write trial. |

See [compatibility](AUTHORIZATION_SERVER_COMPATIBILITY.md), [tunnel setup](TUNNEL_SETUP.md) and [the write design](SYNTHETIC_WRITE_PILOT_DESIGN.md).
