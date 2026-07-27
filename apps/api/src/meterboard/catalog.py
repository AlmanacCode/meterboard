from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class CredentialField(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    label: str
    secret: bool = True
    placeholder: str = ""


class ConnectionRecipe(BaseModel):
    model_config = ConfigDict(frozen=True)

    methods: tuple[Literal["oauth", "github_app", "api_key", "admin_key", "token"], ...]
    fields: tuple[CredentialField, ...] = ()
    instructions_url: str
    role: str
    summary: str


class MetricDefinition(BaseModel):
    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    unit: str
    source: Literal["provider", "calculated", "manual"]


class ProviderDefinition(BaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    name: str
    category: str
    accent: str
    connection: ConnectionRecipe
    metrics: tuple[MetricDefinition, ...]
    caveat: str


def metric(
    key: str,
    label: str,
    unit: str,
    source: Literal["provider", "calculated", "manual"] = "provider",
) -> MetricDefinition:
    return MetricDefinition(key=key, label=label, unit=unit, source=source)


_KEY = CredentialField(name="api_key", label="API key", placeholder="Paste key")
_TOKEN = CredentialField(name="token", label="Access token", placeholder="Paste token")
_ADMIN = CredentialField(
    name="admin_key", label="Admin API key", placeholder="Paste admin key"
)

_PROVIDERS = (
    ProviderDefinition(
        slug="openai",
        name="OpenAI",
        category="AI",
        accent="#10a37f",
        connection=ConnectionRecipe(
            methods=("admin_key",),
            fields=(_ADMIN,),
            instructions_url="https://platform.openai.com/settings/organization/admin-keys",
            role="Organization owner",
            summary="Read organization usage and costs with an Admin API key.",
        ),
        metrics=(
            metric("cost", "Cost", "USD"),
            metric("tokens", "Tokens", "tokens"),
            metric("budget", "Budget", "USD", "manual"),
            metric("runway", "Runway", "days", "calculated"),
        ),
        caveat="Costs do not prove an authoritative prepaid-credit balance.",
    ),
    ProviderDefinition(
        slug="anthropic",
        name="Anthropic",
        category="AI",
        accent="#d97757",
        connection=ConnectionRecipe(
            methods=("admin_key",),
            fields=(_ADMIN,),
            instructions_url="https://console.anthropic.com/settings/admin-keys",
            role="Organization admin",
            summary="Read organization usage, cost, rate limits, and spend limits.",
        ),
        metrics=(
            metric("cost", "Cost", "USD"),
            metric("tokens", "Tokens", "tokens"),
            metric("spend_limit", "Spend limit", "USD"),
            metric("runway", "Runway", "days", "calculated"),
        ),
        caveat=(
            "A spend limit is not a wallet balance; Admin keys are distinct from "
            "ordinary inference API keys."
        ),
    ),
    ProviderDefinition(
        slug="github",
        name="GitHub",
        category="Development",
        accent="#f0f6fc",
        connection=ConnectionRecipe(
            methods=("github_app",),
            instructions_url="https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party",
            role="Organization owner",
            summary="Install the read-only GitHub App without repository contents.",
        ),
        metrics=(
            metric("actions_minutes", "Actions minutes", "minutes"),
            metric("storage", "Artifact storage", "GB"),
            metric("seats", "Seats", "seats"),
        ),
        caveat="Billing endpoints depend on account type and owner permissions.",
    ),
    ProviderDefinition(
        slug="vercel",
        name="Vercel",
        category="Cloud",
        accent="#ffffff",
        connection=ConnectionRecipe(
            methods=("oauth", "token"),
            fields=(_TOKEN,),
            instructions_url="https://vercel.com/account/settings/tokens",
            role="Team owner",
            summary="Authorize a team or provide a scoped access token.",
        ),
        metrics=(
            metric("cost", "Cost", "USD"),
            metric("bandwidth", "Bandwidth", "GB"),
            metric("functions", "Function usage", "GB-hours"),
            metric("builds", "Build time", "minutes"),
        ),
        caveat="Available billing detail varies by Vercel plan.",
    ),
    ProviderDefinition(
        slug="supabase",
        name="Supabase",
        category="Cloud",
        accent="#3ecf8e",
        connection=ConnectionRecipe(
            methods=("oauth", "token"),
            fields=(_TOKEN,),
            instructions_url="https://supabase.com/dashboard/account/tokens",
            role="Organization owner",
            summary="Authorize projects or provide a personal access token.",
        ),
        metrics=(
            metric("database", "Database size", "GB"),
            metric("storage", "Storage", "GB"),
            metric("egress", "Egress", "GB"),
            metric("spend_cap", "Spend cap", "state"),
        ),
        caveat="A spend cap can become an availability risk when quotas are exhausted.",
    ),
    ProviderDefinition(
        slug="modal",
        name="Modal",
        category="Compute",
        accent="#7c5cff",
        connection=ConnectionRecipe(
            methods=("token",),
            fields=(
                CredentialField(name="token_id", label="Token ID"),
                CredentialField(name="token_secret", label="Token secret"),
            ),
            instructions_url="https://modal.com/settings",
            role="Workspace admin",
            summary="Provide a workspace token pair for billing reports.",
        ),
        metrics=(
            metric("cost", "Cost", "USD"),
            metric("compute", "Compute", "seconds"),
            metric("budget", "Budget", "USD"),
            metric("runway", "Runway", "days", "calculated"),
        ),
        caveat="Keep provider-native budget enforcement enabled as a backstop.",
    ),
    ProviderDefinition(
        slug="render",
        name="Render",
        category="Cloud",
        accent="#46e3b7",
        connection=ConnectionRecipe(
            methods=("api_key",),
            fields=(_KEY,),
            instructions_url="https://dashboard.render.com/u/settings#api-keys",
            role="Workspace admin",
            summary=(
                "Provide a Render API key for workspace metadata and operational usage."
            ),
        ),
        metrics=(
            metric("services", "Services", "services"),
            metric("cost", "Cost", "USD", "manual"),
            metric("renewal", "Renewal", "date", "manual"),
        ),
        caveat="Public service APIs may not expose an authoritative live bill.",
    ),
    ProviderDefinition(
        slug="resend",
        name="Resend",
        category="Communication",
        accent="#f8fafc",
        connection=ConnectionRecipe(
            methods=("oauth", "api_key"),
            fields=(_KEY,),
            instructions_url="https://resend.com/api-keys",
            role="Workspace admin",
            summary=(
                "Authorize with OAuth 2.1 or use a full-access key for email activity."
            ),
        ),
        metrics=(
            metric("emails", "Emails sent", "emails"),
            metric("allowance", "Plan allowance", "emails", "manual"),
            metric("delivery_rate", "Delivery rate", "%", "calculated"),
        ),
        caveat=(
            "Plan allowance may require manual configuration if billing is not exposed."
        ),
    ),
    ProviderDefinition(
        slug="posthog",
        name="PostHog",
        category="Analytics",
        accent="#f9bd2b",
        connection=ConnectionRecipe(
            methods=("oauth", "api_key"),
            fields=(
                CredentialField(name="personal_api_key", label="Personal API key"),
                CredentialField(
                    name="project_id",
                    label="Project ID",
                    secret=False,
                    placeholder="12345",
                ),
            ),
            instructions_url="https://app.posthog.com/settings/user-api-keys",
            role="Project admin",
            summary=(
                "Authorize with OAuth or provide a scoped personal API key and project."
            ),
        ),
        metrics=(
            metric("events", "Events", "events"),
            metric("recordings", "Recordings", "recordings"),
            metric("cost", "Cost", "USD"),
        ),
        caveat="Product quotas differ by enabled PostHog products.",
    ),
    ProviderDefinition(
        slug="workos",
        name="WorkOS",
        category="Identity",
        accent="#6c47ff",
        connection=ConnectionRecipe(
            methods=("api_key",),
            fields=(_KEY,),
            instructions_url="https://dashboard.workos.com/api-keys",
            role="Environment admin",
            summary="Provide a secret key for non-billing environment inventory.",
        ),
        metrics=(
            metric("users", "Users", "users"),
            metric("organizations", "Organizations", "organizations"),
            metric("invitations", "Invitations", "invitations"),
            metric("cost", "Cost", "USD", "manual"),
        ),
        caveat=(
            "Customer objects do not necessarily equal billable MAUs or invoice totals."
        ),
    ),
)


def catalog() -> tuple[ProviderDefinition, ...]:
    return _PROVIDERS


def provider(slug: str) -> ProviderDefinition | None:
    return next((item for item in _PROVIDERS if item.slug == slug), None)
