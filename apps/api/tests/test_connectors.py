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


def test_redaction_keeps_ordinary_words_that_start_with_a_secret_prefix():
    text = "provider rejected the credential or required role"
    assert redact(text) == text


@respx.mock
def test_provider_rejection_detail_is_not_garbled_by_redaction():
    respx.get(
        "https://api.openai.com/v1/organization/users", params={"limit": "1"}
    ).mock(return_value=httpx.Response(403, json={}))
    with pytest.raises(CredentialRejected) as error:
        ConnectorRegistry().validate("openai", {"admin_key": "secret-admin-key"})
    assert str(error.value) == "provider rejected the credential or required role"


def test_redaction_still_covers_every_separated_secret_prefix():
    secrets = [
        "sk-proj-abc123XYZ",
        "sk-ant-api03-abc123",
        "sk_live_abc123XYZ",
        "re_abc123XYZ",
        "phx_abc123XYZ",
        "ak-abc123XYZ",
        "as-abc123XYZ",
    ]
    for secret in secrets:
        assert redact(f"token {secret} end") == "token [REDACTED] end"
