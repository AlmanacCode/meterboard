from __future__ import annotations

from collections import OrderedDict, defaultdict
from threading import RLock
from time import monotonic
from typing import Any, Protocol
from uuid import UUID

from psycopg import Error
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from meterboard.connections import Connection, StoredConnection


def set_owner_scope(cursor: Any, owner_id: str) -> None:
    """Enter the restricted RLS role and bind this transaction to one owner."""
    cursor.execute("set local role meterboard_app")
    cursor.execute(
        "select set_config('meterboard.owner_id', %s, true)",
        (owner_id,),
    )


class ConnectionStore(Protocol):
    def ready(self) -> bool: ...

    def consume_probe(
        self, owner_id: str, *, limit: int, window_seconds: int
    ) -> bool: ...

    def add(self, item: StoredConnection, *, limit: int) -> bool: ...

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]: ...

    def get_for_owner(
        self, owner_id: str, connection_id: UUID
    ) -> StoredConnection | None: ...

    def delete_for_owner(self, owner_id: str, connection_id: UUID) -> bool: ...


class MemoryStore:
    def __init__(self, *, rate_limit_capacity: int = 10_000) -> None:
        self._items: dict[str, list[StoredConnection]] = defaultdict(list)
        self._probe_windows: OrderedDict[str, tuple[float, int]] = OrderedDict()
        self._rate_limit_capacity = rate_limit_capacity
        self._lock = RLock()

    def ready(self) -> bool:
        return True

    def consume_probe(self, owner_id: str, *, limit: int, window_seconds: int) -> bool:
        now = monotonic()
        with self._lock:
            started_at, count = self._probe_windows.get(owner_id, (now, 0))
            if started_at <= now - window_seconds:
                started_at, count = now, 0
            if count >= limit:
                return False
            self._probe_windows[owner_id] = (started_at, count + 1)
            self._probe_windows.move_to_end(owner_id)
            while len(self._probe_windows) > self._rate_limit_capacity:
                self._probe_windows.popitem(last=False)
            return True

    def add(self, item: StoredConnection, *, limit: int) -> bool:
        owner_id = item.connection.owner_id
        with self._lock:
            if len(self._items[owner_id]) >= limit:
                return False
            self._items[owner_id].append(item)
            return True

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]:
        with self._lock:
            return list(self._items[owner_id])

    def get_for_owner(
        self, owner_id: str, connection_id: UUID
    ) -> StoredConnection | None:
        with self._lock:
            return next(
                (
                    item
                    for item in self._items[owner_id]
                    if item.connection.id == connection_id
                ),
                None,
            )

    def delete_for_owner(self, owner_id: str, connection_id: UUID) -> bool:
        with self._lock:
            item = self.get_for_owner(owner_id, connection_id)
            if item is None:
                return False
            self._items[owner_id].remove(item)
            return True


class PostgresStore:
    """Synchronous store backed by a small psycopg connection pool."""

    def __init__(self, database_url: str):
        self.pool = ConnectionPool(
            conninfo=database_url,
            min_size=1,
            max_size=5,
            kwargs={"row_factory": dict_row},
            open=True,
        )

    def ready(self) -> bool:
        try:
            with self.pool.connection() as conn, conn.cursor() as cursor:
                set_owner_scope(cursor, "__meterboard_readiness__")
                cursor.execute(
                    "select count(*) from public.connections where owner_id = %s",
                    ("__meterboard_readiness__",),
                )
                return cursor.fetchone() is not None
        except Error:
            return False

    def consume_probe(self, owner_id: str, *, limit: int, window_seconds: int) -> bool:
        with self.pool.connection() as conn, conn.cursor() as cursor:
            set_owner_scope(cursor, owner_id)
            cursor.execute(
                """
                insert into public.probe_rate_limits as limits
                  (owner_id, window_started_at, probe_count)
                values (%s, now(), 1)
                on conflict (owner_id) do update
                  set window_started_at = case
                        when limits.window_started_at <=
                             now() - make_interval(secs => %s)
                        then now() else limits.window_started_at end,
                      probe_count = case
                        when limits.window_started_at <=
                             now() - make_interval(secs => %s)
                        then 1 else limits.probe_count + 1 end
                  where limits.window_started_at <=
                        now() - make_interval(secs => %s)
                     or limits.probe_count < %s
                returning owner_id
                """,
                (owner_id, window_seconds, window_seconds, window_seconds, limit),
            )
            return cursor.fetchone() is not None

    @staticmethod
    def _stored(row: dict[str, Any]) -> StoredConnection:
        credentials = row.pop("encrypted_credentials")
        return StoredConnection(
            connection=Connection.model_validate(row),
            encrypted_credentials=bytes(credentials),
        )

    def add(self, item: StoredConnection, *, limit: int) -> bool:
        connection = item.connection
        with self.pool.connection() as conn, conn.cursor() as cursor:
            set_owner_scope(cursor, connection.owner_id)
            cursor.execute(
                "select pg_advisory_xact_lock(hashtextextended(%s, 0))",
                (connection.owner_id,),
            )
            cursor.execute(
                "select count(*) from public.connections where owner_id = %s",
                (connection.owner_id,),
            )
            row = cursor.fetchone()
            if row is None or int(row["count"]) >= limit:
                return False
            cursor.execute(
                """
                insert into public.connections
                  (id, owner_id, provider, label, status, encrypted_credentials,
                   created_at, last_synced_at, error_code)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    connection.id,
                    connection.owner_id,
                    connection.provider,
                    connection.label,
                    connection.status.value,
                    item.encrypted_credentials,
                    connection.created_at,
                    connection.last_synced_at,
                    connection.error_code,
                ),
            )
            return True

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]:
        with self.pool.connection() as conn, conn.cursor() as cursor:
            set_owner_scope(cursor, owner_id)
            cursor.execute(
                """
                select id, owner_id, provider, label, status, created_at,
                       last_synced_at, error_code, encrypted_credentials
                  from public.connections
                 where owner_id = %s
                 order by created_at desc
                """,
                (owner_id,),
            )
            return [self._stored(dict(row)) for row in cursor.fetchall()]

    def get_for_owner(
        self, owner_id: str, connection_id: UUID
    ) -> StoredConnection | None:
        with self.pool.connection() as conn, conn.cursor() as cursor:
            set_owner_scope(cursor, owner_id)
            cursor.execute(
                """
                select id, owner_id, provider, label, status, created_at,
                       last_synced_at, error_code, encrypted_credentials
                  from public.connections
                 where owner_id = %s and id = %s
                """,
                (owner_id, connection_id),
            )
            row = cursor.fetchone()
            return self._stored(dict(row)) if row else None

    def delete_for_owner(self, owner_id: str, connection_id: UUID) -> bool:
        with self.pool.connection() as conn, conn.cursor() as cursor:
            set_owner_scope(cursor, owner_id)
            cursor.execute(
                "delete from public.connections where owner_id = %s and id = %s",
                (owner_id, connection_id),
            )
            return cursor.rowcount == 1
