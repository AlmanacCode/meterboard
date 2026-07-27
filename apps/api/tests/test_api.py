import base64
import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from meterboard.api import create_app, runtime_app
from meterboard.connectors import ConnectorRegistry
from meterboard.crypto import CredentialCipher
from meterboard.store import MemoryStore


def client() -> TestClient:
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    app = create_app(store=MemoryStore(), cipher=CredentialCipher(key), testing=True)
    return TestClient(app)


def test_health_and_provider_catalog_are_public():
    with client() as api:
        assert api.get("/health").json() == {"status": "ok"}
        assert api.get("/readyz").json() == {"status": "ready"}
        response = api.get("/v1/providers")

    assert response.status_code == 200
    assert len(response.json()) == 10


def test_connections_require_authentication():
    with client() as api:
        response = api.get("/v1/connections")

    assert response.status_code == 401


def test_connection_is_owner_scoped_and_never_returns_credentials():
    headers = {"x-meterboard-user": "user_123"}
    with client() as api:
        created = api.post(
            "/v1/connections",
            headers=headers,
            json={
                "provider": "openai",
                "label": "Almanac OpenAI",
                "credentials": {"admin_key": "sk-admin-sensitive"},
            },
        )
        listed = api.get("/v1/connections", headers=headers)
        other = api.get("/v1/connections", headers={"x-meterboard-user": "user_other"})

    assert created.status_code == 201
    assert created.json()["status"] == "pending"
    assert "credentials" not in created.text
    assert "sensitive" not in created.text
    assert listed.json() == [created.json()]
    assert other.json() == []


def test_connection_requires_exact_provider_fields():
    with client() as api:
        response = api.post(
            "/v1/connections",
            headers={"x-meterboard-user": "user_123"},
            json={
                "provider": "modal",
                "label": "Modal",
                "credentials": {"token_id": "id-only"},
            },
        )

    assert response.status_code == 422
    assert "token_secret" in response.text


def test_runtime_app_never_accepts_the_test_owner_header(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("WORKOS_ISSUER", raising=False)
    monkeypatch.delenv("WORKOS_AUDIENCE", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("CREDENTIAL_ENCRYPTION_KEY", raising=False)

    with TestClient(runtime_app()) as api:
        readiness = api.get("/readyz")
        response = api.get(
            "/v1/connections",
            headers={"x-meterboard-user": "victim"},
        )

    assert readiness.status_code == 503
    assert response.status_code == 503


def test_staging_fails_startup_without_deployed_configuration(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "staging")
    for name in (
        "WORKOS_ISSUER",
        "WORKOS_AUDIENCE",
        "DATABASE_URL",
        "CREDENTIAL_ENCRYPTION_KEY",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(RuntimeError, match="deployed environments require"):
        runtime_app()


@pytest.mark.parametrize(
    ("provider", "credentials"),
    [
        ("github", {}),
        ("modal", {"token_id": "id", "token_secret": "secret"}),
    ],
)
def test_deferred_validation_flows_are_not_persisted(provider, credentials):
    store = MemoryStore()
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    app = create_app(
        store=store,
        cipher=CredentialCipher(key),
        validator=ConnectorRegistry(),
        testing=True,
    )

    with TestClient(app) as api:
        response = api.post(
            "/v1/connections",
            headers={"x-meterboard-user": "user_123"},
            json={"provider": provider, "label": provider, "credentials": credentials},
        )
        listed = api.get("/v1/connections", headers={"x-meterboard-user": "user_123"})

    assert response.status_code == 501
    assert listed.json() == []


@pytest.mark.parametrize(
    "credentials",
    [
        {"admin_key": "x" * 4097},
        {"admin_key": "valid", "ignored": ""},
    ],
)
def test_credentials_are_strictly_bounded(credentials):
    with client() as api:
        response = api.post(
            "/v1/connections",
            headers={"x-meterboard-user": "user_123"},
            json={
                "provider": "openai",
                "label": "OpenAI",
                "credentials": credentials,
            },
        )

    assert response.status_code == 422


def test_provider_probes_are_rate_limited_per_owner():
    class PassingValidator:
        def validate(self, provider, credentials):
            del provider, credentials

    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    app = create_app(
        store=MemoryStore(),
        cipher=CredentialCipher(key),
        validator=PassingValidator(),
        testing=True,
        probe_limit=2,
    )

    with TestClient(app) as api:
        responses = [
            api.post(
                "/v1/connections",
                headers={"x-meterboard-user": "user_123"},
                json={
                    "provider": "openai",
                    "label": f"OpenAI {index}",
                    "credentials": {"admin_key": "valid"},
                },
            )
            for index in range(3)
        ]

    assert [response.status_code for response in responses] == [201, 201, 429]


def test_connection_limit_is_enforced_under_concurrent_http_requests():
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    app = create_app(
        store=MemoryStore(),
        cipher=CredentialCipher(key),
        testing=True,
        connection_limit=1,
    )

    with TestClient(app) as api:

        def create(index):
            return api.post(
                "/v1/connections",
                headers={"x-meterboard-user": "user_123"},
                json={
                    "provider": "openai",
                    "label": f"OpenAI {index}",
                    "credentials": {"admin_key": "valid"},
                },
            )

        with ThreadPoolExecutor(max_workers=8) as executor:
            responses = list(executor.map(create, range(20)))

    statuses = [response.status_code for response in responses]
    assert statuses.count(201) == 1
    assert statuses.count(409) == 19
