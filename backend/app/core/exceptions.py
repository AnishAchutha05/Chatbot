from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base application error with a safe, user-facing message."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class ConfigurationError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(message, code="CONFIGURATION_ERROR", status_code=400, details=details)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Invalid credentials.", *, details: dict[str, Any] | None = None):
        super().__init__(message, code="AUTHENTICATION_ERROR", status_code=401, details=details)


class NotFoundError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(message, code="NOT_FOUND", status_code=404, details=details)


class ProviderError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(message, code="PROVIDER_ERROR", status_code=502, details=details)


class RateLimitError(AppError):
    def __init__(self, message: str = "Rate limit exceeded. Please try again later.", *, details: dict[str, Any] | None = None):
        super().__init__(message, code="RATE_LIMIT_ERROR", status_code=429, details=details)


class ExternalServiceError(AppError):
    def __init__(self, message: str, *, code: str = "EXTERNAL_SERVICE_ERROR", status_code: int = 502, details: dict[str, Any] | None = None):
        super().__init__(message, code=code, status_code=status_code, details=details)
