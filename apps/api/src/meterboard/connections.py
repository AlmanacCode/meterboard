from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class ConnectionStatus(StrEnum):
    pending = "pending"
    connected = "connected"
    error = "error"
    disconnected = "disconnected"


class ConnectionCreate(BaseModel):
    provider: str
    label: str = Field(min_length=1, max_length=80)
    credentials: dict[str, str]


class Connection(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    owner_id: str
    provider: str
    label: str
    status: ConnectionStatus
    created_at: datetime
    last_synced_at: datetime | None = None
    error_code: str | None = None


class StoredConnection(BaseModel):
    model_config = ConfigDict(frozen=True)

    connection: Connection
    encrypted_credentials: bytes


def new_connection(owner_id: str, request: ConnectionCreate) -> Connection:
    return Connection(
        id=uuid4(),
        owner_id=owner_id,
        provider=request.provider,
        label=request.label,
        status=ConnectionStatus.pending,
        created_at=datetime.now(UTC),
    )
