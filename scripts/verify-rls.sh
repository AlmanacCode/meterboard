#!/usr/bin/env bash
set -euo pipefail

name="meterboard-postgres-rls-$RANDOM"
image="postgres:17-alpine@sha256:742f40ea20b9ff2ff31db5458d127452988a2164df9e17441e191f3b72252193"
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT

docker run --detach --name "$name" \
  --env POSTGRES_PASSWORD=meterboard-test-only \
  "$image" >/dev/null

for _ in $(seq 1 30); do
  if docker exec "$name" pg_isready --username postgres >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
docker exec "$name" pg_isready --username postgres >/dev/null

docker exec -i "$name" psql --username postgres --set ON_ERROR_STOP=1 <<'SQL'
create role anon nologin;
create role authenticated nologin;
create role meterboard_app login bypassrls;
SQL

for migration in supabase/migrations/*.sql; do
  docker exec -i "$name" psql --username postgres --set ON_ERROR_STOP=1 \
    < "$migration"
done

role_attributes=$(docker exec "$name" psql --username postgres --tuples-only --no-align \
  --command "select rolcanlogin, rolinherit, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls from pg_roles where rolname = 'meterboard_app'")
test "$role_attributes" = "f|f|f|f|f|f|f"

docker exec -i "$name" psql --username postgres --set ON_ERROR_STOP=1 <<'SQL'
insert into connections (
  id, owner_id, provider, label, status, encrypted_credentials
) values
  ('00000000-0000-0000-0000-000000000001', 'owner-a', 'openai', 'A', 'pending', decode('00', 'hex')),
  ('00000000-0000-0000-0000-000000000002', 'owner-b', 'openai', 'B', 'pending', decode('00', 'hex'));
SQL

for owner in owner-a owner-b; do
  visible=$(docker exec "$name" psql --username postgres --tuples-only --no-align \
    --set ON_ERROR_STOP=1 --command "
      begin;
      set local role meterboard_app;
      set local meterboard.owner_id = '$owner';
      select count(*) from connections;
      rollback;
    " | grep -E '^[0-9]+$')
  test "$visible" = "1"
done

for operation in \
  "insert into connections (id, owner_id, provider, label, status, encrypted_credentials) values ('00000000-0000-0000-0000-000000000003', 'owner-b', 'openai', 'forbidden', 'pending', decode('00', 'hex'))" \
  "update connections set owner_id = 'owner-b' where owner_id = 'owner-a'"; do
  if docker exec "$name" psql --username postgres --set ON_ERROR_STOP=1 \
    --command "
      begin;
      set local role meterboard_app;
      set local meterboard.owner_id = 'owner-a';
      $operation;
      commit;
    " >/dev/null 2>&1; then
    echo "RLS allowed a cross-owner write" >&2
    exit 1
  fi
done

for statement in \
  "with changed as (update connections set label = 'forbidden' where owner_id = 'owner-b' returning 1) select count(*) from changed" \
  "with changed as (delete from connections where owner_id = 'owner-b' returning 1) select count(*) from changed"; do
  affected=$(docker exec "$name" psql --username postgres --tuples-only --no-align \
    --set ON_ERROR_STOP=1 --command "
      begin;
      set local role meterboard_app;
      set local meterboard.owner_id = 'owner-a';
      $statement;
      rollback;
    " | grep -E '^[0-9]+$')
  test "$affected" = "0"
done

echo "Postgres RLS boundary verified"
