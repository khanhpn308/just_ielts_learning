# Owner setup checkpoint

## Decisions before provisioning

Choose an independent synthetic Supabase project under an owner-controlled Free allocation, with a spare active slot. Select a supported region close to the learner and acceptable for privacy requirements. For this project, Singapore is the suggested choice if available. Use the project HTTPS hostname and Free limits. Keep production project refs and real learner credentials out of this pilot.

Require a hosted issuer that passes S256-only, resource-binding, operation permission and revocation checks. Prepare a reviewed SDK release and an authorized HTTPS browser consent UI with no telemetry. Enable OAuth, configure Site URL and authorization path, verify asymmetric signing/JWKS, disable public and anonymous signup, and start with owner-managed client registration. Exact real callback values come from the selected client. The local SQL overlay and Python gateway are synthetic-only artifacts.

## Expected deployment surfaces

| Surface | Expected value |
|---|---|
| MCP | `https://<project-ref>.supabase.co/functions/v1/mcp` |
| Protected resource metadata | `https://<project-ref>.supabase.co/functions/v1/mcp/oauth-protected-resource` when using the documented SDK. Verify by reading the 401 challenge and its exact resource. |
| Issuer | `https://<project-ref>.supabase.co/auth/v1` when using project Auth. Discover and verify AS metadata and JWKS. |
| Authorization UI | `https://<approved-ui-origin>/<consent-path>` under owner control with protected session, Safe redirect handling, explicit consent, and HTTPS. Stock project Edge URLs rewrite HTML GET responses to plain text. Use a separately approved Free static HTTPS origin for the browser UI, or a verified owner-controlled existing origin. Confirm origin, cookies or session storage, CSRF and Auth redirect behavior. |
| Data API | Only the reviewed guarded API schema and RPCs. Keep project administration separate. |
| Credentials | Owner CLI session in a private local profile, publishable key for the scoped SDK when needed, project-managed signing keys, approved client secrets only if required, browser synthetic account. Supply secrets from owner storage. |

A separate Free GitHub Pages repository can serve a public static consent bundle on its default HTTPS origin if the owner approves publication. Keep the source package, learner data, private credentials and any OAuth client secrets outside that bundle. Browser credentials post directly to the verified project Auth endpoint. Validate the callback, authorization details, exact client, CSP and absence of third-party scripts before connecting real clients. An owner-operated HTTPS site can replace Pages without changing the contract. [GitHub Pages availability](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

## Commands after artifacts, issuer and owner approval

Run from a dedicated P02.1C pilot checkout with reviewed hosted migrations and function source present. The command flags were verified against Supabase CLI 3.4.0 help. These commands are conditional. The hosted bundles and consent UI are pending in this branch.

```bash
supabase --version
supabase link --help
supabase db push --help
supabase functions deploy --help
supabase secrets set --help
supabase link --project-ref "<synthetic-project-ref>"
supabase db push --remote="<synthetic-project-ref>" --dry-run --skip-vault
supabase db push --remote="<synthetic-project-ref>" --skip-vault
supabase secrets set --remote="<synthetic-project-ref>" --env-file "<owner-only-runtime-env-file>"
supabase functions deploy mcp --remote="<synthetic-project-ref>"
```

Use an environment file containing approved runtime values only. Confirm CLI link, migration and deployment targets against the exact synthetic ref before applying. Use the scoped SDK authentication wrapper for the endpoint. Configure gateway JWT verification only as documented to allow unauthenticated metadata, and require function verification for all protected requests. Deploy the consent UI once its origin and delivery mechanism pass review.

Validate the AS contract before linking an AI client. Check metadata/issuer, PKCE, correct and incorrect resource targets, consent, live grants, own reads, direct RPC denials and logs. Then run client-specific operations with the learner computer off. Review observed Free usage, latency and availability. Any later write pilot needs separate approval. On completion, disconnect clients, revoke sessions/grants, remove credentials from local stores, unlink the checkout and retire only the identified synthetic deployment with owner approval. Keep sanitized evidence.

Expected additional infrastructure cost is $0 only if all required services fit available allowances. Stop on billing, required paid domains or unresolved authorization incompatibility. [Free-tier details](ZERO_COST_FEASIBILITY.md) · [CLI](https://supabase.com/docs/reference/cli/introduction) · [Deploy Edge Functions](https://supabase.com/docs/guides/functions/deploy) · [MCP recipe](https://supabase.com/docs/guides/ai-tools/byo-mcp) · [Edge HTML limits](https://supabase.com/docs/guides/functions/limits)
