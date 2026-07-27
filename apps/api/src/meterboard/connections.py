from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

CredentialName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
CredentialValue = Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class ConnectionStatus(StrEnum):
    pending = "pending"
    connected = "connected"
    error = "error"
    disconnected = "disconnected"


class ConnectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9-]+$")
    label: str = Field(min_length=1, max_length=80)
    credentials: dict[CredentialName, CredentialValue] = Field(max_length=8)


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
