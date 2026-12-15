from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings
from app.core.exceptions import ConfigurationError


def _get_fernet() -> Fernet:
    key = settings.credential_encryption_key
    if not key:
        raise ConfigurationError(
            "CREDENTIAL_ENCRYPTION_KEY is not configured. Generate a Fernet key and set it in the environment."
        )
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception as e:
        raise ConfigurationError("CREDENTIAL_ENCRYPTION_KEY is invalid. It must be a valid Fernet key.") from e


def encrypt_secret(value: str) -> str:
    f = _get_fernet()
    return f.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    f = _get_fernet()
    try:
        return f.decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as e:
        raise ConfigurationError("Stored credential could not be decrypted. Check CREDENTIAL_ENCRYPTION_KEY.") from e
