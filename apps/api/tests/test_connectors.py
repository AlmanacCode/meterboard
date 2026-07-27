import httpx
import pytest
import respx

from meterboard.connectors import ConnectorRegistry, CredentialRejected, redact


def test_all_launch_providers_have_an_explicit_validation_strategy():
    registry = ConnectorRegistry()
    assert set(registry.slugs()) == {
        "openai",
        "anthropic",
        "github",
        "vercel",
        "supabase",
        "modal",
        "render",
        "resend",
        "posthog",
        "workos",
    }
    assert all(
        registry.spec(slug).strategy in {"http", "oauth", "github_app", "sdk"}
        for slug in registry.slugs()
    )


@respx.mock
def test_openai_validation_uses_read_only_admin_identity_request():
    route = respx.get(
        "https://api.openai.com/v1/organization/users", params={"limit": "1"}
    ).mock(return_value=httpx.Response(200, json={"data": []}))
    ConnectorRegistry().validate("openai", {"admin_key": "secret-admin-key"})
    assert route.called
    request = route.calls[0].request
    assert request.headers["authorization"] == "Bearer secret-admin-key"


@respx.mock
def test_provider_rejection_never_leaks_the_submitted_secret():
    respx.get(
        "https://api.openai.com/v1/organization/users", params={"limit": "1"}
    ).mock(
        return_value=httpx.Response(
            401, json={"error": {"message": "bad secret-admin-key"}}
        )
    )
    with pytest.raises(CredentialRejected) as error:
        ConnectorRegistry().validate("openai", {"admin_key": "secret-admin-key"})
    assert "secret-admin-key" not in str(error.value)


def test_redaction_covers_authorization_and_provider_secret_shapes():
    text = "Authorization: Bearer abc123 sk-test re_example phx_example"
    result = redact(text, ["abc123"])
    assert "abc123" not in result
    assert "sk-test" not in result
    assert "re_example" not in result
    assert "phx_example" not in result
