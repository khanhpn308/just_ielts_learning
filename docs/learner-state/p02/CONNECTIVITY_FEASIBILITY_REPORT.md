# Connectivity feasibility

| Client | Documentation and available capabilities | Connection and meaningful operation | Classification |
| --- | --- | --- | --- |
| ChatGPT in the intended Project | Official documentation describes connected apps in Projects. Custom MCP availability depends on plan and workspace permissions. OpenAI documents read/fetch for Pro and broader write support for qualifying Business, Enterprise and Edu deployments. Neither the available connected tool inventory nor the Codex workstation login confirms custom MCP access in the intended Project or on Plus. | The available Supabase connector lists administrative actions, including SQL and migrations. This session exposes no tool to register a custom endpoint in the intended ChatGPT Project. P02 provides a loopback bearer endpoint and has no authorized public HTTPS endpoint or Secure MCP Tunnel, OAuth discovery, or verified Project entitlement. | **BLOCKED** |
| Codex CLI app-server | CLI 0.172.0 supports streamable HTTP, a bearer-token environment variable and local app-server tool discovery and invocation. Generated CLI schemas confirm `mcpServerStatus/list` and `mcpServer/tool/call`. | Connected to the isolated gateway with a genuine learner A JWT. Discovered exactly three tools, read A’s profile and receipt, received null for B’s receipt, and was denied the administrative tool call. The probe uses an isolated Codex config and direct app-server client calls. | **VERIFIED** for local read-only transport and operations. |

```bash
codex --version
codex mcp --help
codex mcp add --help
codex app-server --help
bash supabase/tests/run-p02.sh --codex
```

Before integration-dependent work, review the intended account and Project with the owner. An authorized synthetic pilot needs a reachable HTTPS endpoint or an approved Secure MCP Tunnel, a supported user-linking OAuth 2.1 flow with PKCE, resource/audience and scope enforcement, eligible account and Project settings, and the ability to authenticate A and B separately. Repeat the allowlist, owner read, foreign receipt denial and administrative denial in the actual Project. The later AC-15 gate still requires the approved cross-device write and read-back workflow. Keep the existing Tutor adapters in use until these prerequisites are resolved. Supabase documents an OAuth 2.1 identity provider and protected-resource metadata support. A remote pilot must verify resource-bound audience handling and per-client scopes against both the gateway and RPC path. The lab used a password grant and bearer environment variable, so it provides no OAuth exchange evidence. [Supabase MCP authentication](https://supabase.com/docs/guides/auth/oauth-server/mcp-authentication)

[OpenAI custom MCP availability](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) · [Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [Connect and test](https://developers.openai.com/plugins/deploy/connect-chatgpt) · [OAuth](https://developers.openai.com/plugins/build/auth) · [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
