from meterboard.catalog import catalog, provider


def test_catalog_contains_the_ten_launch_providers():
    assert tuple(item.slug for item in catalog()) == (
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
    )


def test_every_provider_explains_connection_and_metric_truth():
    for item in catalog():
        assert item.connection.methods
        assert item.connection.instructions_url.startswith("https://")
        assert item.metrics
        assert all(
            metric.source in {"provider", "calculated", "manual"}
            for metric in item.metrics
        )


def test_github_uses_app_installation_not_generic_oauth():
    github = provider("github")
    assert github is not None
    assert github.connection.methods == ("github_app",)


def test_vendor_gaps_are_truthful():
    openai = provider("openai")
    anthropic = provider("anthropic")
    workos = provider("workos")
    assert openai is not None and anthropic is not None and workos is not None
    assert "prepaid-credit" in openai.caveat
    assert "wallet balance" in anthropic.caveat
    assert any(metric.source == "manual" for metric in workos.metrics)


def test_unknown_provider_returns_none():
    assert provider("not-real") is None
