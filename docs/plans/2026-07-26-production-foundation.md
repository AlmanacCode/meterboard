# Meterboard production foundation

## Goal
Ship an open-source personal SaaS command center with a Python API on Render and a Next.js app on Vercel. A user signs in, connects one of ten supported providers, and sees normalized remaining allowance, spend, reset, runway, health, and provenance.

## Providers
OpenAI, Anthropic, GitHub, Vercel, Supabase, Modal, Render, Resend, PostHog, WorkOS.

## Product decisions
- Personal accounts only in V1; every row is owned by one WorkOS user.
- Account-first onboarding; no repository scanning.
- OAuth when it grants the required admin data; otherwise a guided least-privilege API-key flow.
- Credential material is AES-256-GCM encrypted before persistence and never returned.
- Provider truth and estimates remain visibly distinct.
- Missing provider fields are unavailable, never inferred silently.
- Dark, precise dashboard inspired by Linear but with an original emerald signal color.

## Vertical slices
1. Catalog: API and UI expose ten provider-specific connection recipes.
2. Secrets: encrypted credential round trip with tamper detection and redaction.
3. Connections: authenticated owner can create, validate, list, and delete a connection.
4. Metrics: adapters normalize provider values into meters and snapshots with provenance.
5. Dashboard: overview, risk ordering, integration catalog, and setup dialog.
6. Deployment: Supabase schema, Render blueprint, Vercel config, Docker health check, CI.

## Out of scope
Teams, automatic purchases, plan cancellation, provider mutations, invoice inbox parsing, and runtime failover.

## Quality gates
Backend pytest + ruff, frontend Vitest + ESLint + TypeScript + production build, migration checks, Docker health smoke, secret scan, independent review.
