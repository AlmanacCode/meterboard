from __future__ import annotations

import base64
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_V1_VERSION = b"meterboard:v1:"
_V2_VERSION = b"meterboard:v2:"
_V1_ASSOCIATED_DATA = b"meterboard-provider-credentials"
_V2_ASSOCIATED_DATA = b"meterboard-provider-credentials:"


class InvalidCredentialCiphertext(ValueError):
    """Credential ciphertext cannot be authenticated or decoded."""


class CredentialCipher:
    def __init__(self, encoded_key: str):
        try:
            key = base64.urlsafe_b64decode(encoded_key.encode())
        except Exception as error:
            raise ValueError("credential encryption key must be base64") from error
        if len(key) != 32:
            raise ValueError("credential encryption key must decode to 32-byte AES key")
        self._cipher = AESGCM(key)

    def seal(self, credentials: dict[str, str], *, context: str) -> bytes:
        nonce = os.urandom(12)
        payload = json.dumps(
            credentials, sort_keys=True, separators=(",", ":")
        ).encode()
        encrypted = self._cipher.encrypt(
            nonce, payload, _V2_ASSOCIATED_DATA + context.encode()
        )
        return _V2_VERSION + nonce + encrypted

    def open(self, sealed: bytes, *, context: str) -> dict[str, str]:
        if sealed.startswith(_V2_VERSION):
            version = _V2_VERSION
            associated_data = _V2_ASSOCIATED_DATA + context.encode()
        elif sealed.startswith(_V1_VERSION):
            version = _V1_VERSION
            associated_data = _V1_ASSOCIATED_DATA
        else:
            raise InvalidCredentialCiphertext("unsupported credential ciphertext")
        body = sealed[len(version) :]
        nonce, encrypted = body[:12], body[12:]
        try:
            payload = self._cipher.decrypt(nonce, encrypted, associated_data)
            decoded = json.loads(payload)
        except (
            InvalidTag,
            ValueError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            raise InvalidCredentialCiphertext(
                "credential ciphertext failed authentication"
            ) from error
        if not isinstance(decoded, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in decoded.items()
        ):
            raise InvalidCredentialCiphertext("credential payload has invalid shape")
        return decoded

    def open_and_reseal(
        self, sealed: bytes, *, context: str
    ) -> tuple[dict[str, str], bytes | None]:
        """Read either version and return a v2 replacement for legacy ciphertext."""
        credentials = self.open(sealed, context=context)
        replacement = (
            self.seal(credentials, context=context)
            if sealed.startswith(_V1_VERSION)
            else None
        )
        return credentials, replacement
