# ChatGPT plugin configuration

**Owner checkpoint.** Wait for reachable, compliant OAuth and verified tunnel readiness before creating the learner-state plugin. First verify the existing tunnel and credential, then approve an already available no-charge HTTPS ingress or a specific isolated Free-tier OAuth evaluation. Provide the expected deployment location or confirmation of an available service, never credentials in chat. The expected continuation is an issuer that proves S256 authorization code, resource-bound tokens, a learner read scope, and a verified downstream identity path. Completing the UI form alone cannot resolve the current discovery and resource-binding defects. [Tunnel setup](TUNNEL_SETUP.md) · [Compatibility assessment](AUTHORIZATION_SERVER_COMPATIBILITY.md)

| Field | Value or source |
| --- | --- |
| Name | `IELTS Learner State DEV` |
| Description | `Secure IELTS learning progress, vocabulary review, error tracking and session management.` The pilot serves three synthetic read tools only. |
| Connection | Tunnel |
| Tunnel | `just-ielts-tunnel-dev` in the intended workspace |
| Authentication | OAuth |
| Authorization URL and token URL | Use the approved issuer's live metadata after discovery passes. Local GoTrue loopback URLs are diagnostic endpoints only. |
| Client registration | Select the issuer's verified CIMD, DCR or pre-registered client path. Prefer narrowly scoped registration. If a pre-registered client is required, use the approved client ID and enter any secret only in the owner-controlled configuration UI. |
| Redirect URI | Copy the exact URI shown for this connection in the MCP server management UI. Register that URI exactly, with no wildcards or guessed callback ID. |
| Required scope | Use the single learner-read scope the approved issuer actually advertises and enforces. `learner-state:read` is diagnostic/design terminology until supported by that issuer. |
| Advanced OAuth | Use only fields needed for the verified client registration path. Confirm that automatic resource and issuer discovery still succeeds. |

## After the connection is ready

1. Start WSL, Docker, the reviewed synthetic pilot and issuer, and the tunnel. Verify the tunnel reports a successful poll and readiness.
2. In the intended workspace, open ChatGPT Plugins on web. Select **+**, then **Add custom MCP server**. Enter the fields above, review the displayed OAuth permissions, select **I understand and want to continue**, then **Create as a plugin**. Install the resulting private plugin for the intended workspace user. [OpenAI setup guide](https://developers.openai.com/api/docs/guides/custom-mcp-server) · [Plugin connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt)
3. Open the intended private ChatGPT Project. In a new conversation in that Project, type `@` and select **IELTS Learner State DEV** if offered. No specific Project attachment control was observed. Record the Project-specific availability and any missing picker entry or workspace restriction. A successful call in a general chat does not satisfy this check.
4. Complete authorization in the browser using the provisioned synthetic learner A. Confirm the client and read scope on the consent page. Keep the password in the local owner channel or password entry field. Repeat with the separate B session if the client supports safe account switching or isolation. Do not enter passwords or tokens in ChatGPT messages.
5. Execute the [Project test matrix](CONNECTIVITY_TEST_REPORT.md) and retain sanitized tool invocation evidence. Stop if the intended Project cannot expose or invoke the three tools.
