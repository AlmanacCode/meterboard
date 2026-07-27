# Roadmap

## v0.1 — production foundation

- Public provider catalog for all ten launch services
- Personal account boundary with WorkOS JWT verification
- AES-256-GCM credential envelopes and Postgres row ownership
- Validated token/key connection flow and normalized provenance model
- Responsive dashboard, provider search, and connection onboarding
- Docker, Supabase migration, Render blueprint, Vercel configuration, Doppler template

## v0.2 — continuous collection

- Scheduled sync process and retry queue
- OAuth callback flows for GitHub App, Vercel, Supabase, Resend, and PostHog
- Provider-specific cost and usage collectors
- Alert policies for runway, exhaustion, renewal, and failed sync

## v0.3 — team command center

- WorkOS organizations and RBAC
- Shared connections with approval policy
- Slack/email notifications
- Seat waste and renewal workflows

## Non-goals

Meterboard does not scrape private billing dashboards, automate provider changes without explicit approval, or present estimates as provider-reported truth.
