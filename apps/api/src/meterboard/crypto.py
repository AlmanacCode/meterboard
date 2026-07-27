from __future__ import annotations

import base64
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_VERSION = b"meterboard:v1:"
_ASSOCIATED_DATA = b"meterboard-provider-credentials"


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

    def seal(self, credentials: dict[str, str]) -> bytes:
        nonce = os.urandom(12)
        payload = json.dumps(
            credentials, sort_keys=True, separators=(",", ":")
        ).encode()
        encrypted = self._cipher.encrypt(nonce, payload, _ASSOCIATED_DATA)
        return _VERSION + nonce + encrypted

    def open(self, sealed: bytes) -> dict[str, str]:
        if not sealed.startswith(_VERSION):
            raise InvalidCredentialCiphertext("unsupported credential ciphertext")
        body = sealed[len(_VERSION) :]
        nonce, encrypted = body[:12], body[12:]
        try:
            payload = self._cipher.decrypt(nonce, encrypted, _ASSOCIATED_DATA)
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
