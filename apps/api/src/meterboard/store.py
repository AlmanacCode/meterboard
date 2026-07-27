from __future__ import annotations

from collections import defaultdict
from typing import Any, Protocol
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from meterboard.connections import Connection, StoredConnection


class ConnectionStore(Protocol):
    def add(self, item: StoredConnection) -> None: ...

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]: ...

    def get_for_owner(
        self, owner_id: str, connection_id: UUID
    ) -> StoredConnection | None: ...

    def delete_for_owner(self, owner_id: str, connection_id: UUID) -> bool: ...


class MemoryStore:
    def __init__(self) -> None:
        self._items: dict[str, list[StoredConnection]] = defaultdict(list)

    def add(self, item: StoredConnection) -> None:
        self._items[item.connection.owner_id].append(item)

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]:
        return list(self._items[owner_id])

    def get_for_owner(
        self, owner_id: str, connection_id: UUID
    ) -> StoredConnection | None:
        return next(
            (
                item
                for item in self._items[owner_id]
                if item.connection.id == connection_id
            ),
            None,
        )

    def delete_for_owner(self, owner_id: str, connection_id: UUID) -> bool:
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

    @staticmethod
    def _stored(row: dict[str, Any]) -> StoredConnection:
        credentials = row.pop("encrypted_credentials")
        return StoredConnection(
            connection=Connection.model_validate(row),
            encrypted_credentials=bytes(credentials),
        )

    def add(self, item: StoredConnection) -> None:
        connection = item.connection
        with self.pool.connection() as conn, conn.cursor() as cursor:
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

    def list_for_owner(self, owner_id: str) -> list[StoredConnection]:
        with self.pool.connection() as conn, conn.cursor() as cursor:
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
            cursor.execute(
                "delete from public.connections where owner_id = %s and id = %s",
                (owner_id, connection_id),
            )
            return cursor.rowcount == 1
