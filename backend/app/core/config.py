"""Application configuration.

Loads environment variables for local development. No secrets are hardcoded.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env from repository root when present (local development).
# Environment variables already set in the process take precedence.
REPO_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPO_ROOT / ".env", override=False)


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Set it in your environment or in the repository .env file."
        )
    return value


def _optional_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer.") from exc


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise RuntimeError(f"Environment variable {name} must be a boolean value.")


def _csv_env(name: str, default: list[str] | None = None) -> list[str]:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return list(default or [])
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    jwt_secret_key: str
    app_name: str = "Student Academic Assistant API"
    api_v1_prefix: str = "/api/v1"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    auth_cookie_secure: bool = False
    auth_cookie_samesite: str = "lax"
    auth_cookie_domain: str | None = None
    cors_origins: list[str] = None  # type: ignore[assignment]
    admin_cors_origins: list[str] = None  # type: ignore[assignment]
    admin_jwt_secret_key: str = ""
    admin_access_token_expire_minutes: int = 60
    admin_access_token_cookie_name: str = "saa_admin_access_token"
    admin_csrf_cookie_name: str = "saa_admin_csrf_token"

    # Cookie names / CSRF contract
    access_token_cookie_name: str = "saa_access_token"
    refresh_token_cookie_name: str = "saa_refresh_token"
    csrf_cookie_name: str = "saa_csrf_token"
    csrf_header_name: str = "X-CSRF-Token"

    # Gemini / AI agent (Layer 4)
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    chat_history_limit: int = 20

    # RAG (Layer 5)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 5
    max_syllabus_pdf_upload_bytes: int = 25 * 1024 * 1024

    # Redis cache (Layer 6)
    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = True
    cache_ttl_profile_seconds: int = 300
    cache_ttl_academic_seconds: int = 300
    cache_ttl_attendance_seconds: int = 120
    cache_ttl_assignments_seconds: int = 120
    cache_ttl_syllabus_seconds: int = 900

    @classmethod
    def from_env(cls) -> "Settings":
        cors_origins = _csv_env("CORS_ORIGINS", default=["http://localhost:3000"])
        admin_cors_origins = _csv_env(
            "ADMIN_CORS_ORIGINS",
            default=["http://localhost:3100", "http://127.0.0.1:3100"],
        )
        cookie_domain = os.getenv("AUTH_COOKIE_DOMAIN")
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        jwt_secret_key = _required_env("JWT_SECRET_KEY")
        admin_jwt_secret_key = os.getenv("ADMIN_JWT_SECRET_KEY", "").strip()
        if not admin_jwt_secret_key:
            # Domain-separated fallback so the private admin signing key never
            # equals the student signing key even when only JWT_SECRET_KEY is set.
            admin_jwt_secret_key = hmac.new(
                jwt_secret_key.encode("utf-8"),
                b"saa-private-admin-jwt-v1",
                hashlib.sha256,
            ).hexdigest()
        return cls(
            database_url=_required_env("DATABASE_URL"),
            jwt_secret_key=jwt_secret_key,
            admin_cors_origins=admin_cors_origins,
            admin_jwt_secret_key=admin_jwt_secret_key,
            admin_access_token_expire_minutes=_optional_int_env("ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES", 60),
            app_name=os.getenv("APP_NAME", "Student Academic Assistant API"),
            api_v1_prefix=os.getenv("API_V1_PREFIX", "/api/v1"),
            jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            access_token_expire_minutes=_optional_int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 15),
            refresh_token_expire_days=_optional_int_env("REFRESH_TOKEN_EXPIRE_DAYS", 7),
            auth_cookie_secure=_bool_env("AUTH_COOKIE_SECURE", False),
            auth_cookie_samesite=os.getenv("AUTH_COOKIE_SAMESITE", "lax"),
            auth_cookie_domain=cookie_domain.strip() if cookie_domain and cookie_domain.strip() else None,
            cors_origins=cors_origins,
            gemini_api_key=gemini_api_key.strip() if gemini_api_key and gemini_api_key.strip() else None,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            chat_history_limit=_optional_int_env("CHAT_HISTORY_LIMIT", 20),
            embedding_model_name=os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"),
            rag_chunk_size=_optional_int_env("RAG_CHUNK_SIZE", 1000),
            rag_chunk_overlap=_optional_int_env("RAG_CHUNK_OVERLAP", 200),
            rag_top_k=_optional_int_env("RAG_TOP_K", 5),
            max_syllabus_pdf_upload_bytes=_optional_int_env(
                "MAX_SYLLABUS_PDF_UPLOAD_BYTES", 25 * 1024 * 1024
            ),
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            redis_enabled=_bool_env("REDIS_ENABLED", True),
            cache_ttl_profile_seconds=_optional_int_env("CACHE_TTL_PROFILE_SECONDS", 300),
            cache_ttl_academic_seconds=_optional_int_env("CACHE_TTL_ACADEMIC_SECONDS", 300),
            cache_ttl_attendance_seconds=_optional_int_env("CACHE_TTL_ATTENDANCE_SECONDS", 120),
            cache_ttl_assignments_seconds=_optional_int_env("CACHE_TTL_ASSIGNMENTS_SECONDS", 120),
            cache_ttl_syllabus_seconds=_optional_int_env("CACHE_TTL_SYLLABUS_SECONDS", 900),
        )


settings = Settings.from_env()
