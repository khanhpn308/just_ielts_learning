# Secure MCP Tunnel setup

## Owner checkpoint

In the intended ChatGPT workspace and OpenAI organization, confirm the existing `just-ielts-tunnel-dev` workspace association in [Platform tunnel settings](https://platform.openai.com/settings/organization/tunnels). Check the runtime principal and the restricted key independently. It needs Tunnels Read and Use, with no Manage or model permissions. Check the seven-day expiration against the current time. Keep billing and auto-recharge settings as they are. See [cost evidence](ZERO_COST_VALIDATION.md). [OpenAI tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) · [v0.0.21 permissions](https://github.com/openai/tunnel-client/blob/v0.0.21/docs/permissions.md)

Put the reviewed `tunnel-client` binary on PATH. From the repository root, start the local pilot using the [runbook](OPERATIONAL_RUNBOOK.md). Run the following in the owner's WSL terminal with shell tracing disabled. Reuse the variables if the terminal already has them. The subshell keeps newly entered values out of the enclosing environment.

```bash
(
  set +x
  unset OPENAI_API_KEY OPENAI_ADMIN_KEY
  if [[ -z ${CONTROL_PLANE_TUNNEL_ID:-} ]]; then
    read -rs -p 'Current development tunnel ID: ' CONTROL_PLANE_TUNNEL_ID
    printf '\n'
  fi
  if [[ -z ${CONTROL_PLANE_API_KEY:-} ]]; then
    read -rs -p 'Restricted tunnel runtime key: ' CONTROL_PLANE_API_KEY
    printf '\n'
  fi
  [[ -n $CONTROL_PLANE_TUNNEL_ID && -n $CONTROL_PLANE_API_KEY ]] || exit 2
  export CONTROL_PLANE_TUNNEL_ID CONTROL_PLANE_API_KEY
  tunnel-client doctor \
    --config supabase/p02-1/tunnel-client.example.yaml --explain
)
```

The checked-in config points to the actual loopback endpoint and leaves discovery on. With the current upstream, expect doctor to identify an OAuth discovery problem once local metadata checks run. Save only the check names, status codes, and outcome. The owner-reported metadata lookup establishes that the tunnel existed and that the credential used there had Read at that time. Polling requires Use and must be verified separately. [v0.0.21 onboarding](https://github.com/openai/tunnel-client/blob/v0.0.21/docs/onboarding.md) · [v0.0.21 configuration](https://github.com/openai/tunnel-client/blob/v0.0.21/docs/configuration.md)

## Runtime continuation after a compliant issuer is available

1. Verify the canonical resource, secure OAuth endpoints, and exact discovered issuer. Use discovery and forwarding trust lists only for the exact origins needed. Re-run doctor with the reviewed tunnel config. Keep the runtime API key in the owner terminal and keep token capture, remote UI, and raw HTTP logging disabled.
2. Confirm no runtime is attached to this tunnel on another machine or in another terminal. Use `pgrep -x tunnel-client` locally and `tunnel-client runtimes status just-ielts-tunnel-dev` for a managed alias. A missing local alias says nothing about other hosts.
3. With doctor passing, use a foreground owner-controlled process for a short trial. The binary supports `run --config <reviewed-config> --health.url-file <private-path>`. Create the health URL file inside a directory made with `mktemp -d` and `umask 077`. For a managed trial, the verified v0.0.21 command is `runtimes connect` with `--alias just-ielts-tunnel-dev --tunnel-id "$CONTROL_PLANE_TUNNEL_ID" --runtime-api-key env:CONTROL_PLANE_API_KEY --mcp-server-url "$IELTS_MCP_UPSTREAM"`. Supply the approved upstream as `IELTS_MCP_UPSTREAM`. Use managed mode only if the generated profile retains all required discovery trust settings and secret references. Preserve exact explicit settings with foreground `run --config` when necessary.
4. Check `tunnel-client health --url-file <private-path> --require-control-plane-poll`, or check `tunnel-client runtimes status just-ielts-tunnel-dev --json` for the managed runtime. Verify process, liveness, readiness, and a successful poll separately. Check local `/healthz`, `/readyz`, `/health/oauth`, and `/health?details=true` through the resolved private health URL. Keep the admin listener on loopback.
5. Confirm real forwarded MCP requests with the private ChatGPT plugin. Record discovery, an authenticated own-data call, and a sanitized result. A readiness detail such as “mcp initialize requires auth” establishes upstream reachability only. Stop the managed trial with `tunnel-client runtimes stop just-ielts-tunnel-dev`, or interrupt the foreground process. [v0.0.21 help and release](https://github.com/openai/tunnel-client/tree/v0.0.21) · [v0.0.21 troubleshooting](https://github.com/openai/tunnel-client/blob/v0.0.21/docs/troubleshooting.md)
