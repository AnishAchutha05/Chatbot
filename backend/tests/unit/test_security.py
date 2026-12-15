import pytest

from app.core.security import encrypt_secret, decrypt_secret
from app.core.config import settings


def test_encrypt_decrypt_roundtrip(monkeypatch):
    monkeypatch.setattr(settings, "credential_encryption_key", "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=")
    enc = encrypt_secret("secret")
    assert enc != "secret"
    assert decrypt_secret(enc) == "secret"


def test_invalid_key_fails_safely(monkeypatch):
    monkeypatch.setattr(settings, "credential_encryption_key", "not-a-key")
    with pytest.raises(Exception):
        encrypt_secret("secret")
