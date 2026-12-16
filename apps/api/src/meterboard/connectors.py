from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

import httpx

ValidationStrategy = Literal["http", "oauth", "github_app", "sdk"]


class CredentialRejected(ValueError):
    """A credential could not be verified; message is safe to show or log."""


class ValidationDeferred(ValueError):
    """Validation occurs in the provider's OAuth/App/SDK flow."""


@dataclass(frozen=True)
class ProbeSpec:
    slug: str
    strategy: ValidationStrategy
    method: str = "GET"
    url: str | None = None
    credential_field: str | None = None
    auth: Literal["bearer", "x-api-key", "none"] = "none"
    params: tuple[tuple[str, str], ...] = ()
    headers: tuple[tuple[str, str], ...] = ()
    note: str = ""


_SPECS = (
    ProbeSpec(
        "openai",
        "http",
        url="https://api.openai.com/v1/organization/users",
        credential_field="admin_key",
        auth="bearer",
        params=(("limit", "1"),),
        note="Organization Admin API key; read-only user listing.",
    ),
    ProbeSpec(
        "anthropic",
        "http",
        url="https://api.anthropic.com/v1/organizations/me",
        credential_field="admin_key",
        auth="x-api-key",
        headers=(("anthropic-version", "2023-06-01"),),
        note="Admin API key identity lookup.",
    ),
    ProbeSpec(
        "github",
        "github_app",
        note="Validated by signed GitHub App installation callback.",
    ),
    ProbeSpec(
        "vercel",
        "http",
        url="https://api.vercel.com/v2/user",
        credential_field="token",
        auth="bearer",
        note="Read current account.",
    ),
    ProbeSpec(
        "supabase",
        "http",
        url="https://api.supabase.com/v1/organizations",
        credential_field="token",
        auth="bearer",
        note="Read organizations.",
    ),
    ProbeSpec(
        "modal",
        "sdk",
        note="Validated with Modal's workspace billing SDK using the token pair.",
    ),
    ProbeSpec(
        "render",
        "http",
        url="https://api.render.com/v1/owners",
        credential_field="api_key",
        auth="bearer",
        params=(("limit", "1"),),
        note="Read accessible owners/workspaces.",
    ),
    ProbeSpec(
        "resend",
        "http",
        url="https://api.resend.com/api-keys",
        credential_field="api_key",
        auth="bearer",
        params=(("limit", "1"),),
        note="Read API key inventory; OAuth uses a separate callback flow.",
    ),
    ProbeSpec(
        "posthog",
        "http",
        url="https://app.posthog.com/api/users/@me/",
        credential_field="personal_api_key",
        auth="bearer",
        note="Read current user; OAuth uses a separate callback flow.",
    ),
    ProbeSpec(
        "workos",
        "http",
        url="https://api.workos.com/users",
        credential_field="api_key",
        auth="bearer",
        params=(("limit", "1"),),
        note="Read one environment user; not a billing probe.",
    ),
)

_SECRET_PATTERNS = (
    re.compile(r"\b(?:sk|re|phx|ak|as)[-_][A-Za-z0-9_\-]{4,}\b"),
    re.compile(r"(?i)(Authorization\s*:\s*(?:Bearer\s+)?)\S+"),
)


def redact(text: str, submitted_secrets: list[str] | tuple[str, ...] = ()) -> str:
    result = text
    for secret in submitted_secrets:
        if secret:
            result = result.replace(secret, "[REDACTED]")
    for pattern in _SECRET_PATTERNS:
        result = pattern.sub(
            lambda match: (
                f"{match.group(1)}[REDACTED]" if match.lastindex else "[REDACTED]"
            ),
            result,
        )
    return result


class ConnectorRegistry:
    def __init__(self, timeout: float = 10.0):
        self._specs = {item.slug: item for item in _SPECS}
        self.timeout = timeout

    def slugs(self) -> tuple[str, ...]:
        return tuple(self._specs)

    def spec(self, slug: str) -> ProbeSpec:
        try:
            return self._specs[slug]
        except KeyError as error:
            raise KeyError(f"unknown connector: {slug}") from error

    def validate(self, slug: str, credentials: dict[str, str]) -> None:
        spec = self.spec(slug)
        if spec.strategy != "http" or not spec.url or not spec.credential_field:
            raise ValidationDeferred(spec.note)
        secret = credentials.get(spec.credential_field, "")
        if not secret:
            raise CredentialRejected("required credential is missing")
        headers = dict(spec.headers)
        if spec.auth == "bearer":
            headers["authorization"] = f"Bearer {secret}"
        elif spec.auth == "x-api-key":
            headers["x-api-key"] = secret
        try:
            response = httpx.request(
                spec.method,
                spec.url,
                params=dict(spec.params),
                headers=headers,
                timeout=self.timeout,
                follow_redirects=False,
            )
        except httpx.HTTPError as error:
            raise CredentialRejected(
                "provider validation is temporarily unavailable"
            ) from error
        if response.status_code >= 400:
            if response.status_code in {401, 403}:
                message = "provider rejected the credential or required role"
            elif response.status_code == 429:
                message = "provider rate-limited credential validation"
            else:
                message = f"provider validation failed ({response.status_code})"
            raise CredentialRejected(redact(message, [secret]))
