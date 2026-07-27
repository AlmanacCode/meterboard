from __future__ import annotations

import base64
import os

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware

from meterboard.auth import production_auth, testing_owner
from meterboard.catalog import ProviderDefinition, catalog, provider
from meterboard.connections import (
    Connection,
    ConnectionCreate,
    StoredConnection,
    new_connection,
)
from meterboard.connectors import (
    ConnectorRegistry,
    CredentialRejected,
    ValidationDeferred,
)
from meterboard.crypto import CredentialCipher
from meterboard.store import ConnectionStore, MemoryStore, PostgresStore


def create_app(
    *,
    store: ConnectionStore,
    cipher: CredentialCipher,
    validator: ConnectorRegistry | None = None,
    testing: bool = False,
    probe_limit: int = 10,
    probe_window_seconds: int = 60,
    connection_limit: int = 50,
) -> FastAPI:
    application = FastAPI(
        title="Meterboard API",
        version="0.1.0",
        docs_url="/docs"
        if testing or os.getenv("ENVIRONMENT") != "production"
        else None,
    )
    origins = [
        value.strip()
        for value in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if value.strip()
    ]
    allowed_headers = ["Authorization", "Content-Type"]
    if testing:
        allowed_headers.append("X-Meterboard-User")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=allowed_headers,
    )
    owner_dependency = testing_owner if testing else production_auth()
    auth_configured = testing or getattr(owner_dependency, "configured", False)

    @application.get("/health")
    @application.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/readyz")
    def readiness() -> dict[str, str]:
        if not auth_configured or not store.ready():
            raise HTTPException(status_code=503, detail="service is not ready")
        return {"status": "ready"}

    @application.get("/v1/providers", response_model=list[ProviderDefinition])
    def providers() -> list[ProviderDefinition]:
        return list(catalog())

    @application.get("/v1/connections", response_model=list[Connection])
    def connections(owner_id: str = Depends(owner_dependency)) -> list[Connection]:
        return [item.connection for item in store.list_for_owner(owner_id)]

    @application.post(
        "/v1/connections",
        response_model=Connection,
        status_code=status.HTTP_201_CREATED,
    )
    def connect(
        request: ConnectionCreate,
        owner_id: str = Depends(owner_dependency),
    ) -> Connection:
        definition = provider(request.provider)
        if definition is None:
            raise HTTPException(status_code=404, detail="unknown provider")
        required = {field.name for field in definition.connection.fields}
        supplied = {
            key
            for key, value in request.credentials.items()
            if isinstance(value, str) and value
        }
        missing = sorted(required - supplied)
        if missing:
            raise HTTPException(
                status_code=422,
                detail=f"missing credential fields: {', '.join(missing)}",
            )
        unknown = sorted(supplied - required)
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"unknown credential fields: {', '.join(unknown)}",
            )
        if len(store.list_for_owner(owner_id)) >= connection_limit:
            raise HTTPException(
                status_code=409, detail="connection limit reached for this owner"
            )
        if validator is not None:
            if not store.consume_probe(
                owner_id,
                limit=probe_limit,
                window_seconds=probe_window_seconds,
            ):
                raise HTTPException(
                    status_code=429,
                    detail="provider validation rate limit exceeded",
                )
            try:
                validator.validate(request.provider, request.credentials)
            except ValidationDeferred as error:
                raise HTTPException(
                    status_code=status.HTTP_501_NOT_IMPLEMENTED,
                    detail="this provider connection flow is not implemented",
                ) from error
            except CredentialRejected as error:
                raise HTTPException(status_code=422, detail=str(error)) from error
        connection = new_connection(owner_id, request)
        credential_context = (
            f"{connection.owner_id}\0{connection.provider}\0{connection.id}"
        )
        stored = StoredConnection(
            connection=connection,
            encrypted_credentials=cipher.seal(
                request.credentials, context=credential_context
            ),
        )
        if not store.add(stored, limit=connection_limit):
            raise HTTPException(
                status_code=409, detail="connection limit reached for this owner"
            )
        return connection

    @application.delete(
        "/v1/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT
    )
    def disconnect(
        connection_id: str,
        owner_id: str = Depends(owner_dependency),
    ) -> Response:
        from uuid import UUID

        try:
            parsed_id = UUID(connection_id)
        except ValueError as error:
            raise HTTPException(
                status_code=404, detail="connection not found"
            ) from error
        if not store.delete_for_owner(owner_id, parsed_id):
            raise HTTPException(status_code=404, detail="connection not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return application


def runtime_app() -> FastAPI:
    environment = os.getenv("ENVIRONMENT", "development")
    encoded_key = os.getenv("CREDENTIAL_ENCRYPTION_KEY")
    database_url = os.getenv("DATABASE_URL")
    issuer = os.getenv("WORKOS_ISSUER")
    audience = os.getenv("WORKOS_AUDIENCE")
    deployed = environment in {"staging", "production"}
    if deployed and not all((encoded_key, database_url, issuer, audience)):
        raise RuntimeError(
            "deployed environments require CREDENTIAL_ENCRYPTION_KEY, DATABASE_URL, "
            "WORKOS_ISSUER, and WORKOS_AUDIENCE"
        )
    if not encoded_key:
        encoded_key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    store: ConnectionStore = (
        PostgresStore(database_url) if database_url else MemoryStore()
    )
    return create_app(
        store=store,
        cipher=CredentialCipher(encoded_key),
        validator=ConnectorRegistry(),
        testing=False,
    )


app = runtime_app()
