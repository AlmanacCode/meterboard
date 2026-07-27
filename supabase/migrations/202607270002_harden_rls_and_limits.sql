-- Forward-only hardening for databases that already applied the baseline migration.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'meterboard_app') then
    create role meterboard_app;
  end if;
end
$$;

alter role meterboard_app
  nologin noinherit nosuperuser nocreatedb nocreaterole noreplication nobypassrls;

create table if not exists public.probe_rate_limits (
  owner_id text primary key,
  window_started_at timestamptz not null,
  probe_count integer not null check (probe_count > 0)
);

alter table public.connections enable row level security;
alter table public.connections force row level security;
alter table public.metric_snapshots enable row level security;
alter table public.metric_snapshots force row level security;
alter table public.sync_runs enable row level security;
alter table public.sync_runs force row level security;
alter table public.probe_rate_limits enable row level security;
alter table public.probe_rate_limits force row level security;

grant usage on schema public to meterboard_app;
grant select, insert, update, delete on
  public.connections,
  public.metric_snapshots,
  public.sync_runs,
  public.probe_rate_limits
  to meterboard_app;
grant meterboard_app to postgres;

revoke all on public.probe_rate_limits from anon, authenticated;

drop policy if exists connections_owner_isolation on public.connections;
create policy connections_owner_isolation on public.connections
  for all to meterboard_app
  using (owner_id = current_setting('meterboard.owner_id', true))
  with check (owner_id = current_setting('meterboard.owner_id', true));

drop policy if exists metric_snapshots_owner_isolation on public.metric_snapshots;
create policy metric_snapshots_owner_isolation on public.metric_snapshots
  for all to meterboard_app
  using (
    exists (
      select 1 from public.connections
      where connections.id = metric_snapshots.connection_id
        and connections.owner_id = current_setting('meterboard.owner_id', true)
    )
  )
  with check (
    exists (
      select 1 from public.connections
      where connections.id = metric_snapshots.connection_id
        and connections.owner_id = current_setting('meterboard.owner_id', true)
    )
  );

drop policy if exists sync_runs_owner_isolation on public.sync_runs;
create policy sync_runs_owner_isolation on public.sync_runs
  for all to meterboard_app
  using (
    exists (
      select 1 from public.connections
      where connections.id = sync_runs.connection_id
        and connections.owner_id = current_setting('meterboard.owner_id', true)
    )
  )
  with check (
    exists (
      select 1 from public.connections
      where connections.id = sync_runs.connection_id
        and connections.owner_id = current_setting('meterboard.owner_id', true)
    )
  );

drop policy if exists probe_rate_limits_owner_isolation on public.probe_rate_limits;
create policy probe_rate_limits_owner_isolation on public.probe_rate_limits
  for all to meterboard_app
  using (owner_id = current_setting('meterboard.owner_id', true))
  with check (owner_id = current_setting('meterboard.owner_id', true));
