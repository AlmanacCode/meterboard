import base64
import os

import pytest

from meterboard.crypto import CredentialCipher, InvalidCredentialCiphertext


def key() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def test_credentials_round_trip_without_plaintext_in_ciphertext():
    cipher = CredentialCipher(key())
    sealed = cipher.seal({"api_key": "sk-sensitive", "project_id": "42"})

    assert b"sk-sensitive" not in sealed
    assert cipher.open(sealed) == {"api_key": "sk-sensitive", "project_id": "42"}


def test_tampered_credentials_are_rejected():
    cipher = CredentialCipher(key())
    sealed = bytearray(cipher.seal({"token": "secret"}))
    sealed[-1] ^= 1

    with pytest.raises(InvalidCredentialCiphertext):
        cipher.open(bytes(sealed))


def test_invalid_encryption_key_is_rejected():
    with pytest.raises(ValueError, match="32-byte"):
        CredentialCipher(base64.urlsafe_b64encode(b"short").decode())
