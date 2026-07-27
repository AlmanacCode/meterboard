import base64
import json
import os

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from meterboard.crypto import CredentialCipher, InvalidCredentialCiphertext


def key() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def test_credentials_round_trip_without_plaintext_in_ciphertext():
    cipher = CredentialCipher(key())
    sealed = cipher.seal(
        {"api_key": "sk-sensitive", "project_id": "42"}, context="user:openai:id"
    )

    assert b"sk-sensitive" not in sealed
    assert cipher.open(sealed, context="user:openai:id") == {
        "api_key": "sk-sensitive",
        "project_id": "42",
    }


def test_tampered_credentials_are_rejected():
    cipher = CredentialCipher(key())
    sealed = bytearray(cipher.seal({"token": "secret"}, context="user:render:id"))
    sealed[-1] ^= 1

    with pytest.raises(InvalidCredentialCiphertext):
        cipher.open(bytes(sealed), context="user:render:id")


def test_ciphertext_cannot_be_moved_between_connection_records():
    cipher = CredentialCipher(key())
    sealed = cipher.seal({"token": "secret"}, context="owner-a:render:id-a")

    with pytest.raises(InvalidCredentialCiphertext):
        cipher.open(sealed, context="owner-b:render:id-b")


def test_legacy_v1_ciphertext_is_readable_and_can_be_resealed_as_v2():
    encoded_key = key()
    raw_key = base64.urlsafe_b64decode(encoded_key.encode())
    nonce = os.urandom(12)
    credentials = {"token": "legacy-secret"}
    payload = json.dumps(credentials, sort_keys=True, separators=(",", ":")).encode()
    legacy = (
        b"meterboard:v1:"
        + nonce
        + AESGCM(raw_key).encrypt(nonce, payload, b"meterboard-provider-credentials")
    )
    cipher = CredentialCipher(encoded_key)

    decoded, replacement = cipher.open_and_reseal(
        legacy, context="owner:render:connection"
    )

    assert decoded == credentials
    assert replacement is not None
    assert replacement.startswith(b"meterboard:v2:")
    assert cipher.open(replacement, context="owner:render:connection") == credentials


def test_invalid_encryption_key_is_rejected():
    with pytest.raises(ValueError, match="32-byte"):
        CredentialCipher(base64.urlsafe_b64encode(b"short").decode())
