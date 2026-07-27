import base64
import os

from fastapi.testclient import TestClient

from meterboard.api import create_app
from meterboard.crypto import CredentialCipher
from meterboard.store import MemoryStore


def client() -> TestClient:
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    app = create_app(store=MemoryStore(), cipher=CredentialCipher(key), testing=True)
    return TestClient(app)


def test_health_and_provider_catalog_are_public():
    with client() as api:
        assert api.get("/health").json() == {"status": "ok"}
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
