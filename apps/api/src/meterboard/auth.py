from __future__ import annotations

import os
from collections.abc import Callable

import jwt
from fastapi import Header, HTTPException
from jwt import PyJWKClient

OwnerDependency = Callable[..., str]


def testing_owner(x_meterboard_user: str | None = Header(default=None)) -> str:
    if not x_meterboard_user:
        raise HTTPException(status_code=401, detail="authentication required")
    return x_meterboard_user


class WorkOSBearerAuth:
    configured = True

    def __init__(self, issuer: str, audience: str):
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.jwks = PyJWKClient(f"{self.issuer}/.well-known/jwks.json")

    def __call__(self, authorization: str | None = Header(default=None)) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="authentication required")
        token = authorization.removeprefix("Bearer ").strip()
        try:
            signing_key = self.jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
            )
        except jwt.PyJWTError as error:
            raise HTTPException(
                status_code=401, detail="invalid access token"
            ) from error
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise HTTPException(status_code=401, detail="access token has no subject")
        return subject


def production_auth() -> WorkOSBearerAuth:
    issuer = os.environ.get("WORKOS_ISSUER", "")
    audience = os.environ.get("WORKOS_AUDIENCE", "")
    if not issuer or not audience:
        return MissingProductionAuth()
    return WorkOSBearerAuth(issuer, audience)


class MissingProductionAuth(WorkOSBearerAuth):
    configured = False

    def __init__(self) -> None:
        pass

    def __call__(self, authorization: str | None = Header(default=None)) -> str:
        del authorization
        raise HTTPException(status_code=503, detail="authentication is not configured")
