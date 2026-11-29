# Zero additional infrastructure cost

Official pricing and limits accessed 2026-11-29. No hosted resources or model API calls were used in P02.1B. The local Codex integration uses its app-server and the loopback MCP endpoint without a model turn. [P02.1A cost observation](P02_1A_VERIFIED_EVIDENCE.md)

| Free-plan item | Published allowance or condition |
|---|---|
| Active projects | Two active Free projects, subject to account allocation. Check a spare slot before any provision. |
| Database | 500 MB. Measure actual relation, index and append-only ledger growth. No course media in the database. |
| Auth | 50,000 MAUs. OAuth server is beta and documented for all plans without a separate OAuth feature charge. |
| Egress | 5 GB uncached plus 5 GB cached. Budget private reads against uncached usage. |
| Edge | 500,000 invocations per month, 256 MB memory, 150 s worker wall-clock limit, 2 s CPU and 150 s request idle timeout. |
| Availability | Free projects pause after a week of inactivity under the published policy. Resume or recovery can require owner action. |
| Endpoints | Use project-provided HTTPS endpoints. Require an approved HTTPS browser consent UI. Verify signing keys and JWKS reachability. |

[Pricing](https://supabase.com/pricing) · [OAuth setup](https://supabase.com/docs/guides/auth/oauth-server/getting-started) · [Edge limits](https://supabase.com/docs/guides/functions/limits)

Estimate one learner at 24 study days a month and 100 Edge invocations per day. That is 2,400 requests and about 37.5 MiB of outbound application responses at a 16 KiB cap per request, excluding protocol, Auth, consent assets and retries. A hypothetical 100 committed events per day at 4 KiB each adds about 9.4 MiB/month of raw event content before row, index and projection overhead. This estimate illustrates why usage needs periodic measurement even with one learner. Auth should account for one synthetic MAU in a normal one-learner pilot.

A synthetic hosted project fits the pricing model if the owner has an available Free allocation and stays inside the limits. The issuer and browser consent requirements still block the complete deployment. If any required component needs a paid plan, domain, certificate, OAuth service or activation of billing, stop that integration and record the actual requirement. Existing AI subscription or feature eligibility is separate from backend cost. [Client compatibility](CLIENT_COMPATIBILITY_MATRIX.md)
