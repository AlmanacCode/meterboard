# Meterboard architecture

Meterboard is an open-source, account-first command center for SaaS spend, credits, quotas, seats, renewals, and runway.

## Current implementation

The repository currently provides a tested production **foundation**, not a complete hosted SaaS:

- A static Next.js catalog and clearly marked sample dashboard. It does not authenticate users or collect credentials.
- A FastAPI service with a WorkOS JWT verification boundary, exact connector credential schemas, AES-256-GCM credential sealing, owner-scoped CRUD, and read-only HTTP validation probes.
- GitHub App and Modal SDK strategies return `501 Not Implemented`; they are never persisted as validated connections.
- Postgres tables for connections, metric snapshots, and sync runs.
- Forced RLS policies. Every store transaction switches to `meterboard_app` and sets transaction-local `meterboard.owner_id`; application predicates remain as defense in depth.
- Separate liveness (`/healthz`) and readiness (`/readyz`) endpoints.

Not yet implemented: AuthKit in the web application, OAuth code exchange/callbacks, GitHub App callback verification, Modal SDK validation, provider collectors/normalizers, scheduled workers, webhooks, alerts, or a `manual_limits` table. These are tracked in [the roadmap](roadmap.md).

## Target production topology

```text
Browser
  │ WorkOS AuthKit session (target)
  ▼
Next.js web (Vercel)
  │ Bearer JWT / HTTPS
  ▼
FastAPI API (Render)
  ├── Supabase Postgres (implemented foundation)
  ├── Provider APIs (validation probes partially implemented)
  └── Scheduled sync worker / webhooks (target)

Doppler injects deployment secrets into API and web environments.
```

## Implemented trust boundaries

1. **Public demo:** collects no credentials and links only to official provider setup instructions.
2. **API identity:** validates WorkOS JWT issuer, audience, signature, and subject. The test owner header exists only when `create_app(testing=True)` is invoked explicitly by unit tests; runtime deployments never select it from environment names.
3. **Credentials:** connector-specific shape and size constraints are enforced before read-only validation. Accepted credentials are sealed with AES-256-GCM before persistence and never appear in response models.
4. **Database:** application owner predicates are reinforced by forced Postgres RLS under a restricted `meterboard_app` role and transaction-local owner identity.
5. **Provider truth:** manifests declare authentication methods, minimum roles, supported signals, and gaps. Missing billing values remain unavailable.

## Current domain model

- `connections`: one provider connection with encrypted credential envelope and sync state.
- `metric_snapshots`: time-stamped observations with value, unit, source, confidence, provider path, and period.
- `sync_runs`: collection-attempt audit records with sanitized errors.

A future `manual_limits` model will hold user-entered budgets, renewal dates, allowances, and contract data.

## Target connector contract

Completed connectors will implement:

- `validate(credentials)`: read-only identity/account request.
- `collect(connection, window)`: provider calls with timeouts, pagination, and retry/backoff.
- `normalize(raw)`: native-unit meters with explicit provenance.
- `redact(error)`: sanitized failures without keys, authorization headers, or provider payloads.

The current repository implements manifests, redaction, HTTP validation probes, and explicit deferred strategies. Collection and normalization remain roadmap work.

## Deployment targets

- Web: Vercel, root `apps/web`; GitHub Pages hosts the static public preview.
- API: Render Docker service; `/healthz` is liveness and `/readyz` is readiness.
- Data: dedicated Supabase Postgres project.
- Secrets: dedicated Doppler project/config per environment.

No deployment manifest creates paid infrastructure automatically.
