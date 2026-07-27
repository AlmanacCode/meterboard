-- Meterboard baseline schema for Supabase Postgres.
create extension if not exists pgcrypto;

create table if not exists public.connections (
  id uuid primary key,
  owner_id text not null,
  organization_id text,
  provider text not null check (provider in ('openai','anthropic','github','vercel','supabase','modal','render','resend','posthog','workos')),
  label text not null check (char_length(label) between 1 and 80),
  status text not null check (status in ('pending','connected','error','disconnected')),
  encrypted_credentials bytea not null,
  key_version smallint not null default 1,
  created_at timestamptz not null default now(),
  last_synced_at timestamptz,
  error_code text
);

create index if not exists connections_owner_idx on public.connections(owner_id);
create unique index if not exists connections_owner_provider_label_idx
  on public.connections(owner_id, provider, lower(label));

create table if not exists public.metric_snapshots (
  id uuid primary key default gen_random_uuid(),
  connection_id uuid not null references public.connections(id) on delete cascade,
  metric_key text not null,
  value numeric not null,
  unit text not null,
  source text not null check (source in ('provider','calculated','manual','invoice')),
  confidence text not null default 'authoritative' check (confidence in ('authoritative','estimated','manual')),
  provider_path text,
  period_start timestamptz,
  period_end timestamptz,
  observed_at timestamptz not null default now(),
  metadata jsonb not null default '{}'::jsonb
);

create index if not exists metric_snapshots_connection_time_idx
  on public.metric_snapshots(connection_id, observed_at desc);

create table if not exists public.sync_runs (
  id uuid primary key default gen_random_uuid(),
  connection_id uuid not null references public.connections(id) on delete cascade,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  status text not null check (status in ('running','succeeded','failed','rate_limited')),
  metrics_written integer not null default 0,
  sanitized_error_code text
);

alter table public.connections enable row level security;
alter table public.metric_snapshots enable row level security;
alter table public.sync_runs enable row level security;

-- The API uses a direct server-side connection and enforces WorkOS owner_id.
-- Supabase anon/authenticated roles receive no policies and therefore no row access.
revoke all on public.connections, public.metric_snapshots, public.sync_runs from anon, authenticated;
