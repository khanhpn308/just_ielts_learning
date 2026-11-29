# Tunnel connectivity report

| Capability | Classification | Evidence |
| --- | --- | --- |
| Installed binary and help | VERIFIED | The local `tunnel-client` binary is executable and reports `0.0.21+714f2d67844b660af25754f1d19b0360b346b13b`. Its bytes match the binary in the local ZIP. The owner reported the archive SHA-256 check. Ran `--help`, `help quickstart`, `help oauth`, `help troubleshooting`, and command-specific help for doctor, run, health, and runtimes. |
| Runtime config | CONFIGURATION_READY | v0.0.21 doctor selected and loaded the YAML path, then stopped with exit 2 because the API key environment reference did not resolve. Optional Codex tunnel plugin check was skipped. Local Codex MCP does not require that plugin. |
| Owner tunnel association and key validity | OWNER_ACTION_REQUIRED | Owner reported the workspace association, restricted intended grants, seven-day expiry and a successful `admin tunnels get`. Neither `CONTROL_PLANE_TUNNEL_ID` nor `CONTROL_PLANE_API_KEY` was available here. Current expiration and effective Read/Use need owner confirmation. |
| Network to the control-plane host | VERIFIED | Unauthenticated TLS handshake to `mtls.api.openai.com:443` reached TLS 1.3 with hostname verification OK. No control-plane API request or poll was made. |
| Authenticated control-plane connectivity and polling | OWNER_ACTION_REQUIRED | Requires a valid runtime key and an authorized test. Historical Read lookup and TLS handshake give no polling evidence. |
| Runtime launch, liveness, and readiness | BLOCKED | No process was running locally. The named alias was unknown locally. Remote runtime attachments were outside observation. No compliant OAuth upstream was ready to run. |
| Local upstream connectivity | VERIFIED | GoTrue and `127.0.0.1:55422/mcp` responded locally. Authenticated initialize, tool listing and RPC reads worked. |
| Forwarded MCP discovery, requests, responses and authorization headers | BLOCKED | No live tunnel request ran. No permitted echo-only service was started. |
| Tunnel log inspection and interruption recovery | BLOCKED | Requires a live runtime. Local gateway/container log checks ran separately. |

Reproduce the network-only check with `timeout 12 openssl s_client -brief -verify_return_error -verify_hostname mtls.api.openai.com -servername mtls.api.openai.com -connect mtls.api.openai.com:443 </dev/null`. For authenticated continuation, follow [tunnel setup](TUNNEL_SETUP.md).
