# Launch provider capability matrix

Observed against first-party documentation on **2026-07-26**. “Unavailable” means no supported public field was verified; it is not treated as zero.

| Provider | Preferred connection | Authoritative baseline | Explicit gaps |
|---|---|---|---|
| OpenAI | Organization Admin API key | Usage/cost buckets, organization hard spend limit, project rate limits, users | No verified prepaid-credit balance or credit expiry |
| Anthropic | Admin API key | Usage, cost, rate limits, monthly spend limits/reset | Spend limit is not a wallet balance; no generic remaining-credit field verified |
| GitHub | GitHub App, organization Administration: read | Enhanced billing usage/summary, budgets, Copilot seats, REST limits | Budget is policy, not prepaid cash; no universal reset timestamp |
| Vercel | Marketplace integration OAuth; token fallback | Team/project metadata and plan-dependent usage/billing resources | Billing detail depends on plan/integration access; no universal credit wallet |
| Supabase | OAuth for metadata; PAT when usage/billing endpoints require it | Projects, compute add-ons/pricing, selected analytics usage, entitlements | PAT inherits account role; no general live invoice/remaining-credit API verified |
| Modal | Workspace token pair owned by Owner/Manager | Workspace billing summary/report, adjustments/credits applied, budgets, compute | Applied credits do not prove remaining credit; no billing webhook verified |
| Render | API key | Services and operational metrics such as bandwidth/disk; exhaustion webhooks | Public API does not expose authoritative live invoice, spend, or remaining allowance |
| Resend | OAuth 2.1 + PKCE where available; full-access key fallback | Email activity, API rate-limit headers, daily/monthly usage headers | OAuth/API do not expose supported billing, invoice, or cash-credit endpoints |
| PostHog | OAuth 2.0; scoped personal key fallback | Product data and organization member inventory | No supported billing/invoice endpoint; members are not billable seats |
| WorkOS | Secret key for one environment | Users, organizations, invitations, API rate limits | No supported customer billing/usage/allowance endpoint; MAU/invoice remains manual |

## Source entry points

- OpenAI Admin APIs: https://developers.openai.com/api/docs/guides/admin-apis
- Anthropic Usage and Cost API: https://platform.claude.com/docs/en/manage-claude/usage-cost-api
- GitHub billing usage: https://docs.github.com/en/rest/billing/usage
- Vercel REST API: https://vercel.com/docs/rest-api
- Supabase OAuth integrations: https://supabase.com/docs/guides/integrations/build-a-supabase-oauth-integration
- Modal billing: https://modal.com/docs/guide/billing
- Render API authentication: https://api-docs.render.com/reference/authentication
- Resend OAuth client guide: https://resend.com/docs/guides/building-a-resend-oauth-client
- PostHog OAuth: https://posthog.com/docs/api/oauth
- WorkOS API authentication: https://workos.com/docs/reference/api-authentication
