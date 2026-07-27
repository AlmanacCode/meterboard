# Meterboard architecture

Meterboard is an open-source, account-first command center for SaaS spend, credits, quotas, seats, renewals, and runway.

## Production topology

```text
Browser
  │ WorkOS AuthKit session
  ▼
Next.js web (Vercel)
  │ Bearer JWT / HTTPS
  ▼
FastAPI API (Render)
  ├── Supabase Postgres (RLS + encrypted provider credentials)
  ├── Provider APIs (OAuth, GitHub App, or customer-created tokens)
  └── Scheduled sync worker / webhook ingestion

Doppler injects deployment secrets into API and web environments.
```

## Trust boundaries

1. **Browser:** never receives stored provider credentials. OAuth authorization codes are exchanged server-side.
2. **API:** validates WorkOS JWTs, derives the owner from `sub`, validates connector-specific credential shape, and encrypts credentials using AES-256-GCM before persistence.
3. **Database:** row ownership is explicit. Provider payloads are normalized into immutable metric snapshots with provenance; raw secrets are never queryable through dashboard routes.
4. **Providers:** every manifest declares the exact access method, minimum role, known authoritative signals, and known gaps. Meterboard does not infer that a budget is cash, that a user count is a billable seat count, or that historical spend proves remaining credit.
5. **Secrets:** deployment keys live in Doppler. Customer credentials live encrypted in Postgres. `.env` files and plaintext credentials are forbidden in source control.

## Core domain model

- `connections`: one account/workspace installation for one provider, with encrypted credential envelope and sync state.
- `metric_snapshots`: time-stamped normalized observations (`value`, `unit`, `period`, `source`, `confidence`, `provider_path`).
- `manual_limits`: user-entered budgets, renewal dates, plan allowances, or contract data when no supported provider API exists.
- `sync_runs`: audit trail for collection attempts and sanitized errors.

## Connector contract

Each connector must implement:

- `validate(credentials)`: read-only identity/account request.
- `collect(connection, window)`: provider calls with timeouts, pagination, and retry/backoff.
- `normalize(raw)`: explicit `Meter` values with provenance.
- `redact(error)`: no keys, authorization headers, or full provider payloads in logs.

The launch catalog includes OpenAI, Anthropic, GitHub, Vercel, Supabase, Modal, Render, Resend, PostHog, and WorkOS. A catalog entry is not permission to fabricate unavailable fields: unsupported billing values remain absent and can be configured manually.

## Authentication and tenancy

WorkOS AuthKit is the user identity boundary. First sign-in creates a personal Meterboard account. Team organizations can be added later without changing ownership semantics because every row already carries `owner_id` and optional `organization_id`.

## Sync model

- Interactive connect performs validation only.
- A scheduled worker collects every 15 minutes with jitter.
- Webhooks accelerate invalidation where a provider supports relevant events.
- Collectors are idempotent by `(connection_id, metric_key, observed_at, period_start, period_end)`.
- Provider rate-limit headers schedule the next safe run.

## Deployment

- Web: Vercel, root `apps/web`.
- API: Render Docker service, health endpoint `/healthz`.
- Data: dedicated Supabase project on Postgres 17+.
- Secrets: Doppler project/config selected per environment.

No deployment manifest creates paid infrastructure automatically. Operators approve and provision a database/project before applying migrations.
